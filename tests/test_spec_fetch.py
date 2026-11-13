# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The spec files are downloaded and accepted only when they match the lock."""

from __future__ import annotations

import dataclasses
import hashlib
import os
import ssl
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

from tools.generate_sdk import _fetch, _generator, _specs
from tools.generate_sdk._fetch import SpecLockError, fetch, require_verified, verify_local
from tools.generate_sdk._specs import ROOT

GOOD = b"openapi: 3.0.3\ninfo: {title: Fake, version: '1'}\npaths: {}\n"
GOOD_SHA = hashlib.sha256(GOOD).hexdigest()


@pytest.fixture
def fake_spec(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> _specs.ServiceSpec:
    """Replace SERVICE_SPECS with one service whose file lives in ``tmp_path``."""

    service = dataclasses.replace(
        _specs.SERVICE_SPECS["folders"],
        source=tmp_path / "specs" / "fake-v1-openapi.yml",
        url="https://developer.sas.com/api/apis/fake-v1/specifications/openapi.yml",
        sha256=GOOD_SHA,
    )
    for module in (_specs, _fetch, _generator):
        monkeypatch.setattr(module, "SERVICE_SPECS", {"fake": service})
    return service


def _opener(body: bytes, calls: list[str]) -> _fetch.Opener:
    def opener(url: str) -> bytes:
        calls.append(url)
        return body

    return opener


def test_fetch_writes_a_matching_download(fake_spec, tmp_path) -> None:
    calls: list[str] = []
    problems = fetch(["fake"], opener=_opener(GOOD, calls), refresh_dir=tmp_path / "refresh")

    assert problems == []
    assert calls == [fake_spec.url]
    assert fake_spec.source.read_bytes() == GOOD
    assert verify_local(fake_spec).state == "ok"


def test_fetch_skips_the_download_when_the_local_file_already_matches(fake_spec, tmp_path) -> None:
    fake_spec.source.parent.mkdir(parents=True)
    fake_spec.source.write_bytes(GOOD)
    calls: list[str] = []

    assert fetch(["fake"], opener=_opener(GOOD, calls), refresh_dir=tmp_path / "r") == []
    assert calls == []


def test_forced_fetch_reports_an_upstream_change_and_keeps_the_local_file(
    fake_spec, tmp_path
) -> None:
    fake_spec.source.parent.mkdir(parents=True)
    fake_spec.source.write_bytes(GOOD)
    calls: list[str] = []

    problems = fetch(
        ["fake"], opener=_opener(b"new", calls), refresh_dir=tmp_path / "r", force=True
    )

    assert calls == [fake_spec.url]
    assert len(problems) == 1
    assert fake_spec.source.read_bytes() == GOOD


def test_fetch_never_writes_a_mismatched_download_to_the_spec_path(fake_spec, tmp_path) -> None:
    refresh = tmp_path / "refresh"
    problems = fetch(["fake"], opener=_opener(b"changed upstream", []), refresh_dir=refresh)

    assert len(problems) == 1
    assert GOOD_SHA in problems[0]
    assert hashlib.sha256(b"changed upstream").hexdigest() in problems[0]
    assert not fake_spec.source.exists()
    # The download is kept aside for review with tools.spec_diff.
    assert (refresh / fake_spec.source.name).read_bytes() == b"changed upstream"


def test_fetch_replaces_a_tampered_local_file(fake_spec, tmp_path) -> None:
    fake_spec.source.parent.mkdir(parents=True)
    fake_spec.source.write_bytes(b"tampered")

    assert fetch(["fake"], opener=_opener(GOOD, []), refresh_dir=tmp_path / "r") == []
    assert fake_spec.source.read_bytes() == GOOD


def test_fetch_retries_a_dropped_connection_then_succeeds(fake_spec, tmp_path) -> None:
    attempts: list[int] = []
    sleeps: list[float] = []

    def flaky(url: str) -> bytes:
        attempts.append(1)
        if len(attempts) < 3:
            raise urllib.error.URLError("connection reset")
        return GOOD

    assert fetch(["fake"], opener=flaky, refresh_dir=tmp_path / "r", sleep=sleeps.append) == []
    assert len(attempts) == 3
    assert sleeps == [1.0, 2.0]


def test_fetch_gives_up_after_the_retry_budget(fake_spec, tmp_path) -> None:
    def down(url: str) -> bytes:
        raise urllib.error.URLError("unreachable")

    problems = fetch(["fake"], opener=down, refresh_dir=tmp_path / "r", sleep=lambda _: None)

    assert len(problems) == 1
    assert "after 3 attempts" in problems[0]
    assert not fake_spec.source.exists()


@pytest.mark.parametrize(
    "error",
    [
        urllib.error.HTTPError("u", 404, "Not Found", None, None),  # type: ignore[arg-type]
        ssl.SSLCertVerificationError("bad certificate"),
    ],
)
def test_fetch_does_not_retry_http_or_tls_errors(fake_spec, tmp_path, error) -> None:
    attempts: list[int] = []

    def failing(url: str) -> bytes:
        attempts.append(1)
        raise error

    problems = fetch(["fake"], opener=failing, refresh_dir=tmp_path / "r", sleep=lambda _: None)

    assert len(problems) == 1
    assert attempts == [1]


def test_fetch_refuses_a_non_https_url(fake_spec, tmp_path, monkeypatch) -> None:
    plain = dataclasses.replace(fake_spec, url="http://developer.sas.com/x.yml")
    monkeypatch.setattr(_fetch, "SERVICE_SPECS", {"fake": plain})
    calls: list[str] = []

    problems = fetch(["fake"], opener=_opener(GOOD, calls), refresh_dir=tmp_path / "r")

    assert "non-https" in problems[0]
    assert calls == []


def test_a_failed_write_leaves_no_partial_file(fake_spec, tmp_path, monkeypatch) -> None:
    def broken_replace(src: str, dst: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(_fetch.os, "replace", broken_replace)
    with pytest.raises(OSError, match="disk full"):
        fetch(["fake"], opener=_opener(GOOD, []), refresh_dir=tmp_path / "r")

    assert list(fake_spec.source.parent.iterdir()) == []


def test_require_verified_names_the_fetch_command_for_a_missing_file(fake_spec) -> None:
    with pytest.raises(SpecLockError, match="--fetch"):
        require_verified(fake_spec)


def test_require_verified_refuses_a_mismatched_file(fake_spec) -> None:
    fake_spec.source.parent.mkdir(parents=True)
    fake_spec.source.write_bytes(b"tampered")

    with pytest.raises(SpecLockError, match=GOOD_SHA):
        require_verified(fake_spec)


def test_generation_refuses_unverified_specs_before_doing_any_work(fake_spec, tmp_path) -> None:
    with pytest.raises(SpecLockError, match="missing"):
        _generator.generate_selected_services(["fake"], tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_cli_fetch_reports_failure_with_exit_code_one(fake_spec, monkeypatch, capsys) -> None:
    from tools.generate_sdk import _cli

    monkeypatch.setattr(_cli, "SERVICE_SPECS", {"fake": fake_spec})
    monkeypatch.setattr(_cli, "fetch", lambda keys, force: ["fake: boom"])

    assert _cli.main(["--fetch"]) == 1
    assert "fake: boom" in capsys.readouterr().out


def test_list_specs_shows_the_lock_and_the_local_state(fake_spec, capsys) -> None:
    from tools.generate_sdk import _cli

    assert _cli.main(["--list-specs"]) == 0
    out = capsys.readouterr().out
    assert GOOD_SHA in out
    assert "| missing |" in out


def test_the_spec_directory_can_be_overridden(tmp_path) -> None:
    # A subprocess, because the directory is read once at import time.
    code = (
        "from tools.generate_sdk._specs import OPENAPI_DIR, SERVICE_SPECS;"
        "print(OPENAPI_DIR); print(SERVICE_SPECS['alerts'].source.parent)"
    )
    env = {**os.environ, "SASVI_OPENAPI_DIR": str(tmp_path)}
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, check=True
    )
    assert result.stdout.split() == [str(tmp_path), str(tmp_path)]

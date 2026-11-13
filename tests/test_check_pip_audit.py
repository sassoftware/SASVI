# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The Python audit exceptions expire the way the npm ones do."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from tools.check_pip_audit import EXCEPTIONS, check, load_exceptions, main

_TODAY = dt.date(2026, 10, 16)


def _exception(advisory: str, closure: str = "dev", review_by: str = "2027-01-31") -> dict:
    return {
        "advisory": advisory,
        "package": "p",
        "closure": closure,
        "review_by": review_by,
        "reason": "r",
    }


def test_a_current_exception_becomes_an_ignore_flag_for_its_closure_only() -> None:
    entries = [_exception("GHSA-aaaa-bbbb-cccc", "dev")]
    assert check(entries, closure="dev", today=_TODAY) == (
        ["--ignore-vuln GHSA-aaaa-bbbb-cccc"],
        [],
    )
    assert check(entries, closure="core", today=_TODAY) == ([], [])


def test_an_expired_exception_fails_every_closure() -> None:
    # The literal `--ignore-vuln` in ci.yml carried its review date in a comment,
    # so the date could pass and nothing would turn red.
    entries = [_exception("GHSA-aaaa-bbbb-cccc", "dev", review_by="2026-10-15")]
    flags, failures = check(entries, closure="core", today=_TODAY)
    assert flags == []
    assert failures == ["GHSA-aaaa-bbbb-cccc (p, dev): exception expired on 2026-10-15"]


def test_the_committed_exceptions_are_well_formed_and_current() -> None:
    # The file may be empty: the generator upgrade to 0.29.1 retired the last
    # exception (GHSA-5293-mq8x-g3xj).
    entries = load_exceptions(EXCEPTIONS)
    _, failures = check(entries, closure="dev", today=dt.date.today())
    assert not failures, failures


@pytest.mark.parametrize("missing", ["closure", "review_by", "reason"])
def test_a_malformed_entry_is_rejected(tmp_path: Path, missing: str) -> None:
    entry = _exception("GHSA-aaaa-bbbb-cccc")
    del entry[missing]
    path = tmp_path / "audit-exceptions.json"
    path.write_text(json.dumps({"exceptions": [entry]}))
    with pytest.raises(ValueError, match=missing):
        load_exceptions(path)


def test_main_prints_flags_and_exits_1_on_an_expired_entry(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "audit-exceptions.json"
    path.write_text(json.dumps({"exceptions": [_exception("GHSA-aaaa-bbbb-cccc", "cli")]}))
    assert main(["--closure", "cli", "--exceptions", str(path)]) == 0
    assert capsys.readouterr().out.strip() == "--ignore-vuln GHSA-aaaa-bbbb-cccc"

    path.write_text(
        json.dumps({"exceptions": [_exception("GHSA-aaaa-bbbb-cccc", "cli", "2000-01-01")]})
    )
    assert main(["--closure", "cli", "--exceptions", str(path)]) == 1
    captured = capsys.readouterr()
    assert captured.out == "" and "expired" in captured.err

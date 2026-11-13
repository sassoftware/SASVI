# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the ``tools.live_provision`` CLI.

No network, no env vars: connection plumbing is stubbed at the layer
``main()`` uses (``tests.live.support`` / ``tests.live_fixtures.provision``),
and every test chdirs to a tmp dir so the repo ``.env`` is never autoloaded.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.live import support as live_support
from tests.live_fixtures import provision
from tests.live_fixtures._provision.planner import Action, Plan
from tools import live_provision

_ENV_KEYS = (
    "SASVI_BASE_URL",
    "VIYA_URL",
    "SASVI_USERNAME",
    "SASVI_PASSWORD",
    "SASVI_VERIFY_SSL",
    "SASVI_TIMEOUT",
)


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch, tmp_path):
    """Blank connection env and neutral cwd (the repo `.env` must never load).

    setenv-then-delenv records each key in the monkeypatch undo stack, so
    values written later by ``_apply_env_overrides``/``_load_dotenv`` are
    rolled back even for keys that were originally absent.
    """
    for key in _ENV_KEYS:
        monkeypatch.setenv(key, "placeholder")
        monkeypatch.delenv(key)
    monkeypatch.chdir(tmp_path)
    # The autoload reads the repo-root .env from any directory, so the
    # tmp dir's (absent or test-written) file is named explicitly.
    monkeypatch.setenv("SASVI_DOTENV", str(tmp_path / ".env"))


class _FakeClient:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


def _stub_connection(monkeypatch) -> _FakeClient:
    client = _FakeClient()
    monkeypatch.setattr(live_support, "live_settings_from_env", lambda: object())
    monkeypatch.setattr(live_support, "build_live_client", lambda settings: client)
    return client


def _forbid_connection(monkeypatch) -> None:
    def _boom(*args, **kwargs):
        raise AssertionError("client factory must not be called")

    monkeypatch.setattr(live_support, "live_settings_from_env", _boom)
    monkeypatch.setattr(live_support, "build_live_client", _boom)


def _stub_manifest(monkeypatch) -> list[Path]:
    """Replace load_manifest with a sentinel loader; returns the seen paths."""
    seen: list[Path] = []

    def _load(path):
        seen.append(path)
        return object()

    monkeypatch.setattr(provision, "load_manifest", _load)
    return seen


def _plan_with_actions() -> Plan:
    return Plan(
        actions=(
            Action(op="create", kind="entity", target="sdt_person"),
            Action(op="update", kind="child_entity", target="sdt_note", parent="sdt_person"),
        )
    )


# ──────────────────────────────────────────────────────────────────────────
# parse_args
# ──────────────────────────────────────────────────────────────────────────


def test_parse_args_requires_subcommand() -> None:
    with pytest.raises(SystemExit) as excinfo:
        live_provision.parse_args([])
    assert excinfo.value.code == 2


@pytest.mark.parametrize("command", ["plan", "apply", "verify", "destroy", "gc"])
def test_parse_args_common_defaults(command: str) -> None:
    args = live_provision.parse_args([command])

    assert args.command == command
    assert args.manifest is None
    assert args.json is False
    assert args.base_url is None
    assert args.username is None
    assert args.password is None
    assert args.verify_ssl is None
    assert args.timeout is None


@pytest.mark.parametrize("command", ["plan", "apply", "verify", "destroy", "gc"])
def test_parse_args_common_flags(command: str) -> None:
    args = live_provision.parse_args([
        command,
        "--manifest",
        "custom/manifest.yaml",
        "--json",
        "--base-url",
        "https://viya.example.test",
        "--username",
        "analyst",
        "--password",
        "secret",
        "--verify-ssl",
        "false",
        "--timeout",
        "30",
    ])

    assert args.manifest == Path("custom/manifest.yaml")
    assert args.json is True
    assert args.base_url == "https://viya.example.test"
    assert args.username == "analyst"
    assert args.password == "secret"
    assert args.verify_ssl == "false"
    assert args.timeout == "30"


def test_parse_args_apply_flags() -> None:
    defaults = live_provision.parse_args(["apply"])
    assert defaults.dry_run is False
    assert defaults.fresh is False

    args = live_provision.parse_args(["apply", "--dry-run", "--fresh"])
    assert args.dry_run is True
    assert args.fresh is True


def test_parse_args_destroy_flags() -> None:
    defaults = live_provision.parse_args(["destroy"])
    assert defaults.yes is False
    assert defaults.keep_orphans is False

    args = live_provision.parse_args(["destroy", "--yes", "--keep-orphans"])
    assert args.yes is True
    assert args.keep_orphans is True


def test_parse_args_gc_flags() -> None:
    assert live_provision.parse_args(["gc"]).yes is False
    assert live_provision.parse_args(["gc", "--yes"]).yes is True


def test_parse_args_plan_rejects_apply_only_flags() -> None:
    with pytest.raises(SystemExit) as excinfo:
        live_provision.parse_args(["plan", "--dry-run"])
    assert excinfo.value.code == 2


def test_parse_args_viya_url_alias(monkeypatch) -> None:
    monkeypatch.setenv("VIYA_URL", "https://alias.example.test")

    args = live_provision.parse_args(["plan"])

    assert args.base_url == "https://alias.example.test"


def test_parse_args_loads_dotenv(tmp_path) -> None:
    (tmp_path / ".env").write_text(
        "\n".join([
            "SASVI_BASE_URL=https://viya.example.test",
            "SASVI_USERNAME=analyst",
            "SASVI_PASSWORD=secret",
        ]),
        encoding="utf-8",
    )

    args = live_provision.parse_args(["plan"])

    assert args.base_url == "https://viya.example.test"
    assert args.username == "analyst"
    assert args.password == "secret"


def test_parse_args_preserves_exported_env(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SASVI_BASE_URL", "https://env.example.test")
    monkeypatch.setenv("SASVI_USERNAME", "env-user")
    monkeypatch.setenv("SASVI_PASSWORD", "env-pass")
    (tmp_path / ".env").write_text(
        "\n".join([
            "SASVI_BASE_URL=https://file.example.test",
            "SASVI_USERNAME=file-user",
            "SASVI_PASSWORD=file-pass",
        ]),
        encoding="utf-8",
    )

    args = live_provision.parse_args(["plan"])

    assert args.base_url == "https://env.example.test"
    assert args.username == "env-user"
    assert args.password == "env-pass"


def test_parse_args_flag_beats_env(monkeypatch) -> None:
    monkeypatch.setenv("SASVI_BASE_URL", "https://env.example.test")

    args = live_provision.parse_args(["plan", "--base-url", "https://flag.example.test"])

    assert args.base_url == "https://flag.example.test"


# ──────────────────────────────────────────────────────────────────────────
# main: guard rails
# ──────────────────────────────────────────────────────────────────────────


def test_destroy_without_yes_exits_2_and_never_builds_client(monkeypatch, capsys) -> None:
    _forbid_connection(monkeypatch)

    exit_code = live_provision.main(["destroy", "--base-url", "https://viya.example.test"])

    assert exit_code == 2
    assert "destroy refused" in capsys.readouterr().err


def test_missing_base_url_exits_1(monkeypatch, capsys) -> None:
    _forbid_connection(monkeypatch)

    exit_code = live_provision.main(["plan"])

    assert exit_code == 1
    assert "--base-url" in capsys.readouterr().err


def test_manifest_load_error_exits_1_before_client(monkeypatch, capsys) -> None:
    _forbid_connection(monkeypatch)

    def _load(path):
        raise ValueError("manifest violations: boom")

    monkeypatch.setattr(provision, "load_manifest", _load)

    exit_code = live_provision.main(["plan", "--base-url", "https://viya.example.test"])

    assert exit_code == 1
    assert "error loading manifest" in capsys.readouterr().err


def test_main_never_prints_credentials(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)
    monkeypatch.setattr(provision, "plan_provision", lambda client, manifest: Plan())

    live_provision.main([
        "plan",
        "--base-url",
        "https://viya.example.test/path",
        "--username",
        "analyst",
        "--password",
        "hunter2-secret",
    ])

    captured = capsys.readouterr()
    combined = captured.out + captured.err
    assert "hunter2-secret" not in combined
    assert "analyst" not in combined
    assert "tenant: viya.example.test" in captured.err


# ──────────────────────────────────────────────────────────────────────────
# main: plan
# ──────────────────────────────────────────────────────────────────────────


def test_plan_empty_exits_0(monkeypatch, capsys) -> None:
    client = _stub_connection(monkeypatch)
    seen_paths = _stub_manifest(monkeypatch)
    monkeypatch.setattr(provision, "plan_provision", lambda client, manifest: Plan())

    exit_code = live_provision.main(["plan", "--base-url", "https://viya.example.test"])

    assert exit_code == 0
    assert "(no changes)" in capsys.readouterr().out
    assert seen_paths == [provision.MANIFEST_PATH]
    assert client.closed


def test_plan_forwards_custom_manifest_path(monkeypatch, tmp_path) -> None:
    _stub_connection(monkeypatch)
    seen_paths = _stub_manifest(monkeypatch)
    monkeypatch.setattr(provision, "plan_provision", lambda client, manifest: Plan())
    custom = tmp_path / "other.yaml"

    live_provision.main([
        "plan",
        "--manifest",
        str(custom),
        "--base-url",
        "https://viya.example.test",
    ])

    assert seen_paths == [custom]


def test_plan_nonempty_exits_3_and_prints_pretty_plan(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)
    monkeypatch.setattr(provision, "plan_provision", lambda client, manifest: _plan_with_actions())

    exit_code = live_provision.main(["plan", "--base-url", "https://viya.example.test"])

    assert exit_code == 3
    out = capsys.readouterr().out
    assert "+ create" in out
    assert "entity:sdt_person" in out
    assert "child_entity:sdt_person/sdt_note" in out
    assert "summary:" in out


def test_plan_json_output_parses(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)
    monkeypatch.setattr(provision, "plan_provision", lambda client, manifest: _plan_with_actions())

    exit_code = live_provision.main([
        "plan",
        "--json",
        "--base-url",
        "https://viya.example.test",
    ])

    assert exit_code == 3
    payload = json.loads(capsys.readouterr().out)
    assert [a["target"] for a in payload["actions"]] == ["sdt_person", "sdt_note"]


def test_plan_json_empty_exits_0(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)
    monkeypatch.setattr(provision, "plan_provision", lambda client, manifest: Plan())

    exit_code = live_provision.main([
        "plan",
        "--json",
        "--base-url",
        "https://viya.example.test",
    ])

    assert exit_code == 0
    assert json.loads(capsys.readouterr().out)["actions"] == []


def test_plan_command_error_exits_1_and_closes_client(monkeypatch, capsys) -> None:
    client = _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)

    def _boom(client, manifest):
        raise RuntimeError("tenant exploded")

    monkeypatch.setattr(provision, "plan_provision", _boom)

    exit_code = live_provision.main(["plan", "--base-url", "https://viya.example.test"])

    assert exit_code == 1
    assert "error: RuntimeError: tenant exploded" in capsys.readouterr().err
    assert client.closed


# ──────────────────────────────────────────────────────────────────────────
# main: verify
# ──────────────────────────────────────────────────────────────────────────


def test_verify_ok_exits_0(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)
    result = provision.VerifyResult(
        ok=True, residual=Plan(), objects={"entity:sdt_person": "verified"}
    )
    monkeypatch.setattr(provision, "verify_provision", lambda client, manifest: result)

    exit_code = live_provision.main(["verify", "--base-url", "https://viya.example.test"])

    assert exit_code == 0
    out = capsys.readouterr().out
    assert "verified" in out
    assert "entity:sdt_person" in out
    assert "residual plan:" not in out


def test_verify_not_ok_exits_3_and_prints_residual(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)
    result = provision.VerifyResult(
        ok=False,
        residual=_plan_with_actions(),
        objects={"entity:sdt_person": "missing"},
    )
    monkeypatch.setattr(provision, "verify_provision", lambda client, manifest: result)

    exit_code = live_provision.main(["verify", "--base-url", "https://viya.example.test"])

    assert exit_code == 3
    out = capsys.readouterr().out
    assert "missing" in out
    assert "residual plan:" in out
    assert "entity:sdt_person" in out


def test_verify_json_output_parses(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)
    result = provision.VerifyResult(
        ok=False,
        residual=_plan_with_actions(),
        objects={"entity:sdt_person": "drifted"},
    )
    monkeypatch.setattr(provision, "verify_provision", lambda client, manifest: result)

    exit_code = live_provision.main([
        "verify",
        "--json",
        "--base-url",
        "https://viya.example.test",
    ])

    assert exit_code == 3
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert payload["objects"] == {"entity:sdt_person": "drifted"}
    assert len(payload["residual"]["actions"]) == 2


# ──────────────────────────────────────────────────────────────────────────
# apply --fresh (C11a-10): the teardown needs the same confirmation as destroy
# ──────────────────────────────────────────────────────────────────────────


def test_parse_args_apply_fresh_flags() -> None:
    defaults = live_provision.parse_args(["apply"])
    assert defaults.yes is False
    assert defaults.keep_orphans is False

    args = live_provision.parse_args(["apply", "--fresh", "--yes", "--keep-orphans"])
    assert args.fresh is True
    assert args.yes is True
    assert args.keep_orphans is True


def test_apply_fresh_without_yes_exits_2_and_never_builds_client(monkeypatch, capsys) -> None:
    _forbid_connection(monkeypatch)

    exit_code = live_provision.main(["apply", "--fresh", "--base-url", "https://viya.example.test"])

    assert exit_code == 2
    assert "apply --fresh refused" in capsys.readouterr().err


def test_apply_fresh_dry_run_needs_no_yes_and_destroys_nothing(monkeypatch, capsys) -> None:
    client = _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)
    monkeypatch.setattr(
        provision,
        "destroy_provision",
        lambda *args, **kwargs: pytest.fail("--dry-run must not tear the namespace down"),
    )
    applied: list[bool] = []

    def _apply(client, manifest, *, dry_run):
        applied.append(dry_run)
        return provision.ApplyResult(dry_run=False, results=[])

    monkeypatch.setattr(provision, "apply_provision", _apply)

    exit_code = live_provision.main([
        "apply",
        "--fresh",
        "--dry-run",
        "--base-url",
        "https://viya.example.test",
    ])

    assert exit_code == 0
    assert applied == [True]
    assert client.closed


def test_apply_fresh_yes_forwards_keep_orphans_to_destroy(monkeypatch) -> None:
    client = _stub_connection(monkeypatch)
    _stub_manifest(monkeypatch)
    seen: dict[str, object] = {}

    def _destroy(client, manifest, *, include_orphans):
        seen["include_orphans"] = include_orphans
        return provision.ApplyResult(dry_run=False, results=[])

    monkeypatch.setattr(provision, "destroy_provision", _destroy)
    monkeypatch.setattr(
        provision,
        "apply_provision",
        lambda client, manifest, *, dry_run: provision.ApplyResult(dry_run=False, results=[]),
    )

    assert (
        live_provision.main([
            "apply",
            "--fresh",
            "--yes",
            "--keep-orphans",
            "--base-url",
            "https://x.example.test",
        ])
        == 0
    )
    assert seen == {"include_orphans": False}

    assert (
        live_provision.main(["apply", "--fresh", "--yes", "--base-url", "https://x.example.test"])
        == 0
    )
    assert seen == {"include_orphans": True}
    assert client.closed

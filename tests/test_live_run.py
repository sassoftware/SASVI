# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for ``tools.live_run`` and ``tools.live_drift``.

No network, no env vars: connection plumbing is stubbed at the layer the
tools use (``subprocess.run`` for the runner, ``tests.live.support`` /
``tests.live_fixtures.provision`` for drift), and every test chdirs to a tmp
dir so the repo ``.env`` is never autoloaded.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.live import support as live_support
from tests.live_fixtures import provision
from tests.live_fixtures._provision.planner import Action, Plan
from tests.live_fixtures._provision.specs.manifest import TenantManifest
from tools import live_drift, live_run

_ENV_KEYS = (
    "SASVI_BASE_URL",
    "VIYA_URL",
    "SASVI_USERNAME",
    "SASVI_PASSWORD",
    "SASVI_VERIFY_SSL",
    "SASVI_TIMEOUT",
    "SASVI_TEST_TIER",
)


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch, tmp_path):
    """Blank connection env and neutral cwd (the repo `.env` must never load).

    setenv-then-delenv records each key in the monkeypatch undo stack, so
    values written later by ``_apply_env_overrides``/``main`` are rolled back
    even for keys that were originally absent.
    """
    for key in _ENV_KEYS:
        monkeypatch.setenv(key, "placeholder")
        monkeypatch.delenv(key)
    monkeypatch.chdir(tmp_path)
    # The autoload reads the repo-root .env from any directory, so the
    # tmp dir's (absent or test-written) file is named explicitly.
    monkeypatch.setenv("SASVI_DOTENV", str(tmp_path / ".env"))


def _write_dotenv(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "\n".join([
            "SASVI_BASE_URL=https://viya.example.test",
            "SASVI_USERNAME=analyst",
            "SASVI_PASSWORD=secret",
        ]),
        encoding="utf-8",
    )


# ──────────────────────────────────────────────────────────────────────────
# live_run: parse_args
# ──────────────────────────────────────────────────────────────────────────


def test_live_run_parse_args_defaults() -> None:
    args = live_run.parse_args([])

    assert args.tier is None
    assert args.smoke is False
    assert args.fresh is False
    assert args.pytest_args == []
    assert args.base_url is None
    assert args.username is None
    assert args.password is None


def test_live_run_parse_args_loads_dotenv(tmp_path) -> None:
    _write_dotenv(tmp_path)

    args = live_run.parse_args([])

    assert args.base_url == "https://viya.example.test"
    assert args.username == "analyst"
    assert args.password == "secret"


def test_live_run_parse_args_preserves_exported_env(monkeypatch, tmp_path) -> None:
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

    args = live_run.parse_args([])

    assert args.base_url == "https://env.example.test"
    assert args.username == "env-user"
    assert args.password == "env-pass"


def test_live_run_parse_args_tier_choices() -> None:
    assert live_run.parse_args(["--tier", "3"]).tier == "3"
    with pytest.raises(SystemExit) as excinfo:
        live_run.parse_args(["--tier", "4"])
    assert excinfo.value.code == 2


def test_live_run_parse_args_passes_unknown_args_through_in_order() -> None:
    args = live_run.parse_args(["--smoke", "-k", "documents", "-x", "--maxfail=2"])

    assert args.smoke is True
    assert args.pytest_args == ["-k", "documents", "-x", "--maxfail=2"]


# ──────────────────────────────────────────────────────────────────────────
# live_run: main
# ──────────────────────────────────────────────────────────────────────────


def _stub_pytest_run(monkeypatch, returncode: int = 0) -> dict:
    recorded: dict = {}

    def _fake_run(command, check):
        recorded["command"] = command
        recorded["check"] = check
        recorded["tier_env"] = os.environ.get("SASVI_TEST_TIER")
        return SimpleNamespace(returncode=returncode)

    monkeypatch.setattr(live_run.subprocess, "run", _fake_run)
    return recorded


def _forbid_pytest_run(monkeypatch) -> None:
    def _boom(*args, **kwargs):
        raise AssertionError("pytest must not be invoked")

    monkeypatch.setattr(live_run.subprocess, "run", _boom)


def test_live_run_missing_base_url_exits_1_without_running_pytest(monkeypatch, capsys) -> None:
    _forbid_pytest_run(monkeypatch)

    exit_code = live_run.main([])

    assert exit_code == 1
    assert "--base-url" in capsys.readouterr().err


def test_live_run_main_builds_full_suite_command(monkeypatch) -> None:
    recorded = _stub_pytest_run(monkeypatch, returncode=5)

    exit_code = live_run.main([
        "--base-url",
        "https://viya.example.test",
        "--tier",
        "3",
        "--fresh",
        "-k",
        "documents",
    ])

    assert exit_code == 5
    assert recorded["command"] == [
        sys.executable,
        "-m",
        "pytest",
        "--run-live",
        "-m",
        "live",
        "-p",
        "tools.live_run",
        "--fresh",
        "-k",
        "documents",
    ]
    assert recorded["check"] is False
    assert recorded["tier_env"] == "3"
    assert os.environ["SASVI_BASE_URL"] == "https://viya.example.test"


def test_live_run_main_smoke_selects_smoke_markers(monkeypatch) -> None:
    recorded = _stub_pytest_run(monkeypatch)

    exit_code = live_run.main(["--smoke", "--base-url", "https://viya.example.test"])

    assert exit_code == 0
    assert recorded["command"][4:8] == [
        "-m",
        "live and smoke",
        "-p",
        "tools.live_run",
    ]
    assert "--fresh" not in recorded["command"]


def test_live_run_main_a_test_path_replaces_the_default_target(monkeypatch) -> None:
    # pytest runs the union of its targets: with tests/live still on the command
    # line, a path meant to narrow the run ran the whole suite as well.
    recorded = _stub_pytest_run(monkeypatch)

    live_run.main([
        "--base-url",
        "https://viya.example.test",
        "-q",
        "tests/live/test_search_modes_live.py",
    ])

    assert recorded["command"] == [
        sys.executable,
        "-m",
        "pytest",
        "--run-live",
        "-m",
        "live",
        "-p",
        "tools.live_run",
        "-q",
        "tests/live/test_search_modes_live.py",
    ]


def test_live_run_main_a_node_id_with_fresh_replaces_the_default_target(monkeypatch) -> None:
    recorded = _stub_pytest_run(monkeypatch)
    node = "tests/live/test_search_live.py::test_live_search_find_and_count"

    live_run.main(["--base-url", "https://viya.example.test", "--fresh", node])

    assert "tests/live" not in recorded["command"]
    assert recorded["command"][-2:] == ["--fresh", node]


@pytest.mark.parametrize(
    ("pytest_args", "expected"),
    [
        ([], 2),
        (["-k", "documents"], 2),
        (["-k=documents", "-q"], 2),
        (["-m", "smoke", "--deselect", "tests/live/test_a.py::test_documents"], 1),
        (["-p", "no:cacheprovider", "-rfE", "--tb", "short"], 2),
        (["--maxfail=1", "tests/live/test_a.py"], 1),
        (["tests/live/test_a.py", "-k", "documents", "tests/live/test_b.py::test_documents"], 2),
        (["--color", "no", "-m", "not smoke"], 1),
        (["--rootdir", "..", "-m", "not smoke"], 1),
        (["--capture", "no", "tests/live/test_b.py::test_documents"], 1),
    ],
)
def test_live_run_collects_only_requested_tests(
    tmp_path, monkeypatch, pytest_args, expected
) -> None:
    # Pytest falls back to the whole tests directory when an option value
    # such as "no" or "report.xml" is mistaken for the live target.
    monkeypatch.setenv("PYTHONPATH", str(live_run.ROOT), prepend=os.pathsep)
    (tmp_path / "pytest.ini").write_text(
        "[pytest]\ntestpaths = tests\nmarkers =\n    live\n    smoke\n"
    )
    (tmp_path / "conftest.py").write_text(
        "def pytest_addoption(parser):\n    parser.addoption('--run-live', action='store_true')\n"
    )
    live = tmp_path / "tests" / "live"
    live.mkdir(parents=True)
    for name, marker in [("a", ""), ("b", "@pytest.mark.smoke\n")]:
        (live / f"test_{name}.py").write_text(
            f"import pytest\n@pytest.mark.live\n{marker}def test_documents(): pass\n"
        )
    (live.parent / "test_offline.py").write_text("def test_unrelated(): assert False\n")

    result = live_run.main([
        "--base-url",
        "https://viya.example.test",
        "--junitxml",
        "report.xml",
        *pytest_args,
    ])

    assert result == 0
    assert live_run.junit_counts(tmp_path / "report.xml")["passed"] == expected


def test_live_run_main_defaults_tier_to_2_when_env_unset(monkeypatch) -> None:
    recorded = _stub_pytest_run(monkeypatch)

    live_run.main(["--base-url", "https://viya.example.test"])

    assert recorded["tier_env"] == "2"


def test_live_run_main_keeps_exported_tier_without_flag(monkeypatch) -> None:
    monkeypatch.setenv("SASVI_TEST_TIER", "1")
    recorded = _stub_pytest_run(monkeypatch)

    live_run.main(["--base-url", "https://viya.example.test"])

    assert recorded["tier_env"] == "1"


def test_live_run_main_tier_flag_overrides_exported_tier(monkeypatch) -> None:
    monkeypatch.setenv("SASVI_TEST_TIER", "1")
    recorded = _stub_pytest_run(monkeypatch)

    live_run.main(["--tier", "3", "--base-url", "https://viya.example.test"])

    assert recorded["tier_env"] == "3"


# ──────────────────────────────────────────────────────────────────────────
# live_drift: parse_args
# ──────────────────────────────────────────────────────────────────────────


def test_live_drift_parse_args_defaults() -> None:
    args = live_drift.parse_args([])

    assert args.manifest is None
    assert args.json is False
    assert args.probe_writes is False
    assert args.base_url is None
    assert args.username is None
    assert args.password is None


def test_live_drift_parse_args_loads_dotenv(tmp_path) -> None:
    _write_dotenv(tmp_path)

    args = live_drift.parse_args([])

    assert args.base_url == "https://viya.example.test"
    assert args.username == "analyst"
    assert args.password == "secret"


def test_live_drift_parse_args_flags() -> None:
    args = live_drift.parse_args([
        "--manifest",
        "custom/manifest.yaml",
        "--json",
        "--base-url",
        "https://viya.example.test",
    ])

    assert args.manifest == Path("custom/manifest.yaml")
    assert args.json is True


# ──────────────────────────────────────────────────────────────────────────
# live_drift: main
# ──────────────────────────────────────────────────────────────────────────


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


def _stub_drift(monkeypatch, plan: Plan) -> None:
    monkeypatch.setattr(provision, "load_manifest", lambda path: object())
    monkeypatch.setattr(provision, "snapshot_scoped", lambda client: TenantManifest())
    monkeypatch.setattr(provision, "plan_provision", lambda client, manifest: plan)


def _plan_with_actions() -> Plan:
    return Plan(
        actions=(
            Action(op="create", kind="entity", target="sdt_person"),
            Action(op="update", kind="reference_list", target="sdt_status"),
        )
    )


def test_live_drift_probe_writes_is_reserved(monkeypatch, capsys) -> None:
    _forbid_connection(monkeypatch)

    exit_code = live_drift.main(["--probe-writes", "--base-url", "https://viya.example.test"])

    assert exit_code == 2
    assert "not implemented" in capsys.readouterr().err


def test_live_drift_missing_base_url_exits_1(monkeypatch, capsys) -> None:
    _forbid_connection(monkeypatch)

    exit_code = live_drift.main([])

    assert exit_code == 1
    assert "--base-url" in capsys.readouterr().err


def test_live_drift_in_sync_exits_0(monkeypatch, capsys) -> None:
    client = _stub_connection(monkeypatch)
    _stub_drift(monkeypatch, Plan())

    exit_code = live_drift.main(["--base-url", "https://viya.example.test"])

    assert exit_code == 0
    out = capsys.readouterr().out
    assert "tenant catalogue:" in out
    assert "observed sdt_ namespace:" in out
    assert "(no changes)" in out
    assert client.closed


def test_live_drift_drift_exits_3(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_drift(monkeypatch, _plan_with_actions())

    exit_code = live_drift.main(["--base-url", "https://viya.example.test"])

    assert exit_code == 3
    out = capsys.readouterr().out
    assert "entity:sdt_person" in out
    assert "summary:" in out


def test_live_drift_json_output_parses(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_drift(monkeypatch, _plan_with_actions())

    exit_code = live_drift.main(["--json", "--base-url", "https://viya.example.test"])

    assert exit_code == 3
    payload = json.loads(capsys.readouterr().out)
    assert [a["target"] for a in payload["plan"]["actions"]] == ["sdt_person", "sdt_status"]
    assert payload["sdt_namespace"]["entities"] == []
    # The fake client has no admin surface: every catalogue section is a
    # recorded error, never a crash.
    assert set(payload["catalogue"]["errors"]) == {
        "entity_types",
        "relationships",
        "workflows",
        "queues",
        "reference_lists",
    }


def test_live_drift_never_prints_credentials(monkeypatch, capsys) -> None:
    _stub_connection(monkeypatch)
    _stub_drift(monkeypatch, Plan())

    live_drift.main([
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


def test_live_drift_catalogue_counts_real_sections() -> None:
    record = SimpleNamespace(name="person")
    client = SimpleNamespace(
        admin=SimpleNamespace(
            entity_types=SimpleNamespace(list=lambda: [record, SimpleNamespace(name="org")]),
            relationship_types=SimpleNamespace(list=lambda: [object()]),
            workflows=SimpleNamespace(list=lambda: []),
            queues=SimpleNamespace(list=lambda: [object(), object()]),
            reference_lists=SimpleNamespace(list=lambda: [object()]),
        )
    )

    cat = live_drift.catalogue(client)

    assert cat["entity_types"] == ["org", "person"]
    assert cat["counts"] == {
        "entity_types": 2,
        "relationships": 1,
        "workflows": 0,
        "queues": 2,
        "reference_lists": 1,
    }
    assert cat["errors"] == {}


# ──────────────────────────────────────────────────────────────────────────
# live_run: --evidence
# ──────────────────────────────────────────────────────────────────────────

_JUNIT = (
    '<?xml version="1.0"?><testsuites><testsuite tests="148" failures="{failures}" '
    'errors="0" skipped="5"/></testsuites>'
)


def _evidence_setup(monkeypatch, tmp_path: Path, *, dirty: str = "") -> Path:
    """Point the runner at a scratch root with a clean (or dirty) fake git."""
    root = tmp_path / "repo"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "sasvi"\nversion = "9.9.9"\n')
    monkeypatch.setattr(live_run, "ROOT", root)
    monkeypatch.setattr(live_run, "EVIDENCE_DIR", root / "release-evidence")

    def _fake_git(*args: str) -> str:
        if args[0] == "status":
            return dirty
        if args[:1] == ("rev-parse",):
            return f"tree-of-{args[1].split(':')[1]}"
        raise AssertionError(args)

    monkeypatch.setattr(live_run, "_git", _fake_git)
    monkeypatch.setattr(live_run, "service_api_versions", lambda: {"svi-datahub": 11})
    return root


def _stub_pytest_with_junit(monkeypatch, *, returncode: int = 0, failures: int = 0) -> dict:
    recorded: dict = {}

    def _fake_run(command, check):
        recorded["command"] = command
        report = next(arg for arg in command if arg.startswith("--junitxml="))
        Path(report.split("=", 1)[1]).write_text(_JUNIT.format(failures=failures))
        return SimpleNamespace(returncode=returncode)

    monkeypatch.setattr(live_run.subprocess, "run", _fake_run)
    return recorded


def test_evidence_records_counts_trees_and_api_versions_but_no_host(monkeypatch, tmp_path) -> None:
    root = _evidence_setup(monkeypatch, tmp_path)
    recorded = _stub_pytest_with_junit(monkeypatch)

    exit_code = live_run.main([
        "--base-url",
        "https://tenant.internal.example",
        "--tier",
        "3",
        "--evidence",
        "-q",
    ])

    assert exit_code == 0
    assert "-q" in recorded["command"]
    assert "tests/live" in recorded["command"]
    path = root / "release-evidence" / "v9.9.9.json"
    record = json.loads(path.read_text())
    assert record["tier"] == "3"
    assert record["counts"] == {"passed": 143, "failed": 0, "errors": 0, "skipped": 5}
    assert record["trees"] == {"src": "tree-of-src", "tests": "tree-of-tests"}
    assert record["service_api_versions"] == {"svi-datahub": 11}
    assert "tenant.internal.example" not in path.read_text()


def test_a_failed_run_writes_no_evidence(monkeypatch, tmp_path, capsys) -> None:
    root = _evidence_setup(monkeypatch, tmp_path)
    _stub_pytest_with_junit(monkeypatch, returncode=1, failures=2)

    exit_code = live_run.main([
        "--base-url",
        "https://viya.example.test",
        "--tier",
        "3",
        "--evidence",
    ])

    assert exit_code == 1
    assert not (root / "release-evidence").exists()
    assert "no release evidence" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("argv", "dirty", "fragment"),
    [
        (["--tier", "2"], "", "--tier 3"),
        (["--tier", "3", "--smoke"], "", "--smoke"),
        (["--tier", "3", "-k", "alerts"], "", "narrow it"),
        (["--tier", "3", "tests/live/test_cli_live.py"], "", "narrow it"),
        (["--tier", "3"], " M src/sasvi/config.py", "clean tree"),
    ],
)
def test_evidence_is_refused_for_a_partial_run_or_a_dirty_tree(
    monkeypatch, tmp_path, capsys, argv, dirty, fragment
) -> None:
    _evidence_setup(monkeypatch, tmp_path, dirty=dirty)
    _forbid_pytest_run(monkeypatch)

    exit_code = live_run.main(["--base-url", "https://viya.example.test", "--evidence", *argv])

    assert exit_code == 2
    assert fragment in capsys.readouterr().err


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["-q", "-p", "no:randomly", "--tb=short", "-x"], []),
        (["-k", "documents"], ["-k"]),
        (["-kdocuments"], ["-kdocuments"]),
        (["-m", "smoke"], ["-m"]),
        (["--deselect", "tests/live/test_x.py::test_y"], ["--deselect"]),
        (["tests/live/test_cli_live.py"], ["tests/live/test_cli_live.py"]),
    ],
)
def test_narrowing_pytest_args(args: list[str], expected: list[str]) -> None:
    assert live_run.narrowing_pytest_args(args) == expected

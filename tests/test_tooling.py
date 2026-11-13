# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import os
import subprocess
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from tools import check_actions_pinned, coverage_check, live_coverage_check, verify

ROOT = Path(__file__).resolve().parent.parent


def test_pyproject_version_matches_package_version() -> None:
    """packaging-repo-hygiene-001: pyproject and sasvi.__version__ must agree.

    The version is not single-sourced (pyproject uses a static string), so this
    guards against the two drifting — a wheel that reports one version while
    ``sasvi --version`` reports another.
    """
    from sasvi import __version__

    with (ROOT / "pyproject.toml").open("rb") as handle:
        pyproject = tomllib.load(handle)
    assert pyproject["project"]["version"] == __version__, (
        f"pyproject version {pyproject['project']['version']!r} != "
        f"sasvi.__version__ {__version__!r}; keep them in sync (or make the version dynamic)."
    )


def test_promote_excludes_internal_paths() -> None:
    """promote.sh must strip every internal-only path.

    A new internal-only top-level path that is not in EXCLUDE would silently
    publish to the lean public ``main`` — an unrecoverable leak for
    ``security/`` / ``internal/``.
    """
    promote = (ROOT / "scripts" / "promote.sh").read_text()
    required = [
        "AGENTS.md",
        "CLAUDE.md",
        "LEARNINGS.md",
        "backlog.md",
        "internal",
        "security",
        ".claude",
        ".vscode",
    ]
    missing = [p for p in required if p not in promote]
    assert not missing, f"promote.sh EXCLUDE is missing internal path(s): {missing}"


def test_tests_reading_internal_paths_skip_on_the_lean_checkout() -> None:
    """A dev-only fixture must not fail the suite on main.

    ``promote.sh`` strips ``internal/`` and ``security/``, so a test that reads
    a file under one of them raises ``FileNotFoundError`` on the lean production
    branch. That is how ``tests/test_raw_http_inventory.py`` turned a promotion
    into a red ``main``: the suite passed on ``dev``, and nothing ran it against
    the tree ``main`` would actually get. Such a test must skip instead.
    """
    internal_roots = ("internal", "security")
    offenders: list[str] = []
    for path in sorted((ROOT / "tests").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        # A path *join* is a filesystem read; a mention in prose or an error
        # message is not.
        joins = [root for root in internal_roots if f'/ "{root}"' in text or f"/ '{root}'" in text]
        if joins and "pytest.skip(" not in text:
            offenders.append(f"{path.relative_to(ROOT)} reads {joins} with no skip guard")
    assert not offenders, (
        "these tests read a path promote.sh strips, so they fail on main:\n  "
        + "\n  ".join(offenders)
        + "\nGuard them with a pytest.skip() call when the file is absent."
    )


def test_coverage_check_parse_args_defaults() -> None:
    args = coverage_check.parse_args([])

    assert args.sources == ["src/sasvi"]
    assert args.omit_patterns == ["src/sasvi/_generated/*", "src/sasvi/api/*"]
    assert args.fail_under == 85.0
    assert args.xml_output == "coverage.xml"
    assert args.pytest_args == [
        "tests",
        "-m",
        "not live and not perf and not perf_live and not perf_micro",
    ]


def test_live_coverage_check_parse_args_defaults(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SASVI_DOTENV", str(tmp_path / ".env"))
    monkeypatch.delenv("VIYA_URL", raising=False)
    monkeypatch.delenv("SASVI_BASE_URL", raising=False)
    monkeypatch.delenv("SASVI_USERNAME", raising=False)
    monkeypatch.delenv("SASVI_PASSWORD", raising=False)
    (tmp_path / ".env").write_text(
        "\n".join([
            "SASVI_BASE_URL=https://viya.example.test",
            "SASVI_USERNAME=analyst",
            "SASVI_PASSWORD=secret",
        ]),
        encoding="utf-8",
    )

    args = live_coverage_check.parse_args([])

    assert args.base_url == "https://viya.example.test"
    assert args.username == "analyst"
    assert args.password == "secret"
    assert args.sources == ["src/sasvi"]
    assert args.omit_patterns == ["src/sasvi/_generated/*", "src/sasvi/api/*"]
    assert args.fail_under is None
    assert args.xml_output == "live-coverage.xml"
    assert args.pytest_args == ["--run-live", "-m", "live", "tests/live"]
    assert args.include_offline is False


def test_live_coverage_writes_its_own_data_file(monkeypatch, tmp_path) -> None:
    """The live run must not share .coverage with the offline run.

    Both used the default data file, so whichever ran last owned it and the
    two kinds of evidence could not be told apart afterwards.
    """
    assert live_coverage_check.LIVE_DATA_FILE == ".coverage.live"
    assert live_coverage_check.OFFLINE_DATA_FILE == ".coverage.offline"
    assert live_coverage_check.LIVE_DATA_FILE != coverage_check.__dict__.get(
        "DATA_FILE", ".coverage"
    )

    recorded: dict[str, object] = {}

    class _FakeCoverage:
        def __init__(self, **kwargs: object) -> None:
            recorded.update(kwargs)

        def erase(self) -> None: ...
        def start(self) -> None: ...
        def stop(self) -> None: ...
        def save(self) -> None: ...
        def xml_report(self, outfile: str) -> None: ...
        def report(self) -> float:
            return 42.0

    monkeypatch.setattr(live_coverage_check, "Coverage", _FakeCoverage)
    monkeypatch.setattr(live_coverage_check.pytest, "main", lambda args: 0)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SASVI_DOTENV", str(tmp_path / ".env"))

    assert live_coverage_check.main(["--base-url", "https://viya.example.test"]) == 0
    assert recorded["data_file"] == ".coverage.live"


def test_live_coverage_offline_subprocess_is_isolated(monkeypatch) -> None:
    # The offline run must land in its own file, and must not gate on 85%:
    # this call measures, it does not enforce.
    captured: dict[str, object] = {}

    class _Done:
        returncode = 0

    def _fake_run(command, env, check):  # type: ignore[no-untyped-def]
        captured["command"] = command
        captured["env"] = env
        return _Done()

    monkeypatch.setattr(live_coverage_check.subprocess, "run", _fake_run)
    args = SimpleNamespace(sources=["src/sasvi"], omit_patterns=["src/sasvi/_generated/*"])

    assert live_coverage_check.run_offline_suite(args) == 0
    assert captured["env"]["COVERAGE_FILE"] == ".coverage.offline"
    command = captured["command"]
    assert "tools.coverage_check" in command
    assert command[command.index("--fail-under") + 1] == "0"
    # coverage.xml belongs to the gate's own run; do not clobber it.
    assert command[command.index("--xml-output") + 1] == "offline-coverage.xml"


def test_coverage_check_fail_under_trips(tmp_path: Path) -> None:
    package_dir = tmp_path / "samplepkg"
    package_dir.mkdir()
    (package_dir / "__init__.py").write_text("", encoding="utf-8")
    (package_dir / "module.py").write_text(
        "\n".join([
            "def covered() -> int:",
            "    return 1",
            "",
            "def uncovered() -> int:",
            "    return 2",
            "",
        ]),
        encoding="utf-8",
    )

    test_dir = tmp_path / "sampletests"
    test_dir.mkdir()
    (test_dir / "test_module.py").write_text(
        "\n".join([
            "from __future__ import annotations",
            "",
            "import sys",
            "from pathlib import Path",
            "",
            f"sys.path.insert(0, {str(tmp_path)!r})",
            "",
            "from samplepkg.module import covered",
            "",
            "def test_covered() -> None:",
            "    assert covered() == 1",
            "",
        ]),
        encoding="utf-8",
    )

    xml_output = tmp_path / "coverage.xml"
    env = dict(os.environ)
    env["COVERAGE_FILE"] = str(tmp_path / ".coverage")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "tools.coverage_check",
            "--source",
            str(package_dir),
            "--fail-under",
            "100",
            "--xml-output",
            str(xml_output),
            str(test_dir),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert xml_output.exists()
    assert "below fail-under" in result.stderr


def test_verify_uses_coverage_check(monkeypatch) -> None:
    commands: list[list[str]] = []

    def _record(command: list[str]) -> None:
        commands.append(command)

    monkeypatch.setattr(verify, "run", _record)

    exit_code = verify.main()

    assert exit_code == 0
    assert [sys.executable, "-m", "tools.coverage_check"] in commands
    assert [sys.executable, "-m", "pytest"] not in commands


def test_verify_runs_actions_pin_check(monkeypatch) -> None:
    # The action-pinning lint must be part of the standard verify gate.
    commands: list[list[str]] = []

    monkeypatch.setattr(verify, "run", commands.append)

    exit_code = verify.main()

    assert exit_code == 0
    assert [sys.executable, "-m", "tools.check_actions_pinned"] in commands


def test_check_actions_pinned_scan(tmp_path: Path) -> None:
    workflow = tmp_path / "sample.yml"
    workflow.write_text(
        "\n".join([
            "jobs:",
            "  build:",
            "    steps:",
            "      - uses: actions/checkout@v4",
            "      - uses: actions/setup-python@v5.4.0",
            "      - uses: actions/cache@0123456789abcdef0123456789abcdef01234567",
        ]),
        encoding="utf-8",
    )

    findings = check_actions_pinned._scan_workflow(workflow)

    assert len(findings) == 1
    assert "actions/checkout@v4" in findings[0]


def test_docker_and_refless_uses_are_checked(tmp_path: Path) -> None:
    """`docker://` references went unchecked."""
    workflow = tmp_path / "sample.yml"
    digest = "a" * 64
    workflow.write_text(
        "\n".join([
            "jobs:",
            "  build:",
            "    steps:",
            "      - uses: docker://alpine:3.19",
            f"      - uses: docker://alpine@sha256:{digest}",
            "      - uses: owner/repo",
            "      - uses: ./.github/actions/local",
        ]),
        encoding="utf-8",
    )

    findings = check_actions_pinned._scan_workflow(workflow)

    assert len(findings) == 2
    assert "docker://alpine:3.19" in findings[0]
    assert "owner/repo names no ref" in findings[1]


def test_a_missing_workflows_directory_fails(tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.setattr(check_actions_pinned, "_WORKFLOWS_DIR", tmp_path / "missing")

    assert check_actions_pinned.main() == 1

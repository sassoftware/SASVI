# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the interpreter matrix (`tools/verify_matrix.py`).

The matrix itself syncs one environment per Python and needs network access,
so the gate cannot run it. These tests drive its logic with a stubbed process
runner, which proves the commands it issues and how it reports failures.
"""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

import pytest

from tools import verify_matrix

_REPO_ROOT = Path(__file__).resolve().parent.parent


def test_supported_pythons_match_the_package_classifiers() -> None:
    with (_REPO_ROOT / "pyproject.toml").open("rb") as handle:
        classifiers = tomllib.load(handle)["project"]["classifiers"]
    declared = tuple(
        entry.rsplit(":: ", 1)[1]
        for entry in classifiers
        if entry.startswith("Programming Language :: Python :: 3.")
    )
    assert verify_matrix.SUPPORTED_PYTHONS == declared


def test_minimum_roots_are_the_declared_core_and_cli_requirements() -> None:
    roots = verify_matrix.minimum_roots()
    with (_REPO_ROOT / "pyproject.toml").open("rb") as handle:
        project = tomllib.load(handle)["project"]
    assert roots == project["dependencies"] + project["optional-dependencies"]["cli"]


def test_offline_suite_syncs_the_lock_outside_the_checkout_and_runs_offline_markers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[list[str], dict[str, str] | None]] = []

    def fake_run(command, *, cwd, env=None):
        calls.append((command, env))
        return True, "6841 passed, 12 skipped in 60.00s"

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    result = verify_matrix.offline_suite("3.11", tmp_path)

    sync, pytest_run = calls
    assert sync[0][:4] == ["uv", "sync", "--frozen", "--extra"]
    assert "--python" in sync[0] and "3.11" in sync[0]
    assert sync[1]["UV_PROJECT_ENVIRONMENT"] == str(tmp_path / "locked-py3.11")
    assert verify_matrix.OFFLINE_MARKERS in pytest_run[0]
    assert result == verify_matrix.CellResult(
        "3.11", "offline suite", True, "6841 passed, 12 skipped in 60.00s"
    )


def test_a_failed_sync_is_reported_without_running_pytest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []

    def fake_run(command, *, cwd, env=None):
        calls.append(command)
        return False, "No interpreter found for Python 3.12"

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    result = verify_matrix.offline_suite("3.12", tmp_path)

    assert len(calls) == 1
    assert not result.ok
    assert "uv sync failed" in result.detail


def test_latest_typer_cell_upgrades_typer_in_a_locked_copy_and_runs_the_cli_tests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The typer the lock pins is not the typer a fresh install gets."""
    calls: list[tuple[list[str], dict[str, str] | None]] = []

    def fake_run(command, *, cwd, env=None):
        calls.append((command, env))
        if command[1:3] == ["-c", "import typer; print(typer.__version__)"]:
            return True, "0.27.3\n"
        return True, "467 passed in 9.08s"

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    result = verify_matrix.latest_typer_cli("3.14", tmp_path)

    sync, upgrade, _version, pytest_run = calls
    assert sync[0][:4] == ["uv", "sync", "--frozen", "--extra"]
    assert sync[1]["UV_PROJECT_ENVIRONMENT"] == str(tmp_path / "typer-latest-py3.14")
    assert upgrade[0][:3] == ["uv", "pip", "install"]
    assert "--upgrade" in upgrade[0] and verify_matrix.LATEST_TYPER_SPEC in upgrade[0]
    assert str(tmp_path / "typer-latest-py3.14") in upgrade[0][upgrade[0].index("--python") + 1]
    assert pytest_run[0][1:4] == ["-m", "pytest", "tests/cli"]
    assert result == verify_matrix.CellResult(
        "3.14", "latest typer", True, "typer 0.27.3: 467 passed in 9.08s"
    )


def test_a_failed_typer_upgrade_is_reported_without_running_pytest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []

    def fake_run(command, *, cwd, env=None):
        calls.append(command)
        return (
            (False, "No solution found") if command[:3] == ["uv", "pip", "install"] else (True, "")
        )

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    result = verify_matrix.latest_typer_cli("3.14", tmp_path)

    assert len(calls) == 2
    assert not result.ok
    assert "typer upgrade failed" in result.detail


def test_lowest_install_resolves_direct_minimums_then_adds_the_wheel_without_deps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []
    environment = tmp_path / "lowest-py3.11"

    def fake_run(command, *, cwd, env=None):
        calls.append(command)
        if "-I" in command:
            return True, f"{environment}/lib/python3.11/site-packages/sasvi/__init__.py"
        return True, ""

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    wheel = tmp_path / "sasvi-0.1.0-py3-none-any.whl"
    result = verify_matrix.lowest_install("3.11", wheel, tmp_path)

    assert result.ok, result.detail
    minimums = next(command for command in calls if "lowest-direct" in command)
    assert minimums[minimums.index("-r") + 1] == str(tmp_path / "lowest-py3.11.in")
    assert (tmp_path / "lowest-py3.11.in").read_text().splitlines() == (
        verify_matrix.minimum_roots()
    )
    wheel_install = next(command for command in calls if str(wheel) in command)
    assert "--no-deps" in wheel_install
    assert any(command[-1] == "--help" for command in calls)
    assert any(command[-2:] == ["--json", "version"] for command in calls)


def test_lowest_install_reports_the_step_that_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_run(command, *, cwd, env=None):
        if command[-1] == "--help":
            return False, "RuntimeError: Type not yet supported: pathlib.Path | None"
        return True, ""

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    result = verify_matrix.lowest_install("3.11", tmp_path / "w.whl", tmp_path)

    assert not result.ok
    assert result.detail.startswith("--help:")
    assert "Type not yet supported" in result.detail


def test_lowest_install_rejects_an_import_from_outside_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_run(command, *, cwd, env=None):
        if "-I" in command:
            return True, "/somewhere/else/src/sasvi/__init__.py"
        return True, ""

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    result = verify_matrix.lowest_install("3.13", tmp_path / "w.whl", tmp_path)

    assert not result.ok
    assert "imported sasvi from" in result.detail


def test_render_lists_every_cell_then_the_failure_details() -> None:
    report = verify_matrix.render([
        verify_matrix.CellResult("3.11", "offline suite", False, "1 failed\nTypeError"),
        verify_matrix.CellResult("3.14", "offline suite", True, "6841 passed"),
    ])
    lines = report.splitlines()
    assert lines[1].startswith("3.11    offline suite   FAIL")
    assert lines[2] == "3.14    offline suite   pass  6841 passed"
    assert "--- 3.11 offline suite ---" in report
    assert report.rstrip().endswith("TypeError")


def test_skip_suite_requires_lowest() -> None:
    with pytest.raises(SystemExit):
        verify_matrix.main(["--skip-suite"])


def test_offline_suite_reports_the_pytest_summary_despite_trailing_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_run(command, *, cwd, env=None):
        separator = "-" * 40
        return True, f"== 6841 passed, 12 skipped in 60.00s ==\n{separator}"

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    result = verify_matrix.offline_suite("3.14", tmp_path)
    assert result.detail == "6841 passed, 12 skipped in 60.00s"


def test_highest_install_upgrades_the_declared_roots_over_the_lock_and_runs_the_suite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The lock pins typer 0.24 while the range admits 0.27, which vendors click."""
    calls: list[list[str]] = []

    def fake_run(command, *, cwd, env=None):
        calls.append(command)
        return True, "6841 passed in 60.00s"

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    result = verify_matrix.highest_install("3.14", tmp_path)

    sync, upgrade, pytest_run = calls
    assert sync[:3] == ["uv", "sync", "--frozen"]
    assert upgrade[:3] == ["uv", "pip", "install"] and "--upgrade" in upgrade
    assert upgrade[upgrade.index("--resolution") + 1] == "highest"
    requirements = Path(upgrade[upgrade.index("-r") + 1]).read_text().split()
    assert requirements == verify_matrix.minimum_roots()
    assert verify_matrix.OFFLINE_MARKERS in pytest_run
    assert result == verify_matrix.CellResult(
        "3.14", "highest install", True, "6841 passed in 60.00s"
    )


def test_skip_suite_accepts_highest(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verify_matrix.shutil, "which", lambda name: None)
    with pytest.raises(SystemExit):
        verify_matrix.main(["--skip-suite"])
    # --skip-suite with --highest is a valid combination: it fails only on the
    # missing uv, after argument parsing.
    assert verify_matrix.main(["--skip-suite", "--highest"]) == 1


def test_offline_suite_fails_when_pytest_prints_no_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exit 0 with no ``N passed`` line is not evidence that tests ran.

    The phase-0 record for 3.14 read ``pass ------`` because the summary
    column fell back to the last output line.
    """

    def fake_run(command, *, cwd, env=None):
        return True, "-" * 40

    monkeypatch.setattr(verify_matrix, "_run", fake_run)
    result = verify_matrix.offline_suite("3.14", tmp_path)
    assert not result.ok
    assert "printed no 'N passed' summary" in result.detail
    assert verify_matrix._pytest_summary("") is None
    assert verify_matrix._pytest_summary("= 3 passed in 1s =") == "3 passed in 1s"


def test_stderr_noise_after_the_summary_does_not_hide_it(tmp_path: Path) -> None:
    """A server thread's traceback on stderr hid pytest's summary on 3.13."""
    script = tmp_path / "noisy.py"
    script.write_text(
        "import sys\n"
        "print('=== 12 passed, 1 skipped in 1.00s ===')\n"
        "sys.stderr.write('\\n'.join(f'traceback line {n}' for n in range(40)))\n"
    )
    ok, detail = verify_matrix._run([sys.executable, str(script)], cwd=tmp_path)
    assert ok
    assert verify_matrix._pytest_summary(detail) == "12 passed, 1 skipped in 1.00s"

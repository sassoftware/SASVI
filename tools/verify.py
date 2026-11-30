# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import argparse
import filecmp
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tools import check_environment, live_coverage_check

ROOT = Path(__file__).resolve().parent.parent


def run(command: list[str]) -> None:
    """Run a gate command, streaming it and raising on a non-zero exit.

    Args:
        command: Argument vector to execute from the repository root.

    Raises:
        subprocess.CalledProcessError: If the command exits non-zero.
    """
    print("+", " ".join(command))
    subprocess.run(command, check=True, cwd=ROOT)


def _warn(message: str) -> None:
    """Emit a report-only warning that never affects the gate's exit code.

    Args:
        message: Human-readable warning body; multi-line messages are supported.
    """
    for line in message.splitlines() or [""]:
        print(f"WARN [report-only] {line}")


def warn_live_coverage(root: Path = ROOT) -> None:
    """Report public API surface that lacks any test reference (never fails).

    Wires the live-coverage convention into the local gate as a
    report-only advisory: it prints a WARNING
    listing exported symbols with no test reference and no ``# live-waiver:``,
    but never raises and never changes the gate's exit code.

    Args:
        root: Repository root to scan.
    """
    print("+ [report-only] live-coverage surface check")
    try:
        gaps = live_coverage_check.report_public_surface_gaps(root)
    except Exception as exc:  # defensive: an advisory must never break the gate
        _warn(f"live-coverage check skipped (analysis error): {exc!r}")
        return
    if gaps:
        _warn(
            "public symbols and write methods with no live-test reference and no "
            "'# live-waiver:' (add a live test or a live-waiver): " + ", ".join(gaps)
        )


def warn_ambient_packages(root: Path = ROOT) -> None:
    """Report typed packages installed outside the lock (never fails).

    Three consecutive reviews reported that this gate stops at mypy with
    a NumPy stub error, and all three read it as a defect in this repository.
    NumPy is not a dependency here: ``pandas`` had been installed by hand into
    one developer venv and brought it along. The error named the stub, not the
    package that pulled it in, so nobody could tell. This says so up front, and
    never blocks a legitimately extended environment.

    Args:
        root: Repository root to check against.
    """
    print("+ [report-only] environment check")
    try:
        message = check_environment.advisory_message(root)
    except Exception as exc:  # defensive: an advisory must never break the gate
        _warn(f"environment check skipped (error): {exc!r}")
        return
    if message:
        _warn(message)


def _find_pydoc_markdown() -> Path | None:
    """Locate the ``pydoc-markdown`` executable, if it is installed.

    Returns:
        Path to the executable next to the active interpreter or on ``PATH``,
        or ``None`` when it cannot be found.
    """
    candidate = Path(sys.executable).parent / "pydoc-markdown"
    if candidate.exists():
        return candidate
    found = shutil.which("pydoc-markdown")
    return Path(found) if found else None


def _tree_differences(left: Path, right: Path) -> list[str]:
    """Return relative paths that differ between two directory trees.

    Args:
        left: Freshly generated tree.
        right: Committed tree.

    Returns:
        Sorted relative paths present in only one tree or with differing
        contents.
    """
    comparison = filecmp.dircmp(str(left), str(right))
    differences = [
        *comparison.left_only,
        *comparison.right_only,
        *comparison.diff_files,
        *comparison.funny_files,
    ]
    for name in comparison.common_dirs:
        differences.extend(
            f"{name}/{child}" for child in _tree_differences(left / name, right / name)
        )
    return sorted(differences)


def _api_ref_drift(root: Path = ROOT) -> str | None:
    """Regenerate the API reference into a temp dir and detect drift (offline).

    Mirrors the ci.yml ``docs`` job (regenerate ``website/docs/api/generated`` and
    ``git diff --exit-code``) but renders into a throwaway directory so the
    working tree is never mutated, and reports instead of failing.

    Args:
        root: Repository root.

    Returns:
        A WARNING message when the committed reference is stale, when the
        tooling/inputs are unavailable (skip-with-warn), or when regeneration
        fails; ``None`` when the committed reference matches a fresh render.
    """
    config = root / "pydoc-markdown.yml"
    committed = root / "website" / "docs" / "api" / "generated"
    if not config.exists():
        return "api-ref drift check skipped: pydoc-markdown.yml not found"
    if not committed.exists():
        return "api-ref drift check skipped: website/docs/api/generated not found"
    executable = _find_pydoc_markdown()
    if executable is None:
        return "api-ref drift check skipped: pydoc-markdown is not installed"
    try:
        import yaml
    except Exception:
        return "api-ref drift check skipped: PyYAML is not available"

    spec = yaml.safe_load(config.read_text(encoding="utf-8"))
    for loader in spec.get("loaders", []):
        if "search_path" in loader:
            # Absolutize so the render is independent of the temp config's dir.
            loader["search_path"] = [str(root / "src")]
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        spec.setdefault("renderer", {})["docs_base_path"] = str(base)
        config_copy = base / "pydoc-markdown.yml"
        config_copy.write_text(yaml.safe_dump(spec), encoding="utf-8")
        # Render through the wrapper, as scripts/build_docs.sh does, or
        # every page would drift by the spans the wrapper repairs.
        result = subprocess.run(
            [sys.executable, "-m", "tools.render_api_reference", str(config_copy)],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        generated = base / "api" / "generated"
        if result.returncode != 0 or not generated.is_dir():
            tail = (result.stderr or result.stdout).strip().splitlines()[-1:] or [""]
            return f"api-ref drift check skipped: pydoc-markdown failed ({tail[0]})"
        # Mirror scripts/build_docs.sh: fold each package's per-module pages into
        # one index.md. Without this the fresh render still has its `_*.md` pages
        # and `__init__.md` names, so every package would report false drift.
        from tools.merge_api_reference import main as merge_api_reference

        merge_api_reference(generated)
        drift = _tree_differences(generated, committed)
        if drift:
            return (
                "website/docs/api/generated is stale (run scripts/build_docs.sh and commit): "
                + ", ".join(drift)
            )
    return None


def warn_api_ref_drift(root: Path = ROOT) -> None:
    """Report generated-API-reference drift as an advisory (never fails).

    Wires the ci.yml docs-drift check into the local gate as report-only
    A stale ``website/docs/api/generated`` prints a WARNING but
    never raises and never changes the gate's exit code.

    Args:
        root: Repository root.
    """
    print("+ [report-only] api-reference drift check")
    try:
        message = _api_ref_drift(root)
    except Exception as exc:  # defensive: an advisory must never break the gate
        _warn(f"api-ref drift check skipped (error): {exc!r}")
        return
    if message:
        _warn(message)


def main(argv: list[str] | None = None) -> int:
    """Run the full local verification gate.

    Args:
        argv: Optional argument list. ``None`` means no arguments.

    Returns:
        ``0`` on success. The report-only advisories at the end
        (``warn_live_coverage`` / ``warn_api_ref_drift``) print warnings but
        never change this exit code.
    """
    parser = argparse.ArgumentParser(prog="python -m tools.verify")
    parser.add_argument(
        "--skip-specs",
        action="store_true",
        help="Skip the spec download and the regeneration check, and nothing else.",
    )
    args = parser.parse_args(argv or [])
    warn_ambient_packages()
    # The specs are not committed. Download any missing one and check
    # every file against its pinned SHA-256 before anything reads them.
    if args.skip_specs:
        _warn("--skip-specs: the generated code was not compared with the pinned specs")
    else:
        run([sys.executable, "-m", "tools.generate_sdk", "--fetch"])
        run([sys.executable, "-m", "tools.generate_sdk", "--check"])
    # Enforce workflow action pinning as part of the standard gate.
    run([sys.executable, "-m", "tools.check_actions_pinned"])
    # The SAS open source starter kit requires the copyright and license header
    # at the top of every source file.
    run([sys.executable, "-m", "tools.check_source_headers"])
    run([sys.executable, "-m", "ruff", "check", "."])
    run([sys.executable, "-m", "ruff", "format", "--check", "."])
    # Authoritative docstring-coverage gate: ruff's D rules silently skip some
    # large modules, so the AST-based checker is the source of truth.
    run([sys.executable, "-m", "tools.check_docstrings"])
    # A fix applied to one of a sync/async pair and not the other passed
    # every other step. The twin check diffs each pair after normalizing it.
    run([sys.executable, "-m", "tools.check_twins"])
    # A renamed keyword or a dropped public name passed every other step.
    # The snapshot check fails on any difference from tests/snapshots/public_api.json.
    run([sys.executable, "-m", "tools.api_snapshot", "--check"])
    # The `--json` schemas ship in the wheel. A model changed without
    # rebuilding them would publish a contract the CLI no longer keeps.
    run([sys.executable, "-m", "tools.build_cli_schemas", "--check"])
    run([sys.executable, "-m", "mypy", "src/sasvi", "tests/type_checks"])
    run([sys.executable, "-m", "tools.coverage_check"])
    run([sys.executable, "-m", "build", "--no-isolation"])
    # Report-only advisories:
    # surface live-coverage gaps and API-reference drift locally, but NEVER let
    # them make the gate exit non-zero — the user decision is warn, not fail.
    warn_live_coverage()
    warn_api_ref_drift()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Unified runner for the live pytest suite (``tests/live``).

Wraps ``pytest --run-live`` with tier and smoke convenience flags::

    python -m tools.live_run --tier 3            # full suite at config tier
    python -m tools.live_run --smoke             # quick smoke subset
    python -m tools.live_run --tier 3 --fresh    # destroy + re-provision first
    python -m tools.live_run --tier 3 --evidence # also record release evidence
    python -m tools.live_run --tier 3 tests/live/test_search_live.py  # one file

``--tier`` exports ``SASVI_TEST_TIER`` for the tier-gating plugin; without the
flag an already-exported value is kept, otherwise the default tier (2, data)
is used. Any argument the runner does not recognize is passed through to
pytest unchanged. A bare test path or node id replaces the default
``tests/live`` target, so it narrows the run instead of adding to it.
Connection settings come from the standard flags, the environment, or the
repo-root ``.env`` (autoloaded from any directory;
``SASVI_DOTENV`` names another file).

``--evidence`` writes ``release-evidence/v<version>.json`` after a clean
tier-3 run of a clean tree: the counts, the tier, the API versions the tenant
reports (never its host name) and the git tree hashes of ``src/`` and
``tests/``. ``tools.release_check`` refuses a release whose evidence does not
match the code being released.

Exits with the pytest exit code.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ._live_env import _apply_env_overrides, _env, _load_dotenv

if TYPE_CHECKING:
    import pytest

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = ROOT / "release-evidence"
#: Services whose `apiMeta` the evidence records. Hosts are never recorded.
EVIDENCE_SERVICES = (
    "svi-alert",
    "svi-datahub",
    "svi-sand",
    "svi-transport",
    "files",
    "folders",
    "SASLogon",
)

# Mirrors tests.live_fixtures.tiering.DEFAULT_TIER (tier 2, data) without
# importing the tests package at tool-import time.
DEFAULT_TIER = "2"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    _load_dotenv()
    parser = argparse.ArgumentParser(
        prog="python -m tools.live_run",
        description="Run the live pytest suite (tests/live) at a given tier.",
        epilog="Unrecognized arguments are passed through to pytest.",
    )
    parser.add_argument(
        "--tier",
        choices=("1", "2", "3"),
        default=None,
        help=(
            "Session tier, exported as SASVI_TEST_TIER "
            "(default: keep an already-exported value, else 2)."
        ),
    )
    parser.add_argument(
        "--smoke",
        action="store_true",
        help='Run only the smoke subset (-m "live and smoke").',
    )
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="Destroy and re-provision the sdt_ fixture namespace first (needs tier 3).",
    )
    parser.add_argument(
        "--evidence",
        action="store_true",
        help=(
            "After a clean tier-3 run of a clean tree, write release-evidence/v<version>.json "
            "for tools.release_check."
        ),
    )
    parser.add_argument("--base-url", default=_env("SASVI_BASE_URL", None, aliases=("VIYA_URL",)))
    parser.add_argument("--username", default=_env("SASVI_USERNAME", None))
    parser.add_argument("--password", default=_env("SASVI_PASSWORD", None))
    parser.add_argument("--verify-ssl", default=_env("SASVI_VERIFY_SSL", None))
    parser.add_argument("--timeout", default=_env("SASVI_TIMEOUT", None))
    args, extra = parser.parse_known_args(argv)
    args.pytest_args = extra
    return args


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()


#: pytest options that select fewer tests. A run narrowed by one is not evidence.
_NARROWING_OPTIONS = ("-k", "-m", "--deselect", "--lf", "--last-failed", "--sw", "--stepwise")


#: pytest options whose value is the next argument, so that value is not a path.
_VALUE_OPTIONS = frozenset({
    "-p",
    "-o",
    "-c",
    "-W",
    "-r",
    "--tb",
    "--maxfail",
    "--rootdir",
    "--basetemp",
    "--durations",
})


def pytest_configure(config: pytest.Config) -> None:
    """Default to tests/live when pytest found no explicit paths or node ids."""
    # Pytest has parsed every option by now, plugin options included, so an
    # option value such as the "no" of --color no never counts as a test path.
    if config.args_source != config.ArgsSource.ARGS:
        config.args = ["tests/live"]
        config.args_source = config.ArgsSource.ARGS


def narrowing_pytest_args(pytest_args: list[str]) -> list[str]:
    """Return the pass-through arguments that would run less than the whole suite."""
    narrowing = []
    skip_value = False
    for arg in pytest_args:
        if skip_value:
            skip_value = False
            continue
        option = arg.split("=", 1)[0]
        if option in _NARROWING_OPTIONS or (option.startswith("-k") and len(option) > 2):
            narrowing.append(arg)
            skip_value = option in {"-k", "-m", "--deselect"} and "=" not in arg
        elif option in _VALUE_OPTIONS:
            skip_value = "=" not in arg
        elif not arg.startswith("-"):
            # A bare positional argument names a test path or node id.
            narrowing.append(arg)
    return narrowing


def evidence_blockers(args: argparse.Namespace) -> list[str]:
    """Return why ``--evidence`` cannot be honoured for this run, if anything."""
    blockers = []
    if os.environ.get("SASVI_TEST_TIER") != "3":
        blockers.append("--evidence needs --tier 3: only the full suite counts as evidence")
    if args.smoke:
        blockers.append("--evidence cannot be combined with --smoke")
    narrowing = narrowing_pytest_args(args.pytest_args)
    if narrowing:
        blockers.append(f"--evidence needs the whole suite; these arguments narrow it: {narrowing}")
    # The evidence names the tested trees by hash. Uncommitted changes
    # would be tested but not named, so the record would vouch for other code.
    if _git("status", "--porcelain", "--untracked-files=no") or _git(
        "status", "--porcelain", "--", "src", "tests"
    ):
        blockers.append("--evidence needs a clean tree: commit or stash your changes first")
    return blockers


def junit_counts(path: Path) -> dict[str, int]:
    """Read the pass, fail, error and skip counts from a pytest JUnit report."""
    root = ElementTree.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    totals = dict.fromkeys(("tests", "failures", "errors", "skipped"), 0)
    for suite in suites:
        for key in totals:
            totals[key] += int(suite.get(key, 0))
    return {
        "passed": totals["tests"] - totals["failures"] - totals["errors"] - totals["skipped"],
        "failed": totals["failures"],
        "errors": totals["errors"],
        "skipped": totals["skipped"],
    }


def service_api_versions() -> dict[str, Any]:
    """Ask each service for its API version. Best effort: errors are recorded."""
    from tests.live.support import build_live_client, live_settings_from_env

    versions: dict[str, Any] = {}
    try:
        client = build_live_client(live_settings_from_env())
    except Exception as exc:  # noqa: BLE001 - the evidence notes it and goes on
        return {"error": f"{type(exc).__name__}: could not sign in to read apiMeta"}
    with client:
        for service in EVIDENCE_SERVICES:
            try:
                response = client.custom.request(
                    "GET", f"/{service}/apiMeta", headers={"Accept": "application/json"}
                )
                versions[service] = response.json().get("apiVersion")
            except Exception as exc:  # noqa: BLE001 - one service must not void the rest
                versions[service] = f"unavailable ({type(exc).__name__})"
    return versions


def write_evidence(counts: dict[str, int], api_versions: dict[str, Any]) -> Path:
    """Write the evidence file for the declared version and return its path."""
    from tools.wheel_smoke import project_version

    version = project_version(ROOT)
    record = {
        "version": version,
        "date": datetime.datetime.now(datetime.UTC).date().isoformat(),
        "tier": os.environ.get("SASVI_TEST_TIER"),
        "counts": counts,
        "trees": {tree: _git("rev-parse", f"HEAD:{tree}") for tree in ("src", "tests")},
        "service_api_versions": api_versions,
    }
    EVIDENCE_DIR.mkdir(exist_ok=True)
    path = EVIDENCE_DIR / f"v{version}.json"
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.base_url:
        print("error: provide --base-url or set SASVI_BASE_URL", file=sys.stderr)
        return 1
    _apply_env_overrides(args)
    if args.tier is not None:
        os.environ["SASVI_TEST_TIER"] = args.tier
    elif not os.environ.get("SASVI_TEST_TIER"):
        os.environ["SASVI_TEST_TIER"] = DEFAULT_TIER
    if args.evidence:
        blockers = evidence_blockers(args)
        if blockers:
            for blocker in blockers:
                print(f"error: {blocker}", file=sys.stderr)
            return 2
    command = [
        sys.executable,
        "-m",
        "pytest",
        "--run-live",
        "-m",
        "live and smoke" if args.smoke else "live",
    ]
    if args.evidence:
        command.append("tests/live")
    else:
        # Load the default-target hook only for this runner.
        command.extend(["-p", "tools.live_run"])
    if args.fresh:
        command.append("--fresh")
    command.extend(args.pytest_args)
    if not args.evidence:
        return subprocess.run(command, check=False).returncode
    with tempfile.TemporaryDirectory() as scratch:
        report = Path(scratch) / "junit.xml"
        returncode = subprocess.run([*command, f"--junitxml={report}"], check=False).returncode
        if returncode != 0 or not report.is_file():
            print("no release evidence written: the live run did not pass", file=sys.stderr)
            return returncode or 1
        counts = junit_counts(report)
    if counts["failed"] or counts["errors"] or not counts["passed"]:
        print(f"no release evidence written: {counts}", file=sys.stderr)
        return 1
    path = write_evidence(counts, service_api_versions())
    print(f"wrote {path.relative_to(ROOT)}: commit it with the release change")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

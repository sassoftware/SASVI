# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Pick the tests a change needs from the files it touches.

Usage:

- ``python -m tools.change_scope --base origin/main`` prints ``docs`` or ``full``.
- ``python -m tools.change_scope --run-tests`` runs the offline tests for that
  scope. The pre-push hook calls it; pre-commit sets ``PRE_COMMIT_FROM_REF`` and
  ``PRE_COMMIT_TO_REF`` to the range being pushed.

A change that touches only ``examples/`` and ``website/`` cannot affect the
package, so it needs only the tests that read notebooks and docs: secrets and
internal hostnames, notebook calls against the real signatures, links, and the
docs snippets. Anything else, or a range that cannot be read, gets the full
offline suite.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: Paths that never reach the built package. The root README is not one: it is
#: the PyPI project page.
DOCS_PREFIXES = ("examples/", "website/")

#: The offline tests that read notebooks, scripts in examples/ and docs pages.
DOCS_TESTS = (
    "tests/test_examples_hygiene.py",
    "tests/test_docs_coverage.py",
    "tests/test_docs_snippets.py",
    "tests/test_docs_executed_snippets.py",
    "tests/test_compatibility_docs.py",
    "tests/test_public_files_hygiene.py",
    "tests/test_workflow_hygiene.py",
)

OFFLINE_MARKERS = "not live and not perf and not perf_live and not perf_micro"

_NO_COMMIT = "0" * 40


def scope_for(paths: Iterable[str]) -> str:
    """Return ``docs`` when every path is under examples/ or website/, else ``full``.

    An empty change is ``full``: no file list means the range was not read.
    """
    paths = [path for path in paths if path]
    if paths and all(path.startswith(DOCS_PREFIXES) for path in paths):
        return "docs"
    return "full"


def changed_files(base: str, head: str = "HEAD") -> list[str] | None:
    """Return the files changed between the merge base of ``base`` and ``head``.

    Returns ``None`` when git cannot answer, so the caller falls back to ``full``.
    """
    result = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...{head}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return result.stdout.splitlines()


def push_range(environ: dict[str, str]) -> tuple[str, str]:
    """Return the (base, head) refs of the push pre-commit is checking.

    A new branch has no remote ref (pre-commit passes 40 zeros), so the base is
    ``origin/main``.
    """
    head = environ.get("PRE_COMMIT_TO_REF") or "HEAD"
    base = environ.get("PRE_COMMIT_FROM_REF") or ""
    if not base or base == _NO_COMMIT:
        base = "origin/main"
    return base, head


def pytest_args(scope: str) -> list[str]:
    """Return the pytest arguments for ``scope``."""
    targets = list(DOCS_TESTS) if scope == "docs" else ["tests"]
    return [*targets, "-q", "-x", "-m", OFFLINE_MARKERS]


def main(argv: Sequence[str] | None = None) -> int:
    """Print the scope, or run the offline tests for it."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", help="compare against this ref (default: the push range)")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--run-tests", action="store_true", help="run the tests for the scope")
    args = parser.parse_args(argv)

    if args.base:
        base, head = args.base, args.head
    else:
        base, head = push_range(dict(os.environ))
    files = changed_files(base, head)
    scope = scope_for(files or [])
    if not args.run_tests:
        print(scope)
        return 0
    print(f"change_scope: {scope} tests for {base}...{head}", file=sys.stderr)
    return subprocess.run(
        [sys.executable, "-m", "pytest", *pytest_args(scope)], cwd=ROOT, check=False
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())

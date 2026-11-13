# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Fail on any npm advisory in the website lock that has no dated exception.

Usage: ``npm audit --json > audit.json; python -m tools.check_npm_audit audit.json``.

``npm audit`` has no way to accept one advisory, so a single unfixable finding
(an advisory with no patched release) would keep the step red forever, and a
step that is always red gets ignored. This reads the JSON report, collects the
advisories behind every vulnerable package, and fails on any that is not listed
in ``website/audit-exceptions.json`` or whose exception is past its
``review_by`` date. An exception that no longer matches a reported advisory is
named so it can be removed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EXCEPTIONS = ROOT / "website" / "audit-exceptions.json"
_GHSA = re.compile(r"GHSA(?:-[0-9a-z]{4}){3}")
#: An exception may not be dated further out than this. With no limit, a
#: review_by years ahead accepted an advisory for good.
MAX_REVIEW_HORIZON_DAYS = 183


def reported_advisories(report: dict[str, Any]) -> dict[str, set[str]]:
    """Map each advisory id in an ``npm audit --json`` report to its packages."""
    vulnerabilities = report.get("vulnerabilities")
    if not isinstance(vulnerabilities, dict):
        raise ValueError("not an npm audit --json report: no 'vulnerabilities' object")
    advisories: dict[str, set[str]] = {}
    for package, entry in vulnerabilities.items():
        for source in entry.get("via", []):
            if not isinstance(source, dict):
                continue  # a package name: the advisory is listed under that package
            match = _GHSA.search(str(source.get("url", "")))
            advisory = match.group() if match else f"npm-{source.get('source', '?')}"
            advisories.setdefault(advisory, set()).add(str(source.get("name", package)))
    return advisories


def load_exceptions(path: Path) -> dict[str, dict[str, str]]:
    """Return the exception entries keyed by advisory id, checking their shape."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    entries = raw.get("exceptions") if isinstance(raw, dict) else None
    if not isinstance(entries, list):
        raise ValueError(f"{path}: expected an object with an 'exceptions' list")
    exceptions: dict[str, dict[str, str]] = {}
    for entry in entries:
        missing = {"advisory", "package", "review_by", "reason"} - set(entry)
        if missing:
            raise ValueError(f"{path}: exception {entry!r} lacks {sorted(missing)}")
        dt.date.fromisoformat(entry["review_by"])
        exceptions[entry["advisory"]] = entry
    return exceptions


def check(
    report: dict[str, Any], exceptions: dict[str, dict[str, str]], *, today: dt.date
) -> tuple[list[str], list[str]]:
    """Return ``(failures, notes)`` for a report against the exception list."""
    advisories = reported_advisories(report)
    failures: list[str] = []
    # Only the `vulnerabilities` map was read. A report whose metadata
    # counts findings that the map does not carry passed as clean.
    totals = report.get("metadata", {}).get("vulnerabilities", {})
    counted = (
        sum(
            int(value) for key, value in totals.items() if key != "total" and isinstance(value, int)
        )
        if isinstance(totals, dict)
        else 0
    )
    if counted and not advisories:
        failures.append(
            f"the report's metadata counts {counted} vulnerabilities but names no advisory"
        )
    horizon = today + dt.timedelta(days=MAX_REVIEW_HORIZON_DAYS)
    for advisory, entry in sorted(exceptions.items()):
        if dt.date.fromisoformat(entry["review_by"]) > horizon:
            failures.append(
                f"{advisory}: review_by {entry['review_by']} is more than "
                f"{MAX_REVIEW_HORIZON_DAYS} days away; review exceptions at least twice a year"
            )
    for advisory, packages in sorted(advisories.items()):
        names = ", ".join(sorted(packages))
        exception = exceptions.get(advisory)
        if exception is None:
            failures.append(f"{advisory} ({names}) has no exception")
        elif dt.date.fromisoformat(exception["review_by"]) < today:
            failures.append(f"{advisory} ({names}): exception expired on {exception['review_by']}")
    notes = [
        f"{advisory} ({entry['package']}) is no longer reported; remove its exception"
        for advisory, entry in sorted(exceptions.items())
        if advisory not in advisories
    ]
    return failures, notes


def main(argv: list[str] | None = None) -> int:
    """Check an npm audit JSON report and return the process exit status."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path, help="Output of `npm audit --json`.")
    parser.add_argument("--exceptions", type=Path, default=EXCEPTIONS)
    args = parser.parse_args(argv)
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        failures, notes = check(report, load_exceptions(args.exceptions), today=dt.date.today())
    except (OSError, ValueError) as exc:
        print(f"::error::npm audit check could not run: {exc}")
        return 2
    for note in notes:
        print(f"::warning::{note}")
    for failure in failures:
        print(f"::error::{failure}")
    if failures:
        return 1
    print("npm audit: every reported advisory has a current exception")
    return 0


if __name__ == "__main__":
    sys.exit(main())

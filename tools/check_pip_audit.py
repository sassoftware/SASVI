# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Turn the dated Python audit exceptions into ``pip-audit`` flags, and expire them.

Usage: ``python -m tools.check_pip_audit --closure dev`` prints the
``--ignore-vuln <id>`` arguments for that closure, one per line, and exits 1
when any exception in ``audit-exceptions.json`` is past its ``review_by`` date.

The one Python exception lived as a literal ``--ignore-vuln`` in
``ci.yml`` with "Review by 2027-01-31" in a comment. The date could pass and
nothing would turn red, while the npm side (``website/audit-exceptions.json``
and ``tools/check_npm_audit.py``) fails on an expired entry. Both exception
mechanisms now have the same strength.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCEPTIONS = ROOT / "audit-exceptions.json"
CLOSURES = ("core", "cli", "dev")


def load_exceptions(path: Path) -> list[dict[str, str]]:
    """Return the exception entries, checking their shape.

    Args:
        path: The JSON file.

    Returns:
        The entries in file order.

    Raises:
        ValueError: When the file is not an exceptions list or an entry lacks a
            field, names an unknown closure or has an unparseable date.
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    entries = raw.get("exceptions") if isinstance(raw, dict) else None
    if not isinstance(entries, list):
        raise ValueError(f"{path}: expected an object with an 'exceptions' list")
    for entry in entries:
        missing = {"advisory", "package", "closure", "review_by", "reason"} - set(entry)
        if missing:
            raise ValueError(f"{path}: exception {entry!r} lacks {sorted(missing)}")
        if entry["closure"] not in CLOSURES:
            raise ValueError(
                f"{path}: {entry['advisory']} names unknown closure {entry['closure']!r}"
            )
        dt.date.fromisoformat(entry["review_by"])
    return entries


def check(
    entries: list[dict[str, str]], *, closure: str, today: dt.date
) -> tuple[list[str], list[str]]:
    """Return ``(ignore_flags, failures)`` for one closure.

    Args:
        entries: Loaded exception entries.
        closure: ``core``, ``cli`` or ``dev``.
        today: The date to judge ``review_by`` against.

    Returns:
        The ``--ignore-vuln`` arguments for the closure's current exceptions,
        and one failure line per expired exception in any closure.
    """
    failures = [
        f"{entry['advisory']} ({entry['package']}, {entry['closure']}): "
        f"exception expired on {entry['review_by']}"
        for entry in entries
        if dt.date.fromisoformat(entry["review_by"]) < today
    ]
    flags = [
        f"--ignore-vuln {entry['advisory']}"
        for entry in entries
        if entry["closure"] == closure and dt.date.fromisoformat(entry["review_by"]) >= today
    ]
    return flags, failures


def main(argv: list[str] | None = None) -> int:
    """Print the flags for a closure and return the process exit status."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--closure", choices=CLOSURES, required=True)
    parser.add_argument("--exceptions", type=Path, default=EXCEPTIONS)
    args = parser.parse_args(argv)
    try:
        flags, failures = check(
            load_exceptions(args.exceptions), closure=args.closure, today=dt.date.today()
        )
    except (OSError, ValueError) as exc:
        print(f"::error::audit exception check could not run: {exc}", file=sys.stderr)
        return 2
    for failure in failures:
        print(f"::error::{failure}", file=sys.stderr)
    if failures:
        return 1
    for flag in flags:
        print(flag)
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import argparse
import sys

import pytest
from coverage import Coverage

DEFAULT_SOURCE = ["src/sasvi"]
DEFAULT_OMIT = [
    "src/sasvi/_generated/*",
    "src/sasvi/api/*",
]
DEFAULT_PYTEST_ARGS = ["tests", "-m", "not live and not perf and not perf_live and not perf_micro"]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the non-live pytest suite under coverage for handwritten SVI code."
    )
    parser.add_argument(
        "--source",
        action="append",
        dest="sources",
        help="Override the coverage source roots. Repeat for multiple roots.",
    )
    parser.add_argument(
        "--omit",
        action="append",
        dest="omit_patterns",
        help="Override coverage omit patterns. Repeat for multiple patterns.",
    )
    parser.add_argument(
        "--fail-under",
        type=float,
        default=85.0,
        help="Fail when total coverage falls below this percentage.",
    )
    parser.add_argument(
        "--xml-output",
        default="coverage.xml",
        help="Write the XML report to this path.",
    )
    parser.add_argument("pytest_args", nargs="*")
    args = parser.parse_args(argv)
    args.sources = list(args.sources or DEFAULT_SOURCE)
    args.omit_patterns = list(args.omit_patterns or DEFAULT_OMIT)
    args.pytest_args = list(args.pytest_args or DEFAULT_PYTEST_ARGS)
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    coverage = Coverage(
        config_file=True,
        source=args.sources,
        omit=args.omit_patterns,
    )
    coverage.erase()
    coverage.start()
    pytest_exit_code = pytest.main(args.pytest_args)
    coverage.stop()
    coverage.save()
    coverage.xml_report(outfile=args.xml_output)
    total = coverage.report()
    if pytest_exit_code != 0:
        return int(pytest_exit_code)
    if total + 1e-9 < args.fail_under:
        print(
            f"Coverage {total:.2f}% is below fail-under {args.fail_under:.2f}%",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

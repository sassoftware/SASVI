# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ._perf import run_benchmark_suite

ROOT = Path(__file__).resolve().parent.parent


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the opt-in local performance benchmark suite."
    )
    parser.add_argument(
        "--budget-file",
        default=str(ROOT / "perf" / "budgets.toml"),
        help="Path to the checked-in performance budget file.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "artifacts" / "perf"),
        help="Directory for benchmark JSON and markdown summaries.",
    )
    parser.add_argument(
        "--refresh-baselines",
        action="store_true",
        help="Refresh the checked-in baselines from the current micro benchmark run.",
    )
    parser.add_argument(
        "--enforce-budgets",
        action="store_true",
        help="Fail if benchmark results exceed configured budgets.",
    )
    parser.add_argument("pytest_args", nargs="*")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    command = [
        sys.executable,
        "-m",
        "pytest",
        "tests/perf",
        "-m",
        "perf_micro",
        "--run-perf",
        "--benchmark-disable-gc",
        *args.pytest_args,
    ]
    return run_benchmark_suite(
        suite="micro",
        title="Micro Performance Summary",
        command=command,
        budget_path=Path(args.budget_file),
        output_dir=Path(args.output_dir),
        refresh_baselines=args.refresh_baselines,
        enforce_budgets=args.enforce_budgets,
        root=ROOT,
    )


if __name__ == "__main__":
    raise SystemExit(main())

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ._live_env import _apply_env_overrides, _env, _load_dotenv
from ._perf import run_benchmark_suite

ROOT = Path(__file__).resolve().parent.parent


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    _load_dotenv()
    parser = argparse.ArgumentParser(description="Run the opt-in live performance benchmark suite.")
    parser.add_argument("--base-url", default=_env("SASVI_BASE_URL", None, aliases=("VIYA_URL",)))
    parser.add_argument("--username", default=_env("SASVI_USERNAME", None))
    parser.add_argument("--password", default=_env("SASVI_PASSWORD", None))
    parser.add_argument("--verify-ssl", default=_env("SASVI_VERIFY_SSL", None))
    parser.add_argument("--timeout", default=_env("SASVI_TIMEOUT", None))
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
        help="Refresh the checked-in baselines from the current live benchmark run.",
    )
    parser.add_argument(
        "--enforce-budgets",
        action="store_true",
        help="Fail if live benchmark results exceed configured budgets.",
    )
    parser.add_argument("pytest_args", nargs="*")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.base_url or not args.username or not args.password:
        raise SystemExit("Provide --base-url/--username/--password or set SASVI_* env vars")
    _apply_env_overrides(args)
    command = [
        sys.executable,
        "-m",
        "pytest",
        "tests/perf",
        "-m",
        "perf_live",
        "--run-live-perf",
        "--benchmark-disable-gc",
        # Without the per-round samples there is no p95 to check.
        "--benchmark-save-data",
        *args.pytest_args,
    ]
    return run_benchmark_suite(
        suite="live",
        title="Live Performance Summary",
        command=command,
        budget_path=Path(args.budget_file),
        output_dir=Path(args.output_dir),
        refresh_baselines=args.refresh_baselines,
        enforce_budgets=args.enforce_budgets,
        root=ROOT,
    )


if __name__ == "__main__":
    raise SystemExit(main())

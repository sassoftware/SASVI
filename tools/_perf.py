# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime as dt
import json
import math
import platform
import subprocess

# packaging-repo-hygiene-002: requires-python >= 3.11 always ships stdlib
# tomllib, so the third-party tomli dependency is unnecessary.
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

# A p95 interpolated from two or three samples is not a p95. The live
# write benchmarks collect that few, so a refresh records no p95 baseline for
# them and a budgeted p95 with fewer rounds fails loudly instead of passing on
# a number that is mostly interpolation.
MIN_P95_ROUNDS = 5


@dataclass(frozen=True)
class SuiteThresholds:
    median_pct: float
    median_ms: float
    p95_pct: float | None = None
    p95_ms: float | None = None
    # The absolute floor (``median_ms``) is there for timer noise, but
    # at 0.25 ms it was larger than every micro baseline, so a 2x slowdown of
    # a 20 us function passed. ``median_floor_pct`` caps the floor at this
    # fraction of the baseline: with 1.0 the allowed delta never exceeds the
    # baseline itself, so doubling always fails, whatever the floor.
    median_floor_pct: float | None = None


@dataclass(frozen=True)
class BenchmarkBudget:
    perf_id: str
    suite: str
    baseline_median_ms: float
    baseline_p95_ms: float | None = None
    optional: bool = False
    median_pct: float | None = None
    median_ms: float | None = None
    p95_pct: float | None = None
    p95_ms: float | None = None
    median_floor_pct: float | None = None


@dataclass(frozen=True)
class BenchmarkResult:
    perf_id: str
    suite: str
    fullname: str
    name: str
    median_ms: float
    p95_ms: float | None
    rounds: int
    iterations: int


@dataclass(frozen=True)
class ComparisonItem:
    perf_id: str
    suite: str
    median_ms: float
    baseline_median_ms: float
    allowed_median_delta_ms: float
    median_delta_ms: float
    median_regression: bool
    p95_ms: float | None
    baseline_p95_ms: float | None
    allowed_p95_delta_ms: float | None
    p95_delta_ms: float | None
    p95_regression: bool
    p95_missing: bool = False
    rounds: int = 0


@dataclass(frozen=True)
class ComparisonReport:
    suite: str
    items: tuple[ComparisonItem, ...]
    missing_results: tuple[str, ...]
    optional_missing_results: tuple[str, ...]
    unbudgeted_results: tuple[str, ...]

    @property
    def has_failures(self) -> bool:
        if self.missing_results or self.unbudgeted_results:
            return True
        return any(
            item.median_regression or item.p95_regression or item.p95_missing for item in self.items
        )


@dataclass(frozen=True)
class BudgetFile:
    defaults: dict[str, SuiteThresholds]
    benchmarks: dict[str, BenchmarkBudget]
    # A baseline is only meaningful on the machine and interpreter that
    # produced it; the file used to record neither, so a red micro run could
    # not be told apart from a slower machine.
    provenance: dict[str, dict[str, str]] = field(default_factory=dict)


def ensure_perf_dependencies() -> None:
    try:
        import pytest_benchmark  # noqa: F401
    except ModuleNotFoundError as exc:  # pragma: no cover - dependency check
        raise RuntimeError(
            "pytest-benchmark is required for perf runs. Install with `.[dev,perf]`."
        ) from exc


def load_budgets(path: Path) -> BudgetFile:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    defaults_raw = raw.get("defaults")
    benchmarks_raw = raw.get("benchmarks")
    if not isinstance(defaults_raw, dict) or not isinstance(benchmarks_raw, dict):
        raise ValueError(f"Invalid perf budget file: {path}")

    defaults: dict[str, SuiteThresholds] = {}
    for suite_name, payload in defaults_raw.items():
        if not isinstance(payload, dict):
            raise ValueError(f"Invalid defaults for suite {suite_name!r}")
        defaults[str(suite_name)] = SuiteThresholds(
            median_pct=float(payload["median_pct"]),
            median_ms=float(payload["median_ms"]),
            p95_pct=_optional_float(payload.get("p95_pct")),
            p95_ms=_optional_float(payload.get("p95_ms")),
            median_floor_pct=_optional_float(payload.get("median_floor_pct")),
        )

    benchmarks: dict[str, BenchmarkBudget] = {}
    for perf_id, payload in benchmarks_raw.items():
        if not isinstance(payload, dict):
            raise ValueError(f"Invalid budget entry for benchmark {perf_id!r}")
        benchmarks[str(perf_id)] = BenchmarkBudget(
            perf_id=str(perf_id),
            suite=str(payload["suite"]),
            baseline_median_ms=_baseline_ms(payload.get("baseline_median_ms"), perf_id=perf_id),
            baseline_p95_ms=(
                None
                if payload.get("baseline_p95_ms") is None
                else _baseline_ms(payload["baseline_p95_ms"], perf_id=perf_id)
            ),
            optional=bool(payload.get("optional", False)),
            median_pct=_optional_float(payload.get("median_pct")),
            median_ms=_optional_float(payload.get("median_ms")),
            p95_pct=_optional_float(payload.get("p95_pct")),
            p95_ms=_optional_float(payload.get("p95_ms")),
            median_floor_pct=_optional_float(payload.get("median_floor_pct")),
        )

    provenance_raw = raw.get("provenance", {})
    if not isinstance(provenance_raw, dict) or not all(
        isinstance(entry, dict) for entry in provenance_raw.values()
    ):
        raise ValueError(f"Invalid provenance table in perf budget file: {path}")
    provenance = {
        str(suite_name): {str(key): str(value) for key, value in entry.items()}
        for suite_name, entry in provenance_raw.items()
    }

    return BudgetFile(defaults=defaults, benchmarks=benchmarks, provenance=provenance)


def save_budgets(path: Path, budget_file: BudgetFile) -> None:
    lines = ["version = 1", ""]

    for suite_name in sorted(budget_file.defaults):
        thresholds = budget_file.defaults[suite_name]
        lines.extend([
            f"[defaults.{suite_name}]",
            f"median_pct = {_format_float(thresholds.median_pct)}",
            f"median_ms = {_format_float(thresholds.median_ms)}",
        ])
        if thresholds.p95_pct is not None:
            lines.append(f"p95_pct = {_format_float(thresholds.p95_pct)}")
        if thresholds.p95_ms is not None:
            lines.append(f"p95_ms = {_format_float(thresholds.p95_ms)}")
        if thresholds.median_floor_pct is not None:
            lines.append(f"median_floor_pct = {_format_float(thresholds.median_floor_pct)}")
        lines.append("")

    for suite_name in sorted(budget_file.provenance):
        lines.append(f"[provenance.{suite_name}]")
        for key, value in sorted(budget_file.provenance[suite_name].items()):
            lines.append(f"{key} = {json.dumps(value)}")
        lines.append("")

    for perf_id in sorted(budget_file.benchmarks):
        budget = budget_file.benchmarks[perf_id]
        lines.extend([
            f'[benchmarks."{perf_id}"]',
            f'suite = "{budget.suite}"',
            f"baseline_median_ms = {_format_float(budget.baseline_median_ms)}",
        ])
        if budget.baseline_p95_ms is not None:
            lines.append(f"baseline_p95_ms = {_format_float(budget.baseline_p95_ms)}")
        if budget.optional:
            lines.append("optional = true")
        if budget.median_pct is not None:
            lines.append(f"median_pct = {_format_float(budget.median_pct)}")
        if budget.median_ms is not None:
            lines.append(f"median_ms = {_format_float(budget.median_ms)}")
        if budget.p95_pct is not None:
            lines.append(f"p95_pct = {_format_float(budget.p95_pct)}")
        if budget.p95_ms is not None:
            lines.append(f"p95_ms = {_format_float(budget.p95_ms)}")
        if budget.median_floor_pct is not None:
            lines.append(f"median_floor_pct = {_format_float(budget.median_floor_pct)}")
        lines.append("")

    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def load_benchmark_results(path: Path) -> dict[str, BenchmarkResult]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    results: dict[str, BenchmarkResult] = {}
    for item in raw.get("benchmarks", []):
        if not isinstance(item, dict):
            continue
        extra_info = item.get("extra_info")
        stats = item.get("stats")
        if not isinstance(extra_info, dict) or not isinstance(stats, dict):
            continue
        perf_id = str(extra_info.get("perf_id") or item.get("fullname") or item.get("name"))
        suite = str(extra_info.get("suite") or _infer_suite(perf_id))
        samples = cast(list[Any], stats.get("data")) if isinstance(stats.get("data"), list) else []
        # A NaN median compares False against every limit and a
        # negative one always "improves", so both passed --enforce-budgets
        # and --refresh-baselines would have written them into budgets.toml.
        median_ms = _measured_ms(stats.get("median"), perf_id=perf_id, what="median")
        for sample in samples:
            _measured_ms(sample, perf_id=perf_id, what="sample")
        results[perf_id] = BenchmarkResult(
            perf_id=perf_id,
            suite=suite,
            fullname=str(item.get("fullname") or ""),
            name=str(item.get("name") or perf_id),
            median_ms=median_ms,
            p95_ms=_percentile_ms(samples, 0.95),
            rounds=_count(stats.get("rounds"), perf_id=perf_id, what="rounds"),
            iterations=_count(stats.get("iterations"), perf_id=perf_id, what="iterations"),
        )
    return results


def compare_results(
    budget_file: BudgetFile,
    results: dict[str, BenchmarkResult],
    *,
    suite: str,
) -> ComparisonReport:
    defaults = budget_file.defaults.get(suite)
    if defaults is None:
        raise ValueError(f"No default thresholds configured for suite {suite!r}")

    expected = {
        perf_id: budget
        for perf_id, budget in budget_file.benchmarks.items()
        if budget.suite == suite
    }
    actual = {perf_id: result for perf_id, result in results.items() if result.suite == suite}

    items: list[ComparisonItem] = []
    for perf_id in sorted(expected.keys() & actual.keys()):
        budget = expected[perf_id]
        result = actual[perf_id]
        threshold = _effective_thresholds(budget, defaults)
        allowed_median_delta_ms = max(
            budget.baseline_median_ms * threshold.median_pct,
            allowed_floor_ms(budget.baseline_median_ms, threshold),
        )
        median_delta_ms = result.median_ms - budget.baseline_median_ms
        median_regression = median_delta_ms > allowed_median_delta_ms + 1e-9

        baseline_p95_ms = budget.baseline_p95_ms
        allowed_p95_delta_ms: float | None = None
        p95_delta_ms: float | None = None
        p95_regression = False
        p95_budgeted = (
            baseline_p95_ms is not None
            and threshold.p95_pct is not None
            and threshold.p95_ms is not None
        )
        # A run without per-round samples has no p95, and the check
        # used to be skipped silently, so no live p95 budget was ever applied.
        # A p95 from fewer than MIN_P95_ROUNDS samples is interpolation,
        # so it is treated as missing rather than compared.
        p95_missing = p95_budgeted and (result.p95_ms is None or result.rounds < MIN_P95_ROUNDS)
        if (
            not p95_missing
            and result.p95_ms is not None
            and baseline_p95_ms is not None
            and threshold.p95_pct is not None
            and threshold.p95_ms is not None
        ):
            allowed_p95_delta_ms = max(
                baseline_p95_ms * threshold.p95_pct,
                threshold.p95_ms,
            )
            p95_delta_ms = result.p95_ms - baseline_p95_ms
            p95_regression = p95_delta_ms > allowed_p95_delta_ms + 1e-9

        items.append(
            ComparisonItem(
                perf_id=perf_id,
                suite=suite,
                median_ms=result.median_ms,
                baseline_median_ms=budget.baseline_median_ms,
                allowed_median_delta_ms=allowed_median_delta_ms,
                median_delta_ms=median_delta_ms,
                median_regression=median_regression,
                p95_ms=result.p95_ms,
                baseline_p95_ms=baseline_p95_ms,
                allowed_p95_delta_ms=allowed_p95_delta_ms,
                p95_delta_ms=p95_delta_ms,
                p95_regression=p95_regression,
                p95_missing=p95_missing,
                rounds=result.rounds,
            )
        )

    missing_results = tuple(sorted(expected.keys() - actual.keys()))
    optional_missing_results = tuple(
        sorted(perf_id for perf_id in missing_results if expected[perf_id].optional)
    )
    missing_results = tuple(
        sorted(perf_id for perf_id in missing_results if not expected[perf_id].optional)
    )
    unbudgeted_results = tuple(sorted(actual.keys() - expected.keys()))
    return ComparisonReport(
        suite=suite,
        items=tuple(items),
        missing_results=missing_results,
        optional_missing_results=optional_missing_results,
        unbudgeted_results=unbudgeted_results,
    )


def refresh_budgets(
    budget_file: BudgetFile,
    results: dict[str, BenchmarkResult],
    *,
    suite: str,
) -> BudgetFile:
    benchmarks = dict(budget_file.benchmarks)
    for result in results.values():
        if result.suite != suite:
            continue
        existing = benchmarks.get(result.perf_id)
        # No p95 baseline from a run too short to have one.
        records_p95 = suite == "live" and result.rounds >= MIN_P95_ROUNDS
        benchmarks[result.perf_id] = BenchmarkBudget(
            perf_id=result.perf_id,
            suite=suite,
            baseline_median_ms=result.median_ms,
            baseline_p95_ms=result.p95_ms if records_p95 else None,
            optional=existing.optional if existing is not None else False,
            median_pct=existing.median_pct if existing is not None else None,
            median_ms=existing.median_ms if existing is not None else None,
            p95_pct=existing.p95_pct if existing is not None else None,
            p95_ms=existing.p95_ms if existing is not None else None,
            median_floor_pct=existing.median_floor_pct if existing is not None else None,
        )
    provenance = dict(budget_file.provenance)
    provenance[suite] = environment_provenance()
    return BudgetFile(
        defaults=dict(budget_file.defaults), benchmarks=benchmarks, provenance=provenance
    )


def environment_provenance() -> dict[str, str]:
    """Describe the interpreter and machine that measured a set of baselines."""
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or "unknown",
        "recorded": dt.date.today().isoformat(),
    }


def render_markdown_summary(
    report: ComparisonReport,
    *,
    title: str,
    budgets_updated: bool = False,
) -> str:
    lines = [f"# {title}", ""]
    if budgets_updated:
        lines.append("Baselines were refreshed from this run.")
        lines.append("")

    if report.items:
        lines.extend([
            "| Benchmark | Median ms | Baseline ms | Delta ms | Allowed ms | P95 ms | Status |",
            "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
        ])
        for item in report.items:
            failed = item.median_regression or item.p95_regression or item.p95_missing
            status = "FAIL" if failed else "PASS"
            lines.append(
                "| "
                f"`{item.perf_id}` | "
                f"{_format_ms(item.median_ms)} | "
                f"{_format_ms(item.baseline_median_ms)} | "
                f"{_format_delta(item.median_delta_ms)} | "
                f"{_format_ms(item.allowed_median_delta_ms)} | "
                f"{_format_ms(item.p95_ms)} | "
                f"{status} |"
            )
            if item.p95_missing:
                why = (
                    "no samples"
                    if item.p95_ms is None
                    else f"{item.rounds} rounds, fewer than {MIN_P95_ROUNDS}"
                )
                lines.append(
                    f"| `{item.perf_id} (p95)` | - | {_format_ms(item.baseline_p95_ms)} "
                    f"| - | - | {why} | FAIL |"
                )
            elif item.p95_ms is not None and item.baseline_p95_ms is not None:
                p95_status = "FAIL" if item.p95_regression else "PASS"
                lines.append(
                    "| "
                    f"`{item.perf_id} (p95)` | - | "
                    f"{_format_ms(item.baseline_p95_ms)} | "
                    f"{_format_delta(item.p95_delta_ms)} | "
                    f"{_format_ms(item.allowed_p95_delta_ms)} | "
                    f"{_format_ms(item.p95_ms)} | "
                    f"{p95_status} |"
                )

    if report.missing_results:
        lines.append("")
        lines.append("Missing benchmark results:")
        for perf_id in report.missing_results:
            lines.append(f"- `{perf_id}`")

    if report.optional_missing_results:
        lines.append("")
        lines.append("Optional benchmarks not run:")
        for perf_id in report.optional_missing_results:
            lines.append(f"- `{perf_id}`")

    if report.unbudgeted_results:
        lines.append("")
        lines.append("Unbudgeted benchmark results:")
        for perf_id in report.unbudgeted_results:
            lines.append(f"- `{perf_id}`")

    if not report.items and not report.missing_results and not report.unbudgeted_results:
        lines.extend(["No benchmark results were found.", ""])

    return "\n".join(lines).rstrip() + "\n"


def run_benchmark_suite(
    *,
    suite: str,
    title: str,
    command: list[str],
    budget_path: Path,
    output_dir: Path,
    refresh_baselines: bool,
    enforce_budgets: bool,
    root: Path,
) -> int:
    ensure_perf_dependencies()
    output_dir.mkdir(parents=True, exist_ok=True)
    benchmark_path = output_dir / f"{suite}-benchmark.json"
    summary_path = output_dir / f"{suite}-summary.md"
    full_command = [*command, "--benchmark-json", str(benchmark_path)]
    print("+", " ".join(full_command))
    exit_code = subprocess.run(full_command, check=False, cwd=root).returncode
    if exit_code != 0:
        return exit_code

    budget_file = load_budgets(budget_path)
    for line in provenance_mismatch(budget_file, suite=suite):
        print(f"WARNING: {line}")
    try:
        results = load_benchmark_results(benchmark_path)
    except ValueError as exc:
        print(f"Benchmark results rejected, budgets left unchanged: {exc}")
        return 2
    budgets_updated = False
    if refresh_baselines:
        budget_file = refresh_budgets(budget_file, results, suite=suite)
        save_budgets(budget_path, budget_file)
        budgets_updated = True

    report = compare_results(budget_file, results, suite=suite)
    summary = render_markdown_summary(report, title=title, budgets_updated=budgets_updated)
    summary_path.write_text(summary, encoding="utf-8")
    print(summary)

    if enforce_budgets and report.has_failures:
        return 2
    return 0


def _effective_thresholds(
    budget: BenchmarkBudget,
    defaults: SuiteThresholds,
) -> SuiteThresholds:
    return SuiteThresholds(
        median_pct=budget.median_pct if budget.median_pct is not None else defaults.median_pct,
        median_ms=budget.median_ms if budget.median_ms is not None else defaults.median_ms,
        p95_pct=budget.p95_pct if budget.p95_pct is not None else defaults.p95_pct,
        p95_ms=budget.p95_ms if budget.p95_ms is not None else defaults.p95_ms,
        median_floor_pct=(
            budget.median_floor_pct
            if budget.median_floor_pct is not None
            else defaults.median_floor_pct
        ),
    )


def allowed_floor_ms(baseline_median_ms: float, threshold: SuiteThresholds) -> float:
    """Return the absolute part of the allowed median delta.

    ``median_ms`` alone let every micro benchmark regress by a fixed
    0.25 ms, which was 1.4x to 87x the baselines. With ``median_floor_pct`` the
    floor is capped at that fraction of the baseline, so the floor still
    absorbs timer noise on a 3 us function but never hides a doubling.
    """
    if threshold.median_floor_pct is None:
        return threshold.median_ms
    return min(threshold.median_ms, baseline_median_ms * threshold.median_floor_pct)


def provenance_mismatch(budget_file: BudgetFile, *, suite: str) -> list[str]:
    """Say where the suite's baselines differ from the machine running now.

    A baseline is only comparable on the machine and interpreter that
    measured it. The weekly workflow compares ubuntu x86 runs with baselines
    recorded elsewhere; the mismatch is printed so a red run can be read for
    what it is, and a green one is not mistaken for proof.
    """
    recorded = budget_file.provenance.get(suite, {})
    current = environment_provenance()
    lines: list[str] = []
    for key in ("machine", "implementation", "python"):
        if key in recorded and recorded[key] != current[key]:
            lines.append(
                f"{suite} baselines were measured on {key}={recorded[key]!r}; this run is "
                f"{key}={current[key]!r}. Compare on the recorded machine, or refresh the "
                f"baselines there with --refresh-baselines."
            )
    if "machine" not in recorded:
        lines.append(
            f"{suite} baselines carry no machine provenance; a difference from them is not "
            f"evidence of a regression until --refresh-baselines records one."
        )
    return lines


def _percentile_ms(samples: list[Any], quantile: float) -> float | None:
    values = sorted(float(sample) for sample in samples if isinstance(sample, int | float))
    if not values:
        return None
    if len(values) == 1:
        return values[0] * 1000.0
    position = (len(values) - 1) * quantile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return values[lower] * 1000.0
    fraction = position - lower
    interpolated = values[lower] + (values[upper] - values[lower]) * fraction
    return interpolated * 1000.0


def _measured_ms(value: Any, *, perf_id: str, what: str) -> float:
    """Return a timing in milliseconds, refusing one that is not a duration."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{perf_id}: {what} {value!r} is not a number")
    seconds = float(value)
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError(f"{perf_id}: {what} {value!r} is not a finite, non-negative duration")
    return seconds * 1000.0


def _baseline_ms(value: Any, *, perf_id: str) -> float:
    """Return a budget baseline, refusing one no measurement could produce."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"Budget for {perf_id!r}: baseline {value!r} is not a number")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"Budget for {perf_id!r}: baseline {value!r} is not a valid duration")
    return float(value)


def _count(value: Any, *, perf_id: str, what: str) -> int:
    """Return a round or iteration count, refusing a negative or non-integer one."""
    if value is None:
        return 0
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{perf_id}: {what} {value!r} is not a non-negative integer")
    return value


def _infer_suite(perf_id: str) -> str:
    if perf_id.startswith("live."):
        return "live"
    return "micro"


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _format_float(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")


def _format_ms(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{value:.3f}"


def _format_delta(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{value:+.3f}"

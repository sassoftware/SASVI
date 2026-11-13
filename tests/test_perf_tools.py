# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from pathlib import Path

import pytest

from tools._perf import (
    MIN_P95_ROUNDS,
    BenchmarkBudget,
    BenchmarkResult,
    BudgetFile,
    SuiteThresholds,
    compare_results,
    load_budgets,
    refresh_budgets,
    save_budgets,
)


def _micro_budgets(baseline_ms: float, thresholds: SuiteThresholds) -> BudgetFile:
    return BudgetFile(
        defaults={"micro": thresholds},
        benchmarks={
            "micro.case": BenchmarkBudget(
                perf_id="micro.case", suite="micro", baseline_median_ms=baseline_ms
            )
        },
    )


def _micro_result(median_ms: float, *, rounds: int = 10) -> dict[str, BenchmarkResult]:
    return {
        "micro.case": BenchmarkResult(
            perf_id="micro.case",
            suite="micro",
            fullname="tests/perf/test_micro.py::test_case",
            name="test_case",
            median_ms=median_ms,
            p95_ms=None,
            rounds=rounds,
            iterations=10,
        )
    }


def test_the_micro_floor_is_capped_at_a_fraction_of_the_baseline() -> None:
    """A 0.25 ms floor let a 3 us function regress 80x and pass.

    With ``median_floor_pct = 1`` the floor never exceeds the baseline, so a
    doubling fails for every benchmark; the floor still absorbs a 30% jitter on
    the tiny ones, where the relative rule alone would be flaky.
    """
    thresholds = SuiteThresholds(median_pct=0.15, median_ms=0.02, median_floor_pct=1.0)

    tiny = compare_results(_micro_budgets(0.003, thresholds), _micro_result(0.004), suite="micro")
    assert tiny.items[0].allowed_median_delta_ms == pytest.approx(0.003)
    assert not tiny.has_failures
    doubled = compare_results(
        _micro_budgets(0.003, thresholds), _micro_result(0.0061), suite="micro"
    )
    assert doubled.has_failures

    small = compare_results(_micro_budgets(0.019, thresholds), _micro_result(0.0391), suite="micro")
    assert small.items[0].allowed_median_delta_ms == pytest.approx(0.019)
    assert small.has_failures, "the packet's 2.0x run must fail now"

    large = compare_results(_micro_budgets(0.3, thresholds), _micro_result(0.36), suite="micro")
    assert large.items[0].allowed_median_delta_ms == pytest.approx(0.045)
    assert large.has_failures
    assert not compare_results(
        _micro_budgets(0.3, thresholds), _micro_result(0.34), suite="micro"
    ).has_failures


def test_the_committed_micro_rule_fails_every_benchmark_at_twice_its_baseline() -> None:
    budgets = load_budgets(Path(__file__).resolve().parents[1] / "perf" / "budgets.toml")
    for perf_id, budget in budgets.benchmarks.items():
        if budget.suite != "micro":
            continue
        results = {
            perf_id: BenchmarkResult(
                perf_id=perf_id,
                suite="micro",
                fullname=perf_id,
                name=perf_id,
                median_ms=budget.baseline_median_ms * 2.01,
                p95_ms=None,
                rounds=10,
                iterations=10,
            )
        }
        report = compare_results(budgets, results, suite="micro")
        assert [item.perf_id for item in report.items if item.median_regression] == [perf_id]


def test_compare_results_uses_absolute_floor_for_micro_thresholds() -> None:
    """Without ``median_floor_pct`` the floor stays absolute."""
    budgets = BudgetFile(
        defaults={"micro": SuiteThresholds(median_pct=0.15, median_ms=0.25)},
        benchmarks={
            "micro.case": BenchmarkBudget(
                perf_id="micro.case",
                suite="micro",
                baseline_median_ms=1.0,
            )
        },
    )
    results = {
        "micro.case": BenchmarkResult(
            perf_id="micro.case",
            suite="micro",
            fullname="tests/perf/test_micro.py::test_case",
            name="test_case",
            median_ms=1.2,
            p95_ms=None,
            rounds=10,
            iterations=10,
        )
    }

    report = compare_results(budgets, results, suite="micro")

    assert not report.has_failures
    assert report.items[0].allowed_median_delta_ms == 0.25


def test_compare_results_flags_live_p95_regressions() -> None:
    budgets = BudgetFile(
        defaults={
            "live": SuiteThresholds(
                median_pct=0.25,
                median_ms=25.0,
                p95_pct=0.35,
                p95_ms=50.0,
            )
        },
        benchmarks={
            "live.case": BenchmarkBudget(
                perf_id="live.case",
                suite="live",
                baseline_median_ms=80.0,
                baseline_p95_ms=120.0,
            )
        },
    )
    results = {
        "live.case": BenchmarkResult(
            perf_id="live.case",
            suite="live",
            fullname="tests/perf/test_live.py::test_case",
            name="test_case",
            median_ms=90.0,
            p95_ms=180.0,
            rounds=5,
            iterations=1,
        )
    }

    report = compare_results(budgets, results, suite="live")

    assert report.has_failures
    assert not report.items[0].median_regression
    assert report.items[0].p95_regression
    assert report.optional_missing_results == ()


def test_refresh_budgets_updates_existing_entries_and_adds_new_ones() -> None:
    budgets = BudgetFile(
        defaults={"micro": SuiteThresholds(median_pct=0.15, median_ms=0.25)},
        benchmarks={
            "micro.existing": BenchmarkBudget(
                perf_id="micro.existing",
                suite="micro",
                baseline_median_ms=1.0,
            )
        },
    )
    results = {
        "micro.existing": BenchmarkResult(
            perf_id="micro.existing",
            suite="micro",
            fullname="existing",
            name="existing",
            median_ms=1.4,
            p95_ms=None,
            rounds=10,
            iterations=10,
        ),
        "micro.new": BenchmarkResult(
            perf_id="micro.new",
            suite="micro",
            fullname="new",
            name="new",
            median_ms=0.4,
            p95_ms=None,
            rounds=10,
            iterations=10,
        ),
    }

    updated = refresh_budgets(budgets, results, suite="micro")

    assert updated.benchmarks["micro.existing"].baseline_median_ms == 1.4
    assert updated.benchmarks["micro.new"].baseline_median_ms == 0.4


def test_compare_results_ignores_missing_optional_benchmarks() -> None:
    budgets = BudgetFile(
        defaults={
            "live": SuiteThresholds(
                median_pct=0.25,
                median_ms=25.0,
                p95_pct=0.35,
                p95_ms=50.0,
            )
        },
        benchmarks={
            "live.optional": BenchmarkBudget(
                perf_id="live.optional",
                suite="live",
                baseline_median_ms=100.0,
                baseline_p95_ms=150.0,
                optional=True,
            )
        },
    )

    report = compare_results(budgets, results={}, suite="live")

    assert not report.has_failures
    assert report.missing_results == ()
    assert report.optional_missing_results == ("live.optional",)


def test_save_and_load_budgets_round_trip(tmp_path: Path) -> None:
    budget_path = tmp_path / "budgets.toml"
    budgets = BudgetFile(
        defaults={
            "micro": SuiteThresholds(median_pct=0.15, median_ms=0.25),
            "live": SuiteThresholds(
                median_pct=0.25,
                median_ms=25.0,
                p95_pct=0.35,
                p95_ms=50.0,
            ),
        },
        benchmarks={
            "micro.case": BenchmarkBudget(
                perf_id="micro.case",
                suite="micro",
                baseline_median_ms=1.0,
            ),
            "live.case": BenchmarkBudget(
                perf_id="live.case",
                suite="live",
                baseline_median_ms=50.0,
                baseline_p95_ms=75.0,
            ),
        },
    )

    save_budgets(budget_path, budgets)
    loaded = load_budgets(budget_path)

    assert loaded.defaults["micro"].median_pct == 0.15
    assert loaded.defaults["live"].p95_ms == 50.0
    assert loaded.benchmarks["live.case"].baseline_p95_ms == 75.0


def test_a_p95_from_too_few_rounds_is_not_compared_and_not_recorded() -> None:
    """A p95 interpolated from two samples is not a p95.

    The live write benchmarks collect two or three rounds. A budgeted p95
    against such a run is reported as missing, and a refresh records none.
    """
    thresholds = SuiteThresholds(median_pct=0.25, median_ms=25.0, p95_pct=0.35, p95_ms=50.0)
    budgets = BudgetFile(
        defaults={"live": thresholds},
        benchmarks={
            "live.write": BenchmarkBudget(
                perf_id="live.write", suite="live", baseline_median_ms=400.0, baseline_p95_ms=600.0
            ),
            "live.read": BenchmarkBudget(
                perf_id="live.read", suite="live", baseline_median_ms=100.0
            ),
        },
    )

    def result(perf_id: str, rounds: int) -> BenchmarkResult:
        return BenchmarkResult(
            perf_id=perf_id,
            suite="live",
            fullname=perf_id,
            name=perf_id,
            median_ms=100.0,
            p95_ms=120.0,
            rounds=rounds,
            iterations=1,
        )

    short = compare_results(budgets, {"live.write": result("live.write", 2)}, suite="live")
    assert short.items[0].p95_missing
    assert short.has_failures
    from tools._perf import render_markdown_summary

    assert "2 rounds, fewer than 5 | FAIL" in render_markdown_summary(short, title="t")
    enough = compare_results(
        budgets, {"live.write": result("live.write", MIN_P95_ROUNDS)}, suite="live"
    )
    assert not enough.items[0].p95_missing
    assert enough.items[0].p95_delta_ms == pytest.approx(-480.0)

    refreshed = refresh_budgets(
        budgets,
        {"live.write": result("live.write", 3), "live.read": result("live.read", MIN_P95_ROUNDS)},
        suite="live",
    )
    assert refreshed.benchmarks["live.write"].baseline_p95_ms is None
    assert refreshed.benchmarks["live.read"].baseline_p95_ms == pytest.approx(120.0)


def test_the_committed_write_benchmarks_carry_no_p95_budget() -> None:
    """The write benchmarks run 2-3 rounds, below MIN_P95_ROUNDS."""
    budgets = load_budgets(Path(__file__).resolve().parents[1] / "perf" / "budgets.toml")
    for perf_id in (
        "live.documents.create.investigation",
        "live.alerts.create.investigation",
        "live.reference_lists.create",
        "live.workspaces.create.investigation",
        "live.attachments.upload.investigation",
    ):
        assert budgets.benchmarks[perf_id].baseline_p95_ms is None, perf_id
    assert budgets.benchmarks["live.alerts.list"].baseline_p95_ms is not None
    assert budgets.defaults["micro"].median_floor_pct == 1.0
    assert budgets.defaults["micro"].median_ms == pytest.approx(0.02)


def test_median_floor_pct_round_trips_through_the_budget_file(tmp_path: Path) -> None:
    budget_path = tmp_path / "budgets.toml"
    budgets = BudgetFile(
        defaults={"micro": SuiteThresholds(median_pct=0.15, median_ms=0.02, median_floor_pct=1.0)},
        benchmarks={
            "micro.case": BenchmarkBudget(
                perf_id="micro.case", suite="micro", baseline_median_ms=1.0, median_floor_pct=0.5
            )
        },
    )
    save_budgets(budget_path, budgets)
    loaded = load_budgets(budget_path)
    assert loaded.defaults["micro"].median_floor_pct == 1.0
    assert loaded.benchmarks["micro.case"].median_floor_pct == 0.5


def test_a_run_on_another_machine_is_named_in_the_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    """The weekly workflow compares ubuntu runs with baselines from elsewhere."""
    from tools import _perf

    budgets = BudgetFile(
        defaults={"micro": SuiteThresholds(median_pct=0.15, median_ms=0.02)},
        benchmarks={},
        provenance={"micro": {"machine": "arm64", "implementation": "CPython", "python": "3.14.2"}},
    )
    monkeypatch.setattr(
        _perf,
        "environment_provenance",
        lambda: {"machine": "x86_64", "implementation": "CPython", "python": "3.14.2"},
    )
    lines = _perf.provenance_mismatch(budgets, suite="micro")
    assert len(lines) == 1
    assert "machine='arm64'" in lines[0] and "machine='x86_64'" in lines[0]
    assert _perf.provenance_mismatch(BudgetFile(defaults={}, benchmarks={}), suite="micro") == [
        "micro baselines carry no machine provenance; a difference from them is not evidence "
        "of a regression until --refresh-baselines records one."
    ]

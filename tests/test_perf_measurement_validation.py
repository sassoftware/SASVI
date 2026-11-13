# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The budget check refuses measurements that are not durations.

A NaN median compares False against every limit and a negative one always
looks faster, so both passed ``--enforce-budgets``. A live run without
per-round samples has no p95, and the p95 check was skipped instead of failed,
so no live p95 budget was ever applied: ``tools.live_perf`` never asked
pytest-benchmark for the samples.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import pytest

from tools import live_perf
from tools._perf import (
    BenchmarkBudget,
    BenchmarkResult,
    BudgetFile,
    SuiteThresholds,
    compare_results,
    load_benchmark_results,
    load_budgets,
    refresh_budgets,
    render_markdown_summary,
    run_benchmark_suite,
    save_budgets,
)

_BUDGETS = """version = 1

[defaults.micro]
median_pct = 0.15
median_ms = 0.25

[benchmarks."micro.case"]
suite = "micro"
baseline_median_ms = 1.0
"""


def _report(path: Path, median: Any, data: list[Any] | None = None, **stats: Any) -> Path:
    payload: dict[str, Any] = {"median": median, "rounds": 5, "iterations": 1, **stats}
    if data is not None:
        payload["data"] = data
    path.write_text(
        json.dumps(
            {
                "benchmarks": [
                    {
                        "name": "test_case",
                        "fullname": "tests/perf/test_case",
                        "extra_info": {"perf_id": "micro.case", "suite": "micro"},
                        "stats": payload,
                    }
                ]
            },
            allow_nan=True,
        ),
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize("median", [math.nan, math.inf, -0.001, "fast", True])
def test_a_median_that_is_not_a_duration_is_rejected(tmp_path: Path, median: Any) -> None:
    with pytest.raises(ValueError, match="micro.case"):
        load_benchmark_results(_report(tmp_path / "r.json", median))


def test_a_sample_that_is_not_a_duration_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="sample"):
        load_benchmark_results(_report(tmp_path / "r.json", 0.001, data=[0.001, -1.0]))


@pytest.mark.parametrize("rounds", [-1, 2.5, "5"])
def test_a_round_count_that_is_not_a_count_is_rejected(tmp_path: Path, rounds: Any) -> None:
    with pytest.raises(ValueError, match="rounds"):
        load_benchmark_results(_report(tmp_path / "r.json", 0.001, rounds=rounds))


def test_a_finite_measurement_still_loads(tmp_path: Path) -> None:
    results = load_benchmark_results(_report(tmp_path / "r.json", 0.001, data=[0.001, 0.002]))
    assert results["micro.case"].median_ms == pytest.approx(1.0)
    assert results["micro.case"].p95_ms == pytest.approx(1.95)


def _run(tmp_path: Path, median: Any, *, refresh: bool) -> tuple[int, Path]:
    budget_path = tmp_path / "budgets.toml"
    budget_path.write_text(_BUDGETS, encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    _report(out / "micro-benchmark.json", median)
    # The command only has to succeed; the report it would have written is
    # already in place, and --benchmark-json is ignored by a bare interpreter.
    code = run_benchmark_suite(
        suite="micro",
        title="t",
        command=[sys.executable, "-c", "pass"],
        budget_path=budget_path,
        output_dir=out,
        refresh_baselines=refresh,
        enforce_budgets=True,
        root=tmp_path,
    )
    return code, budget_path


def test_a_malformed_run_fails_enforcement_and_never_refreshes_baselines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("tools._perf.ensure_perf_dependencies", lambda: None)
    code, budget_path = _run(tmp_path, math.nan, refresh=True)
    assert code == 2
    assert budget_path.read_text(encoding="utf-8") == _BUDGETS


def test_a_finite_run_within_budget_still_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("tools._perf.ensure_perf_dependencies", lambda: None)
    assert _run(tmp_path, 0.001, refresh=False)[0] == 0


def test_a_finite_regression_still_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("tools._perf.ensure_perf_dependencies", lambda: None)
    assert _run(tmp_path, 0.002, refresh=False)[0] == 2


def _live_budgets() -> BudgetFile:
    return BudgetFile(
        defaults={
            "live": SuiteThresholds(median_pct=0.25, median_ms=25.0, p95_pct=0.35, p95_ms=50.0)
        },
        benchmarks={
            "live.case": BenchmarkBudget(
                perf_id="live.case", suite="live", baseline_median_ms=80.0, baseline_p95_ms=120.0
            )
        },
    )


def _live_result(p95_ms: float | None) -> dict[str, BenchmarkResult]:
    return {
        "live.case": BenchmarkResult(
            perf_id="live.case",
            suite="live",
            fullname="f",
            name="n",
            median_ms=80.0,
            p95_ms=p95_ms,
            rounds=5,
            iterations=1,
        )
    }


def test_a_budgeted_p95_without_samples_fails() -> None:
    report = compare_results(_live_budgets(), _live_result(None), suite="live")
    assert report.items[0].p95_missing
    assert report.has_failures
    assert "no samples | FAIL" in render_markdown_summary(report, title="t")


def test_a_budgeted_p95_with_samples_inside_the_budget_passes() -> None:
    report = compare_results(_live_budgets(), _live_result(130.0), suite="live")
    assert not report.items[0].p95_missing
    assert not report.has_failures


def test_live_perf_asks_for_the_per_round_samples(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    def fake_run(**kwargs: Any) -> int:
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(live_perf, "run_benchmark_suite", fake_run)
    live_perf.main(["--base-url", "https://viya.example", "--username", "u", "--password", "p"])
    assert "--benchmark-save-data" in captured["command"]


@pytest.mark.parametrize("baseline", ["nan", "inf", "-1.0", '"fast"'])
def test_a_budget_baseline_that_is_not_a_duration_is_rejected(
    tmp_path: Path, baseline: str
) -> None:
    path = tmp_path / "budgets.toml"
    path.write_text(_BUDGETS.replace("= 1.0", f"= {baseline}"), encoding="utf-8")
    with pytest.raises(ValueError, match="micro.case"):
        load_budgets(path)


def test_refreshing_records_where_the_baselines_were_measured(tmp_path: Path) -> None:
    budget_path = tmp_path / "budgets.toml"
    budget_path.write_text(_BUDGETS, encoding="utf-8")
    result = {
        "micro.case": BenchmarkResult(
            perf_id="micro.case",
            suite="micro",
            fullname="f",
            name="n",
            median_ms=0.9,
            p95_ms=None,
            rounds=5,
            iterations=1,
        )
    }
    save_budgets(budget_path, refresh_budgets(load_budgets(budget_path), result, suite="micro"))
    provenance = load_budgets(budget_path).provenance["micro"]
    assert provenance["python"] == ".".join(map(str, sys.version_info[:3]))
    assert {"implementation", "platform", "machine", "processor", "recorded"} <= set(provenance)


def test_the_committed_budgets_name_their_micro_provenance() -> None:
    budgets = load_budgets(Path(__file__).resolve().parents[1] / "perf" / "budgets.toml")
    assert "micro" in budgets.provenance


def test_the_precomputed_field_aliases_keep_both_spellings() -> None:
    from sasvi._entity_metadata import _ATTR_ALIASES, entity_field_info
    from sasvi._generated.datahub.models.entity_type_field import EntityTypeField

    assert ("cascading_reference_data_filter_by_code", "cascadingReferenceDataFilterByCode") in (
        _ATTR_ALIASES
    )
    field = EntityTypeField.from_dict({
        "name": "region",
        "dataType": "STRING",
        "columnName": "REGION_CD",
        "cascadingReferenceDataFilterByField": "country",
    })
    info = entity_field_info(field)
    assert info is not None
    extras = info.additional_properties
    assert extras["column_name"] == extras["columnName"] == "REGION_CD"
    assert info.cascading_reference_data_filter_by_field == "country"

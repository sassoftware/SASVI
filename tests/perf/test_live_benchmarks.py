# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import pytest

from tests.perf.support import run_benchmark

pytestmark = [pytest.mark.live, pytest.mark.perf, pytest.mark.perf_live, pytest.mark.live_read]


def test_live_config_entity_types_list(benchmark, perf_live_client) -> None:
    perf_live_client.admin.entity_types.list(exclude_unauthorized=False)
    run_benchmark(
        benchmark,
        perf_id="live.config.entity_types.list",
        suite="live",
        func=lambda: perf_live_client.admin.entity_types.list(exclude_unauthorized=False),
        rounds=5,
        iterations=1,
        warmup_rounds=1,
    )


def test_live_search_count_investigation(
    benchmark,
    perf_live_client,
    perf_search_type: str,
) -> None:
    query = perf_live_client.search.types(perf_search_type).text("*:*")
    query.count()
    run_benchmark(
        benchmark,
        perf_id="live.search.count.investigation",
        suite="live",
        func=query.count,
        rounds=5,
        iterations=1,
        warmup_rounds=1,
    )


def test_live_search_summary_investigation(
    benchmark,
    perf_live_client,
    perf_search_type: str,
) -> None:
    query = perf_live_client.search.types(perf_search_type).text("*:*")
    query.summary(limit=10)
    run_benchmark(
        benchmark,
        perf_id="live.search.summary.investigation",
        suite="live",
        func=lambda: query.summary(limit=10),
        rounds=5,
        iterations=1,
        warmup_rounds=1,
    )


def test_live_alerts_list(benchmark, perf_live_client) -> None:
    perf_live_client.alerts.list(limit=10)
    run_benchmark(
        benchmark,
        perf_id="live.alerts.list",
        suite="live",
        func=lambda: perf_live_client.alerts.list(limit=10),
        rounds=5,
        iterations=1,
        warmup_rounds=1,
    )

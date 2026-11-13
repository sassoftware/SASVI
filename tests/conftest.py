# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import signal
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

pytest_plugins = ["tests.live_fixtures.plugin"]


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--run-live",
        action="store_true",
        default=False,
        help="Run opt-in live tests that require a reachable VI environment.",
    )
    parser.addoption(
        "--run-perf",
        action="store_true",
        default=False,
        help="Run opt-in local performance benchmarks.",
    )
    parser.addoption(
        "--run-live-perf",
        action="store_true",
        default=False,
        help="Run opt-in live performance benchmarks against a controlled VI environment.",
    )


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Skip a ``specs`` test when the spec files are absent; fail it on a mismatch.

    The OpenAPI specs are not committed. A missing file is a setup
    the contributor has not done yet, so the test skips with the fetch
    command. A file whose bytes differ from the lock is never silently
    skipped: the test fails and names the file.
    """
    if item.get_closest_marker("specs") is None:
        return
    from tools.generate_sdk._fetch import FETCH_HINT, verify_local
    from tools.generate_sdk._specs import SERVICE_SPECS

    statuses = [verify_local(service) for service in SERVICE_SPECS.values()]
    mismatched = [s.service.source.name for s in statuses if s.state == "mismatch"]
    if mismatched:
        pytest.fail(f"spec files do not match the lock: {', '.join(mismatched)}")
    missing = [s.service.source.name for s in statuses if s.state == "missing"]
    if missing:
        pytest.skip(f"spec files missing ({', '.join(missing)}); {FETCH_HINT}")


_SLOW_TEST_TIMEOUT_SECONDS = 1800
_HAS_SIGALRM = hasattr(signal, "SIGALRM")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    skip_live = pytest.mark.skip(reason="live tests require --run-live")
    skip_perf = pytest.mark.skip(reason="performance tests require --run-perf")
    skip_live_perf = pytest.mark.skip(reason="live performance tests require --run-live-perf")
    run_live_perf = bool(config.getoption("--run-live-perf"))
    run_live = bool(config.getoption("--run-live") or run_live_perf)
    run_perf = bool(config.getoption("--run-perf") or run_live_perf)

    # A tier marker implies live: a test marked only ``live_data`` (no explicit
    # ``live``) must still be gated behind --run-live, or it would execute
    # during an offline ``pytest`` run against real tenant credentials.
    tier_markers = ("live_read", "live_data", "live_config")

    for item in items:
        if any(tier in item.keywords for tier in tier_markers) and "live" not in item.keywords:
            item.add_marker(pytest.mark.live)
        # The 120 s default is for offline tests. A live import or a
        # benchmark legitimately runs for minutes, so they get a wider limit
        # unless the test set its own.
        slow = any(name in item.keywords for name in ("live", "perf", "perf_live", "perf_micro"))
        if slow and item.get_closest_marker("timeout") is None:
            # The project-wide ``thread`` method ends the whole process
            # on a timeout, so a live test that overran left its documents on
            # the tenant: no teardown, no CleanupRegistry. The ``signal``
            # method raises inside the test instead, and fixtures tear down.
            # It needs SIGALRM (not Windows) and the main thread, which is
            # where pytest runs tests.
            method = "signal" if "live" in item.keywords and _HAS_SIGALRM else "thread"
            item.add_marker(pytest.mark.timeout(_SLOW_TEST_TIMEOUT_SECONDS, method=method))
        if "live" in item.keywords and not run_live:
            item.add_marker(skip_live)
        if "perf" in item.keywords and not run_perf:
            item.add_marker(skip_perf)
        if "perf_live" in item.keywords and not run_live_perf:
            item.add_marker(skip_live_perf)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for live-test tier gating (tests/live_fixtures/tiering.py).

Covers the pure tier-parsing/marker logic plus one pytester integration test
that exercises the real plugin's collection-time skip without any network.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.live_fixtures.tiering import (
    DEFAULT_TIER,
    SKIP_PREFIX,
    TIER_CONFIG,
    TIER_DATA,
    TIER_NAMES,
    TIER_READ,
    parse_tier,
    provision_allowed,
    required_tier,
    skip_reason,
    tenant_import_allowed,
)

pytest_plugins = ["pytester"]


# ──────────────────────────────────────────────────────────────────────────
# parse_tier
# ──────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1", TIER_READ),
        ("2", TIER_DATA),
        ("3", TIER_CONFIG),
        ("read", TIER_READ),
        ("data", TIER_DATA),
        ("config", TIER_CONFIG),
        ("READ", TIER_READ),
        ("Config", TIER_CONFIG),
        (" 3 ", TIER_CONFIG),
        ("\tdata\n", TIER_DATA),
        (" CONFIG ", TIER_CONFIG),
    ],
)
def test_parse_tier_accepts_numbers_and_aliases(raw: str, expected: int) -> None:
    assert parse_tier(raw) == expected


@pytest.mark.parametrize("raw", [None, "", "   ", "\t\n"])
def test_parse_tier_defaults_when_unset_or_blank(raw: str | None) -> None:
    assert parse_tier(raw) == DEFAULT_TIER


@pytest.mark.parametrize("raw", ["0", "4", "-1", "2.0", "tier3", "full", "yes", "readonly"])
def test_parse_tier_rejects_junk(raw: str) -> None:
    with pytest.raises(ValueError, match="invalid tier"):
        parse_tier(raw)


# ──────────────────────────────────────────────────────────────────────────
# required_tier
# ──────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "marker_names",
    [
        [],
        ["live"],
        ["smoke", "parametrize"],
        ["live", "asyncio"],
    ],
)
def test_required_tier_none_without_tier_markers(marker_names: list[str]) -> None:
    assert required_tier(marker_names) is None


@pytest.mark.parametrize(
    ("marker_names", "expected"),
    [
        (["live_read"], TIER_READ),
        (["live", "live_read"], TIER_READ),
        (["live_data"], TIER_DATA),
        (["live", "live_config"], TIER_CONFIG),
        (["live_read", "live_data"], TIER_DATA),
        (["live_read", "live_config"], TIER_CONFIG),
        (["live_read", "live_data", "live_config"], TIER_CONFIG),
        (["live", "smoke", "live_data"], TIER_DATA),
    ],
)
def test_required_tier_takes_max_of_tier_markers(marker_names: list[str], expected: int) -> None:
    assert required_tier(marker_names) == expected


def test_required_tier_accepts_any_iterable() -> None:
    assert required_tier({"live", "live_config"}) == TIER_CONFIG
    assert required_tier(iter(["live_read"])) == TIER_READ


# ──────────────────────────────────────────────────────────────────────────
# skip_reason
# ──────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("required", "declared"),
    [(TIER_DATA, TIER_READ), (TIER_CONFIG, TIER_READ), (TIER_CONFIG, TIER_DATA)],
)
def test_skip_reason_contract(required: int, declared: int) -> None:
    reason = skip_reason(required, declared)
    assert reason.startswith(SKIP_PREFIX)
    assert TIER_NAMES[required] in reason
    assert TIER_NAMES[declared] in reason
    assert str(required) in reason
    assert str(declared) in reason
    assert f"SASVI_TEST_TIER={required}" in reason


# ──────────────────────────────────────────────────────────────────────────
# provision_allowed
# ──────────────────────────────────────────────────────────────────────────


def test_provision_allowed_defaults_true_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SASVI_TEST_ALLOW_PROVISION", raising=False)
    assert provision_allowed() is True


@pytest.mark.parametrize("raw", ["1", "true", "yes", "TRUE", "Yes", " 1 ", ""])
def test_provision_allowed_truthy(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("SASVI_TEST_ALLOW_PROVISION", raw)
    assert provision_allowed() is True


@pytest.mark.parametrize("raw", ["0", "false", "no", "FALSE", "No", " 0 "])
def test_provision_allowed_falsy(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("SASVI_TEST_ALLOW_PROVISION", raw)
    assert provision_allowed() is False


@pytest.mark.parametrize("raw", ["maybe", "2", "on", "off", "nope"])
def test_provision_allowed_rejects_junk(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("SASVI_TEST_ALLOW_PROVISION", raw)
    with pytest.raises(ValueError, match="SASVI_TEST_ALLOW_PROVISION"):
        provision_allowed()


# ──────────────────────────────────────────────────────────────────────────
# Plugin integration (pytester, hermetic)
# ──────────────────────────────────────────────────────────────────────────

_MARKERS_INI = """
[pytest]
markers =
    live: tests that exercise a real VI environment
    live_read: live tests needing only read access (tier >= 1)
    live_data: live tests writing data-plane objects (tier >= 2)
    live_config: live tests needing the provisioned sdt_ fixture config (tier >= 3)
"""

# Mirrors the --run-live opt-in from the repo's tests/conftest.py, which
# pytester does not load (the plugin itself only defines --fresh).
_STUB_CONFTEST = """
import pytest


def pytest_addoption(parser):
    parser.addoption("--run-live", action="store_true", default=False)


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-live"):
        return
    skip_live = pytest.mark.skip(reason="live tests require --run-live")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip_live)
"""

_MINI_TESTS = """
import pytest


@pytest.mark.live
@pytest.mark.live_read
def test_read_ok():
    assert True


@pytest.mark.live
@pytest.mark.live_config
def test_needs_config():
    assert True
"""


# Regression: the real tests/conftest.py must
# auto-add the ``live`` marker to any tier-only test so it is gated behind
# --run-live.
#
# An earlier version installed a hand-written copy of the
# conftest hook, so removing the promotion from the real conftest left this
# test green. The pytester session now loads the exact text of the real
# tests/conftest.py as its root conftest, so the hook under test is the one
# every offline run uses.
_REAL_CONFTEST = Path(__file__).resolve().parent / "conftest.py"

_TIER_ONLY_TESTS = """
import pytest


@pytest.mark.live_read
def test_read_only_no_explicit_live():
    assert True


@pytest.mark.live_data
def test_data_only_no_explicit_live():
    assert True


@pytest.mark.live_config
def test_config_only_no_explicit_live():
    assert True


def test_offline_runs():
    assert True
"""


def test_tier_only_test_is_gated_offline(pytester: pytest.Pytester) -> None:
    """A tier-only test (no explicit ``live``) must be skipped by the real conftest."""
    pytester.makeini(_MARKERS_INI)
    pytester.makeconftest(_REAL_CONFTEST.read_text(encoding="utf-8"))
    pytester.makepyfile(test_tier_only=_TIER_ONLY_TESTS)

    # No --run-live: every tier-only test must be skipped, not executed, by
    # the real hook's --run-live gate; the unmarked test still runs.
    result = pytester.runpytest("-rs")
    result.assert_outcomes(passed=1, skipped=3)
    result.stdout.fnmatch_lines(["SKIPPED*: live tests require --run-live"] * 3)


def test_plugin_skips_config_tests_at_data_tier(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With SASVI_TEST_TIER=2 the live_config test is tier-gated; live_read runs."""
    import tests.live_fixtures.plugin as live_plugin

    monkeypatch.setenv("SASVI_TEST_TIER", "2")
    monkeypatch.delenv("SASVI_TEST_ALLOW_PROVISION", raising=False)
    # Hermetic: the in-process run shares our modules; keep the session's
    # capability report out of the real repo's artifacts/ directory.
    monkeypatch.setattr(live_plugin, "write_report", lambda report, directory=None: None)

    pytester.makeini(_MARKERS_INI)
    pytester.makeconftest(_STUB_CONFTEST)
    pytester.makepyfile(test_mini_live=_MINI_TESTS)

    result = pytester.runpytest("-rs", "--run-live", "-p", "tests.live_fixtures.plugin")

    # Exactly one skip (the config-tier test); the read-tier test executed.
    result.assert_outcomes(passed=1, skipped=1)
    result.stdout.fnmatch_lines([
        f"*test_needs_config*{SKIP_PREFIX} requires config (tier 3)*set SASVI_TEST_TIER=3*"
    ])
    for line in result.stdout.lines:
        if "test_read_ok" in line:
            assert SKIP_PREFIX not in line


# ──────────────────────────────────────────────────────────────────────────
# tenant_import_allowed
# ──────────────────────────────────────────────────────────────────────────


def test_tenant_import_allowed_defaults_false(monkeypatch: pytest.MonkeyPatch) -> None:
    """A full-tenant import is opt-in: unset means no, unlike provisioning."""
    monkeypatch.delenv("SASVI_TEST_ALLOW_TENANT_IMPORT", raising=False)
    assert tenant_import_allowed() is False


@pytest.mark.parametrize("raw", ["1", "true", "yes", "TRUE", " Yes "])
def test_tenant_import_allowed_truthy(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("SASVI_TEST_ALLOW_TENANT_IMPORT", raw)
    assert tenant_import_allowed() is True


@pytest.mark.parametrize("raw", ["", "0", "false", "no", "maybe", "on"])
def test_tenant_import_allowed_anything_else_is_no(
    monkeypatch: pytest.MonkeyPatch, raw: str
) -> None:
    monkeypatch.setenv("SASVI_TEST_ALLOW_TENANT_IMPORT", raw)
    assert tenant_import_allowed() is False


# ──────────────────────────────────────────────────────────────────────────
# A live test times out inside the test, not the process
# ──────────────────────────────────────────────────────────────────────────

_TIMEOUT_METHOD_TESTS = """
import signal

import pytest


@pytest.mark.live
@pytest.mark.live_read
def test_live_timeout_method(request):
    marker = request.node.get_closest_marker("timeout")
    expected = "signal" if hasattr(signal, "SIGALRM") else "thread"
    assert marker.kwargs == {"method": expected}
    assert marker.args == (1800,)


def test_offline_has_no_timeout_marker(request):
    assert request.node.get_closest_marker("timeout") is None
"""


def test_a_live_test_times_out_with_the_signal_method(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A thread-method timeout ends the process and skips every cleanup."""
    import tests.live_fixtures.plugin as live_plugin

    monkeypatch.setenv("SASVI_TEST_TIER", "1")
    monkeypatch.setattr(live_plugin, "write_report", lambda report, directory=None: None)
    pytester.makeini(_MARKERS_INI)
    pytester.makeconftest(_REAL_CONFTEST.read_text(encoding="utf-8"))
    pytester.makepyfile(test_timeout_method=_TIMEOUT_METHOD_TESTS)
    result = pytester.runpytest("--run-live")
    result.assert_outcomes(passed=2)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Pytest plugin wiring the live fixture harness into test sessions.

Registered from ``tests/conftest.py``. Importing this module is cheap and
side-effect free: no environment variables are read and the manifest is not
loaded at import time — everything environment- or network-touching happens
inside fixtures (which lazily import ``tests.live.support`` and
``tests.live_fixtures.provision``).

What it provides:

* Session fixtures: ``live_tier``, ``live_settings``, ``live_client``,
  ``live_run_id``, ``provisioned_tenant`` (tier-dependent provision/verify of
  the ``sdt_`` namespace) and ``fixture_map`` (the read-only view tests use).
* Function fixtures: ``cleanup_registry`` and ``sdt_token``.
* Tier gating: items marked ``live_read``/``live_data``/``live_config`` are
  skipped when the session tier (``SASVI_TEST_TIER``) is too low.
* A session :class:`CapabilityReport` (stashed lazily on first live record)
  written to ``artifacts/live/capability_report.json`` and rendered in the
  terminal summary.
"""

from __future__ import annotations

import datetime as dt
import os
from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING

import pytest

from tests.live_fixtures.report import (
    REPORT_KEY,
    CapabilityRecord,
    CapabilityReport,
    host_only,
    write_report,
)
from tests.live_fixtures.session import FixtureMap, build_fixture_map, new_run_id, run_token
from tests.live_fixtures.tiering import (
    DEFAULT_TIER,
    SKIP_PREFIX,
    TIER_CONFIG,
    TIER_DATA,
    TIER_MARKERS,
    parse_tier,
    provision_allowed,
    required_tier,
    skip_reason,
)

if TYPE_CHECKING:
    from tests.live_fixtures._provision.executor import ApplyResult
    from tests.live_fixtures._provision.planner import Action
    from tests.live_fixtures.provision import VerifyResult

_NOT_PROVISIONED_SKIP = "manifest-not-provisioned (run tools/live_provision.py apply at tier 3)"

#: Index of each node's record in the capability report, so a later phase of the
#: same test (a failing teardown after a passing call) updates it.
_SEEN_NODES_KEY: pytest.StashKey[dict[str, int]] = pytest.StashKey()

# Verify-object status -> (report status, reason). Report statuses are limited
# to the CapabilityRecord vocabulary, which has no "missing".
_VERIFY_STATUS = {
    "verified": ("verified", ""),
    "drifted": ("drifted", ""),
    "missing": ("failed", "missing from tenant"),
}


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _declared_tier_lenient() -> int:
    """Session tier from the environment; junk falls back to the default.

    Only used for lazy report creation from hooks (where raising would mask
    the real test outcome). Fixtures use :func:`parse_tier` strictly.
    """
    try:
        return parse_tier(os.environ.get("SASVI_TEST_TIER"))
    except ValueError:
        return DEFAULT_TIER


def _ensure_report(
    config: pytest.Config,
    *,
    tier: int | None = None,
    run_id: str | None = None,
    host: str | None = None,
) -> CapabilityReport:
    """Get the stashed session report, creating it lazily on first use."""
    report = config.stash.get(REPORT_KEY, None)
    if report is None:
        report = CapabilityReport(
            started=_now_iso(),
            finished="",
            base_url_host="",
            tier=_declared_tier_lenient(),
            run_id="",
            # A release needs to know which tenant cadence and which
            # selection produced the run, not just which capabilities it saw.
            declared_viya_cadence=os.environ.get("SASVI_TEST_VIYA_CADENCE", ""),
            selection=" ".join(config.invocation_params.args),
        )
        config.stash[REPORT_KEY] = report
    if tier is not None:
        report.tier = tier
    if run_id:
        report.run_id = run_id
    if host:
        report.base_url_host = host
    return report


def _action_key(action: Action) -> str:
    """``kind:identifier`` key matching ``VerifyResult.objects`` keys."""
    if action.kind == "child_entity" and action.parent:
        return f"{action.kind}:{action.parent}/{action.target}"
    return f"{action.kind}:{action.target}"


def _record_verify_objects(report: CapabilityReport, verify: VerifyResult, *, tier: int) -> None:
    for key, status in verify.objects.items():
        kind, name = key.split(":", 1)
        mapped, reason = _VERIFY_STATUS.get(status, ("failed", status))
        report.records.append(
            CapabilityRecord(name=name, kind=kind, status=mapped, tier=tier, reason=reason)
        )


def _first_failure_detail(result: ApplyResult) -> str:
    failure = result.first_failure
    if failure is None:
        refused = [
            f"{r.action.op} {_action_key(r.action)}"
            for r in result.results
            if r.status == "refused"
        ]
        if refused:
            return (
                f"refused destructive actions (run with --fresh, or "
                f"`tools.live_provision gc --yes` for orphans): {', '.join(refused)}"
            )
        return f"statuses: {result.summary()}"
    return f"{failure.action.op} {_action_key(failure.action)}: {failure.detail}"


# ──────────────────────────────────────────────────────────────────────────
# Options, tier gating, and report hooks
# ──────────────────────────────────────────────────────────────────────────


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--fresh",
        action="store_true",
        default=False,
        help="Destroy and re-provision the sdt_ fixture config at session start (tier 3 only).",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.pluginmanager.register(
        _CapabilityCollector(config), name="sasvi-live-capability-collector"
    )


def _live_session(config: pytest.Config) -> bool:
    """Whether this session talks to a tenant: ``--run-live`` or ``--run-live-perf``.

    Tier gating checked ``--run-live`` alone, and ``--run-live-perf``
    turns live tests on without it, so the perf write benchmarks ran under a
    read-only tier.
    """
    return bool(
        config.getoption("--run-live", default=False)
        or config.getoption("--run-live-perf", default=False)
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if not _live_session(config):
        return
    try:
        declared = parse_tier(os.environ.get("SASVI_TEST_TIER"))
    except ValueError as exc:
        raise pytest.UsageError(str(exc)) from exc
    for item in items:
        marker_names = {marker.name for marker in item.iter_markers()}
        required = required_tier(marker_names)
        if required is not None and required > declared:
            item.add_marker(pytest.mark.skip(reason=skip_reason(required, declared)))


class _CapabilityCollector:
    """Collects tier-gated / skipped live-test outcomes into the report.

    Registered as a separate plugin object because ``pytest_runtest_logreport``
    does not receive the config.
    """

    def __init__(self, config: pytest.Config) -> None:
        self._config = config

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        # The collector gated on --run-live alone, so a --run-live-perf
        # session (also a live session) recorded no outcome at all.
        if not _live_session(self._config):
            return
        keywords = set(report.keywords)
        if not ({"live", *TIER_MARKERS} & keywords):
            return

        # The report used to record skips only, so a session that ran
        # nothing and one that verified the whole suite produced the same file.
        if report.skipped:
            status = "skipped"
        elif report.failed:
            status = "failed"
        elif report.when == "call":
            status = "passed"
        else:
            return

        seen = self._config.stash.setdefault(_SEEN_NODES_KEY, {})
        capability_report = _ensure_report(self._config)
        if report.nodeid in seen:
            # The first phase recorded used to win, so a teardown that
            # failed after a passing call (a cleanup that left tenant state
            # behind) stayed "passed" in the report.
            if status == "failed":
                record = capability_report.records[seen[report.nodeid]]
                if record.status != "failed":
                    record.status = "failed"
                    record.reason = f"{report.when} failed: {_failure_reason(report)}"
                    capability_report.failed.append(report.nodeid)
            return
        seen[report.nodeid] = len(capability_report.records)

        reason = ""
        longrepr = report.longrepr
        if isinstance(longrepr, tuple) and len(longrepr) == 3:
            reason = str(longrepr[2])
        elif longrepr is not None:
            reason = str(longrepr)
        reason = reason.removeprefix("Skipped: ")

        if status == "skipped" and SKIP_PREFIX in reason:
            status = "tier-gated"
        if status == "failed":
            capability_report.failed.append(report.nodeid)
            reason = _failure_reason(report)
        tier = required_tier(keywords) or capability_report.tier
        capability_report.records.append(
            CapabilityRecord(
                name=report.nodeid, kind="test", status=status, tier=tier, reason=reason
            )
        )


def _failure_reason(report: pytest.TestReport) -> str:
    """The last line of a failure, at most 200 characters.

    A traceback can carry tenant data; the node id is the evidence.
    """
    longrepr = report.longrepr
    if isinstance(longrepr, tuple) and len(longrepr) == 3:
        text = str(longrepr[2])
    else:
        text = "" if longrepr is None else str(longrepr)
    return text.splitlines()[-1][:200] if text else ""


#: Non-test record statuses that mean the tenant was not in the state the run
#: claims to have tested.
_BROKEN_FIXTURE_STATUSES = frozenset({"failed", "drifted"})


def broken_fixture_records(report: CapabilityReport) -> list[CapabilityRecord]:
    """The fixture (non-test) records that report a failed or drifted object."""
    return [
        record
        for record in report.records
        if record.kind != "test" and record.status in _BROKEN_FIXTURE_STATUSES
    ]


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    # Every live session writes a report, including one that collected
    # nothing. "No report" and "nothing ran" used to look identical.
    # The writer gated on --run-live alone, so a --run-live-perf session
    # touched the tenant and left no report.
    if not _live_session(session.config):
        return
    report = _ensure_report(session.config)
    report.finished = _now_iso()
    status = int(exitstatus)
    broken = broken_fixture_records(report)
    if status == 0 and broken:
        # A tier-2 session whose namespace verify found drift skipped
        # every fixture-bound test and exited 0, and the acceptance checklist
        # reads exit_status first. A run that could not verify its fixtures
        # has not passed.
        status = 1
        session.exitstatus = status
        report.failed.extend(f"{record.kind}:{record.name}" for record in broken)
    report.exit_status = status
    write_report(report)


def pytest_terminal_summary(terminalreporter) -> None:  # type: ignore[no-untyped-def]
    report = terminalreporter.config.stash.get(REPORT_KEY, None)
    if report is None or not report.records:
        return
    terminalreporter.section("live capabilities")
    terminalreporter.write_line(report.render_table())


# ──────────────────────────────────────────────────────────────────────────
# Session fixtures
# ──────────────────────────────────────────────────────────────────────────


@pytest.fixture(scope="session")
def live_tier() -> int:
    """Session tier declared via ``SASVI_TEST_TIER`` (default: tier 2, data)."""
    try:
        return parse_tier(os.environ.get("SASVI_TEST_TIER"))
    except ValueError as exc:
        raise pytest.UsageError(str(exc)) from exc


@pytest.fixture(scope="session")
def live_settings():  # type: ignore[no-untyped-def]
    from tests.live.support import live_settings_from_env

    return live_settings_from_env()


@pytest.fixture(scope="session")
def live_client(live_settings) -> Iterator:  # type: ignore[no-untyped-def]
    from tests.live.support import build_live_client

    client = build_live_client(live_settings)
    try:
        yield client
    finally:
        client.close()


@pytest.fixture(scope="session")
def live_run_id() -> str:
    return new_run_id()


@pytest.fixture(scope="session")
def provisioned_tenant(
    request: pytest.FixtureRequest,
    live_tier: int,
    live_run_id: str,
) -> VerifyResult | None:
    """Provision (tier 3) or verify (tier 2) the ``sdt_`` fixture namespace.

    Tier 1 returns ``None`` without touching env, manifest, or network.
    Tier 2 verifies only and raises when the namespace is missing or drifted.
    Tier 3 provisions (optionally ``--fresh``) and raises on any apply/verify
    failure.
    """
    if live_tier < TIER_DATA:
        return None
    from tests.live_fixtures import provision

    settings = request.getfixturevalue("live_settings")
    client = request.getfixturevalue("live_client")
    manifest = provision.load_manifest()
    report = _ensure_report(
        request.config,
        tier=live_tier,
        run_id=live_run_id,
        host=host_only(settings.base_url),
    )

    if live_tier < TIER_CONFIG:
        verify = provision.verify_provision(client, manifest)
        _record_verify_objects(report, verify, tier=live_tier)
        if not verify.ok:
            # A failed verify returned None, every fixture-bound test
            # skipped as "manifest-not-provisioned", the residual-only tests
            # passed and the default-tier session exited 0: a false green on
            # a tenant that was never provisioned.
            drifted = sorted(key for key, status in verify.objects.items() if status != "verified")
            raise RuntimeError(
                "sdt_ fixture namespace is not provisioned or has drifted; residual plan:\n"
                + verify.residual.pretty()
                + "\nObjects not verified: "
                + (", ".join(drifted) or "none")
                + "\nRun `tools.live_provision apply` at tier 3, or run a read-only "
                "session with SASVI_TEST_TIER=1."
            )
        return verify

    if request.config.getoption("--fresh"):
        # --fresh destroyed the namespace before the opt-out was read,
        # and ignored the destroy result, so SASVI_TEST_ALLOW_PROVISION=0 still
        # deleted fixtures and a half-failed teardown went on to re-plan.
        if not provision_allowed():
            raise RuntimeError(
                "--fresh destroys and re-provisions the sdt_ namespace, but "
                "SASVI_TEST_ALLOW_PROVISION forbids changing it."
            )
        destroyed = provision.destroy_provision(client, manifest)
        if not destroyed.ok:
            detail = _first_failure_detail(destroyed)
            report.records.append(
                CapabilityRecord(
                    name="destroy", kind="provision", status="failed", tier=live_tier, reason=detail
                )
            )
            raise RuntimeError(f"--fresh could not destroy the sdt_ namespace: {detail}")

    plan = provision.plan_provision(client, manifest)
    if not plan.is_empty and not provision_allowed():
        raise RuntimeError(
            "sdt_ fixture config needs provisioning but SASVI_TEST_ALLOW_PROVISION forbids "
            "applying changes. Pending plan:\n" + plan.pretty()
        )
    # The report labelled an updated object "provisioned" with no way to
    # tell it from a created one; the reason now carries the plan's verb.
    planned_ops = {_action_key(action): action.op for action in plan.actions}

    result = provision.apply_provision(client, manifest, allow_destructive=False)
    if not result.ok:
        detail = _first_failure_detail(result)
        report.records.append(
            CapabilityRecord(
                name="apply", kind="provision", status="failed", tier=live_tier, reason=detail
            )
        )
        raise RuntimeError(f"sdt_ fixture provisioning failed: {detail}")

    verify = provision.verify_provision(client, manifest)
    if not verify.ok:
        _record_verify_objects(report, verify, tier=live_tier)
        raise RuntimeError(
            "sdt_ fixture verify failed after apply; residual plan:\n" + verify.residual.pretty()
        )
    for key in verify.objects:
        kind, name = key.split(":", 1)
        op = planned_ops.get(key)
        status = "provisioned" if op is not None else "reused"
        reason = f"{op}d" if op is not None else ""
        report.records.append(
            CapabilityRecord(name=name, kind=kind, status=status, tier=live_tier, reason=reason)
        )
    return verify


@pytest.fixture(scope="session")
def fixture_map(
    live_tier: int,
    live_run_id: str,
    provisioned_tenant: VerifyResult | None,
) -> FixtureMap:
    """Manifest-derived fixture map; skips requesting tests when the namespace
    is required (tier >= 2) but not provisioned."""
    from tests.live_fixtures.provision import load_manifest

    if live_tier >= TIER_DATA and provisioned_tenant is None:
        # Unreachable now that ``provisioned_tenant`` raises instead of
        # returning None at tier >= 2; kept so a future None cannot pass.
        pytest.skip(_NOT_PROVISIONED_SKIP)
    return build_fixture_map(
        load_manifest(), provisioned_tenant, tier=live_tier, run_id=live_run_id
    )


# ──────────────────────────────────────────────────────────────────────────
# Function fixtures
# ──────────────────────────────────────────────────────────────────────────


@pytest.fixture()
def cleanup_registry() -> Iterator:
    from tests.live.support import CleanupRegistry

    registry = CleanupRegistry()
    yield registry
    registry.run()


@pytest.fixture()
def sdt_token(live_run_id: str) -> Callable[[str], str]:
    """Namespaced, janitor-parseable data-plane token factory."""

    def _token(prefix: str = "sdk-live") -> str:
        return run_token(live_run_id, prefix)

    return _token

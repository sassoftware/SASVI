# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alerts the live and perf suites create are closed, and never rediscovered.

``tests.live.alert_hygiene.resolve_alert`` is the cleanup every created alert
registers; it is driven here with fakes so its contract (disposition until the alert
is no longer ACTIVE, delete when allowed, fail loudly otherwise) is
pinned offline. ``residual._list_alerts`` must skip alerts the suites minted.
"""

from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Any, cast

import pytest

from sasvi.errors import AlertOperationError, DocumentOperationError, SVIError
from tests.live import residual
from tests.live.alert_hygiene import create_managed_alert, register_alert_cleanup, resolve_alert
from tests.live.support import CleanupRegistry
from tests.live_fixtures.session import alert_trigger


class _FakeAlert:
    def __init__(
        self,
        alert_id: str,
        *,
        dispositioned: str | None = None,
        accept: set[str] = frozenset(),
        delete_error: Exception | None = None,
        trigger: str | None = None,
        external: bool = False,
        leaves_active: set[str] = frozenset(),
    ) -> None:
        self.document_id = alert_id
        self.alert_disposition_id = dispositioned
        self.alert_status_id = "CLOSED" if dispositioned else "ACTIVE"
        # Accepted, but the alert stays ACTIVE, like "Suppress Alert" or a reroute.
        self._leaves_active = leaves_active
        # The Data Hub column name, which an alert document carries,
        # read through ``fields`` as on a real document.
        self.fields = {"alert_trigger_txt": trigger}
        self._accept = accept
        self._delete_error = delete_error
        self._external = external
        self.dispositions: list[str] = []
        self.deleted = False

    def fetch_entity_type_mode(self) -> str:
        return "SOURCE" if self._external else "MANAGED"

    def disposition(self, *, disposition_id: str) -> None:
        self.dispositions.append(disposition_id)
        if disposition_id not in self._accept:
            raise AlertOperationError(f"{disposition_id} not applicable")
        self.alert_disposition_id = disposition_id
        if disposition_id not in self._leaves_active:
            self.alert_status_id = "CLOSED"

    def delete(self) -> None:
        if self._delete_error is not None:
            raise self._delete_error
        self.deleted = True


class _FakeAlertsAPI:
    def __init__(self, alerts: list[_FakeAlert]) -> None:
        self._alerts = {alert.document_id: alert for alert in alerts}

    def get(self, *, alert_id: str) -> _FakeAlert | None:
        return self._alerts.get(alert_id)

    def list(self, *, limit: int, start: int = 0) -> list[_FakeAlert]:
        return list(self._alerts.values())[start : start + limit]


class _FakeClient:
    def __init__(self, *alerts: _FakeAlert) -> None:
        self.alerts = _FakeAlertsAPI(list(alerts))


def _forbidden() -> SVIError:
    return SVIError("forbidden", status_code=403)


def test_resolve_alert_uses_the_first_accepted_disposition_then_deletes() -> None:
    alert = _FakeAlert("a-1", accept={"d-2"})
    client = _FakeClient(alert)

    used = resolve_alert(client, alert_id="a-1", disposition_ids=("d-1", "d-2", "d-3"))

    assert used == "d-2"
    assert alert.dispositions == ["d-1", "d-2"]
    assert alert.deleted


def test_resolve_alert_fails_loudly_when_no_disposition_is_accepted() -> None:
    alert = _FakeAlert("a-1", accept=set())
    client = _FakeClient(alert)

    with pytest.raises(AssertionError, match="still open") as excinfo:
        resolve_alert(client, alert_id="a-1", disposition_ids=("d-1", "d-2"))

    assert "d-1: AlertOperationError" in str(excinfo.value)
    assert "d-2: AlertOperationError" in str(excinfo.value)
    assert not alert.deleted


def test_resolve_alert_reports_an_empty_candidate_list() -> None:
    client = _FakeClient(_FakeAlert("a-1"))
    with pytest.raises(AssertionError, match="no disposition ids were available"):
        resolve_alert(client, alert_id="a-1", disposition_ids=())


def test_resolve_alert_skips_the_disposition_of_an_already_closed_alert() -> None:
    """A test that dispositioned its alert itself must not have the cleanup redo it."""
    alert = _FakeAlert("a-1", dispositioned="d-9", accept=set())
    client = _FakeClient(alert)

    assert resolve_alert(client, alert_id="a-1", disposition_ids=("d-1",)) is None
    assert alert.dispositions == []
    assert alert.deleted


def test_resolve_alert_keeps_going_while_the_alert_stays_active() -> None:
    """Suppress is accepted but leaves the alert ACTIVE; the cleanup stopped there."""
    alert = _FakeAlert("a-1", accept={"suppress", "close"}, leaves_active={"suppress"})
    client = _FakeClient(alert)

    used = resolve_alert(client, alert_id="a-1", disposition_ids=("suppress", "close"))

    assert used == "close"
    assert alert.dispositions == ["suppress", "close"]
    assert alert.alert_status_id == "CLOSED"


def test_resolve_alert_closes_an_alert_a_test_left_dispositioned_but_active() -> None:
    """A reroute sets a disposition id and leaves the alert ACTIVE in another queue."""
    alert = _FakeAlert("a-1", accept={"close"})
    alert.alert_disposition_id = "reroute"
    client = _FakeClient(alert)

    assert resolve_alert(client, alert_id="a-1", disposition_ids=("close",)) == "close"
    assert alert.alert_status_id == "CLOSED"


def test_resolve_alert_fails_loudly_when_every_accepted_disposition_leaves_it_active() -> None:
    alert = _FakeAlert("a-1", accept={"suppress"}, leaves_active={"suppress"})
    client = _FakeClient(alert)

    with pytest.raises(AssertionError, match="still open") as excinfo:
        resolve_alert(client, alert_id="a-1", disposition_ids=("suppress",))

    assert "suppress: accepted, but the alert is still ACTIVE" in str(excinfo.value)
    assert not alert.deleted


def test_alert_disposition_ids_put_a_closing_disposition_first() -> None:
    suppress = {"alertDispositionId": "AD_BUILT_IN_SUPPRESS", "autoActivateMinutes": -1}
    close = {"id": "AD_BUILT_IN_CLOSE", "auto_close_days": 0}
    client = cast(
        Any,
        SimpleNamespace(
            admin=SimpleNamespace(
                alert_dispositions=SimpleNamespace(list=lambda: [suppress, close])
            )
        ),
    )

    ids = residual._alert_disposition_ids(client, alert_id=None)

    assert ids == ("AD_BUILT_IN_CLOSE", "AD_BUILT_IN_SUPPRESS")


def test_resolve_alert_logs_a_forbidden_delete_and_raises_anything_else(caplog) -> None:
    forbidden = _FakeAlert("a-1", accept={"d-1"}, delete_error=_forbidden())
    broken = _FakeAlert("a-2", accept={"d-1"}, delete_error=RuntimeError("boom"))
    client = _FakeClient(forbidden, broken)

    with caplog.at_level(logging.WARNING, logger="tests.live.alert_hygiene"):
        assert resolve_alert(client, alert_id="a-1", disposition_ids=("d-1",)) == "d-1"
    assert any("may not delete alerts" in record.message for record in caplog.records)
    assert not forbidden.deleted

    with pytest.raises(RuntimeError, match="boom"):
        resolve_alert(client, alert_id="a-2", disposition_ids=("d-1",))


def test_resolve_alert_closes_a_source_alert_without_deleting_it() -> None:
    """The SDK refuses to delete a SOURCE alert; that refusal failed every teardown."""
    refusal = DocumentOperationError("Cannot delete alerts/a-1: 'alerts' is a SOURCE entity type.")
    alert = _FakeAlert("a-1", accept={"d-1"}, delete_error=refusal, external=True)
    registry = CleanupRegistry()
    register_alert_cleanup(registry, _FakeClient(alert), alert_id="a-1", disposition_ids=["d-1"])

    registry.run()

    assert alert.alert_disposition_id == "d-1"
    assert not alert.deleted


def test_resolve_alert_tolerates_a_missing_alert_and_a_missing_id() -> None:
    client = _FakeClient()
    assert resolve_alert(client, alert_id="gone", disposition_ids=("d-1",)) is None
    assert resolve_alert(client, alert_id=None, disposition_ids=("d-1",)) is None


def test_register_alert_cleanup_runs_resolution_from_the_registry() -> None:
    alert = _FakeAlert("a-1", accept={"d-1"})
    client = _FakeClient(alert)
    registry = CleanupRegistry()

    label = register_alert_cleanup(registry, client, alert_id="a-1", disposition_ids=["d-1"])
    registry.run()

    assert label == "resolve-alert:a-1"
    assert alert.alert_disposition_id == "d-1"
    assert alert.deleted


def test_register_alert_cleanup_failure_surfaces_through_the_registry() -> None:
    client = _FakeClient(_FakeAlert("a-1", accept=set()))
    registry = CleanupRegistry()
    register_alert_cleanup(registry, client, alert_id="a-1", disposition_ids=["d-1"])

    with pytest.raises(AssertionError, match="resolve-alert:a-1"):
        registry.run()


def test_residual_discovery_skips_alerts_the_suites_minted() -> None:
    """A leftover with a managed trigger text is never the residual alert."""
    client: Any = _FakeClient(
        _FakeAlert("a-3", trigger="sdk-live-20260101000000-abcdef-123456"),
        _FakeAlert("a-2", trigger="perf-alert-20260101000000-abcdef12"),
        _FakeAlert("a-1", trigger="Suspicious transfer"),
        _FakeAlert("a-0", trigger=None),
    )

    assert [alert.document_id for alert in residual._list_alerts(client)] == ["a-0", "a-1"]


def test_alert_trigger_reads_the_document_column_and_the_event_name() -> None:
    """An alert document has ``alert_trigger_txt``, never ``alert_trigger_text``."""

    class _Event:
        alert_trigger_text = "sdk-live-20260101000000-abcdef-123456"

    assert alert_trigger(_FakeAlert("a-1", trigger="perf-alert-x")) == "perf-alert-x"
    assert alert_trigger(_Event()) == "sdk-live-20260101000000-abcdef-123456"
    assert alert_trigger(object()) is None


def test_alert_trigger_reads_a_real_document_through_fields() -> None:
    """A real document raises on field-name attributes, so the trigger comes from ``fields``.

    The fakes above model that shape; this pins it to the SDK's own class, so
    a change to how ``Document`` exposes columns fails here instead of making
    every leftover alert look like one of the tenant's own.
    """
    from sasvi import Document
    from sasvi._document_runtime_core import DocumentRuntime
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument

    trigger = "sdk-live-20260101000000-abcdef-123456"
    runtime = DocumentRuntime(
        datahub_api=cast(Any, object()),
        document_type="sdt_person",
        document_id="a-1",
        snapshot=EnrichedDocument.from_dict({
            "id": "a-1",
            "objectTypeName": "sdt_person",
            "fieldValues": {"alert_trigger_txt": trigger},
        }),
    )
    document = Document(runtime)

    with pytest.raises(AttributeError):
        _ = document.alert_trigger_txt
    assert alert_trigger(document) == trigger


def test_create_managed_alert_refuses_an_unmanaged_trigger_text() -> None:
    """A trigger text without a managed prefix is invisible to the janitor."""
    with pytest.raises(AssertionError, match="not a managed token"):
        create_managed_alert(
            object(),
            object(),  # type: ignore[arg-type]
            object(),  # type: ignore[arg-type]
            score=1,
            trigger_text="alert-reversible-20260101000000-abcdef-123456",
            cleanup=CleanupRegistry(),
        )


def test_residual_discovery_skips_leftovers_with_a_pre_fix_prefix() -> None:
    """``alert-reversible-{run}-{hex}`` leftovers are the suites' own too."""
    client: Any = _FakeClient(
        _FakeAlert("a-2", trigger="alert-reversible-20261020022139-5d8bd6-0bf220"),
        _FakeAlert("a-1", trigger="Alert 20261020022139 for review"),
    )

    assert [alert.document_id for alert in residual._list_alerts(client)] == ["a-1"]


def test_residual_discovery_pages_past_a_page_of_leftovers() -> None:
    """A first page holding only suite leftovers must not read as "no alerts"."""
    leftovers = [
        _FakeAlert(f"z-{index:03d}", trigger=f"sdk-live-20260101000000-abcdef-{index:06d}")
        for index in range(residual._ALERT_PAGE)
    ]
    client: Any = _FakeClient(*leftovers, _FakeAlert("a-1", trigger="Suspicious transfer"))

    assert [alert.document_id for alert in residual._list_alerts(client)] == ["a-1"]

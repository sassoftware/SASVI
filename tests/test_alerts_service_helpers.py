# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime
from typing import Any, cast

import pytest

from sasvi._generated.alerts.models.alert_rep import AlertRep
from sasvi._generated.alerts.models.alerting_data_flat_rep import AlertingDataFlatRep
from sasvi._generated.alerts.models.alerting_data_nested_rep import AlertingDataNestedRep
from sasvi._generated.alerts.models.disposition_request import DispositionRequest
from sasvi._generated.alerts.models.error_2 import Error2
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi.alerts._dispositions import AlertDispositionResult, _prepare_disposition_request
from sasvi.alerts._inputs import (
    ObjectRef,
    _normalize_alerting_data,
    _normalize_contributing_object_inputs,
    _normalize_object_ref,
    _resolve_sfe_value_fields,
)
from sasvi.alerts._services import AlertsService, _build_alert_filter_clauses, _combine_filter
from sasvi.errors import (
    AlertOperationError,
    DispositionPromptRequiredError,
    IncompleteListingError,
)
from tests.test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI
from tests.test_insights import FakeDatahubAPI, client_document


class _PagingAlertsAPI(FakeAlertsAPI):
    """Alerts API stub that serves a caller-supplied flat list of page items.

    Each element is either an alert id string (a normal row) or ``None`` (a row
    the server returned with no ``alertId``, which the service must drop). The
    stub slices the flat list by ``start``/``limit`` exactly like the real API,
    so a full server page can still contain a droppable row.
    """

    def __init__(self, item_ids: list[str | None]) -> None:
        super().__init__()
        self._item_ids = item_ids

    def _page(self, **kwargs: Any) -> AlertRep:
        start = kwargs.get("start", 0)
        limit = kwargs.get("limit", 10)
        payload = AlertRep()
        payload.additional_properties["items"] = [
            {} if item_id is None else {"alertId": item_id}
            for item_id in self._item_ids[start : start + limit]
        ]
        return payload

    def get_alerts(self, **kwargs: Any) -> AlertRep:
        self.calls.append(("get_alerts", kwargs))
        return self._page(**kwargs)

    async def get_alerts_async(self, **kwargs: Any) -> AlertRep:
        self.calls.append(("get_alerts_async", kwargs))
        return self._page(**kwargs)


class _MissingAlertsAPI(FakeAlertsAPI):
    def get_alert(self, **kwargs: Any) -> Error2:
        self.calls.append(("get_alert", kwargs))
        return Error2(message="Not found", http_status_code=404)


class _NoDispositionsAlertsAPI(FakeAlertsAPI):
    def get_dispositions_for_alert(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.calls.append(("get_dispositions_for_alert", kwargs))
        return []


class _DuplicateResolutionAlertsAPI(FakeAlertsAPI):
    def get_dispositions_for_alert(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.calls.append(("get_dispositions_for_alert", kwargs))
        return [
            {
                "alertDispositionId": "disp-1",
                "alertDispositionResolutionCode": "PRODUCTIVE",
            },
            {
                "alertDispositionId": "disp-2",
                "alertDispositionResolutionCode": "PRODUCTIVE",
            },
        ]


def test_alert_helper_normalization_functions_cover_additional_filter_object_and_value_paths() -> (
    None
):
    document = client_document(FakeDatahubAPI())

    assert _build_alert_filter_clauses(
        queue_id="queue-1",
        status_id="OPEN",
        min_score=10,
        max_score=99,
        assigned_user_id="analyst",
        checkout_user_id="reviewer",
        actionable_entity_id="person-1",
        actionable_entity_type="Person",
    ) == [
        "eq(queueId,'queue-1')",
        "eq(alertStatusId,'OPEN')",
        "ge(currentScore,10)",
        "le(currentScore,99)",
        "eq(assignedUserId,'analyst')",
        "eq(checkoutUserId,'reviewer')",
        "eq(actionableEntityId,'person-1')",
        "eq(actionableEntityType,'Person')",
    ]
    assert _combine_filter(None, ["", "eq(queueId,'queue-1')"]) == "eq(queueId,'queue-1')"
    assert _combine_filter("eq(status,'OPEN')", ["eq(queueId,'queue-1')"]) == (
        "and(eq(status,'OPEN'),eq(queueId,'queue-1'))"
    )

    flat = _normalize_alerting_data(
        layout="flat",
        body={"jsonLayout": "flat", "alertingEvents": []},
    )
    nested = _normalize_alerting_data(
        layout="nested",
        body={"jsonLayout": "nested", "alertingEvents": []},
    )
    assert isinstance(flat, AlertingDataFlatRep)
    assert isinstance(nested, AlertingDataNestedRep)
    with pytest.raises(
        AlertOperationError,
        match="layout='flat' does not accept AlertingDataNestedRep",
    ):
        _normalize_alerting_data(layout="flat", body=AlertingDataNestedRep())
    with pytest.raises(
        AlertOperationError,
        match="layout='nested' does not accept AlertingDataFlatRep",
    ):
        _normalize_alerting_data(layout="nested", body=AlertingDataFlatRep())

    object_ref = _normalize_object_ref(document, parameter_name="entity")
    assert object_ref == ObjectRef(entity_type_name="alerts", document_id="alert-1")
    contributors = _normalize_contributing_object_inputs(
        [
            document,
            ObjectRef(entity_type_name="Person", document_id="person-1"),
            ("Case", "case-1"),
        ],
        parameter_prefix="contributors",
    )
    assert [item.object_ref.document_id for item in contributors] == [
        "alert-1",
        "person-1",
        "case-1",
    ]

    assert _resolve_sfe_value_fields("text", "TEXT")["value_text"] == "text"
    assert _resolve_sfe_value_fields(7, "NUMERIC")["value_numeric"] == 7.0
    assert _resolve_sfe_value_fields(True, "BOOLEAN")["value_boolean"] is True
    assert _resolve_sfe_value_fields(date(2026, 4, 1), "TIMESTAMP")["value_time_stamp"] == (
        "2026-04-01"
    )
    assert _resolve_sfe_value_fields(datetime(2026, 4, 1, 12, 0, 0), None)["value_type"] == (
        "TIMESTAMP"
    )


def test_alert_service_and_bound_alert_cover_missing_action_and_disposition_edge_cases() -> None:
    datahub_api = FakeDatahubAPI()
    alerts_api = FakeAlertsAPI()
    service = AlertsService(alerts_api=cast(Any, alerts_api), datahub_api=cast(Any, datahub_api))

    alert = service.get(alert_id="alert-1")
    assert alert is not None
    assert alert.perform_action(
        action_type="REACTIVATE",
        leave_checked_out_to_user_for_reactivate=True,
    ) == {"status": "ok"}
    action_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_action"
    )
    assert action_call["alert_id"] == "alert-1"
    assert action_call["action_type"] == "REACTIVATE"
    assert action_call["body"].alert_id == "alert-1"
    assert action_call["leave_checked_out_to_user_for_reactivate"] is True

    disposition_result = alert.disposition(
        disposition_id="disp-1",
        modified_override=True,
    )
    assert isinstance(disposition_result, AlertDispositionResult)
    assert disposition_result.success is True
    assert disposition_result.disposition_id == "disp-1"
    disposition_call = next(
        kwargs for name, kwargs in alerts_api.calls if name == "create_perform_dispositions"
    )
    assert disposition_call["disposition_id"] == "disp-1"
    assert isinstance(disposition_call["body"], DispositionRequest)
    # modified_override=True is now actually wired onto the request
    # (previously the parameter was accepted but never applied).
    assert disposition_call["body"].modified_override is True

    missing_service = AlertsService(
        alerts_api=cast(Any, _MissingAlertsAPI()),
        datahub_api=cast(Any, FakeDatahubAPI()),
    )
    # A Data Hub document without an Alerts record is not an alert.
    assert missing_service.get(alert_id="missing-alert") is None

    missing_document_api = FakeDatahubAPI()
    missing_document_api.get_document = lambda **kwargs: SasError(  # type: ignore[assignment]
        message="Not found",
        http_status_code=404,
    )
    missing_document_service = AlertsService(
        alerts_api=cast(Any, _MissingAlertsAPI()),
        datahub_api=cast(Any, missing_document_api),
    )
    assert missing_document_service.get(alert_id="missing-alert") is None

    no_dispositions_alert = AlertsService(
        alerts_api=cast(Any, _NoDispositionsAlertsAPI()),
        datahub_api=cast(Any, FakeDatahubAPI()),
    ).get(alert_id="alert-1")
    assert no_dispositions_alert is not None
    assert (
        no_dispositions_alert._resolve_disposition_id(  # type: ignore[attr-defined]
            disposition_id="disp-explicit",
            resolution_code=None,
        )
        == "disp-explicit"
    )
    with pytest.raises(AlertOperationError, match="No dispositions are available"):
        no_dispositions_alert._resolve_disposition_id(  # type: ignore[attr-defined]
            disposition_id=None,
            resolution_code="PRODUCTIVE",
        )

    duplicate_dispositions_alert = AlertsService(
        alerts_api=cast(Any, _DuplicateResolutionAlertsAPI()),
        datahub_api=cast(Any, FakeDatahubAPI()),
    ).get(alert_id="alert-1")
    assert duplicate_dispositions_alert is not None
    with pytest.raises(AlertOperationError, match="maps to multiple dispositions"):
        duplicate_dispositions_alert._resolve_disposition_id(  # type: ignore[attr-defined]
            disposition_id=None,
            resolution_code="PRODUCTIVE",
        )


def test_list_all_does_not_stop_paging_on_a_full_page_with_a_dropped_row() -> None:
    # A droppable row (here an UNSET alertId) on a *full* server page must
    # not end pagination early. With batch_size=2 the first page is full (2 raw
    # rows) even though one is dropped, so list_all must fetch the next page and
    # surface the row that lives there.
    alerts_api = _PagingAlertsAPI(["alert-1", None, "alert-3"])
    service = AlertsService(
        alerts_api=cast(Any, alerts_api),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alerts = service.list_all(batch_size=2)

    assert [alert.document_id for alert in alerts] == ["alert-1", "alert-3"]
    get_alerts_calls = [kwargs for name, kwargs in alerts_api.calls if name == "get_alerts"]
    # The second page was fetched despite the first page's filtered length (1)
    # being below batch_size; termination keyed off the raw page size instead.
    assert [call["start"] for call in get_alerts_calls] == [0, 2]


def test_list_all_raises_when_the_server_re_serves_a_page() -> None:
    # The Alerts API reports no total, so a non-advancing server is
    # indistinguishable from a large collection except by the repeat guard. That
    # guard used to log a WARNING and return page one twice as if it were the
    # whole queue. Both execution modes now refuse to pretend.
    class _StuckAlertsAPI(_PagingAlertsAPI):
        """A server that ignores ``start`` and re-serves the first page."""

        def get_alerts(self, **kwargs: Any) -> Any:
            return super().get_alerts(**{**kwargs, "start": 0})

        async def get_alerts_async(self, **kwargs: Any) -> Any:
            return await super().get_alerts_async(**{**kwargs, "start": 0})

    def _service() -> AlertsService:
        return AlertsService(
            alerts_api=cast(Any, _StuckAlertsAPI(["alert-1", "alert-2", "alert-3", "alert-4"])),
            datahub_api=cast(Any, FakeAlertDocumentsAPI()),
        )

    with pytest.raises(IncompleteListingError) as excinfo:
        _service().list_all(batch_size=2)
    assert excinfo.value.reason == "repeated_page"
    assert "Alert" in (excinfo.value.label or "")

    with pytest.raises(IncompleteListingError) as async_excinfo:
        asyncio.run(_service().list_all_async(batch_size=2))
    assert async_excinfo.value.reason == "repeated_page"


def test_list_warns_when_a_row_is_dropped(caplog: pytest.LogCaptureFixture) -> None:
    # Dropping a row must never be silent.
    alerts_api = _PagingAlertsAPI(["alert-1", "missing-doc"])
    service = AlertsService(
        alerts_api=cast(Any, alerts_api),
        datahub_api=cast(Any, FakeAlertDocumentsAPI(missing_alert_ids={"missing-doc"})),
    )

    with caplog.at_level(logging.WARNING, logger="sasvi.alerts._services"):
        alerts = service.list(limit=10)

    assert [alert.document_id for alert in alerts] == ["alert-1"]
    warnings = [
        record
        for record in caplog.records
        if record.levelno == logging.WARNING and "dropped" in record.getMessage()
    ]
    assert len(warnings) == 1
    assert "missing alertId or datahub document" in warnings[0].getMessage()


def test_list_async_does_not_refetch_each_alert_rep() -> None:
    # list_async must reuse the AlertRep already parsed from the page instead
    # of issuing a per-row get_alert_async (the old 2N+1 pattern).
    alerts_api = _PagingAlertsAPI(["alert-1", "alert-2"])
    service = AlertsService(
        alerts_api=cast(Any, alerts_api),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
    )

    alerts = asyncio.run(service.list_async(limit=10))

    assert [alert.document_id for alert in alerts] == ["alert-1", "alert-2"]
    call_names = [name for name, _ in alerts_api.calls]
    assert "get_alerts_async" in call_names
    assert "get_alert_async" not in call_names


def test_scenario_input_keeps_a_generator_of_contributors() -> None:
    """A generator was consumed by the first read, and the alert lost its contributors."""
    from sasvi.alerts import ScenarioFiredEventInput

    contributors = (pair for pair in [("person", "p1"), ("person", "p2")])
    event = ScenarioFiredEventInput(scenario_id="s1", contributing_objects=contributors)
    first = event.to_dict()
    second = event.to_dict()
    assert first == second
    assert len(event.contributing_objects) == 2


def _prepare(payload: DispositionRequest, **overrides: Any) -> DispositionRequest:
    arguments: dict[str, Any] = {
        "resolved_disposition_id": "disp-1",
        "applicable": [{"alertDispositionId": "disp-1", "alertDispositionName": "Close"}],
        "body": None,
        "note": None,
        "reason_code": None,
        "document_fields": None,
        "scenario_fired_event_dispositions": None,
        "modified_override": False,
    }
    arguments.update(overrides)
    return _prepare_disposition_request(payload, **arguments)


def test_disposition_request_preparation_needs_no_client() -> None:
    """The disposition request builder is pure: it fills the template's defaults."""
    prepared = _prepare(
        DispositionRequest.from_dict({"promptForNoteFlag": True}),
        note="closing",
        modified_override=True,
    )

    assert prepared.disposition_id == "disp-1"
    assert prepared.disposition_note == "closing"
    assert prepared.modified_override is True
    assert prepared.additional_properties["alertDispositionName"] == "Close"
    assert prepared.additional_properties["relationshipsLabelsNames"] == {}
    assert prepared.workspaces_and_insights_to_copy == []


def test_disposition_request_preparation_names_every_missing_prompt() -> None:
    template = DispositionRequest.from_dict({
        "promptForNoteFlag": True,
        "promptForReasonFlag": True,
    })

    with pytest.raises(DispositionPromptRequiredError) as excinfo:
        _prepare(template)

    assert excinfo.value.missing == ("note", "reason_code")
    assert excinfo.value.disposition_id == "disp-1"

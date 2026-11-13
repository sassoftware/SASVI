# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The bound alert handles: :class:`Alert` and :class:`AlertingEvent`.

:class:`Alert` joins an alert's Data Hub document to its Alerts-service record
and exposes its actions, dispositions, scorecard, audit trail and
scenario-fired events. :class:`AlertingEvent` is one alerting event, and binds
the alert it raised.
"""

# The two classes share a module because each builds the other at runtime
# (`Alert.current_alerting_event`, `AlertingEvent.alert`). Two modules would
# need an import cycle, which tests/test_import_layers.py refuses.

from __future__ import annotations

import builtins
import time
from collections.abc import Iterable, Mapping, Sequence
from functools import partial
from typing import TYPE_CHECKING, Any, cast

from .._document_runtime import DocumentRuntime, ensure_datahub_success
from .._generated.alerts.models.action_request import ActionRequest
from .._generated.alerts.models.alert_rep import AlertRep
from .._generated.alerts.models.alerting_event_nested_rep import AlertingEventNestedRep
from .._generated.alerts.models.disposition_request import DispositionRequest
from .._generated.alerts.models.scenario_fired_event_disposition_rep import (
    ScenarioFiredEventDispositionRep,
)
from .._generated.alerts.models.score_card_rep import ScoreCardRep
from .._generated.alerts.types import UNSET
from .._generated.datahub.models.enriched_document import EnrichedDocument
from .._service_utils import (
    Page,
    bind_page,
    collection_items,
    paginate,
    paginate_async,
)
from .._typing import JsonObject
from ..api import AlertsAPI, DatahubAPI, WorkflowsAPI
from ..documents import Document, DocumentCollection
from ..errors import (
    AlertNotFoundError,
    AlertOperationError,
    NotFoundError,
    ValidationError,
    ensure_alerts_success,
)
from ..handles import (
    RawBackedHandle,
    raw_get,
    raw_int,
    raw_str,
    raw_to_python,
)
from ..reference_lists.service import ReferenceListsService
from ._audit import AlertAuditManager
from ._dispositions import (
    _DISPOSITION_PAGE_SIZE,
    AlertDispositionResult,
    AlertScenarioDispositionInput,
    _disposition_item_identity,
    _ensure_disposition_response_success,
    _prepare_disposition_request,
    _same_item,
)
from ._inputs import _check_action_type, _request_model
from ._records import _as_extended_scenario_fired_event
from ._scenario_events import ScenarioFiredEvent, ScenarioFiredEventsManager
from ._scorecard import AlertingScore, AlertScorecard

if TYPE_CHECKING:
    from ..admin.service import AlertDispositionOption


def _validate_poll_budget(*, timeout: float, poll_interval: float) -> None:
    """Refuse a poll budget that would spin or that ``sleep`` would reject.

    Args:
        timeout: Maximum number of seconds to wait.
        poll_interval: Seconds between polls.

    Raises:
        ValidationError: If ``poll_interval`` is not greater than zero or
            ``timeout`` is negative. NaN fails both checks.
    """
    # poll_interval=0 sent 3,256 requests in 0.3 s, and a negative one
    # reached the caller as a bare ValueError from time.sleep().
    if not poll_interval > 0:
        raise ValidationError(
            f"poll_interval must be greater than 0 seconds; got {poll_interval!r}"
        )
    if not timeout >= 0:
        raise ValidationError(f"timeout must be 0 seconds or more; got {timeout!r}")


def _alerting_event_not_found(event_id: str) -> AlertNotFoundError:
    return AlertNotFoundError(f"AlertingEvent {event_id} was not found", status_code=404)


class Alert(Document):
    """Bound alert object with alert-specific actions on top of `Document`.

    Args:
        runtime: Document runtime that owns the alert-backed document state.
        alerts_api: Generated alerts namespace used for follow-on calls.
        documents: Document lookup service used by related alert helpers.
        alert_rep: Optional generated alert payload.
    """

    scenario_fired_events: ScenarioFiredEventsManager
    #: Alert-service audit trail (actions, action types, versions). ``history``
    #: stays the inherited Data Hub document trail of the ``alerts`` record.
    audit: AlertAuditManager

    def __init__(
        self,
        runtime: DocumentRuntime,
        *,
        alerts_api: AlertsAPI,
        documents: DocumentCollection,
        alert_rep: AlertRep | None = None,
        workflows_api: WorkflowsAPI | None = None,
        current_username: str | None = None,
    ) -> None:
        """Bind an alert document with alert-specific behavior.

        Args:
            runtime: Document runtime that owns the alert-backed document state.
            alerts_api: Generated alerts namespace used for follow-on calls.
            documents: Document lookup service used by related alert helpers.
            alert_rep: Optional generated alert payload.
            workflows_api: Optional generated Workflows namespace for workflow
                task operations.
            current_username: Optional username of the calling user.
        """
        # ``super().__init__(runtime)`` dropped the workflows namespace,
        # so the inherited ``current_tasks()`` raised on every alert.
        super().__init__(
            runtime,
            workflows_api=workflows_api,
            documents=documents,
            current_username=current_username,
        )
        object.__setattr__(self, "_alerts_api", alerts_api)
        object.__setattr__(self, "_documents", documents)
        object.__setattr__(self, "_alert_rep", alert_rep)
        object.__setattr__(
            self,
            "scenario_fired_events",
            ScenarioFiredEventsManager(alert=self, alerts_api=alerts_api, documents=documents),
        )
        object.__setattr__(
            self,
            "audit",
            AlertAuditManager(alerts_api=alerts_api, alert_id=runtime.document_id),
        )

    @property
    def alert_raw(self) -> AlertRep | None:
        """The generated Alerts-service payload, when this alert carries one.

        An alert reached through the Alerts API is backed by an ``AlertRep``;
        one reached only through Data Hub is not. Use :attr:`raw` for the Data
        Hub document, which is always present.

        Returns:
            The ``AlertRep`` this alert was built from, or ``None``.
        """
        return cast("AlertRep | None", object.__getattribute__(self, "_alert_rep"))

    @property
    def _alert_payload(self) -> AlertRep | EnrichedDocument:
        """The payload the alert-only fields below read from.

        What :attr:`raw` used to return. Alert fields live on the
        ``AlertRep`` when there is one and on the Data Hub document otherwise,
        and the ``raw_*`` helpers tolerate both spellings. Keeping that behind
        a private accessor is what lets :attr:`raw` state one honest type.

        Returns:
            The ``AlertRep`` when present, else the Data Hub document.
        """
        alert_rep = cast("AlertRep | None", object.__getattribute__(self, "_alert_rep"))
        if alert_rep is not None:
            return alert_rep
        return cast(EnrichedDocument, super().raw)

    def __repr__(self) -> str:
        """Return a concise representation of the alert's id, status, score, and queue."""
        return (
            f"Alert(id={self.alert_id!r}, "
            f"status={self.alert_status_id!r}, "
            f"score={self.current_score!r}, "
            f"queue={self.queue_id!r})"
        )

    @property
    def alert_id(self) -> str:
        """The alert's unique identifier (its document id)."""
        return self.document_id

    @property
    def disposition_note(self) -> str | None:
        """The note recorded with the alert's current disposition."""
        return raw_str(self._alert_payload, "disposition_note", "dispositionNote")

    @property
    def disposition_reason_code(self) -> str | None:
        """The reason code recorded with the alert's current disposition."""
        return raw_str(self._alert_payload, "disposition_reason_code", "dispositionReasonCode")

    @property
    def disposition_time_stamp(self) -> str | None:
        """The timestamp at which the alert was last dispositioned."""
        return raw_str(self._alert_payload, "disposition_time_stamp", "dispositionTimeStamp")

    @property
    def linked_object_id(self) -> str | None:
        """The document id of the object linked by the alert's disposition, if any."""
        disposition_data = raw_get(
            self._alert_payload, "disposition_data_json", "dispositionDataJson"
        )
        value = raw_get(disposition_data, "linked_object_id", "linkedObjectId")
        if isinstance(value, str) and value:
            return value
        extras = getattr(disposition_data, "additional_properties", None)
        if isinstance(extras, Mapping):
            linked_object_id = extras.get("linkedObjectId", extras.get("linked_object_id"))
            if isinstance(linked_object_id, str) and linked_object_id:
                return linked_object_id
        return None

    @property
    def linked_object_type(self) -> str | None:
        """The entity type of the object linked by the alert's disposition, if any."""
        disposition_data = raw_get(
            self._alert_payload, "disposition_data_json", "dispositionDataJson"
        )
        value = raw_get(disposition_data, "linked_object_type", "linkedObjectType")
        if isinstance(value, str) and value:
            return value
        extras = getattr(disposition_data, "additional_properties", None)
        if isinstance(extras, Mapping):
            linked_object_type = extras.get(
                "linkedObjectType",
                extras.get("linked_object_type"),
            )
            if isinstance(linked_object_type, str) and linked_object_type:
                return linked_object_type
        return None

    @property
    def queue_id(self) -> str | None:
        """The identifier of the queue the alert currently sits in."""
        return raw_str(self._alert_payload, "queue_id", "queueId")

    @property
    def alert_status_id(self) -> str | None:
        """The identifier of the alert's current workflow status."""
        return raw_str(self._alert_payload, "alert_status_id", "alertStatusId")

    @property
    def current_score(self) -> int | None:
        """The alert's current score."""
        return raw_int(self._alert_payload, "current_score", "currentScore")

    @property
    def alert_disposition_id(self) -> str | None:
        """The identifier of the disposition currently applied to the alert."""
        return raw_str(self._alert_payload, "alert_disposition_id", "alertDispositionId")

    @property
    def alert_disposition_resolution_code(self) -> str | None:
        """The resolution code of the disposition currently applied to the alert."""
        return raw_str(
            self._alert_payload,
            "alert_disposition_resolution_code",
            "alertDispositionResolutionCode",
        )

    @property
    def current_alerting_event_id(self) -> str | None:
        """The identifier of the alert's current alerting event."""
        return raw_str(self._alert_payload, "current_alerting_event_id", "currentAlertingEventId")

    @property
    def assigned_user_id(self) -> str | None:
        """The identifier of the user the alert is assigned to, if any."""
        return raw_str(self._alert_payload, "assigned_user_id", "assignedUserId")

    @property
    def checkout_user_id(self) -> str | None:
        """The identifier of the user who currently has the alert checked out, if any."""
        return raw_str(self._alert_payload, "checkout_user_id", "checkoutUserId")

    @property
    def actionable_entity_type(self) -> str | None:
        """The entity type of the alert's actionable (primary) object."""
        return raw_str(self._alert_payload, "actionable_entity_type", "actionableEntityType")

    @property
    def actionable_entity_id(self) -> str | None:
        """The document id of the alert's actionable (primary) object."""
        return raw_str(self._alert_payload, "actionable_entity_id", "actionableEntityId")

    def refresh(self) -> Alert:
        """Refresh both the backing document snapshot and alert payload.

        Returns:
            This alert, with both snapshots replaced.

        Raises:
            DocumentOperationError: If the Data Hub document no longer exists or
                its read fails.
            AlertOperationError: If the Alerts service rejects the alert read; a
                404 leaves ``alert_raw`` as ``None``.
        """
        # This twin fetched the document twice, and the async twin
        # fetched it once with no not-found guard, so an empty document read left
        # ``snapshot`` as ``None`` in async only. Both go through the runtime,
        # which does one GET and raises DocumentOperationError when it is gone.
        self._runtime.refresh()
        self._reload_alert_rep()
        return self

    async def refresh_async(self) -> Alert:
        """Asynchronously refresh both the backing document and alert payload.

        Returns:
            This alert, with both snapshots replaced.

        Raises:
            DocumentOperationError: If the Data Hub document no longer exists or
                its read fails.
            AlertOperationError: If the Alerts service rejects the alert read; a
                404 leaves ``alert_raw`` as ``None``.
        """
        # See refresh(). One GET, and a missing document raises.
        await self._runtime.refresh_async()
        await self._reload_alert_rep_async()
        return self

    def _reload_alert_rep(self) -> None:
        alert_id = cast(str, getattr(self._runtime.snapshot, "id", self._runtime.document_id))
        object.__setattr__(
            self,
            "_alert_rep",
            ensure_alerts_success(
                cast(Any, object.__getattribute__(self, "_alerts_api")).get_alert(
                    alert_id=alert_id
                ),
                missing_is_none=True,
            ),
        )

    async def _reload_alert_rep_async(self) -> None:
        alert_id = cast(str, getattr(self._runtime.snapshot, "id", self._runtime.document_id))
        object.__setattr__(
            self,
            "_alert_rep",
            ensure_alerts_success(
                await cast(Any, object.__getattribute__(self, "_alerts_api")).get_alert_async(
                    alert_id=alert_id
                ),
                missing_is_none=True,
            ),
        )

    def update(self, mapping: Mapping[str, Any]) -> Alert:
        """Update alert fields from a mapping.

        The alert record is re-read after the write, so ``queue_id``,
        ``alert_status_id`` and the other alert fields reflect it.

        Args:
            mapping: Alert/document field names mapped to replacement values.

        Returns:
            The updated bound alert.
        """
        super().update(mapping)
        # The Data Hub write left the AlertRep read before it, so
        # ``alert.queue_id`` (and the repr the recipe prints) still showed the
        # old queue after ``update_fields(queue_id=...)``. ``update_fields`` and
        # ``set_field`` route through here, so one reload covers them.
        self._reload_alert_rep()
        return self

    async def update_async(self, mapping: Mapping[str, Any]) -> Alert:
        """Asynchronously update alert fields from a mapping.

        The alert record is re-read after the write, so ``queue_id``,
        ``alert_status_id`` and the other alert fields reflect it.

        Args:
            mapping: Alert/document field names mapped to replacement values.

        Returns:
            The updated bound alert.
        """
        await super().update_async(mapping)
        # See update().
        await self._reload_alert_rep_async()
        return self

    def update_fields(self, **changes: Any) -> Alert:
        """Update alert fields from keyword arguments.

        Args:
            **changes: Alert/document field names mapped to replacement values.

        Returns:
            The updated bound alert.
        """
        super().update_fields(**changes)
        return self

    async def update_fields_async(self, **changes: Any) -> Alert:
        """Asynchronously update alert fields from keyword arguments.

        Args:
            **changes: Alert/document field names mapped to replacement values.

        Returns:
            The updated bound alert.
        """
        await super().update_fields_async(**changes)
        return self

    def raw_dict(self) -> JsonObject:
        """Return the Data Hub document payload as a deep-copied dictionary.

        This follows :attr:`raw`, so the shape is the same whether or not the
        alert carries an ``AlertRep``. Use :meth:`alert_raw_dict` for the
        Alerts-service payload.

        Returns:
            The document payload as a plain dictionary.
        """
        # This returned Alerts-service keys when the alert carried an ``AlertRep``, so one
        # method name had two shapes.
        return cast(JsonObject, super().raw_dict())

    def alert_raw_dict(self) -> JsonObject | None:
        """Return the Alerts-service payload as a deep-copied dictionary.

        Returns:
            The ``AlertRep`` payload as a plain dictionary, or ``None`` when
            this alert carries none.
        """
        alert_rep = self.alert_raw
        if alert_rep is None:
            return None
        return cast(JsonObject, raw_to_python(alert_rep))

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable snapshot of the alert wrapper."""
        payload = super().to_dict()
        payload.update({
            "disposition_note": self.disposition_note,
            "disposition_reason_code": self.disposition_reason_code,
            "disposition_time_stamp": self.disposition_time_stamp,
            "linked_object_id": self.linked_object_id,
            "linked_object_type": self.linked_object_type,
            "queue_id": self.queue_id,
            "alert_status_id": self.alert_status_id,
            "current_score": self.current_score,
            "alert_disposition_id": self.alert_disposition_id,
            "alert_disposition_resolution_code": self.alert_disposition_resolution_code,
            "assigned_user_id": self.assigned_user_id,
            "checkout_user_id": self.checkout_user_id,
            "actionable_entity_type": self.actionable_entity_type,
            "actionable_entity_id": self.actionable_entity_id,
        })
        return payload

    def perform_action(
        self,
        *,
        action_type: str,
        body: Any | None = None,
        leave_checked_out_to_user_for_reactivate: bool = False,
    ) -> object | None:
        """Perform an alert action: ``ASSIGNMENT``, ``CHECKIN``, ``CHECKOUT`` or ``REACTIVATE``.

        Args:
            action_type: One of the four action codes the Alerts API publishes.
            body: Optional explicit action payload. When omitted, the SDK creates
                a minimal ``ActionRequest``.
            leave_checked_out_to_user_for_reactivate: Forwarded flag used by
                reactivate flows.

        Returns:
            The underlying service response payload.

        Raises:
            AlertOperationError: If ``action_type`` is not a published code
                (nothing is sent) or the Alerts service rejects the action;
                ``AlertConflictError`` when the alert's state blocks it, for
                example because another user holds the checkout.
        """
        alerts_api = cast(Any, object.__getattribute__(self, "_alerts_api"))
        _check_action_type(action_type)
        if body is None:
            payload = ActionRequest(
                alert_id=self.document_id,
                action_type=cast(Any, action_type),
            )
        else:
            payload = _request_model(body, ActionRequest, "action")
        return ensure_alerts_success(
            alerts_api.create_perform_action(
                alert_id=self.document_id,
                action_type=action_type,
                body=payload,
                leave_checked_out_to_user_for_reactivate=leave_checked_out_to_user_for_reactivate,
            )
        )

    async def perform_action_async(
        self,
        *,
        action_type: str,
        body: Any | None = None,
        leave_checked_out_to_user_for_reactivate: bool = False,
    ) -> object | None:
        """Asynchronously perform an alert action.

        Args:
            action_type: One of the four action codes the Alerts API publishes:
                ``ASSIGNMENT``, ``CHECKIN``, ``CHECKOUT`` or ``REACTIVATE``.
            body: Optional explicit action payload. When omitted, the SDK creates
                a minimal ``ActionRequest``.
            leave_checked_out_to_user_for_reactivate: Forwarded flag used by
                reactivate flows.

        Returns:
            The underlying service response payload.

        Raises:
            AlertOperationError: If ``action_type`` is not a published code
                (nothing is sent) or the Alerts service rejects the action;
                ``AlertConflictError`` when the alert's state blocks it, for
                example because another user holds the checkout.
        """
        alerts_api = cast(Any, object.__getattribute__(self, "_alerts_api"))
        _check_action_type(action_type)
        if body is None:
            payload = ActionRequest(
                alert_id=self.document_id,
                action_type=cast(Any, action_type),
            )
        else:
            payload = _request_model(body, ActionRequest, "action")
        return ensure_alerts_success(
            await alerts_api.create_perform_action_async(
                alert_id=self.document_id,
                action_type=action_type,
                body=payload,
                leave_checked_out_to_user_for_reactivate=leave_checked_out_to_user_for_reactivate,
            )
        )

    def disposition_options(self) -> builtins.list[AlertDispositionOption]:
        """Return the alert dispositions currently applicable to this alert."""
        from ..admin.service import AlertDispositionOption, EntityTypesService

        alerts_api = cast(Any, object.__getattribute__(self, "_alerts_api"))
        reference_lists = ReferenceListsService(datahub_api=self._runtime.datahub_api)
        entity_types = EntityTypesService(
            datahub_api=self._runtime.datahub_api,
            reference_lists_service=reference_lists,
        )
        return [
            AlertDispositionOption(
                item,
                alert_id=self.document_id,
                alerts_api=alerts_api,
                reference_lists_service=reference_lists,
                entity_types_service=entity_types,
            )
            for item in self._applicable_disposition_items()
        ]

    async def disposition_options_async(self) -> builtins.list[AlertDispositionOption]:
        """Asynchronously return the alert dispositions currently applicable to this alert."""
        # The async triage loop picks a disposition from this listing,
        # and with only the sync method that GET blocked the event loop.
        from ..admin.service import AlertDispositionOption, EntityTypesService

        alerts_api = cast(Any, object.__getattribute__(self, "_alerts_api"))
        reference_lists = ReferenceListsService(datahub_api=self._runtime.datahub_api)
        entity_types = EntityTypesService(
            datahub_api=self._runtime.datahub_api,
            reference_lists_service=reference_lists,
        )
        return [
            AlertDispositionOption(
                item,
                alert_id=self.document_id,
                alerts_api=alerts_api,
                reference_lists_service=reference_lists,
                entity_types_service=entity_types,
            )
            for item in await self._applicable_disposition_items_async()
        ]

    def current_alerting_event(self) -> AlertingEvent | None:
        """Return the alert's current alerting event when the alert payload exposes it.

        Returns:
            The bound alerting event, or ``None`` when the alert names none or
                the service no longer has it.

        Raises:
            AlertOperationError: If the Alerts service rejects the event read.
        """
        event_id = self.current_alerting_event_id
        if not event_id:
            return None
        refreshed = ensure_alerts_success(
            cast(Any, object.__getattribute__(self, "_alerts_api")).get_alerting_event(
                event_id=event_id,
                include_scenario_fired_event_labels=True,
            ),
            missing_is_none=True,
        )
        if refreshed is None:
            return None
        return AlertingEvent(
            alerts_api=cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")),
            datahub_api=self._runtime.datahub_api,
            documents=cast(DocumentCollection, object.__getattribute__(self, "_documents")),
            snapshot=cast(AlertingEventNestedRep, refreshed),
        )

    async def current_alerting_event_async(self) -> AlertingEvent | None:
        """Asynchronously return the alert's current alerting event when the payload exposes it.

        Returns:
            The bound alerting event, or ``None`` when the alert names none or
                the service no longer has it.

        Raises:
            AlertOperationError: If the Alerts service rejects the event read.
        """
        # An alert from ``get_async`` had only the sync event read, so
        # looking at why the alert fired blocked the event loop.
        event_id = self.current_alerting_event_id
        if not event_id:
            return None
        refreshed = ensure_alerts_success(
            await cast(Any, object.__getattribute__(self, "_alerts_api")).get_alerting_event_async(
                event_id=event_id,
                include_scenario_fired_event_labels=True,
            ),
            missing_is_none=True,
        )
        if refreshed is None:
            return None
        return AlertingEvent(
            alerts_api=cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")),
            datahub_api=self._runtime.datahub_api,
            documents=cast(DocumentCollection, object.__getattribute__(self, "_documents")),
            snapshot=cast(AlertingEventNestedRep, refreshed),
        )

    def _bind_scorecard(self, result: Any) -> AlertScorecard:
        if result is None:
            raise AlertOperationError(
                f"Alerts service returned no scorecard for alert {self.alert_id}"
            )
        return AlertScorecard(
            raw=cast(ScoreCardRep, result),
            alerts_api=cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")),
            documents=cast(DocumentCollection, object.__getattribute__(self, "_documents")),
            alert_id=self.alert_id,
            alerting_event_id=self.current_alerting_event_id,
            domain_id=cast(str | None, self.fields.get("domain_id")),
        )

    def scorecard(self, *, include_labels: bool = False) -> AlertScorecard:
        """Explain the alert's current score: range, description, per-entity scenarios.

        Args:
            include_labels: Whether to ask the service to resolve display labels
                on the scenario-fired events in the card.

        Returns:
            The scorecard with its scenario-fired events bound to this alert.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request or
                returns no scorecard.
        """
        result = ensure_alerts_success(
            cast(Any, object.__getattribute__(self, "_alerts_api")).get_score_card_new_for_alert(
                alert_id=self.alert_id,
                include_scenario_fired_event_labels=include_labels,
            )
        )
        return self._bind_scorecard(result)

    async def scorecard_async(self, *, include_labels: bool = False) -> AlertScorecard:
        """Asynchronously explain the alert's current score.

        Args:
            include_labels: Whether to ask the service to resolve display labels
                on the scenario-fired events in the card.

        Returns:
            The scorecard with its scenario-fired events bound to this alert.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request or
                returns no scorecard.
        """
        result = ensure_alerts_success(
            await cast(
                Any, object.__getattribute__(self, "_alerts_api")
            ).get_score_card_new_for_alert_async(
                alert_id=self.alert_id,
                include_scenario_fired_event_labels=include_labels,
            )
        )
        return self._bind_scorecard(result)

    def _disposition_items_page(self, *, start: int, limit: int) -> Page[Any]:
        alerts_api = cast(Any, object.__getattribute__(self, "_alerts_api"))
        result = ensure_alerts_success(
            alerts_api.get_dispositions_for_alert(
                alert_id=self.document_id, start=start, limit=limit
            )
        )
        return bind_page(result, _same_item)

    async def _disposition_items_page_async(self, *, start: int, limit: int) -> Page[Any]:
        alerts_api = cast(Any, object.__getattribute__(self, "_alerts_api"))
        result = ensure_alerts_success(
            await alerts_api.get_dispositions_for_alert_async(
                alert_id=self.document_id, start=start, limit=limit
            )
        )
        return bind_page(result, _same_item)

    def _applicable_disposition_items(self) -> builtins.list[Any]:
        # This sent `start=0&limit=10` once, so an alert with more than
        # 10 applicable dispositions got a truncated list and `disposition()`
        # could not resolve a valid disposition that sat on a later page.
        def _page(start: int, limit: int) -> Page[Any]:
            return self._disposition_items_page(start=start, limit=limit)

        return [
            item
            for item in paginate(
                _page,
                page_size=_DISPOSITION_PAGE_SIZE,
                id_of=_disposition_item_identity,
                label="applicable alert dispositions",
            )
        ]

    async def _applicable_disposition_items_async(self) -> builtins.list[Any]:
        # See `_applicable_disposition_items`.
        async def _page(start: int, limit: int) -> Page[Any]:
            return await self._disposition_items_page_async(start=start, limit=limit)

        return [
            item
            async for item in paginate_async(
                _page,
                page_size=_DISPOSITION_PAGE_SIZE,
                id_of=_disposition_item_identity,
                label="applicable alert dispositions",
            )
        ]

    def _resolve_disposition_id(
        self,
        *,
        disposition_id: str | None,
        resolution_code: str | None,
        items: Sequence[Any] | None = None,
    ) -> str:
        if disposition_id is None and resolution_code is None:
            raise AlertOperationError("Either disposition_id or resolution_code is required")

        requested_resolution = resolution_code
        requested_id = disposition_id
        if items is None:
            items = self._applicable_disposition_items()
        if not items:
            if requested_id is not None:
                return requested_id
            raise AlertOperationError(
                f"No dispositions are available for alert {self.document_id!r}"
            )

        if requested_id is not None:
            for item in items:
                candidate_id = raw_str(item, "alert_disposition_id", "alertDispositionId", "id")
                if candidate_id == requested_id:
                    return candidate_id
            if requested_resolution is None:
                requested_resolution = requested_id

        matches = [
            cast(str, candidate_id)
            for item in items
            for candidate_id in [raw_str(item, "alert_disposition_id", "alertDispositionId", "id")]
            if candidate_id
            and raw_str(
                item,
                "alert_disposition_resolution_code",
                "alertDispositionResolutionCode",
                "resolutionCode",
            )
            == requested_resolution
        ]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise AlertOperationError(
                f"Resolution code {requested_resolution!r} maps to multiple dispositions for "
                f"alert {self.document_id!r}; use an explicit disposition id"
            )
        raise AlertOperationError(
            "No applicable disposition id or resolution code matched "
            f"{requested_id or requested_resolution!r}"
        )

    def disposition(
        self,
        *,
        disposition_id: str | None = None,
        resolution_code: str | None = None,
        body: Any | None = None,
        note: str | None = None,
        reason_code: str | None = None,
        document_fields: Mapping[str, Any] | None = None,
        scenario_fired_event_dispositions: Iterable[
            AlertScenarioDispositionInput
            | ScenarioFiredEventDispositionRep
            | Mapping[str, Any]
            | tuple[str, str]
            | tuple[str, str, str | None]
            | tuple[str, str, str | None, str | None]
        ]
        | None = None,
        modified_override: bool = False,
    ) -> AlertDispositionResult:
        """Apply a disposition to the alert.

        Args:
            disposition_id: Disposition identifier to apply. When no matching id
                exists for the alert, the SDK treats the value as a resolution
                code and resolves the applicable disposition automatically.
            resolution_code: Optional resolution code to resolve to an
                applicable disposition id.
            body: Optional explicit disposition request payload.
            note: Optional disposition note for prompted dispositions.
            reason_code: Optional disposition reason code for prompted
                dispositions.
            document_fields: Optional document field payload for prompted
                document-creation dispositions. Values are serialized using the
                request's document-validation metadata when available.
            scenario_fired_event_dispositions: Optional per-SFE productivity
                inputs for dispositions that prompt for scenario results.
            modified_override: When ``True``, set the request's
                ``modifiedOverride`` flag to bypass the server's
                optimistic-lock check on the alert.

        Returns:
            The disposition response wrapped in :class:`AlertDispositionResult`.

        Raises:
            DispositionPromptRequiredError: If the disposition prompts for an input
                the call did not supply; ``missing`` names each one and nothing
                is sent.
            AlertOperationError: If no applicable disposition matches, the
                request template or the explicit ``body`` cannot be used, or the
                Alerts service rejects the decision; ``AlertConflictError`` when
                the alert changed since it was read or its state blocks the
                disposition.
        """
        alerts_api = cast(Any, object.__getattribute__(self, "_alerts_api"))
        # One call listed /alerts/{id}/alertDispositions twice, once to
        # resolve the id and once more to look up the disposition name. The
        # listing is read once and both steps use it.
        applicable = self._applicable_disposition_items()
        resolved_disposition_id = self._resolve_disposition_id(
            disposition_id=disposition_id,
            resolution_code=resolution_code,
            items=applicable,
        )
        payload = body
        if payload is None:
            payload = ensure_alerts_success(
                alerts_api.get_alert_disposition_request(
                    disposition_id=resolved_disposition_id,
                    alert_id=self.document_id,
                )
            )
        else:
            payload = _request_model(payload, DispositionRequest, "disposition")
        if isinstance(payload, DispositionRequest):
            payload = _prepare_disposition_request(
                payload,
                resolved_disposition_id=resolved_disposition_id,
                applicable=applicable,
                body=body,
                note=note,
                reason_code=reason_code,
                document_fields=document_fields,
                scenario_fired_event_dispositions=scenario_fired_event_dispositions,
                modified_override=modified_override,
            )
        result = _ensure_disposition_response_success(
            ensure_alerts_success(
                alerts_api.create_perform_dispositions(
                    disposition_id=resolved_disposition_id,
                    body=payload,
                )
            )
        )
        disposition_result = AlertDispositionResult(
            raw=result,
            alert=self,
            requested_disposition_id=resolved_disposition_id,
        )
        # The response's AlertRep replaced the alert record but the Data
        # Hub snapshot stayed as read before the write, so ``alert.fields`` and
        # ``to_dict()`` disagreed with ``alert.alert_status_id`` after a close.
        self._runtime.refresh()
        return disposition_result

    async def disposition_async(
        self,
        *,
        disposition_id: str | None = None,
        resolution_code: str | None = None,
        body: Any | None = None,
        note: str | None = None,
        reason_code: str | None = None,
        document_fields: Mapping[str, Any] | None = None,
        scenario_fired_event_dispositions: Iterable[
            AlertScenarioDispositionInput
            | ScenarioFiredEventDispositionRep
            | Mapping[str, Any]
            | tuple[str, str]
            | tuple[str, str, str | None]
            | tuple[str, str, str | None, str | None]
        ]
        | None = None,
        modified_override: bool = False,
    ) -> AlertDispositionResult:
        """Asynchronously apply a disposition to this alert.

        The coroutine twin of :meth:`disposition`: it reads the applicable
        dispositions and the request template, sends the decision and reloads
        the alert's document with awaited requests.

        Args:
            disposition_id: Disposition identifier to apply. When no matching id
                exists for the alert, the SDK treats the value as a resolution
                code and resolves the applicable disposition automatically.
            resolution_code: Optional resolution code to resolve to an
                applicable disposition id.
            body: Optional explicit disposition request payload.
            note: Optional disposition note for prompted dispositions.
            reason_code: Optional disposition reason code for prompted
                dispositions.
            document_fields: Optional document field payload for prompted
                document-creation dispositions.
            scenario_fired_event_dispositions: Optional per-SFE productivity
                inputs for dispositions that prompt for scenario results.
            modified_override: When ``True``, set the request's
                ``modifiedOverride`` flag to bypass the optimistic-lock check.

        Returns:
            The disposition response wrapped in :class:`AlertDispositionResult`.

        Raises:
            DispositionPromptRequiredError: If the disposition prompts for an input
                the call did not supply; nothing is sent.
            AlertOperationError: If no applicable disposition matches, the
                request template or the explicit ``body`` cannot be used, or the
                Alerts service rejects the decision; ``AlertConflictError`` when
                the alert changed since it was read or its state blocks the
                disposition.
        """
        alerts_api = cast(Any, object.__getattribute__(self, "_alerts_api"))
        # See disposition(). The listing is read once.
        applicable = await self._applicable_disposition_items_async()
        resolved_disposition_id = self._resolve_disposition_id(
            disposition_id=disposition_id,
            resolution_code=resolution_code,
            items=applicable,
        )
        payload = body
        if payload is None:
            payload = ensure_alerts_success(
                await alerts_api.get_alert_disposition_request_async(
                    disposition_id=resolved_disposition_id,
                    alert_id=self.document_id,
                )
            )
        else:
            payload = _request_model(payload, DispositionRequest, "disposition")
        if isinstance(payload, DispositionRequest):
            payload = _prepare_disposition_request(
                payload,
                resolved_disposition_id=resolved_disposition_id,
                applicable=applicable,
                body=body,
                note=note,
                reason_code=reason_code,
                document_fields=document_fields,
                scenario_fired_event_dispositions=scenario_fired_event_dispositions,
                modified_override=modified_override,
            )
        result = _ensure_disposition_response_success(
            ensure_alerts_success(
                await alerts_api.create_perform_dispositions_async(
                    disposition_id=resolved_disposition_id,
                    body=payload,
                )
            )
        )
        disposition_result = AlertDispositionResult(
            raw=result,
            alert=self,
            requested_disposition_id=resolved_disposition_id,
        )
        # See disposition().
        await self._runtime.refresh_async()
        return disposition_result


class AlertingEvent(RawBackedHandle):
    """Bound alerting event returned immediately after alert creation.

    Args:
        alerts_api: Generated Alerts API namespace used for follow-up calls.
        datahub_api: Generated Data Hub API namespace used for bound alert hydration.
        documents: Bound document collection used for hydration helpers.
        snapshot: Raw alerting-event payload.
    """

    _raw_attr = "_raw"

    def __init__(
        self,
        *,
        alerts_api: AlertsAPI,
        datahub_api: DatahubAPI,
        documents: DocumentCollection,
        snapshot: AlertingEventNestedRep,
    ) -> None:
        """Bind an alerting-event snapshot for follow-up calls.

        Args:
            alerts_api: Generated Alerts API namespace used for follow-up calls.
            datahub_api: Generated Data Hub API namespace used for bound alert
                hydration.
            documents: Bound document collection used for hydration helpers.
            snapshot: Raw alerting-event payload.
        """
        object.__setattr__(self, "_alerts_api", alerts_api)
        object.__setattr__(self, "_datahub_api", datahub_api)
        object.__setattr__(self, "_documents", documents)
        object.__setattr__(self, "_raw", snapshot)

    def __repr__(self) -> str:
        """Return a concise representation of the event's id, alert, and entity."""
        return (
            "AlertingEvent("
            f"id={self.id!r}, "
            f"alert_id={self.alert_id!r}, "
            f"entity_label={self.actionable_entity_label!r})"
        )

    @property
    def id(self) -> str | None:
        """The alerting event's unique identifier."""
        return raw_str(self.raw, "alerting_event_id", "alertingEventId")

    @property
    def alert_id(self) -> str | None:
        """The identifier of the alert produced from this event, once available."""
        return raw_str(self.raw, "alert_id", "alertId")

    @property
    def domain_id(self) -> str | None:
        """The identifier of the domain this alerting event belongs to."""
        return raw_str(self.raw, "domain_id", "domainId")

    @property
    def actionable_entity_type(self) -> str | None:
        """The entity type of the event's actionable (primary) object."""
        return raw_str(self.raw, "actionable_entity_type", "actionableEntityType")

    @property
    def actionable_entity_id(self) -> str | None:
        """The document id of the event's actionable (primary) object."""
        return raw_str(self.raw, "actionable_entity_id", "actionableEntityId")

    @property
    def actionable_entity_label(self) -> str | None:
        """The human-readable label of the event's actionable object."""
        return raw_str(self.raw, "actionable_entity_label", "actionableEntityLabel")

    @property
    def score(self) -> int | None:
        """The overall score reported for this alerting event."""
        return raw_int(self.raw, "score")

    @property
    def alert_origin_code(self) -> str | None:
        """The origin code describing how this alerting event was produced."""
        return raw_str(self.raw, "alert_origin_code", "alertOriginCode")

    @property
    def alert_type_code(self) -> str | None:
        """The code describing the type of alert this event produces."""
        return raw_str(self.raw, "alert_type_code", "alertTypeCode")

    @property
    def alert_trigger_text(self) -> str | None:
        """The trigger text summarizing why this alerting event fired."""
        return raw_str(self.raw, "alert_trigger_text", "alertTriggerText")

    @property
    def recommended_queue_id(self) -> str | None:
        """The identifier of the queue recommended for the resulting alert."""
        return raw_str(self.raw, "recommended_queue_id", "recommendedQueueId")

    @property
    def scenario_fired_events(self) -> builtins.list[ScenarioFiredEvent]:
        """The scenario-fired events bound to this alerting event."""
        items = getattr(self.raw, "scenario_fired_events", UNSET)
        if items is UNSET:
            return []
        return [
            ScenarioFiredEvent(
                alerts_api=cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")),
                documents=cast(DocumentCollection, object.__getattribute__(self, "_documents")),
                alert_id=self.alert_id,
                domain_id=self.domain_id,
                snapshot=_as_extended_scenario_fired_event(item, alert_id=self.alert_id),
            )
            for item in cast(list[Any], items)
        ]

    def refresh(self) -> AlertingEvent:
        """Reload this alerting event from the Alerts API.

        Returns:
            This event, updated in place.

        Raises:
            AlertNotFoundError: If the alerting event does not exist (yet).
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        refreshed = ensure_alerts_success(
            cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")).get_alerting_event(
                event_id=event_id,
                include_scenario_fired_event_labels=True,
            ),
            missing_is_none=True,
        )
        if refreshed is None:
            raise _alerting_event_not_found(event_id)
        object.__setattr__(self, "_raw", cast(AlertingEventNestedRep, refreshed))
        return self

    async def refresh_async(self) -> AlertingEvent:
        """Asynchronously reload this alerting event from the Alerts API.

        Returns:
            This event, updated in place.

        Raises:
            AlertNotFoundError: If the alerting event does not exist (yet).
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        refreshed = ensure_alerts_success(
            await cast(
                AlertsAPI, object.__getattribute__(self, "_alerts_api")
            ).get_alerting_event_async(
                event_id=event_id,
                include_scenario_fired_event_labels=True,
            ),
            missing_is_none=True,
        )
        if refreshed is None:
            raise _alerting_event_not_found(event_id)
        object.__setattr__(self, "_raw", cast(AlertingEventNestedRep, refreshed))
        return self

    def _require_id(self) -> str:
        event_id = self.id
        if event_id is None:
            raise AlertOperationError("AlertingEvent has no id")
        return event_id

    def _bind_scorecard(self, result: Any, *, event_id: str) -> AlertScorecard:
        if result is None:
            raise AlertOperationError(
                f"Alerts service returned no scorecard for alerting event {event_id}"
            )
        return AlertScorecard(
            raw=cast(ScoreCardRep, result),
            alerts_api=cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")),
            documents=cast(DocumentCollection, object.__getattribute__(self, "_documents")),
            alert_id=self.alert_id,
            alerting_event_id=event_id,
            domain_id=self.domain_id,
        )

    def scorecard(self, *, include_labels: bool = False) -> AlertScorecard:
        """Explain this alerting event's score: range, description, per-entity scenarios.

        Args:
            include_labels: Whether to ask the service to resolve display labels
                on the scenario-fired events in the card.

        Returns:
            The scorecard with its scenario-fired events bound to this event.

        Raises:
            AlertNotFoundError: If the alerting event does not exist.
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        result = ensure_alerts_success(
            cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")).get_score_card(
                alerting_event_id=event_id,
                include_scenario_fired_event_labels=include_labels,
            )
        )
        return self._bind_scorecard(result, event_id=event_id)

    async def scorecard_async(self, *, include_labels: bool = False) -> AlertScorecard:
        """Asynchronously explain this alerting event's score.

        Args:
            include_labels: Whether to ask the service to resolve display labels
                on the scenario-fired events in the card.

        Returns:
            The scorecard with its scenario-fired events bound to this event.

        Raises:
            AlertNotFoundError: If the alerting event does not exist.
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        result = ensure_alerts_success(
            await cast(
                AlertsAPI, object.__getattribute__(self, "_alerts_api")
            ).get_score_card_async(
                alerting_event_id=event_id,
                include_scenario_fired_event_labels=include_labels,
            )
        )
        return self._bind_scorecard(result, event_id=event_id)

    def scores(self) -> builtins.list[AlertingScore]:
        """List the score calculations recorded for this alerting event.

        Returns:
            Score records, including which scenario-fired events counted or
            were suppressed.

        Raises:
            AlertNotFoundError: If the alerting event does not exist.
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        result = ensure_alerts_success(
            cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")).get_scores(
                event_id=event_id
            )
        )
        return [AlertingScore(cast(Any, item)) for item in collection_items(result)]

    async def scores_async(self) -> builtins.list[AlertingScore]:
        """Asynchronously list the score calculations recorded for this event.

        Returns:
            Score records, including which scenario-fired events counted or
            were suppressed.

        Raises:
            AlertNotFoundError: If the alerting event does not exist.
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        result = ensure_alerts_success(
            await cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")).get_scores_async(
                event_id=event_id
            )
        )
        return [AlertingScore(cast(Any, item)) for item in collection_items(result)]

    def alert(
        self,
        *,
        wait: bool = True,
        timeout: float = 10.0,
        poll_interval: float = 0.5,
    ) -> Alert | None:
        """Resolve the final alert associated with this alerting event.

        Args:
            wait: Whether to poll for an alert id when one is not present yet.
            timeout: Maximum number of seconds to wait for alert creation.
                Must not be negative.
            poll_interval: Seconds between refresh polls while waiting. Must be
                greater than zero. The last sleep is cut to what is left of
                ``timeout``.

        Returns:
            The bound alert, or ``None`` when no alert is available yet.

        Raises:
            AlertNotFoundError: If the event is still not visible when
                ``timeout`` expires (or at once with ``wait=False``).
            AlertOperationError: If the event has no id or the Alerts service
                rejects a request; raised immediately, without polling on.
            ValidationError: If ``wait`` is set and ``poll_interval`` is not
                greater than zero or ``timeout`` is negative.
        """
        if self.alert_id:
            return self._build_bound_alert(self.alert_id)
        if not wait:
            self.refresh()
            return self._build_bound_alert(self.alert_id)
        _validate_poll_budget(timeout=timeout, poll_interval=poll_interval)
        deadline = time.monotonic() + timeout
        missing: NotFoundError | None = None
        while time.monotonic() < deadline:
            try:
                self.refresh()
            except NotFoundError as exc:
                # A freshly created event can be unreadable for a moment while
                # alert generation runs (404 on the first poll, live-verified
                # 2026-09-13); keep polling until the deadline.
                # Only not-found means "not yet". A 403 or 5xx is a real
                # failure; retrying it to the deadline hid the cause and could
                # end in ``None`` as if no alert had been generated.
                missing = exc
            else:
                missing = None
                if self.alert_id:
                    return self._build_bound_alert(self.alert_id)
            # A full interval slept after the deadline made timeout=0.2
            # with poll_interval=1.0 return after 1.01 s. Sleep only what is
            # left of the budget, and not at all once it is spent.
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(poll_interval, remaining))
        if missing is not None:
            raise missing
        return None

    async def alert_async(
        self,
        *,
        wait: bool = True,
        timeout: float = 10.0,
        poll_interval: float = 0.5,
    ) -> Alert | None:
        """Asynchronously resolve the final alert associated with this event.

        Polls with ``asyncio.sleep`` so it does not block an event loop.

        Args:
            wait: Whether to poll for an alert id when one is not present yet.
            timeout: Maximum number of seconds to wait for alert creation.
                Must not be negative.
            poll_interval: Seconds between refresh polls while waiting. Must be
                greater than zero. The last sleep is cut to what is left of
                ``timeout``.

        Returns:
            The bound alert, or ``None`` when no alert is available yet.

        Raises:
            AlertNotFoundError: If the event is still not visible when
                ``timeout`` expires (or at once with ``wait=False``).
            AlertOperationError: If the event has no id or the Alerts service
                rejects a request; raised immediately, without polling on.
            ValidationError: If ``wait`` is set and ``poll_interval`` is not
                greater than zero or ``timeout`` is negative.
        """
        import asyncio

        if self.alert_id:
            return await self._build_bound_alert_async(self.alert_id)
        if not wait:
            await self.refresh_async()
            return await self._build_bound_alert_async(self.alert_id)
        _validate_poll_budget(timeout=timeout, poll_interval=poll_interval)
        deadline = time.monotonic() + timeout
        missing: NotFoundError | None = None
        while time.monotonic() < deadline:
            try:
                await self.refresh_async()
            except NotFoundError as exc:
                # Same tolerance as the sync twin: not-found while the event
                # is still being materialised is "not yet", until the deadline.
                # Every other failure propagates at once.
                missing = exc
            else:
                missing = None
                if self.alert_id:
                    return await self._build_bound_alert_async(self.alert_id)
            # A full interval slept after the deadline made timeout=0.2
            # with poll_interval=1.0 return after 1.01 s. Sleep only what is
            # left of the budget, and not at all once it is spent.
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            await asyncio.sleep(min(poll_interval, remaining))
        if missing is not None:
            raise missing
        return None

    async def _build_bound_alert_async(self, alert_id: str | None) -> Alert | None:
        if not alert_id:
            return None
        alert_rep = ensure_alerts_success(
            await cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")).get_alert_async(
                alert_id=alert_id
            ),
            missing_is_none=True,
        )
        if alert_rep is None:
            return None
        documents = cast(DocumentCollection, object.__getattribute__(self, "_documents"))
        datahub_api = cast(DatahubAPI, object.__getattribute__(self, "_datahub_api"))
        document = ensure_datahub_success(
            await datahub_api.get_document_async(
                entity_type_name="alerts",
                document_id=alert_id,
                include_display_label=True,
            ),
            missing_is_none=True,
        )
        if document is None:
            return None
        # One builder for every handle. The copy that stood here read
        # seven private attributes of the collection and left out the workflows
        # namespace, so ``Alert.current_tasks()`` always raised.
        return documents._bind_document(
            "alerts",
            cast(EnrichedDocument, document),
            fallback_id=alert_id,
            factory=partial(
                Alert,
                alerts_api=cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")),
                alert_rep=cast(AlertRep, alert_rep),
            ),
        )

    def _build_bound_alert(self, alert_id: str | None) -> Alert | None:
        if not alert_id:
            return None
        alert_rep = ensure_alerts_success(
            cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")).get_alert(
                alert_id=alert_id
            ),
            missing_is_none=True,
        )
        if alert_rep is None:
            return None
        documents = cast(DocumentCollection, object.__getattribute__(self, "_documents"))
        datahub_api = cast(DatahubAPI, object.__getattribute__(self, "_datahub_api"))
        document = ensure_datahub_success(
            datahub_api.get_document(
                entity_type_name="alerts",
                document_id=alert_id,
                include_display_label=True,
            ),
            missing_is_none=True,
        )
        if document is None:
            return None
        # One builder for every handle. The copy that stood here read
        # seven private attributes of the collection and left out the workflows
        # namespace, so ``Alert.current_tasks()`` always raised.
        return documents._bind_document(
            "alerts",
            cast(EnrichedDocument, document),
            fallback_id=alert_id,
            factory=partial(
                Alert,
                alerts_api=cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")),
                alert_rep=cast(AlertRep, alert_rep),
            ),
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the alerting event wrapper."""
        return {
            "id": self.id,
            "alert_id": self.alert_id,
            "domain_id": self.domain_id,
            "actionable_entity_type": self.actionable_entity_type,
            "actionable_entity_id": self.actionable_entity_id,
            "actionable_entity_label": self.actionable_entity_label,
            "score": self.score,
            "alert_origin_code": self.alert_origin_code,
            "alert_type_code": self.alert_type_code,
            "alert_trigger_text": self.alert_trigger_text,
            "recommended_queue_id": self.recommended_queue_id,
            "scenario_fired_events": [event.to_dict() for event in self.scenario_fired_events],
        }

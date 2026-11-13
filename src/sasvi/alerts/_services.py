# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The alert service entry points.

:class:`AlertsService` (``client.alerts``) gets, ingests, creates and lists
alerts, with request previews. :class:`AlertingEventsService`
(``client.alerts.events``) gets and lists alerting events.
"""

from __future__ import annotations

import builtins
import copy
import logging
from collections.abc import Iterable, Mapping, Sequence
from functools import partial
from typing import TYPE_CHECKING, Any, Literal, cast

from .._document_runtime import ensure_datahub_success
from .._filters import filter_and, filter_eq, filter_ge, filter_le
from .._generated.alerts.api.alerting_events import (
    create_alerting_events_from_flat_and_nested as _create_alerting_events_op,
)
from .._generated.alerts.api.alerts import get_alerts as _get_alerts_op
from .._generated.alerts.models.alert_rep import AlertRep
from .._generated.alerts.models.alerting_data_flat_rep import AlertingDataFlatRep
from .._generated.alerts.models.alerting_data_nested_rep import AlertingDataNestedRep
from .._generated.alerts.models.alerting_event_in_nested_alerting_data_rep import (
    AlertingEventInNestedAlertingDataRep,
)
from .._generated.alerts.models.alerting_event_nested_collection_rep import (
    AlertingEventNestedCollectionRep,
)
from .._generated.alerts.models.alerting_event_nested_rep import AlertingEventNestedRep
from .._generated.alerts.types import UNSET
from .._generated.datahub.models.enriched_document import EnrichedDocument
from .._preview import RequestPreview, build_preview
from .._service_utils import (
    Page,
    bind_page,
    paginate,
    paginate_async,
)
from ..api import AlertsAPI, DatahubAPI, WorkflowsAPI
from ..documents import Document, DocumentCollection
from ..errors import (
    AlertCreationFailedError,
    AlertOperationError,
    ensure_alerts_success,
)
from ._alert import Alert, AlertingEvent
from ._inputs import (
    ObjectRef,
    ScenarioFiredEventInput,
    _build_contributing_object,
    _build_scenario_fired_event,
    _check_legacy_create_kwargs,
    _generated_alerting_id,
    _normalize_alerting_data,
    _normalize_contributing_object_inputs,
    _normalize_object_ref,
)

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


def _alert_page_identity(alert: Alert) -> object:
    """Return a stable identity for a bound alert, to detect a repeated page.

    Bound alerts raise ``AttributeError`` for absent snapshot fields, so this
    reads ``document_id`` defensively and falls back to object identity, which
    never matches across pages. That disables only the repeat heuristic; the
    page cap still bounds the loop.

    Args:
        alert: A bound alert from a listing page.

    Returns:
        The alert's document id, or its object id when unavailable.
    """
    try:
        return alert.document_id
    except AttributeError:
        return id(alert)


def _filter_eq(field_name: str, value: str) -> str:
    return filter_eq(field_name, value)


def _filter_ge(field_name: str, value: int) -> str:
    return filter_ge(field_name, value)


def _filter_le(field_name: str, value: int) -> str:
    return filter_le(field_name, value)


def _build_alert_filter_clauses(
    *,
    queue_id: str | None = None,
    status_id: str | None = None,
    min_score: int | None = None,
    max_score: int | None = None,
    assigned_user_id: str | None = None,
    checkout_user_id: str | None = None,
    actionable_entity_id: str | None = None,
    actionable_entity_type: str | None = None,
) -> list[str]:
    clauses: list[str] = []
    if queue_id is not None:
        clauses.append(_filter_eq("queueId", queue_id))
    if status_id is not None:
        clauses.append(_filter_eq("alertStatusId", status_id))
    if min_score is not None:
        clauses.append(_filter_ge("currentScore", min_score))
    if max_score is not None:
        clauses.append(_filter_le("currentScore", max_score))
    if assigned_user_id is not None:
        clauses.append(_filter_eq("assignedUserId", assigned_user_id))
    if checkout_user_id is not None:
        clauses.append(_filter_eq("checkoutUserId", checkout_user_id))
    if actionable_entity_id is not None:
        clauses.append(_filter_eq("actionableEntityId", actionable_entity_id))
    if actionable_entity_type is not None:
        clauses.append(_filter_eq("actionableEntityType", actionable_entity_type))
    return clauses


def _combine_filter(filter_: str | None, clauses: Iterable[str]) -> str | None:
    combined = [filter_] if filter_ else []
    combined.extend(clause for clause in clauses if clause)
    return filter_and(*combined)


def _parse_alert_collection(result: Any) -> list[AlertRep]:
    raw_items = result.additional_properties.get("items")
    if isinstance(raw_items, list):
        return [AlertRep.from_dict(item) for item in raw_items if isinstance(item, dict)]
    return [cast(AlertRep, result)]


def _listed_alert_ids(alert_reps: Sequence[object]) -> builtins.list[str]:
    """Return the distinct non-empty alert ids of a listed page, in page order."""
    ids = (getattr(alert_rep, "alert_id", UNSET) for alert_rep in alert_reps)
    return builtins.list(dict.fromkeys(i for i in ids if isinstance(i, str) and i))


def _warn_dropped_alert_rows(dropped: int, raw_page_len: int, *, start: int) -> None:
    # A dropped row (UNSET alert id or missing datahub document) must
    # never be silent — it can hide truncation and mask data-integrity issues.
    if dropped:
        logger.warning(
            "alerts.list dropped %d of %d alert(s) on the page at start=%d "
            "(missing alertId or datahub document); results are incomplete",
            dropped,
            raw_page_len,
            start,
        )


def _created_events(
    result: AlertingEventNestedCollectionRep | None,
) -> list[AlertingEventNestedRep]:
    if result is None:
        return []
    items = getattr(result, "items", UNSET)
    if items is UNSET:
        return []
    return cast(list[AlertingEventNestedRep], items)


def _build_alerting_event_filter_clauses(
    *,
    alert_id: str | None = None,
    domain_id: str | None = None,
    actionable_entity_id: str | None = None,
    actionable_entity_type: str | None = None,
    min_score: int | None = None,
    max_score: int | None = None,
) -> list[str]:
    clauses: list[str] = []
    if alert_id is not None:
        clauses.append(_filter_eq("alertId", alert_id))
    if domain_id is not None:
        clauses.append(_filter_eq("domainId", domain_id))
    if actionable_entity_id is not None:
        clauses.append(_filter_eq("actionableEntityId", actionable_entity_id))
    if actionable_entity_type is not None:
        clauses.append(_filter_eq("actionableEntityType", actionable_entity_type))
    if min_score is not None:
        clauses.append(_filter_ge("score", min_score))
    if max_score is not None:
        clauses.append(_filter_le("score", max_score))
    return clauses


class AlertingEventsService:
    """Read alerting events across alerts, mounted as ``client.alerts.events``.

    Args:
        alerts_api: Generated alerts namespace used for event operations.
        datahub_api: Generated Data Hub namespace used to hydrate bound alerts.
        documents: Shared document collection used for hydration helpers.
    """

    def __init__(
        self,
        *,
        alerts_api: AlertsAPI,
        datahub_api: DatahubAPI,
        documents: DocumentCollection,
    ) -> None:
        """Create the alerting-events service over its API namespaces.

        Args:
            alerts_api: Generated alerts namespace used for event operations.
            datahub_api: Generated Data Hub namespace used to hydrate bound
                alerts.
            documents: Shared document collection used for hydration helpers.
        """
        self._alerts_api = alerts_api
        self._datahub_api = datahub_api
        self._documents = documents

    def __repr__(self) -> str:
        """Return a representation naming the entry points."""
        return "AlertingEventsService(call .list(), .list_all() or .get(...))"

    def _bind(self, item: Any) -> AlertingEvent:
        if isinstance(item, AlertingEventNestedRep):
            snapshot = item
        elif hasattr(item, "to_dict"):
            snapshot = AlertingEventNestedRep.from_dict(cast(Any, item).to_dict())
        elif isinstance(item, Mapping):
            snapshot = AlertingEventNestedRep.from_dict(dict(item))
        else:
            raise AlertOperationError("Unsupported alerting-event payload in listing")
        return AlertingEvent(
            alerts_api=self._alerts_api,
            datahub_api=self._datahub_api,
            documents=self._documents,
            snapshot=snapshot,
        )

    def list(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        alert_id: str | None = None,
        domain_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        deep: bool = False,
        include_labels: bool = False,
    ) -> builtins.list[AlertingEvent]:
        """List alerting events with optional alert, domain, entity, and score filters.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of events to return.
            sort_by: Alerts API sort expression.
            filter_: Optional raw Alerts API filter expression, combined with
                the typed filters below.
            alert_id: Optional alert id filter.
            domain_id: Optional domain id filter.
            actionable_entity_id: Optional actionable-entity id filter.
            actionable_entity_type: Optional actionable-entity type filter.
            min_score: Optional inclusive minimum score.
            max_score: Optional inclusive maximum score.
            deep: Whether to ask the service for the deep (nested) representation.
            include_labels: Whether to resolve display labels on the nested
                scenario-fired events.

        Returns:
            Bound alerting events matching the supplied filters.

        Raises:
            AlertOperationError: If the Alerts service rejects the request.
        """
        return self._list_page(
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
            alert_id=alert_id,
            domain_id=domain_id,
            actionable_entity_id=actionable_entity_id,
            actionable_entity_type=actionable_entity_type,
            min_score=min_score,
            max_score=max_score,
            deep=deep,
            include_labels=include_labels,
        ).items

    def _list_page(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        alert_id: str | None = None,
        domain_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        deep: bool = False,
        include_labels: bool = False,
    ) -> Page[AlertingEvent]:
        """Fetch one page of alerting events, keeping the service's count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of events to return.
            sort_by: Alerts API sort expression.
            filter_: Optional raw Alerts API filter expression.
            alert_id: Optional alert id filter.
            domain_id: Optional domain id filter.
            actionable_entity_id: Optional actionable-entity id filter.
            actionable_entity_type: Optional actionable-entity type filter.
            min_score: Optional inclusive minimum score.
            max_score: Optional inclusive maximum score.
            deep: Whether to ask the service for the deep representation.
            include_labels: Whether to resolve display labels.

        Returns:
            One page of bound alerting events with the service's own count.

        Raises:
            AlertOperationError: If the Alerts service rejects the request.
        """
        # The exhaustive walk was handed a bare list, so it never saw the
        # Alerts service's own count and stopped on the first page the service
        # clamped short of the requested limit.
        combined_filter = _combine_filter(
            filter_,
            _build_alerting_event_filter_clauses(
                alert_id=alert_id,
                domain_id=domain_id,
                actionable_entity_id=actionable_entity_id,
                actionable_entity_type=actionable_entity_type,
                min_score=min_score,
                max_score=max_score,
            ),
        )
        result = ensure_alerts_success(
            self._alerts_api.get_alerting_events(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=combined_filter if combined_filter is not None else UNSET,
                deep=deep,
                include_scenario_fired_event_labels=include_labels,
            )
        )
        return bind_page(result, self._bind)

    async def list_async(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        alert_id: str | None = None,
        domain_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        deep: bool = False,
        include_labels: bool = False,
    ) -> builtins.list[AlertingEvent]:
        """Asynchronously list alerting events with optional filters.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of events to return.
            sort_by: Alerts API sort expression.
            filter_: Optional raw Alerts API filter expression, combined with
                the typed filters below.
            alert_id: Optional alert id filter.
            domain_id: Optional domain id filter.
            actionable_entity_id: Optional actionable-entity id filter.
            actionable_entity_type: Optional actionable-entity type filter.
            min_score: Optional inclusive minimum score.
            max_score: Optional inclusive maximum score.
            deep: Whether to ask the service for the deep (nested) representation.
            include_labels: Whether to resolve display labels on the nested
                scenario-fired events.

        Returns:
            Bound alerting events matching the supplied filters.

        Raises:
            AlertOperationError: If the Alerts service rejects the request.
        """
        return (
            await self._list_page_async(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                alert_id=alert_id,
                domain_id=domain_id,
                actionable_entity_id=actionable_entity_id,
                actionable_entity_type=actionable_entity_type,
                min_score=min_score,
                max_score=max_score,
                deep=deep,
                include_labels=include_labels,
            )
        ).items

    async def _list_page_async(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        alert_id: str | None = None,
        domain_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        deep: bool = False,
        include_labels: bool = False,
    ) -> Page[AlertingEvent]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of events to return.
            sort_by: Alerts API sort expression.
            filter_: Optional raw Alerts API filter expression.
            alert_id: Optional alert id filter.
            domain_id: Optional domain id filter.
            actionable_entity_id: Optional actionable-entity id filter.
            actionable_entity_type: Optional actionable-entity type filter.
            min_score: Optional inclusive minimum score.
            max_score: Optional inclusive maximum score.
            deep: Whether to ask the service for the deep representation.
            include_labels: Whether to resolve display labels.

        Returns:
            One page of bound alerting events with the service's own count.

        Raises:
            AlertOperationError: If the Alerts service rejects the request.
        """
        combined_filter = _combine_filter(
            filter_,
            _build_alerting_event_filter_clauses(
                alert_id=alert_id,
                domain_id=domain_id,
                actionable_entity_id=actionable_entity_id,
                actionable_entity_type=actionable_entity_type,
                min_score=min_score,
                max_score=max_score,
            ),
        )
        result = ensure_alerts_success(
            await self._alerts_api.get_alerting_events_async(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=combined_filter if combined_filter is not None else UNSET,
                deep=deep,
                include_scenario_fired_event_labels=include_labels,
            )
        )
        return bind_page(result, self._bind)

    def list_all(
        self,
        *,
        batch_size: int = 100,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        alert_id: str | None = None,
        domain_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        deep: bool = False,
        include_labels: bool = False,
    ) -> builtins.list[AlertingEvent]:
        """List all matching alerting events by paging until the service is exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            sort_by: Alerts API sort expression.
            filter_: Optional raw Alerts API filter expression, combined with
                the typed filters below.
            alert_id: Optional alert id filter.
            domain_id: Optional domain id filter.
            actionable_entity_id: Optional actionable-entity id filter.
            actionable_entity_type: Optional actionable-entity type filter.
            min_score: Optional inclusive minimum score.
            max_score: Optional inclusive maximum score.
            deep: Whether to ask the service for the deep (nested) representation.
            include_labels: Whether to resolve display labels on the nested
                scenario-fired events.

        Returns:
            All matching alerting events accumulated across result pages.

        Raises:
            AlertOperationError: If ``batch_size`` is not greater than 0 or the
                Alerts service rejects a page.
        """
        if batch_size <= 0:
            raise AlertOperationError("batch_size must be greater than 0")
        return list(
            paginate(
                lambda start, limit: self._list_page(
                    start=start,
                    limit=limit,
                    sort_by=sort_by,
                    filter_=filter_,
                    alert_id=alert_id,
                    domain_id=domain_id,
                    actionable_entity_id=actionable_entity_id,
                    actionable_entity_type=actionable_entity_type,
                    min_score=min_score,
                    max_score=max_score,
                    deep=deep,
                    include_labels=include_labels,
                ),
                page_size=batch_size,
                id_of=lambda event: event.id,
                label="alerting events",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        alert_id: str | None = None,
        domain_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        deep: bool = False,
        include_labels: bool = False,
    ) -> builtins.list[AlertingEvent]:
        """Asynchronously list all matching alerting events by paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            sort_by: Alerts API sort expression.
            filter_: Optional raw Alerts API filter expression, combined with
                the typed filters below.
            alert_id: Optional alert id filter.
            domain_id: Optional domain id filter.
            actionable_entity_id: Optional actionable-entity id filter.
            actionable_entity_type: Optional actionable-entity type filter.
            min_score: Optional inclusive minimum score.
            max_score: Optional inclusive maximum score.
            deep: Whether to ask the service for the deep (nested) representation.
            include_labels: Whether to resolve display labels on the nested
                scenario-fired events.

        Returns:
            All matching alerting events accumulated across result pages.

        Raises:
            AlertOperationError: If ``batch_size`` is not greater than 0 or the
                Alerts service rejects a page.
        """
        if batch_size <= 0:
            raise AlertOperationError("batch_size must be greater than 0")

        async def _page(start: int, limit: int) -> Page[AlertingEvent]:
            return await self._list_page_async(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                alert_id=alert_id,
                domain_id=domain_id,
                actionable_entity_id=actionable_entity_id,
                actionable_entity_type=actionable_entity_type,
                min_score=min_score,
                max_score=max_score,
                deep=deep,
                include_labels=include_labels,
            )

        return [
            item
            async for item in paginate_async(
                _page,
                page_size=batch_size,
                id_of=lambda event: event.id,
                label="alerting events",
            )
        ]

    def get(self, *, event_id: str, include_labels: bool = True) -> AlertingEvent | None:
        """Fetch one alerting event by id.

        Args:
            event_id: Alerting-event identifier.
            include_labels: Whether to resolve display labels on the nested
                scenario-fired events.

        Returns:
            The bound event, or ``None`` when no event has that id.

        Raises:
            AlertOperationError: If the Alerts service rejects the request.
        """
        result = ensure_alerts_success(
            self._alerts_api.get_alerting_event(
                event_id=event_id,
                include_scenario_fired_event_labels=include_labels,
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        return self._bind(result)

    async def get_async(
        self, *, event_id: str, include_labels: bool = True
    ) -> AlertingEvent | None:
        """Asynchronously fetch one alerting event by id.

        Args:
            event_id: Alerting-event identifier.
            include_labels: Whether to resolve display labels on the nested
                scenario-fired events.

        Returns:
            The bound event, or ``None`` when no event has that id.

        Raises:
            AlertOperationError: If the Alerts service rejects the request.
        """
        result = ensure_alerts_success(
            await self._alerts_api.get_alerting_event_async(
                event_id=event_id,
                include_scenario_fired_event_labels=include_labels,
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        return self._bind(result)


class AlertsService:
    """Service for fetching, listing, creating, and ingesting alerts.

    Args:
        alerts_api: Generated alerts namespace used for alert operations.
        datahub_api: Generated Data Hub namespace used to hydrate alert-backed documents.
        documents: Optional shared document collection for hydration and follow-on calls.
    """

    #: Alerting events across alerts (``client.alerts.events``).
    events: AlertingEventsService

    def __init__(
        self,
        *,
        alerts_api: AlertsAPI,
        datahub_api: DatahubAPI,
        documents: DocumentCollection | None = None,
        workflows_api: WorkflowsAPI | None = None,
        current_username: str | None = None,
    ) -> None:
        """Create the alerts service over its API namespaces.

        Args:
            alerts_api: Generated alerts namespace used for alert operations.
            datahub_api: Generated Data Hub namespace used to hydrate
                alert-backed documents.
            documents: Optional shared document collection for hydration and
                follow-on calls.
            workflows_api: Optional generated Workflows namespace. Used only
                when ``documents`` is omitted, for the collection built here.
            current_username: Optional username of the calling user. Used only
                when ``documents`` is omitted.
        """
        self._alerts_api = alerts_api
        self._datahub_api = datahub_api
        self._documents = documents or DocumentCollection(
            datahub_api=datahub_api,
            workflows_api=workflows_api,
            current_username=current_username,
        )
        self.events = AlertingEventsService(
            alerts_api=alerts_api,
            datahub_api=datahub_api,
            documents=self._documents,
        )

    def get(self, *, alert_id: str) -> Alert | None:
        """Fetch an alert by id.

        Args:
            alert_id: Alert identifier.

        Returns:
            A bound alert, or `None` when the alert does not exist.

        Raises:
            AlertOperationError: If the Alerts service rejects the read with
                anything but a 404.
            DocumentOperationError: If the Data Hub read of the alert's
                document fails with anything but a 404.
        """
        alert_rep = ensure_alerts_success(
            self._alerts_api.get_alert(alert_id=alert_id),
            missing_is_none=True,
        )
        # The Alerts-service 404 was ignored and the Data Hub document
        # alone decided, so a deleted alert whose document lingered came back as
        # an ``Alert`` whose every alert field read ``None`` and whose first
        # scenario-event read raised. ``events.get`` already returned ``None``.
        if alert_rep is None:
            return None
        return self._build_bound_alert(
            alert_id=alert_id,
            alert_rep=cast(AlertRep, alert_rep),
        )

    async def get_async(self, *, alert_id: str) -> Alert | None:
        """Asynchronously fetch an alert by id.

        Args:
            alert_id: Alert identifier.

        Returns:
            A bound alert, or `None` when the alert does not exist.

        Raises:
            AlertOperationError: If the Alerts service rejects the read with
                anything but a 404.
            DocumentOperationError: If the Data Hub read of the alert's
                document fails with anything but a 404.
        """
        alert_rep = ensure_alerts_success(
            await self._alerts_api.get_alert_async(alert_id=alert_id),
            missing_is_none=True,
        )
        # See ``get``. A missing Alerts record is a missing alert.
        if alert_rep is None:
            return None
        return await self._build_bound_alert_async(
            alert_id=alert_id,
            alert_rep=cast(AlertRep, alert_rep),
        )

    def _build_nested_create_payload(
        self,
        *,
        domain_id: str,
        actionable_entity: Document | ObjectRef | tuple[str, str],
        scenario_fired_events: Iterable[ScenarioFiredEventInput],
        score: int | None,
        recommended_queue_id: str | None,
        alert_trigger_text: str | None,
        alert_origin_code: str,
        alert_type_code: str,
        generate_ids: bool,
        alerting_event_id: str | None = None,
    ) -> AlertingDataNestedRep:
        if not domain_id:
            raise AlertOperationError("domain_id is required")
        actionable_ref = _normalize_object_ref(
            actionable_entity,
            parameter_name="actionable_entity",
        )
        normalized_sfe_inputs = list(scenario_fired_events)
        scenario_models = [
            _build_scenario_fired_event(
                value,
                actionable_entity=actionable_ref,
                generate_ids=generate_ids,
                recommended_queue_id=recommended_queue_id,
                alert_trigger_text=alert_trigger_text,
            )
            for value in normalized_sfe_inputs
        ]
        for index, (value, scenario_model) in enumerate(
            zip(normalized_sfe_inputs, scenario_models, strict=True)
        ):
            normalized_contributors = _normalize_contributing_object_inputs(
                value.contributing_objects,
                parameter_prefix=f"scenario_fired_events[{index}].contributing_objects",
            )
            if normalized_contributors:
                scenario_model.contributing_objects = [
                    _build_contributing_object(contributor)
                    for contributor in normalized_contributors
                ]

        resolved_alerting_event_id = alerting_event_id
        if resolved_alerting_event_id is None and generate_ids:
            resolved_alerting_event_id = _generated_alerting_id("event")

        alerting_event = AlertingEventInNestedAlertingDataRep(
            actionable_entity_type=actionable_ref.entity_type_name,
            actionable_entity_id=actionable_ref.document_id,
            alert_origin_code=alert_origin_code,
            alert_type_code=alert_type_code,
            domain_id=domain_id,
            alerting_event_id=resolved_alerting_event_id
            if resolved_alerting_event_id is not None
            else UNSET,
            score=score if score is not None else UNSET,
            alert_trigger_text=alert_trigger_text if alert_trigger_text is not None else UNSET,
            recommended_queue_id=recommended_queue_id
            if recommended_queue_id is not None
            else UNSET,
            scenario_fired_events=cast(list[Any], scenario_models) if scenario_models else UNSET,
        )
        return AlertingDataNestedRep(alerting_events=[alerting_event])

    def _bind_created_events(
        self, result: AlertingEventNestedCollectionRep | None
    ) -> builtins.list[AlertingEvent]:
        if result is None:
            return []
        return [
            AlertingEvent(
                alerts_api=self._alerts_api,
                datahub_api=self._datahub_api,
                documents=self._documents,
                snapshot=created_event,
            )
            for created_event in _created_events(result)
        ]

    def _single_created_event(self, events: builtins.list[AlertingEvent]) -> AlertingEvent:
        # ``AlertCreationFailedError`` was exported and documented for exactly
        # this outcome but never raised, so a caller who caught it to inspect a
        # creation that produced no handle got the base class instead.
        if not events:
            raise AlertCreationFailedError(
                "Alert creation succeeded but produced no alerting events"
            )
        if len(events) != 1:
            raise AlertCreationFailedError(
                f"Alert creation expected exactly one alerting event but received {len(events)}"
            )
        return events[0]

    async def ingest_async(
        self,
        *,
        layout: Literal["flat", "nested"],
        body: AlertingDataFlatRep | AlertingDataNestedRep | Mapping[str, Any],
        generate_ids: bool = False,
    ) -> builtins.list[AlertingEvent]:
        """Ingest raw alerting-event payloads asynchronously.

        Args:
            layout: Payload layout variant, ``"flat"`` or ``"nested"``.
            body: Raw or generated alerting-data payload.
            generate_ids: Whether the service should generate missing ids.

        Returns:
            The created alerting events as bound ``AlertingEvent`` objects.

        Raises:
            AlertOperationError: If ``layout`` and ``body`` disagree, the body is
                neither a mapping nor a generated model, or the Alerts service
                rejects the ingest.
        """
        payload = _normalize_alerting_data(layout=layout, body=body)
        result = ensure_alerts_success(
            await self._alerts_api.create_alerting_events_from_flat_and_nested_async(
                body=payload,
                generate_ids=generate_ids,
            )
        )
        return self._bind_created_events(cast(AlertingEventNestedCollectionRep | None, result))

    def ingest(
        self,
        *,
        layout: Literal["flat", "nested"],
        body: AlertingDataFlatRep | AlertingDataNestedRep | Mapping[str, Any],
        generate_ids: bool = False,
    ) -> builtins.list[AlertingEvent]:
        """Ingest raw alerting-event payloads and bind the created alerting events.

        Args:
            layout: Payload layout variant, ``"flat"`` or ``"nested"``.
            body: Raw or generated alerting-data payload.
            generate_ids: Whether the service should generate missing ids.

        Returns:
            Created alerting events as bound ``AlertingEvent`` objects.

        Raises:
            AlertOperationError: If ``layout`` and ``body`` disagree, the body is
                neither a mapping nor a generated model, or the Alerts service
                rejects the ingest.
        """
        payload = _normalize_alerting_data(layout=layout, body=body)
        result = ensure_alerts_success(
            self._alerts_api.create_alerting_events_from_flat_and_nested(
                body=payload,
                generate_ids=generate_ids,
            )
        )
        return self._bind_created_events(cast(AlertingEventNestedCollectionRep | None, result))

    def ingest_preview(
        self,
        *,
        layout: Literal["flat", "nested"],
        body: AlertingDataFlatRep | AlertingDataNestedRep | Mapping[str, Any],
        generate_ids: bool = False,
    ) -> RequestPreview:
        """Preview the HTTP request :meth:`ingest` would fire, without sending it.

        Args:
            layout: Payload layout variant, ``"flat"`` or ``"nested"``.
            body: Raw or generated alerting-data payload.
            generate_ids: Whether the service should generate missing ids.

        Returns:
            A :class:`RequestPreview` with ``.to_curl()`` and ``.to_httpx()``
            renderers.

        Raises:
            AlertOperationError: If ``layout`` and ``body`` disagree, or the body
                is neither a mapping nor a generated model.
        """
        payload = _normalize_alerting_data(layout=layout, body=body)
        return build_preview(
            op_module=_create_alerting_events_op,
            client=self._alerts_api._client,
            body=payload,
            generate_ids=generate_ids,
        )

    async def create_async(
        self,
        *,
        domain_id: str,
        actionable_entity: Document | ObjectRef | tuple[str, str],
        scenario_fired_events: Iterable[ScenarioFiredEventInput] = (),
        score: int | None = None,
        recommended_queue_id: str | None = None,
        alert_trigger_text: str | None = None,
        alert_origin_code: str = "SCENARIO",
        alert_type_code: str = "DEFAULT",
        generate_ids: bool = False,
        alerting_event_id: str | None = None,
        **legacy_kwargs: Any,
    ) -> AlertingEvent:
        """Create one alert asynchronously and return its alerting event handle.

        An entity has at most one active alert per domain. When the entity
        already has one in ``domain_id``, the service updates that alert
        instead of creating another: the new event becomes its current event
        and the alert keeps its id. Add a disposition to the domain before
        you create alerts in it, or they cannot be closed.

        Args:
            domain_id: Target alert domain id.
            actionable_entity: Bound document, ``ObjectRef``, or ``(type, id)``
                tuple for the entity that should receive the alert.
            scenario_fired_events: Scenario-fired events to attach to the alert.
            score: Optional overall alert score.
            recommended_queue_id: Optional recommended queue id.
            alert_trigger_text: Optional analyst-facing trigger text.
            alert_origin_code: Alert origin code sent to the service.
            alert_type_code: Alert type code sent to the service.
            generate_ids: Whether the service should generate missing ids.
            alerting_event_id: Optional explicit alerting-event id.
            **legacy_kwargs: Rejected legacy keyword arguments kept only so the
                SDK can raise a clear compatibility error.

        Returns:
            The created bound alerting event.

        Raises:
            AlertOperationError: If ``domain_id`` is empty, a scenario-fired
                event has no ``scenario_id``, the legacy ``contributing_objects``
                keyword is passed, or the Alerts service rejects the creation;
                ``AlertCreationFailedError`` when the service created no alerting
                event or more than one.
            TypeError: If an unexpected keyword argument is passed.
        """
        _check_legacy_create_kwargs(legacy_kwargs)
        payload = self._build_nested_create_payload(
            domain_id=domain_id,
            actionable_entity=actionable_entity,
            scenario_fired_events=scenario_fired_events,
            score=score,
            recommended_queue_id=recommended_queue_id,
            alert_trigger_text=alert_trigger_text,
            alert_origin_code=alert_origin_code,
            alert_type_code=alert_type_code,
            generate_ids=generate_ids,
            alerting_event_id=alerting_event_id,
        )
        result = ensure_alerts_success(
            await self._alerts_api.create_alerting_events_from_flat_and_nested_async(
                body=payload,
                generate_ids=generate_ids,
            )
        )
        return self._single_created_event(
            self._bind_created_events(cast(AlertingEventNestedCollectionRep | None, result))
        )

    def create(
        self,
        *,
        domain_id: str,
        actionable_entity: Document | ObjectRef | tuple[str, str],
        scenario_fired_events: Iterable[ScenarioFiredEventInput] = (),
        score: int | None = None,
        recommended_queue_id: str | None = None,
        alert_trigger_text: str | None = None,
        alert_origin_code: str = "SCENARIO",
        alert_type_code: str = "DEFAULT",
        generate_ids: bool = False,
        alerting_event_id: str | None = None,
        **legacy_kwargs: Any,
    ) -> AlertingEvent:
        """Create one alert and return its alerting event handle.

        An entity has at most one active alert per domain. When the entity
        already has one in ``domain_id``, the service updates that alert
        instead of creating another: the new event becomes its current event
        and the alert keeps its id. Add a disposition to the domain before
        you create alerts in it, or they cannot be closed.

        Args:
            domain_id: Target alert domain id.
            actionable_entity: Bound document, ``ObjectRef``, or ``(type, id)``
                tuple for the entity that should receive the alert.
            scenario_fired_events: Scenario-fired events to attach to the alert.
            score: Optional overall alert score.
            recommended_queue_id: Optional recommended queue id.
            alert_trigger_text: Optional analyst-facing trigger text.
            alert_origin_code: Alert origin code sent to the service.
            alert_type_code: Alert type code sent to the service.
            generate_ids: Whether the service should generate missing ids.
            alerting_event_id: Optional explicit alerting-event id.
            **legacy_kwargs: Rejected legacy keyword arguments kept only so the
                SDK can raise a clear compatibility error.

        Returns:
            The created bound alerting event.

        Raises:
            AlertOperationError: If ``domain_id`` is empty, a scenario-fired
                event has no ``scenario_id``, the legacy ``contributing_objects``
                keyword is passed, or the Alerts service rejects the creation;
                ``AlertCreationFailedError`` when the service created no alerting
                event or more than one.
            TypeError: If an unexpected keyword argument is passed.
        """
        _check_legacy_create_kwargs(legacy_kwargs)
        payload = self._build_nested_create_payload(
            domain_id=domain_id,
            actionable_entity=actionable_entity,
            scenario_fired_events=scenario_fired_events,
            score=score,
            recommended_queue_id=recommended_queue_id,
            alert_trigger_text=alert_trigger_text,
            alert_origin_code=alert_origin_code,
            alert_type_code=alert_type_code,
            generate_ids=generate_ids,
            alerting_event_id=alerting_event_id,
        )
        result = ensure_alerts_success(
            self._alerts_api.create_alerting_events_from_flat_and_nested(
                body=payload,
                generate_ids=generate_ids,
            )
        )
        return self._single_created_event(
            self._bind_created_events(cast(AlertingEventNestedCollectionRep | None, result))
        )

    def create_preview(
        self,
        *,
        domain_id: str,
        actionable_entity: Document | ObjectRef | tuple[str, str],
        scenario_fired_events: Iterable[ScenarioFiredEventInput] = (),
        score: int | None = None,
        recommended_queue_id: str | None = None,
        alert_trigger_text: str | None = None,
        alert_origin_code: str = "SCENARIO",
        alert_type_code: str = "DEFAULT",
        generate_ids: bool = False,
        alerting_event_id: str | None = None,
        **legacy_kwargs: Any,
    ) -> RequestPreview:
        """Preview the HTTP request :meth:`create` would fire, without sending it.

        Args:
            domain_id: Target alert domain id.
            actionable_entity: Bound document, ``ObjectRef``, or ``(type, id)``
                tuple for the entity that should receive the alert.
            scenario_fired_events: Scenario-fired events to attach to the alert.
            score: Optional overall alert score.
            recommended_queue_id: Optional recommended queue id.
            alert_trigger_text: Optional analyst-facing trigger text.
            alert_origin_code: Alert origin code sent to the service.
            alert_type_code: Alert type code sent to the service.
            generate_ids: Whether the service should generate missing ids.
            alerting_event_id: Optional explicit alerting-event id.
            **legacy_kwargs: Rejected legacy keyword arguments kept only so the
                SDK can raise a clear compatibility error.

        Returns:
            A :class:`RequestPreview` with ``.to_curl()`` and ``.to_httpx()``
            renderers.

        Raises:
            AlertOperationError: If ``domain_id`` is empty, a scenario-fired
                event has no ``scenario_id``, or the legacy
                ``contributing_objects`` keyword is passed.
            TypeError: If an unexpected keyword argument is passed.
        """
        _check_legacy_create_kwargs(legacy_kwargs)
        payload = self._build_nested_create_payload(
            domain_id=domain_id,
            actionable_entity=actionable_entity,
            scenario_fired_events=scenario_fired_events,
            score=score,
            recommended_queue_id=recommended_queue_id,
            alert_trigger_text=alert_trigger_text,
            alert_origin_code=alert_origin_code,
            alert_type_code=alert_type_code,
            generate_ids=generate_ids,
            alerting_event_id=alerting_event_id,
        )
        return build_preview(
            op_module=_create_alerting_events_op,
            client=self._alerts_api._client,
            body=payload,
            generate_ids=generate_ids,
        )

    def list(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        queue_id: str | None = None,
        status_id: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        assigned_user_id: str | None = None,
        checkout_user_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
    ) -> builtins.list[Alert]:
        """List alerts with optional score, queue, user, and entity filters.

        Args:
            start: Zero-based offset of the first alert.
            limit: Most alerts to return in this page.
            sort_by: Alerts API sort expression, ``<field>:ascending`` or
                ``<field>:descending``. Defaults to newest first.
            filter_: Raw Alerts API filter expression, AND-ed with the filters
                the other arguments build.
            queue_id: Only alerts in this queue (``queueId``).
            status_id: Only alerts with this status id (``alertStatusId``).
            min_score: Only alerts whose current score is at least this.
            max_score: Only alerts whose current score is at most this.
            assigned_user_id: Only alerts assigned to this user id.
            checkout_user_id: Only alerts checked out by this user id.
            actionable_entity_id: Only alerts on the entity with this id.
            actionable_entity_type: Only alerts on entities of this type.

        Returns:
            Bound alert wrappers matching the supplied filters.

        Raises:
            AlertOperationError: When the Alerts service rejects the request.
            DocumentOperationError: When Data Hub rejects the read of the listed
                alerts' documents.
        """
        alerts, _raw_page_len = self._list_page(
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
            queue_id=queue_id,
            status_id=status_id,
            min_score=min_score,
            max_score=max_score,
            assigned_user_id=assigned_user_id,
            checkout_user_id=checkout_user_id,
            actionable_entity_id=actionable_entity_id,
            actionable_entity_type=actionable_entity_type,
        )
        return alerts

    def _list_page(
        self,
        *,
        start: int,
        limit: int,
        sort_by: str,
        filter_: str | None,
        queue_id: str | None,
        status_id: str | None,
        min_score: int | None,
        max_score: int | None,
        assigned_user_id: str | None,
        checkout_user_id: str | None,
        actionable_entity_id: str | None,
        actionable_entity_type: str | None,
    ) -> tuple[builtins.list[Alert], int]:
        """List one page of alerts, returning the wrappers and raw page size.

        The second tuple element is the number of alert reps the server
        returned for this page *before* any client-side filtering (dropping
        rows with an ``UNSET`` id or a missing datahub document). Callers that
        page must base their continue/stop decision on this raw count, never on
        the filtered wrapper count, or a single dropped row on a full server
        page would end pagination early and silently truncate results.
        """
        combined_filter = _combine_filter(
            filter_,
            _build_alert_filter_clauses(
                queue_id=queue_id,
                status_id=status_id,
                min_score=min_score,
                max_score=max_score,
                assigned_user_id=assigned_user_id,
                checkout_user_id=checkout_user_id,
                actionable_entity_id=actionable_entity_id,
                actionable_entity_type=actionable_entity_type,
            ),
        )
        result = ensure_alerts_success(
            self._alerts_api.get_alerts(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=combined_filter if combined_filter is not None else UNSET,
            )
        )
        if result is None:
            return [], 0
        alert_reps = _parse_alert_collection(result)
        # Each alert's Data Hub document was read with its own GET, one
        # after another, so a page of 100 cost 101 round trips (about 13 s) and
        # ``list_all`` over a few thousand alerts ran for minutes. The documents
        # come from the documented by-id collection read in chunks of 100. It
        # returns the same payload and omits an id it lacks, which is dropped
        # and counted as the 404 of a single read was.
        snapshots = self._documents._snapshots_by_id("alerts", _listed_alert_ids(alert_reps))
        alerts, dropped = self._bind_listed_alerts(alert_reps, snapshots)
        _warn_dropped_alert_rows(dropped, len(alert_reps), start=start)
        return alerts, len(alert_reps)

    async def list_async(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        queue_id: str | None = None,
        status_id: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        assigned_user_id: str | None = None,
        checkout_user_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
    ) -> builtins.list[Alert]:
        """Asynchronously list alerts with optional filters.

        Args:
            start: Zero-based offset of the first alert.
            limit: Most alerts to return in this page.
            sort_by: Alerts API sort expression, ``<field>:ascending`` or
                ``<field>:descending``. Defaults to newest first.
            filter_: Raw Alerts API filter expression, AND-ed with the filters
                the other arguments build.
            queue_id: Only alerts in this queue (``queueId``).
            status_id: Only alerts with this status id (``alertStatusId``).
            min_score: Only alerts whose current score is at least this.
            max_score: Only alerts whose current score is at most this.
            assigned_user_id: Only alerts assigned to this user id.
            checkout_user_id: Only alerts checked out by this user id.
            actionable_entity_id: Only alerts on the entity with this id.
            actionable_entity_type: Only alerts on entities of this type.

        Returns:
            Bound alert wrappers matching the supplied filters.

        Raises:
            AlertOperationError: When the Alerts service rejects the request.
            DocumentOperationError: When Data Hub rejects the read of the listed
                alerts' documents.
        """
        alerts, _raw_page_len = await self._list_page_async(
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
            queue_id=queue_id,
            status_id=status_id,
            min_score=min_score,
            max_score=max_score,
            assigned_user_id=assigned_user_id,
            checkout_user_id=checkout_user_id,
            actionable_entity_id=actionable_entity_id,
            actionable_entity_type=actionable_entity_type,
        )
        return alerts

    async def _list_page_async(
        self,
        *,
        start: int,
        limit: int,
        sort_by: str,
        filter_: str | None,
        queue_id: str | None,
        status_id: str | None,
        min_score: int | None,
        max_score: int | None,
        assigned_user_id: str | None,
        checkout_user_id: str | None,
        actionable_entity_id: str | None,
        actionable_entity_type: str | None,
    ) -> tuple[builtins.list[Alert], int]:
        """Async twin of :meth:`_list_page`.

        Returns the bound wrappers and the raw (pre-filter) page size; see
        :meth:`_list_page` for why callers must page on the raw count.
        """
        combined_filter = _combine_filter(
            filter_,
            _build_alert_filter_clauses(
                queue_id=queue_id,
                status_id=status_id,
                min_score=min_score,
                max_score=max_score,
                assigned_user_id=assigned_user_id,
                checkout_user_id=checkout_user_id,
                actionable_entity_id=actionable_entity_id,
                actionable_entity_type=actionable_entity_type,
            ),
        )
        result = ensure_alerts_success(
            await self._alerts_api.get_alerts_async(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=combined_filter if combined_filter is not None else UNSET,
            )
        )
        if result is None:
            return [], 0
        alert_reps = _parse_alert_collection(result)
        # Each alert's Data Hub document was read with its own GET, one
        # after another, so a page of 100 cost 101 round trips (about 13 s) and
        # ``list_all`` over a few thousand alerts ran for minutes. The documents
        # come from the documented by-id collection read in chunks of 100. It
        # returns the same payload and omits an id it lacks, which is dropped
        # and counted as the 404 of a single read was.
        snapshots = await self._documents._snapshots_by_id_async(
            "alerts", _listed_alert_ids(alert_reps)
        )
        alerts, dropped = self._bind_listed_alerts(alert_reps, snapshots)
        _warn_dropped_alert_rows(dropped, len(alert_reps), start=start)
        return alerts, len(alert_reps)

    def list_preview(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        queue_id: str | None = None,
        status_id: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        assigned_user_id: str | None = None,
        checkout_user_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
    ) -> RequestPreview:
        """Preview the HTTP request :meth:`list` would fire, without sending it.

        Only the Alerts request is previewed; :meth:`list` follows it with a
        Data Hub read of the listed alerts' documents.

        Args:
            start: Zero-based offset of the first alert.
            limit: Most alerts to return in this page.
            sort_by: Alerts API sort expression, ``<field>:ascending`` or
                ``<field>:descending``. Defaults to newest first.
            filter_: Raw Alerts API filter expression, AND-ed with the filters
                the other arguments build.
            queue_id: Only alerts in this queue (``queueId``).
            status_id: Only alerts with this status id (``alertStatusId``).
            min_score: Only alerts whose current score is at least this.
            max_score: Only alerts whose current score is at most this.
            assigned_user_id: Only alerts assigned to this user id.
            checkout_user_id: Only alerts checked out by this user id.
            actionable_entity_id: Only alerts on the entity with this id.
            actionable_entity_type: Only alerts on entities of this type.

        Returns:
            A :class:`RequestPreview` with ``.to_curl()`` and ``.to_httpx()``
            renderers.
        """
        combined_filter = _combine_filter(
            filter_,
            _build_alert_filter_clauses(
                queue_id=queue_id,
                status_id=status_id,
                min_score=min_score,
                max_score=max_score,
                assigned_user_id=assigned_user_id,
                checkout_user_id=checkout_user_id,
                actionable_entity_id=actionable_entity_id,
                actionable_entity_type=actionable_entity_type,
            ),
        )
        return build_preview(
            op_module=_get_alerts_op,
            client=self._alerts_api._client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=combined_filter if combined_filter is not None else UNSET,
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        queue_id: str | None = None,
        status_id: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        assigned_user_id: str | None = None,
        checkout_user_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
    ) -> builtins.list[Alert]:
        """List all matching alerts by paging until the service is exhausted.

        Args:
            batch_size: Page size used for repeated list requests.
            sort_by: Alerts API sort expression.
            filter_: Optional raw Alerts API filter expression.
            queue_id: Optional queue id filter.
            status_id: Optional status id filter.
            min_score: Optional inclusive minimum score.
            max_score: Optional inclusive maximum score.
            assigned_user_id: Optional assigned-user filter.
            checkout_user_id: Optional checkout-user filter.
            actionable_entity_id: Optional actionable-entity id filter.
            actionable_entity_type: Optional actionable-entity type filter.

        Returns:
            All matching alerts accumulated across result pages.

        Raises:
            AlertOperationError: If ``batch_size`` is not greater than 0 or the
                Alerts service rejects a page.
        """
        if batch_size <= 0:
            raise AlertOperationError("batch_size must be greater than 0")

        def fetch_page(start: int, limit: int) -> Page[Alert]:
            batch, raw_page_len = self._list_page(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                queue_id=queue_id,
                status_id=status_id,
                min_score=min_score,
                max_score=max_score,
                assigned_user_id=assigned_user_id,
                checkout_user_id=checkout_user_id,
                actionable_entity_id=actionable_entity_id,
                actionable_entity_type=actionable_entity_type,
            )
            # Advance on the RAW server page length, not the filtered
            # wrapper count. A row dropped for an UNSET id or a missing datahub
            # document shrinks ``batch`` below the page size even on a full
            # server page; advancing by the short count would re-read rows and
            # stopping on it would truncate. The Alerts API reports no total,
            # so a short raw page is the only exhaustion signal.
            return Page(items=batch, total=None, consumed=raw_page_len)

        # This loop carried its own page cap and repeat guard,
        # and both ended in a WARNING and a truncated list. The shared paginator
        # owns that policy and raises IncompleteListingError instead.
        return list(
            paginate(
                fetch_page,
                page_size=batch_size,
                id_of=_alert_page_identity,
                label="Alert",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        queue_id: str | None = None,
        status_id: str | None = None,
        min_score: int | None = None,
        max_score: int | None = None,
        assigned_user_id: str | None = None,
        checkout_user_id: str | None = None,
        actionable_entity_id: str | None = None,
        actionable_entity_type: str | None = None,
    ) -> builtins.list[Alert]:
        """Asynchronously list all matching alerts, paging exhaustively.

        Args:
            batch_size: Page size used for repeated list requests.
            sort_by: Alerts API sort expression.
            filter_: Optional raw Alerts API filter expression.
            queue_id: Optional queue id filter.
            status_id: Optional status id filter.
            min_score: Optional inclusive minimum score.
            max_score: Optional inclusive maximum score.
            assigned_user_id: Optional assigned-user filter.
            checkout_user_id: Optional checkout-user filter.
            actionable_entity_id: Optional actionable-entity id filter.
            actionable_entity_type: Optional actionable-entity type filter.

        Returns:
            All matching alerts accumulated across result pages.

        Raises:
            AlertOperationError: If ``batch_size`` is not greater than 0 or the
                Alerts service rejects a page.
        """
        if batch_size <= 0:
            raise AlertOperationError("batch_size must be greater than 0")

        async def fetch_page(start: int, limit: int) -> Page[Alert]:
            batch, raw_page_len = await self._list_page_async(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                queue_id=queue_id,
                status_id=status_id,
                min_score=min_score,
                max_score=max_score,
                assigned_user_id=assigned_user_id,
                checkout_user_id=checkout_user_id,
                actionable_entity_id=actionable_entity_id,
                actionable_entity_type=actionable_entity_type,
            )
            # Advance on the RAW server page length, not the filtered
            # wrapper count. A row dropped for an UNSET id or a missing datahub
            # document shrinks ``batch`` below the page size even on a full
            # server page; advancing by the short count would re-read rows and
            # stopping on it would truncate. The Alerts API reports no total,
            # so a short raw page is the only exhaustion signal.
            return Page(items=batch, total=None, consumed=raw_page_len)

        # This loop carried its own page cap and repeat guard,
        # and both ended in a WARNING and a truncated list. The shared paginator
        # owns that policy and raises IncompleteListingError instead.
        return [
            alert
            async for alert in paginate_async(
                fetch_page,
                page_size=batch_size,
                id_of=_alert_page_identity,
                label="Alert",
            )
        ]

    def _bind_listed_alerts(
        self,
        alert_reps: Sequence[object],
        snapshots: Mapping[str, EnrichedDocument],
    ) -> tuple[builtins.list[Alert], int]:
        """Bind each listed alert to its document, in page order.

        Returns the bound alerts and the number of rows dropped for a missing
        alert id or a document the Data Hub did not return.
        """
        alerts: builtins.list[Alert] = []
        bound: set[str] = set()
        dropped = 0
        for alert_rep in alert_reps:
            alert_id = getattr(alert_rep, "alert_id", UNSET)
            document = snapshots.get(alert_id) if isinstance(alert_id, str) else None
            if document is None:
                dropped += 1
                continue
            if alert_id in bound:
                # A page that repeats an alert gets a handle per row; they must
                # not share one mutable snapshot.
                document = copy.deepcopy(document)
            bound.add(cast(str, alert_id))
            # One builder for every handle. The copy that stood here read
            # seven private attributes of the collection and left out the
            # workflows namespace, so ``Alert.current_tasks()`` always raised.
            alerts.append(
                self._documents._bind_document(
                    "alerts",
                    document,
                    fallback_id=cast(str, alert_id),
                    factory=partial(
                        Alert,
                        alerts_api=self._alerts_api,
                        alert_rep=cast(AlertRep, alert_rep),
                    ),
                )
            )
        return alerts, dropped

    def _build_bound_alert(
        self,
        *,
        alert_id: str,
        alert_rep: AlertRep | None,
    ) -> Alert | None:
        document = ensure_datahub_success(
            self._datahub_api.get_document(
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
        return self._documents._bind_document(
            "alerts",
            cast(EnrichedDocument, document),
            fallback_id=alert_id,
            factory=partial(
                Alert,
                alerts_api=self._alerts_api,
                alert_rep=alert_rep,
            ),
        )

    async def _build_bound_alert_async(
        self,
        *,
        alert_id: str,
        alert_rep: AlertRep | None,
    ) -> Alert | None:
        document = ensure_datahub_success(
            await self._datahub_api.get_document_async(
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
        return self._documents._bind_document(
            "alerts",
            cast(EnrichedDocument, document),
            fallback_id=alert_id,
            factory=partial(
                Alert,
                alerts_api=self._alerts_api,
                alert_rep=alert_rep,
            ),
        )

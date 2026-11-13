# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The scenario-fired-event handle and the manager that lists it.

:class:`ScenarioFiredEvent` refreshes itself, reads its contributing and
replicated objects and its details, and rates its productivity, checking the
parent alert out and back in around that write.
:class:`ScenarioFiredEventsManager`, reached as
``alert.scenario_fired_events``, lists and finds the events of one alert.
"""

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Final, cast

from .._generated.alerts.models.action_request import ActionRequest
from .._generated.alerts.models.extended_scenario_fired_event_rep import (
    ExtendedScenarioFiredEventRep,
)
from .._generated.alerts.models.scenario_fired_event_disposition_collection_rep import (
    ScenarioFiredEventDispositionCollectionRep,
)
from .._generated.alerts.models.scenario_fired_event_disposition_rep import (
    ScenarioFiredEventDispositionRep,
)
from .._generated.alerts.models.scenario_fired_event_flat_rep import ScenarioFiredEventFlatRep
from .._generated.alerts.types import UNSET
from .._service_utils import (
    Page,
    collection_items,
    paginate,
    paginate_async,
    server_count,
)
from .._typing import JsonObject
from ..api import AlertsAPI, DatahubAPI
from ..documents import Document, DocumentCollection
from ..errors import (
    AlertNotCheckedOutError,
    AlertNotFoundError,
    AlertOperationError,
    ensure_alerts_success,
)
from ..handles import (
    RawBackedHandle,
    raw_get,
    raw_int,
    raw_str,
)
from ..reference_lists.service import ReferenceListsService
from ._records import (
    ProductivityRatingOption,
    ScenarioFiredEventDetail,
    _as_extended_scenario_fired_event,
    _normalize_sfe_value,
)

if TYPE_CHECKING:
    from ._alert import Alert

logger = logging.getLogger(__name__)


_EXTENDED_SFE_ACCEPT_ITEM: Final = (
    "application/vnd.sas.investigation.triage.scenario.fired.event.extended+json"
)


class ScenarioFiredEvent(RawBackedHandle):
    """Bound scenario-fired event attached to an alert.

    Args:
        alerts_api: Generated Alerts API namespace used for follow-up calls.
        documents: Bound document collection used for hydration helpers.
        alert_id: Parent alert identifier when the event is already attached to an alert.
        domain_id: Optional domain identifier used for productivity metadata lookups.
        snapshot: Raw scenario-fired-event payload.
    """

    _raw_attr = "_raw"

    def __init__(
        self,
        *,
        alerts_api: AlertsAPI,
        documents: DocumentCollection,
        alert_id: str | None,
        alerting_event_id: str | None = None,
        domain_id: str | None = None,
        snapshot: ExtendedScenarioFiredEventRep,
    ) -> None:
        """Bind a scenario-fired-event snapshot for follow-up calls.

        Args:
            alerts_api: Generated Alerts API namespace used for follow-up calls.
            documents: Bound document collection used for hydration helpers.
            alert_id: Parent alert identifier when the event is already attached
                to an alert.
            alerting_event_id: Identifier of the alerting event the snapshot came
                from, when known.
            domain_id: Optional domain identifier used for productivity metadata
                lookups.
            snapshot: Raw scenario-fired-event payload.
        """
        object.__setattr__(self, "_alerts_api", alerts_api)
        object.__setattr__(self, "_documents", documents)
        object.__setattr__(self, "_alert_id", alert_id)
        object.__setattr__(self, "_alerting_event_id", alerting_event_id)
        object.__setattr__(self, "_domain_id", domain_id)
        object.__setattr__(self, "_raw", snapshot)

    def __repr__(self) -> str:
        """Return a concise representation keyed on id, scenario, and entity."""
        return (
            "ScenarioFiredEvent("
            f"id={self.id!r}, "
            f"scenario_name={self.scenario_name!r}, "
            f"entity_label={self.scenario_fired_entity_label!r})"
        )

    @property
    def id(self) -> str | None:
        """The scenario-fired event's unique identifier."""
        return raw_str(self.raw, "scenario_fired_event_id", "scenarioFiredEventId")

    @property
    def scenario_id(self) -> str | None:
        """The identifier of the scenario that fired this event."""
        return raw_str(self.raw, "scenario_id", "scenarioId")

    @property
    def scenario_name(self) -> str | None:
        """The display name of the scenario that fired this event."""
        return raw_str(self.raw, "scenario_name", "scenarioName")

    @property
    def scenario_fired_entity_type(self) -> str | None:
        """The entity type of the object the scenario fired against."""
        return raw_str(self.raw, "scenario_fired_entity_type", "scenarioFiredEntityType")

    @property
    def scenario_fired_entity_id(self) -> str | None:
        """The document id of the object the scenario fired against."""
        return raw_str(self.raw, "scenario_fired_entity_id", "scenarioFiredEntityId")

    @property
    def scenario_fired_entity_label(self) -> str | None:
        """The human-readable label of the object the scenario fired against."""
        return raw_str(self.raw, "scenario_fired_entity_label", "scenarioFiredEntityLabel")

    @property
    def score(self) -> int | None:
        """The score the scenario assigned when it fired."""
        return raw_int(self.raw, "score")

    @property
    def display_flag(self) -> bool:
        """Whether VI displays this event in the analyst UI."""
        value = raw_get(self.raw, "display_flag", "displayFlag")
        return bool(value) if value is not None else True

    @property
    def value_type(self) -> str | None:
        """The declared type (TEXT, NUMERIC, BOOLEAN, TIMESTAMP) of the event value."""
        return raw_str(self.raw, "value_type", "valueType")

    @property
    def value(self) -> object | None:
        """The scenario-fired event's value, normalized to a native Python type."""
        return cast(object | None, _normalize_sfe_value(self.raw))

    @property
    def current_disposition_resolution_code(self) -> str | None:
        """The resolution code of the event's current disposition, if dispositioned."""
        return raw_str(
            self.raw,
            "current_disposition_resolution_code",
            "currentDispositionResolutionCode",
        )

    @property
    def current_disposition_resolution_label(self) -> str | None:
        """The human-readable label of the event's current disposition resolution."""
        return raw_str(
            self.raw,
            "current_disposition_resolution_label",
            "currentDispositionResolutionLabel",
        )

    @property
    def current_disposition_comment(self) -> str | None:
        """The analyst comment recorded with the event's current disposition."""
        return raw_str(
            self.raw,
            "current_disposition_comment",
            "currentDispositionComment",
        )

    @property
    def current_reason_code(self) -> str | None:
        """The reason code recorded with the event's current disposition."""
        return raw_str(self.raw, "reason_code", "reasonCode")

    @property
    def current_reason_label(self) -> str | None:
        """The human-readable label of the event's current disposition reason."""
        return raw_str(self.raw, "reason_label", "reasonLabel")

    @property
    def current_productive_user_id(self) -> str | None:
        """The id of the user who last set this event's productivity outcome."""
        return raw_str(self.raw, "current_productive_user_id", "currentProductiveUserId")

    @property
    def current_productive_user_name(self) -> str | None:
        """The name of the user who last set this event's productivity outcome."""
        return raw_str(self.raw, "current_productive_user_name", "currentProductiveUserName")

    @property
    def current_productive_time_stamp(self) -> str | None:
        """The timestamp at which this event's productivity outcome was last set."""
        return raw_str(self.raw, "current_productive_time_stamp", "currentProductiveTimeStamp")

    @property
    def productivity_rating(self) -> str | None:
        """The event's productivity outcome (alias of the current resolution code)."""
        return self.current_disposition_resolution_code

    @property
    def productivity_rating_label(self) -> str | None:
        """The human-readable label of the event's productivity outcome."""
        return self.current_disposition_resolution_label

    @property
    def productivity_comment(self) -> str | None:
        """The analyst comment recorded with the event's productivity outcome."""
        return self.current_disposition_comment

    @property
    def productivity_reason_code(self) -> str | None:
        """The reason code recorded with the event's productivity outcome."""
        return self.current_reason_code

    @property
    def productivity_reason_label(self) -> str | None:
        """The human-readable label of the event's productivity reason."""
        return self.current_reason_label

    async def refresh_async(self) -> ScenarioFiredEvent:
        """Asynchronously reload this scenario-fired event from its parent alert.

        Returns:
            This event, with its snapshot replaced.

        Raises:
            AlertOperationError: If the event has no id or is not attached to an
                alert, or the Alerts service rejects a read;
                ``AlertNotFoundError`` when the alert's listing does not
                contain the event.
        """
        # These raised DocumentRuntimeError, the parent of the alert
        # errors, so ``except AlertOperationError`` around a refresh on a
        # detached event missed what the sibling methods raise for the same
        # condition.
        if self.id is None:
            raise AlertOperationError("ScenarioFiredEvent has no id")
        alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
        if not alert_id:
            raise AlertOperationError(
                "ScenarioFiredEvent is not yet attached to an alert and cannot be refreshed"
            )
        alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
        alerting_event_id = cast(
            str | None,
            object.__getattribute__(self, "_alerting_event_id"),
        )
        if not alerting_event_id:
            alert = ensure_alerts_success(
                await alerts_api.get_alert_async(alert_id=alert_id),
                missing_is_none=True,
            )
            if alert is not None:
                alerting_event_id = raw_str(
                    alert, "current_alerting_event_id", "currentAlertingEventId"
                )
        if alerting_event_id:
            alerting_event = ensure_alerts_success(
                await alerts_api.get_alerting_event_async(
                    event_id=alerting_event_id,
                    include_scenario_fired_event_labels=True,
                ),
                missing_is_none=True,
            )
            if alerting_event is not None:
                items = getattr(alerting_event, "scenario_fired_events", UNSET)
                if items is not UNSET:
                    for item in cast(list[Any], items):
                        candidate = _as_extended_scenario_fired_event(item, alert_id=alert_id)
                        if candidate.scenario_fired_event_id == self.id:
                            object.__setattr__(self, "_raw", candidate)
                            object.__setattr__(self, "_alerting_event_id", alerting_event_id)
                            return self

        # One page of 500 was read, so a server that clamps the page, or
        # an alert with more events, reported an existing event as missing, and
        # a rating that had already landed ended in "not found".

        async def fetch_page(start: int, limit: int) -> Page[ExtendedScenarioFiredEventRep]:
            return _extended_sfe_page(
                ensure_alerts_success(
                    await alerts_api.get_extended_scenario_fired_events_async(
                        alert_id=alert_id,
                        start=start,
                        limit=limit,
                        accept_item=_EXTENDED_SFE_ACCEPT_ITEM,
                    )
                )
            )

        async for item in paginate_async(
            fetch_page,
            page_size=_SFE_LOOKUP_PAGE_SIZE,
            id_of=_extended_sfe_id,
            label="Scenario-fired event listing",
        ):
            if _extended_sfe_id(item) == self.id:
                object.__setattr__(self, "_raw", item)
                return self
        raise _scenario_fired_event_not_found(self.id)

    def refresh(self) -> ScenarioFiredEvent:
        """Reload this scenario-fired event from its parent alert.

        Returns:
            This event, with its snapshot replaced.

        Raises:
            AlertOperationError: If the event has no id or is not attached to an
                alert, or the Alerts service rejects a read;
                ``AlertNotFoundError`` when the alert's listing does not
                contain the event.
        """
        # These raised DocumentRuntimeError, the parent of the alert
        # errors, so ``except AlertOperationError`` around a refresh on a
        # detached event missed what the sibling methods raise for the same
        # condition.
        if self.id is None:
            raise AlertOperationError("ScenarioFiredEvent has no id")
        alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
        if not alert_id:
            raise AlertOperationError(
                "ScenarioFiredEvent is not yet attached to an alert and cannot be refreshed"
            )
        alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
        alerting_event_id = cast(
            str | None,
            object.__getattribute__(self, "_alerting_event_id"),
        )
        if not alerting_event_id:
            alert = ensure_alerts_success(
                alerts_api.get_alert(alert_id=alert_id),
                missing_is_none=True,
            )
            if alert is not None:
                alerting_event_id = raw_str(
                    alert, "current_alerting_event_id", "currentAlertingEventId"
                )
        if alerting_event_id:
            alerting_event = ensure_alerts_success(
                alerts_api.get_alerting_event(
                    event_id=alerting_event_id,
                    include_scenario_fired_event_labels=True,
                ),
                missing_is_none=True,
            )
            if alerting_event is not None:
                items = getattr(alerting_event, "scenario_fired_events", UNSET)
                if items is not UNSET:
                    for item in cast(list[Any], items):
                        candidate = _as_extended_scenario_fired_event(item, alert_id=alert_id)
                        if candidate.scenario_fired_event_id == self.id:
                            object.__setattr__(self, "_raw", candidate)
                            object.__setattr__(self, "_alerting_event_id", alerting_event_id)
                            return self

        # One page of 500 was read, so a server that clamps the page, or
        # an alert with more events, reported an existing event as missing, and
        # a rating that had already landed ended in "not found".

        def fetch_page(start: int, limit: int) -> Page[ExtendedScenarioFiredEventRep]:
            return _extended_sfe_page(
                ensure_alerts_success(
                    alerts_api.get_extended_scenario_fired_events(
                        alert_id=alert_id,
                        start=start,
                        limit=limit,
                        accept_item=_EXTENDED_SFE_ACCEPT_ITEM,
                    )
                )
            )

        for item in paginate(
            fetch_page,
            page_size=_SFE_LOOKUP_PAGE_SIZE,
            id_of=_extended_sfe_id,
            label="Scenario-fired event listing",
        ):
            if _extended_sfe_id(item) == self.id:
                object.__setattr__(self, "_raw", item)
                return self
        raise _scenario_fired_event_not_found(self.id)

    def _ensure_parent_alert_checked_out(self) -> bool:
        alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
        if not alert_id:
            return False
        alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
        alert = ensure_alerts_success(
            alerts_api.get_alert(alert_id=alert_id),
            missing_is_none=True,
        )
        if alert is None:
            return False
        if self._held_elsewhere(alert, alert_id):
            return False
        ensure_alerts_success(
            alerts_api.create_perform_action(
                alert_id=alert_id,
                action_type="CHECKOUT",
                body=ActionRequest(
                    alert_id=alert_id,
                    action_type=cast(Any, "CHECKOUT"),
                ),
            )
        )
        return True

    async def _ensure_parent_alert_checked_out_async(self) -> bool:
        alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
        if not alert_id:
            return False
        alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
        alert = ensure_alerts_success(
            await alerts_api.get_alert_async(alert_id=alert_id),
            missing_is_none=True,
        )
        if alert is None:
            return False
        if self._held_elsewhere(alert, alert_id):
            return False
        ensure_alerts_success(
            await alerts_api.create_perform_action_async(
                alert_id=alert_id,
                action_type="CHECKOUT",
                body=ActionRequest(
                    alert_id=alert_id,
                    action_type=cast(Any, "CHECKOUT"),
                ),
            )
        )
        return True

    def _held_elsewhere(self, alert: Any, alert_id: str) -> bool:
        """Return whether the parent alert is already checked out, refusing a foreign holder.

        Raises:
            AlertNotCheckedOutError: When the client knows the current user and
                someone else holds the checkout.
        """
        holder = raw_str(alert, "checkout_user_id", "checkoutUserId")
        if not holder:
            return False
        # "checked out by someone" was read as "checked out to me", so
        # a rating on an alert another analyst holds skipped the checkout and
        # was posted anyway; the service's refusal reached the caller untyped
        # and without the holder's name. When the client knows the current
        # user, a foreign holder stops the write here; otherwise the service
        # still decides and its refusal is an ``AlertConflictError``.
        documents = cast(DocumentCollection, object.__getattribute__(self, "_documents"))
        current_user = cast(str | None, getattr(documents, "_current_username", None))
        if current_user is not None and holder.casefold() != current_user.casefold():
            raise AlertNotCheckedOutError(
                f"Alert {alert_id} is checked out to {holder!r}, not to "
                f"{current_user!r}; the productivity rating was not sent",
                checkout_user_id=holder,
            )
        return True

    def _release_parent_alert_checkout(self) -> None:
        alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
        if not alert_id:
            return
        alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
        ensure_alerts_success(
            alerts_api.create_perform_action(
                alert_id=alert_id,
                action_type="CHECKIN",
                body=ActionRequest(
                    alert_id=alert_id,
                    action_type=cast(Any, "CHECKIN"),
                ),
            )
        )

    async def _release_parent_alert_checkout_async(self) -> None:
        alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
        if not alert_id:
            return
        alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
        ensure_alerts_success(
            await alerts_api.create_perform_action_async(
                alert_id=alert_id,
                action_type="CHECKIN",
                body=ActionRequest(
                    alert_id=alert_id,
                    action_type=cast(Any, "CHECKIN"),
                ),
            )
        )

    def get_contributing_objects(self, *, limit: int = 50) -> builtins.list[Document]:
        """Resolve contributing objects to bound documents.

        Args:
            limit: Maximum number of contributing objects to request from the
                alerts service.

        Returns:
            Bound documents for contributing objects that can be hydrated.

        Raises:
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        # The alert service answers 404 ("Unable to retrieve contributing object
        # documents") for events that exist but have nothing to contribute
        # (live-verified); that is an empty result, not a missing event.
        result = ensure_alerts_success(
            cast(Any, object.__getattribute__(self, "_alerts_api")).get_contributing_objects(
                sfe_id=event_id,
                limit=limit,
            ),
            missing_is_none=True,
        )
        if result is None:
            return []
        documents = cast(DocumentCollection, object.__getattribute__(self, "_documents"))
        return _bind_enriched_documents(documents, result)

    def _require_id(self) -> str:
        event_id = self.id
        if event_id is None:
            raise AlertOperationError("ScenarioFiredEvent has no id")
        return event_id

    async def get_contributing_objects_async(self, *, limit: int = 50) -> builtins.list[Document]:
        """Asynchronously resolve contributing objects to bound documents.

        Args:
            limit: Maximum number of contributing objects to request from the
                alerts service.

        Returns:
            Bound documents for contributing objects that can be hydrated.

        Raises:
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        result = ensure_alerts_success(
            await cast(
                Any, object.__getattribute__(self, "_alerts_api")
            ).get_contributing_objects_async(
                sfe_id=event_id,
                limit=limit,
            ),
            missing_is_none=True,
        )
        if result is None:
            return []
        documents = cast(DocumentCollection, object.__getattribute__(self, "_documents"))
        return await _bind_enriched_documents_async(documents, result)

    def get_replicated_objects(self, *, limit: int = 50) -> builtins.list[Document]:
        """Resolve the objects replicated into the alert for this event to bound documents.

        Args:
            limit: Maximum number of replicated objects to request from the
                alerts service.

        Returns:
            Bound documents for replicated objects that can be hydrated.

        Raises:
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        result = ensure_alerts_success(
            cast(Any, object.__getattribute__(self, "_alerts_api")).get_replicated_objects(
                sfe_id=event_id,
                limit=limit,
            )
        )
        documents = cast(DocumentCollection, object.__getattribute__(self, "_documents"))
        return _bind_enriched_documents(documents, result)

    async def get_replicated_objects_async(self, *, limit: int = 50) -> builtins.list[Document]:
        """Asynchronously resolve the objects replicated into the alert for this event.

        Args:
            limit: Maximum number of replicated objects to request from the
                alerts service.

        Returns:
            Bound documents for replicated objects that can be hydrated.

        Raises:
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        result = ensure_alerts_success(
            await cast(
                Any, object.__getattribute__(self, "_alerts_api")
            ).get_replicated_objects_async(
                sfe_id=event_id,
                limit=limit,
            )
        )
        documents = cast(DocumentCollection, object.__getattribute__(self, "_documents"))
        return await _bind_enriched_documents_async(documents, result)

    def details(self, *, include_labels: bool = False) -> ScenarioFiredEventDetail:
        """Fetch the full detail record of this event from the by-id endpoint.

        The result is a separate read-only record; the alert-scoped snapshot
        this wrapper holds is left untouched (use :meth:`refresh` for that).

        Args:
            include_labels: Whether to ask the service to resolve display labels.

        Returns:
            The event's detail record.

        Raises:
            AlertNotFoundError: If the event does not exist.
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        result = ensure_alerts_success(
            cast(
                Any, object.__getattribute__(self, "_alerts_api")
            ).get_extended_scenario_fired_event(
                sfe_id=event_id,
                include_scenario_fired_event_labels=include_labels,
            )
        )
        if result is None:
            raise AlertOperationError(
                f"Alerts service returned no detail for scenario-fired event {event_id}"
            )
        return ScenarioFiredEventDetail(cast(ScenarioFiredEventFlatRep, result))

    async def details_async(self, *, include_labels: bool = False) -> ScenarioFiredEventDetail:
        """Asynchronously fetch the full detail record of this event.

        Args:
            include_labels: Whether to ask the service to resolve display labels.

        Returns:
            The event's detail record.

        Raises:
            AlertNotFoundError: If the event does not exist.
            AlertOperationError: If the event has no id or the Alerts service
                rejects the request.
        """
        event_id = self._require_id()
        result = ensure_alerts_success(
            await cast(
                Any, object.__getattribute__(self, "_alerts_api")
            ).get_extended_scenario_fired_event_async(
                sfe_id=event_id,
                include_scenario_fired_event_labels=include_labels,
            )
        )
        if result is None:
            raise AlertOperationError(
                f"Alerts service returned no detail for scenario-fired event {event_id}"
            )
        return ScenarioFiredEventDetail(cast(ScenarioFiredEventFlatRep, result))

    def rate_productivity(
        self,
        *,
        resolution_code: str,
        reason_code: str | None = None,
        comment: str | None = None,
        alert_disposition_id: str | None = None,
    ) -> ScenarioFiredEvent:
        """Record a productivity/disposition outcome for this event.

        Args:
            resolution_code: Resolution code required by the alerting workflow.
            reason_code: Optional reason code paired with the resolution.
            comment: Optional analyst comment stored with the rating.
            alert_disposition_id: Optional disposition identifier when the
                endpoint requires it.

        Returns:
            The updated bound scenario-fired event.

        Raises:
            AlertOperationError: If the event has no id, or the Alerts service
                rejects the checkout, the rating or the check-in;
                ``AlertNotCheckedOutError`` when another user holds the parent
                alert's checkout (nothing is sent); ``AlertConflictError`` when
                the service refuses the write for the alert's state;
                ``AlertNotFoundError`` when the refresh that follows the rating
                does not find the event.
        """
        # See refresh(); the same typed error as the sibling methods.
        event_id = self._require_id()
        parent_alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
        body = _rating_body(
            event_id,
            resolution_code=resolution_code,
            reason_code=reason_code,
            comment=comment,
            alert_disposition_id=alert_disposition_id,
        )
        alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
        checked_out_here = self._ensure_parent_alert_checked_out()
        disposition_error: Exception | None = None
        try:
            ensure_alerts_success(alerts_api.create_scenario_fired_event_dispositions(body=body))
        except Exception as exc:
            disposition_error = exc
            raise
        finally:
            if checked_out_here:
                try:
                    self._release_parent_alert_checkout()
                except Exception as release_error:
                    if disposition_error is None:
                        raise
                    # Rule 6: a cleanup failure must be logged even when the
                    # original disposition error is the one re-raised — otherwise
                    # the alert is left checked out with no trace.
                    # The warning did not say which alert, so an operator
                    # reading the log could not go and check it back in. The
                    # error's type is logged, not its text, which can echo a body.
                    logger.warning(
                        "Failed to release the checkout of parent alert %s after a "
                        "disposition error (%s); the alert may remain checked out.",
                        parent_alert_id,
                        type(release_error).__name__,
                    )
        return self.refresh()

    async def rate_productivity_async(
        self,
        *,
        resolution_code: str,
        reason_code: str | None = None,
        comment: str | None = None,
        alert_disposition_id: str | None = None,
    ) -> ScenarioFiredEvent:
        """Asynchronously record a productivity/disposition outcome for this event.

        Checks the parent alert out and back in around the rating, as
        :meth:`rate_productivity` does.

        Args:
            resolution_code: Resolution code required by the alerting workflow.
            reason_code: Optional reason code paired with the resolution.
            comment: Optional analyst comment stored with the rating.
            alert_disposition_id: Optional disposition identifier when the
                endpoint requires it.

        Returns:
            The updated bound scenario-fired event.

        Raises:
            AlertOperationError: If the event has no id, or the Alerts service
                rejects the checkout, the rating or the check-in;
                ``AlertNotCheckedOutError`` when another user holds the parent
                alert's checkout (nothing is sent); ``AlertConflictError`` when
                the service refuses the write for the alert's state;
                ``AlertNotFoundError`` when the refresh that follows the rating
                does not find the event.
        """
        # See refresh(); the same typed error as the sibling methods.
        event_id = self._require_id()
        parent_alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
        body = _rating_body(
            event_id,
            resolution_code=resolution_code,
            reason_code=reason_code,
            comment=comment,
            alert_disposition_id=alert_disposition_id,
        )
        alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
        checked_out_here = await self._ensure_parent_alert_checked_out_async()
        disposition_error: Exception | None = None
        try:
            ensure_alerts_success(
                await alerts_api.create_scenario_fired_event_dispositions_async(body=body)
            )
        except Exception as exc:
            disposition_error = exc
            raise
        finally:
            if checked_out_here:
                try:
                    await self._release_parent_alert_checkout_async()
                except Exception as release_error:
                    if disposition_error is None:
                        raise
                    # Rule 6: see rate_productivity.
                    logger.warning(
                        "Failed to release the checkout of parent alert %s after a "
                        "disposition error (%s); the alert may remain checked out.",
                        parent_alert_id,
                        type(release_error).__name__,
                    )
        return await self.refresh_async()

    def productivity_options(self) -> builtins.list[ProductivityRatingOption]:
        """Return the productivity rating choices exposed by VI for this event.

        Returns:
            The productive, unproductive and indeterminate options, with the
            domain's reason-code settings when the domain can be read.

        Raises:
            AlertOperationError: If the Alerts service rejects the domain read.
            DocumentOperationError: If reading the parent alert's document to
                find its domain fails.
        """
        documents = cast(DocumentCollection, object.__getattribute__(self, "_documents"))
        domain_id = cast(str | None, object.__getattribute__(self, "_domain_id"))
        if not domain_id:
            alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
            if alert_id:
                alert = documents.get(entity_type_name="alerts", document_id=alert_id)
                domain_id = _alert_domain_id(alert) or domain_id
        domain = None
        if isinstance(domain_id, str) and domain_id:
            alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
            domain = ensure_alerts_success(
                alerts_api.get_domain(domain_id=domain_id),
                missing_is_none=True,
            )
        return _productivity_rating_options(domain, documents)

    async def productivity_options_async(self) -> builtins.list[ProductivityRatingOption]:
        """Asynchronously return the productivity rating choices VI exposes for this event.

        Returns:
            The productive, unproductive and indeterminate options, with the
            domain's reason-code settings when the domain can be read. Use
            ``reasons_async()`` on an option to read its reason codes.

        Raises:
            AlertOperationError: If the Alerts service rejects the domain read.
            DocumentOperationError: If reading the parent alert's document to
                find its domain fails.
        """
        documents = cast(DocumentCollection, object.__getattribute__(self, "_documents"))
        domain_id = cast(str | None, object.__getattribute__(self, "_domain_id"))
        if not domain_id:
            alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
            if alert_id:
                alert = await documents.get_async(entity_type_name="alerts", document_id=alert_id)
                domain_id = _alert_domain_id(alert) or domain_id
        domain = None
        if isinstance(domain_id, str) and domain_id:
            alerts_api = cast(AlertsAPI, object.__getattribute__(self, "_alerts_api"))
            domain = ensure_alerts_success(
                await alerts_api.get_domain_async(domain_id=domain_id),
                missing_is_none=True,
            )
        return _productivity_rating_options(domain, documents)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the scenario-fired event."""
        return {
            "id": self.id,
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "scenario_fired_entity_type": self.scenario_fired_entity_type,
            "scenario_fired_entity_id": self.scenario_fired_entity_id,
            "scenario_fired_entity_label": self.scenario_fired_entity_label,
            "score": self.score,
            "value": cast(Any, self.value),
            "value_type": self.value_type,
            "current_disposition_resolution_code": self.current_disposition_resolution_code,
            "current_disposition_resolution_label": self.current_disposition_resolution_label,
            "current_disposition_comment": self.current_disposition_comment,
            "current_reason_code": self.current_reason_code,
            "current_reason_label": self.current_reason_label,
            "current_productive_user_id": self.current_productive_user_id,
            "current_productive_user_name": self.current_productive_user_name,
            "current_productive_time_stamp": self.current_productive_time_stamp,
            "productivity_rating": self.productivity_rating,
            "productivity_rating_label": self.productivity_rating_label,
            "productivity_comment": self.productivity_comment,
            "productivity_reason_code": self.productivity_reason_code,
            "productivity_reason_label": self.productivity_reason_label,
        }


class ScenarioFiredEventsManager:
    """Collection helper for scenario-fired events on one alert.

    Args:
        alert: Bound parent alert.
        alerts_api: Generated Alerts API namespace used for follow-up calls.
        documents: Bound document collection used for hydration helpers.
    """

    def __init__(
        self,
        *,
        alert: Alert,
        alerts_api: AlertsAPI,
        documents: DocumentCollection,
    ) -> None:
        """Bind the manager to its parent alert and API namespaces.

        Args:
            alert: Bound parent alert.
            alerts_api: Generated Alerts API namespace used for follow-up calls.
            documents: Bound document collection used for hydration helpers.
        """
        self._alert = alert
        self._alerts_api = alerts_api
        self._documents = documents

    def __repr__(self) -> str:
        """Return a concise representation naming the parent alert."""
        return (
            "ScenarioFiredEventsManager("
            f"alert_id={self._alert.document_id!r}, "
            "call .list() or .get(...))"
        )

    def list(
        self,
        *,
        start: int = 0,
        limit: int = 50,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        _force_api: bool = False,
    ) -> builtins.list[ScenarioFiredEvent]:
        """List scenario-fired events for the parent alert.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of events to return.
            sort_by: Alerts API sort expression.
            filter_: Optional Alerts API filter expression.
            _force_api: Internal. Bypass the current-event shortcut and query the
                Alerts API so events across all alerting events are returned.

        Returns:
            Bound scenario-fired-event wrappers.

        Raises:
            AlertOperationError: If the Alerts service rejects a read.
        """
        if not _force_api and filter_ is None and sort_by == "creationTimeStamp:descending":
            current_event = self._alert.current_alerting_event()
            if current_event is not None:
                items = current_event.scenario_fired_events
                return items[start : start + limit]

        return self._api_page(start=start, limit=limit, sort_by=sort_by, filter_=filter_).items

    async def list_async(
        self,
        *,
        start: int = 0,
        limit: int = 50,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
        _force_api: bool = False,
    ) -> builtins.list[ScenarioFiredEvent]:
        """Asynchronously list scenario-fired events for the parent alert.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of events to return.
            sort_by: Alerts API sort expression.
            filter_: Optional Alerts API filter expression.
            _force_api: Internal. Bypass the current-event shortcut and query the
                Alerts API so events across all alerting events are returned.

        Returns:
            Bound scenario-fired-event wrappers.

        Raises:
            AlertOperationError: If the Alerts service rejects a read.
        """
        if not _force_api and filter_ is None and sort_by == "creationTimeStamp:descending":
            current_event = await self._alert.current_alerting_event_async()
            if current_event is not None:
                items = current_event.scenario_fired_events
                return items[start : start + limit]

        return (
            await self._api_page_async(start=start, limit=limit, sort_by=sort_by, filter_=filter_)
        ).items

    def _api_page(
        self,
        *,
        start: int,
        limit: int,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
    ) -> Page[ScenarioFiredEvent]:
        """Read one page of the alert's scenario-fired events from the Alerts API."""
        result = ensure_alerts_success(
            self._alerts_api.get_extended_scenario_fired_events(
                alert_id=self._alert.document_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_EXTENDED_SFE_ACCEPT_ITEM,
            )
        )
        return self._bind_page(result)

    async def _api_page_async(
        self,
        *,
        start: int,
        limit: int,
        sort_by: str = "creationTimeStamp:descending",
        filter_: str | None = None,
    ) -> Page[ScenarioFiredEvent]:
        """Asynchronously read one page of the alert's scenario-fired events."""
        result = ensure_alerts_success(
            await self._alerts_api.get_extended_scenario_fired_events_async(
                alert_id=self._alert.document_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_EXTENDED_SFE_ACCEPT_ITEM,
            )
        )
        return self._bind_page(result)

    def _bind_page(self, result: Any) -> Page[ScenarioFiredEvent]:
        """Bind one page of extended scenario-fired events to this alert."""
        if result is None:
            return Page(items=[])
        raw_items = getattr(result, "items", None)
        if raw_items is None or raw_items is UNSET:
            return Page(items=[])
        event_items = cast(list[ExtendedScenarioFiredEventRep], raw_items)
        current = self._alert.current_alerting_event_id
        return Page(
            items=[
                ScenarioFiredEvent(
                    alerts_api=self._alerts_api,
                    documents=self._documents,
                    alert_id=self._alert.document_id,
                    # Every row was bound to the alert's current alerting
                    # event, so a historical event's handle named the wrong one.
                    alerting_event_id=cast(
                        str | None,
                        raw_get(item, "alerting_event_id", "alertingEventId") or current,
                    ),
                    domain_id=cast(str | None, self._alert.fields.get("domain_id")),
                    snapshot=item,
                )
                for item in event_items
            ],
            total=server_count(result),
            consumed=len(event_items),
        )

    def get(self, *, scenario_fired_event_id: str) -> ScenarioFiredEvent | None:
        """Fetch one scenario-fired event by id.

        Args:
            scenario_fired_event_id: Scenario-fired-event identifier.

        Returns:
            The bound event, or ``None`` when no matching event exists.

        Raises:
            AlertOperationError: If the Alerts service rejects a read.
        """
        current_event = self._alert.current_alerting_event()
        if current_event is not None:
            for event in current_event.scenario_fired_events:
                if event.id == scenario_fired_event_id:
                    return event

        # Fall back to the API (bypassing the current-event
        # shortcut) so an SFE that belongs to a different/historical alerting
        # event can still be found — the previous fallback re-searched the same
        # current-event set and could never reach those.
        # One page of 500 was read, so a server that clamped the page, or an
        # alert with more events, reported an existing event as missing.
        def fetch_page(start: int, limit: int) -> Page[ScenarioFiredEvent]:
            return self._api_page(start=start, limit=limit)

        for event in paginate(
            fetch_page,
            page_size=_SFE_LOOKUP_PAGE_SIZE,
            id_of=_bound_sfe_id,
            label="Scenario-fired event listing",
        ):
            if event.id == scenario_fired_event_id:
                return event
        return None

    async def get_async(self, *, scenario_fired_event_id: str) -> ScenarioFiredEvent | None:
        """Asynchronously fetch one scenario-fired event by id.

        Args:
            scenario_fired_event_id: Scenario-fired-event identifier.

        Returns:
            The bound event, or ``None`` when no matching event exists.

        Raises:
            AlertOperationError: If the Alerts service rejects a read.
        """
        current_event = await self._alert.current_alerting_event_async()
        if current_event is not None:
            for event in current_event.scenario_fired_events:
                if event.id == scenario_fired_event_id:
                    return event

        # See get().
        async def fetch_page(start: int, limit: int) -> Page[ScenarioFiredEvent]:
            return await self._api_page_async(start=start, limit=limit)

        async for event in paginate_async(
            fetch_page,
            page_size=_SFE_LOOKUP_PAGE_SIZE,
            id_of=_bound_sfe_id,
            label="Scenario-fired event listing",
        ):
            if event.id == scenario_fired_event_id:
                return event
        return None


_SFE_LOOKUP_PAGE_SIZE: Final = 500


def _bound_sfe_id(event: ScenarioFiredEvent) -> str | None:
    return event.id


def _rating_body(
    event_id: str,
    *,
    resolution_code: str,
    reason_code: str | None,
    comment: str | None,
    alert_disposition_id: str | None,
) -> ScenarioFiredEventDispositionCollectionRep:
    """Build the one-item rating body ``rate_productivity`` and its twin send."""
    disposition_item = ScenarioFiredEventDispositionRep(
        scenario_fired_event_id=event_id,
        alert_disposition_id=(alert_disposition_id if alert_disposition_id is not None else UNSET),
        resolution_code=resolution_code,
        resolution_comment=comment if comment is not None else UNSET,
        reason_code=reason_code if reason_code is not None else UNSET,
    )
    # The item carries no alertId: ScenarioFiredEventDispositionRep does not
    # define one and the service resolves the alert from the event id. The
    # key the SDK used to add was outside the published spec (C5-13).
    return ScenarioFiredEventDispositionCollectionRep(items=[disposition_item])


def _alert_domain_id(alert: Document | None) -> str | None:
    """Return the domain id an alert's document carries, if any."""
    if alert is None:
        return None
    raw_domain_id = alert.fields.get("domain_id") or alert.fields.get("domainId")
    if isinstance(raw_domain_id, str) and raw_domain_id:
        return raw_domain_id
    return None


def _productivity_rating_options(
    domain: Any, documents: DocumentCollection
) -> list[ProductivityRatingOption]:
    """Build the three productivity options from the domain's reason settings.

    Args:
        domain: The alert's domain, or ``None`` when it is unknown or missing.
        documents: The collection whose Data Hub API reads the reason list.

    Returns:
        The productive, unproductive and indeterminate options.
    """
    prompt_for_reason = False
    reason_reference_list_name: str | None = None
    reason_productivity_mapping: dict[str, Any] | None = None
    if domain is not None:
        prompt_for_reason = bool(
            raw_get(
                domain,
                "prompt_for_sfe_reason_code",
                "promptForSFEReasonCode",
                default=False,
            )
        )
        reason_reference_list_name = raw_str(
            domain,
            "disposition_reason_reference_table_name",
            "dispositionReasonReferenceTableName",
        )
        raw_mapping = raw_get(
            domain,
            "sfe_disposition_reason_productivity_mapping_json",
            "sfeDispositionReasonProductivityMappingJson",
        )
        if hasattr(raw_mapping, "to_dict"):
            reason_productivity_mapping = cast(Any, raw_mapping).to_dict()
        elif isinstance(raw_mapping, Mapping):
            reason_productivity_mapping = dict(raw_mapping)
    reference_lists = ReferenceListsService(datahub_api=cast(DatahubAPI, documents._datahub_api))
    return [
        ProductivityRatingOption(
            code=code,
            label=label,
            prompt_for_reason=prompt_for_reason,
            reason_reference_list_name=reason_reference_list_name,
            reason_productivity_mapping=reason_productivity_mapping,
            _reference_lists=reference_lists,
        )
        for code, label in (
            ("PRODUCTIVE", "Productive"),
            ("NON_PRODUCTIVE", "Unproductive"),
            ("INDETERMINATE", "Indeterminate"),
        )
    ]


def _extended_sfe_id(item: ExtendedScenarioFiredEventRep) -> str | None:
    return raw_str(item, "scenario_fired_event_id", "scenarioFiredEventId")


def _extended_sfe_page(result: Any) -> Page[ExtendedScenarioFiredEventRep]:
    # One page of an alert's extended scenario-fired events, with the
    # server's count so the walk keeps going past a short or clamped page.
    items = getattr(result, "items", UNSET) if result is not None else UNSET
    rows = (
        [] if items is UNSET or items is None else cast(list[ExtendedScenarioFiredEventRep], items)
    )
    total = server_count(result) if result is not None else None
    return Page(items=rows, total=total, consumed=len(rows))


def _scenario_fired_event_not_found(event_id: str) -> AlertNotFoundError:
    # A refresh that found no row raised DocumentRuntimeError, which
    # ``except AlertNotFoundError`` does not catch.
    return AlertNotFoundError(f"Scenario-fired event {event_id} was not found", status_code=404)


def _warn_dropped_enriched_documents(dropped: list[str], total: int) -> None:
    # A contributing or replicated object the service listed but the SDK
    # could not bind (no type or id, or no Data Hub document) vanished from the
    # result with no trace, so a shorter list than the service reported looked
    # complete. The alert listing warns the same way for dropped alert rows.
    if dropped:
        logger.warning(
            "Dropped %d of %d enriched document(s) (missing objectTypeName/id or "
            "Data Hub document): %s; results are incomplete",
            len(dropped),
            total,
            ", ".join(dropped),
        )


def _bind_enriched_documents(documents: DocumentCollection, result: Any) -> list[Document]:
    bound: list[Document] = []
    dropped: list[str] = []
    items = list(collection_items(result))
    for item in items:
        entity_type_name = raw_str(item, "object_type_name", "objectTypeName")
        document_id = raw_str(item, "id")
        if not entity_type_name or not document_id:
            dropped.append(f"{entity_type_name or '?'}:{document_id or '?'}")
            continue
        document = documents.get(entity_type_name=entity_type_name, document_id=document_id)
        if document is None:
            dropped.append(f"{entity_type_name}:{document_id}")
            continue
        bound.append(document)
    _warn_dropped_enriched_documents(dropped, len(items))
    return bound


async def _bind_enriched_documents_async(
    documents: DocumentCollection, result: Any
) -> list[Document]:
    bound: list[Document] = []
    dropped: list[str] = []
    items = list(collection_items(result))
    for item in items:
        entity_type_name = raw_str(item, "object_type_name", "objectTypeName")
        document_id = raw_str(item, "id")
        if not entity_type_name or not document_id:
            dropped.append(f"{entity_type_name or '?'}:{document_id or '?'}")
            continue
        document = await documents.get_async(
            entity_type_name=entity_type_name, document_id=document_id
        )
        if document is None:
            dropped.append(f"{entity_type_name}:{document_id}")
            continue
        bound.append(document)
    _warn_dropped_enriched_documents(dropped, len(items))
    return bound

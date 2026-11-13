# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alert metadata, alerting-event, scenario, scenario-tag, and action services."""

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, cast

from .._generated.alerts.models import ActionRequestCollectionRep, CreatePerformActionsActionType
from .._generated.alerts.types import UNSET
from .._service_utils import Page, bind_one, bind_page, paginate, paginate_async, pythonize
from ..errors import AdminOperationError
from ._base import (
    _AdminServiceBase,
    _bind_with_etag,
    _first_page,
    _given,
    _given_header,
    _update_conflicts,
)
from ._records import ScenarioTagRecord

if TYPE_CHECKING:
    from ..api import AlertsAPI

logger = logging.getLogger(__name__)


class AlertMetadataService(_AdminServiceBase):
    """Service for alert stored-object metadata lookups.

    Args:
        alerts_api: Generated Alerts API namespace used for metadata calls.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def __init__(self, *, alerts_api: Any) -> None:
        """Bind the service to a generated Alerts API namespace.

        Args:
            alerts_api: Generated Alerts API namespace.
        """
        super().__init__(api=alerts_api)

    def fields(self) -> object | None:
        """Return alert metadata field definitions.

        Returns:
            The generated field-description payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(self._invoke(self._api.get_alert_fields))

    async def fields_async(self) -> object | None:
        """Asynchronously return alert metadata field definitions.

        Returns:
            The generated field-description payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(await self._invoke_async(self._api.get_alert_fields_async))

    def stored_object(self) -> object | None:
        """Return the alert stored-object definition when available.

        Returns:
            The generated stored-object payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(self._invoke_or_none(self._api.get_stored_object_rep))

    async def stored_object_async(self) -> object | None:
        """Asynchronously return the alert stored-object definition when available.

        Returns:
            The generated stored-object payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(await self._invoke_or_none_async(self._api.get_stored_object_rep_async))


class AlertingEventMetadataService(_AdminServiceBase):
    """Service for alerting-event stored-object metadata lookups.

    Args:
        alerts_api: Generated Alerts API namespace used for metadata calls.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def __init__(self, *, alerts_api: Any) -> None:
        """Bind the service to a generated Alerts API namespace.

        Args:
            alerts_api: Generated Alerts API namespace.
        """
        super().__init__(api=alerts_api)

    def fields(self) -> object | None:
        """Return alerting-event metadata field definitions.

        Returns:
            The generated field-description payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(self._invoke(self._api.get_alerting_event_metadata_fields))

    async def fields_async(self) -> object | None:
        """Asynchronously return alerting-event metadata field definitions.

        Returns:
            The generated field-description payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_async(self._api.get_alerting_event_metadata_fields_async)
        )


class ScenariosService(_AdminServiceBase):
    """Service for scenario-related admin lookups.

    Args:
        alerts_api: Generated Alerts API namespace used for scenario calls.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def __init__(self, *, alerts_api: Any) -> None:
        """Bind the service to a generated Alerts API namespace.

        Args:
            alerts_api: Generated Alerts API namespace.
        """
        super().__init__(api=alerts_api)

    def summaries(self, *, body: Any) -> object | None:
        """Request scenario summary information for a supplied payload.

        Args:
            body: Raw or generated scenario-summary request payload.

        Returns:
            The generated summary response payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(self._invoke(self._api.create_summaries, body=body))

    async def summaries_async(self, *, body: Any) -> object | None:
        """Asynchronously request scenario summary information for a supplied payload.

        Args:
            body: Raw or generated scenario-summary request payload.

        Returns:
            The generated summary response payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(await self._invoke_async(self._api.create_summaries_async, body=body))

    def list_dispositions(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> object | None:
        """List available scenario dispositions.

        Args:
            start: Optional zero-based page offset.
            limit: Optional maximum number of items to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            The generated disposition collection payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke(
                self._api.get_all_scenario_dispositions,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            )
        )

    async def list_dispositions_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> object | None:
        """Asynchronously list available scenario dispositions.

        Args:
            start: Optional zero-based page offset.
            limit: Optional maximum number of items to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            The generated disposition collection payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_async(
                self._api.get_all_scenario_dispositions_async,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            )
        )

    def get_disposition(self, *, scenario_id: str) -> object | None:
        """Fetch the default disposition for one scenario id.

        Args:
            scenario_id: Scenario identifier.

        Returns:
            The generated disposition payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke_or_none(self._api.get_scenario_disposition, scenario_id=scenario_id)
        )

    async def get_disposition_async(self, *, scenario_id: str) -> object | None:
        """Asynchronously fetch the default disposition for one scenario id.

        Args:
            scenario_id: Scenario identifier.

        Returns:
            The generated disposition payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_or_none_async(
                self._api.get_scenario_disposition_async, scenario_id=scenario_id
            )
        )


class AlertActionsService(_AdminServiceBase):
    """Service for executing alert actions from admin-style payloads.

    Args:
        alerts_api: Generated Alerts API namespace used for action calls.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def __init__(self, *, alerts_api: Any) -> None:
        """Bind the service to a generated Alerts API namespace.

        Args:
            alerts_api: Generated Alerts API namespace.
        """
        super().__init__(api=alerts_api)

    def perform(
        self,
        *,
        action_type: CreatePerformActionsActionType,
        body: ActionRequestCollectionRep | Mapping[str, Any],
    ) -> object | None:
        """Perform one action on a group of alerts.

        Sends ``POST /alertActions/{actionType}``. A mapping body is in wire
        form, for example
        ``{"items": [{"alertIds": [...], "actionType": "CHECKOUT"}]}``.

        Args:
            action_type: The action to perform, one of ``"ASSIGNMENT"``,
                ``"CHECKIN"``, ``"CHECKOUT"`` or ``"REACTIVATE"``. It is the
                last segment of the request path.
            body: The action request collection, as the generated model or as a
                mapping in wire form.

        Returns:
            The service response payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # `perform(body=)` never passed the `action_type` the operation
        # requires, so every call raised TypeError. The generated operation also
        # sends a body only when it is the generated model, so a mapping is
        # parsed here or the request would leave with no body at all.
        if not isinstance(body, ActionRequestCollectionRep):
            body = ActionRequestCollectionRep.from_dict(dict(body))
        return pythonize(
            self._invoke(self._api.create_perform_actions, action_type=action_type, body=body)
        )

    async def perform_async(
        self,
        *,
        action_type: CreatePerformActionsActionType,
        body: ActionRequestCollectionRep | Mapping[str, Any],
    ) -> object | None:
        """Asynchronously perform one action on a group of alerts.

        Args:
            action_type: The action to perform; see :meth:`perform`.
            body: The action request collection, as the generated model or as a
                mapping in wire form.

        Returns:
            The service response payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        if not isinstance(body, ActionRequestCollectionRep):
            body = ActionRequestCollectionRep.from_dict(dict(body))
        return pythonize(
            await self._invoke_async(
                self._api.create_perform_actions_async, action_type=action_type, body=body
            )
        )


class ScenarioTagsService(_AdminServiceBase):
    """Service for listing configured scenario tags."""

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def list(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[ScenarioTagRecord]:
        """List scenario tags.

        Reads one page. A WARNING is logged when the server reports more
        scenario tags than the page holds and neither ``start`` nor ``limit``
        was passed. :meth:`list_all` reads every page.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound records for one page.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return _first_page(
            self._list_page(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="scenario tags",
            start=start,
            limit=limit,
            reader="list_all()",
        )

    async def list_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[ScenarioTagRecord]:
        """Async variant of :meth:`list`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound records for one page.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return _first_page(
            await self._list_page_async(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="scenario tags",
            start=start,
            limit=limit,
            reader="list_all_async()",
        )

    def _list_page(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[ScenarioTagRecord]:
        """Fetch one page, keeping the server's reported collection count.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound records with the server's total.
        """
        # `list()` bound straight to a list, which threw the collection
        # envelope away. Nothing could then tell a caller that the 10 rows in
        # hand were the first page of 37.
        return bind_page(
            self._invoke(
                self._api.get_scenario_tags,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            ),
            ScenarioTagRecord,
        )

    async def _list_page_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[ScenarioTagRecord]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound records with the server's total.
        """
        return bind_page(
            await self._invoke_async(
                self._api.get_scenario_tags_async,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            ),
            ScenarioTagRecord,
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[ScenarioTagRecord]:
        """List every one of the scenario tags, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound records across every page.

        Raises:
            AdminOperationError: When ``batch_size`` is not positive or the
                server rejects a page.
            IncompleteListingError: When the server stops advancing or the
                page cap is reached. The offset to resume from is on the error.
        """
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")
        return list(
            paginate(
                lambda start, limit: self._list_page(
                    start=start, limit=limit, sort_by=sort_by, filter_=filter_
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.id,
                label="scenario tags",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[ScenarioTagRecord]:
        """Async variant of :meth:`list_all`.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound records across every page.

        Raises:
            AdminOperationError: As for :meth:`list_all`.
            IncompleteListingError: As for :meth:`list_all`.
        """
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")

        async def fetch(start: int, limit: int) -> Page[ScenarioTagRecord]:
            return await self._list_page_async(
                start=start, limit=limit, sort_by=sort_by, filter_=filter_
            )

        return [
            record
            async for record in paginate_async(
                fetch,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.id,
                label="scenario tags",
            )
        ]

    def get(self, *, scenario_tag_id: str) -> ScenarioTagRecord | None:
        """Fetch one scenario tag by id.

        Args:
            scenario_tag_id: Scenario-tag identifier.

        Returns:
            The bound scenario-tag record with ``etag`` set, or ``None`` when
            not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            ScenarioTagRecord | None,
            _bind_with_etag(
                self._invoke(self._api.get_scenario_tag_detailed, scenario_tag_id=scenario_tag_id),
                ScenarioTagRecord,
            ),
        )

    async def get_async(self, *, scenario_tag_id: str) -> ScenarioTagRecord | None:
        """Asynchronously fetch one scenario tag by id.

        Args:
            scenario_tag_id: Scenario-tag identifier.

        Returns:
            The bound scenario-tag record with ``etag`` set, or ``None`` when
            not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            ScenarioTagRecord | None,
            _bind_with_etag(
                await self._invoke_async(
                    self._api.get_scenario_tag_detailed_async, scenario_tag_id=scenario_tag_id
                ),
                ScenarioTagRecord,
            ),
        )

    def create(self, *, body: Any, accept_item: str | None = None) -> ScenarioTagRecord | None:
        """Create a scenario tag from a raw/generated payload.

        Args:
            body: Raw or generated scenario-tag payload.
            accept_item: Optional accept header override.

        Returns:
            The created bound scenario-tag record.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            ScenarioTagRecord | None,
            bind_one(
                self._invoke(
                    self._api.create_scenario_tags,
                    body=body,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                ScenarioTagRecord,
            ),
        )

    async def create_async(
        self, *, body: Any, accept_item: str | None = None
    ) -> ScenarioTagRecord | None:
        """Asynchronously create a scenario tag from a raw/generated payload.

        Args:
            body: Raw or generated scenario-tag payload.
            accept_item: Optional accept header override.

        Returns:
            The created bound scenario-tag record.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            ScenarioTagRecord | None,
            bind_one(
                await self._invoke_async(
                    self._api.create_scenario_tags_async,
                    body=body,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                ScenarioTagRecord,
            ),
        )

    def update(
        self,
        *,
        scenario_tag_id: str,
        body: Any,
        if_match: str | None = None,
        force: bool = False,
    ) -> ScenarioTagRecord | None:
        """Update a scenario tag by id.

        Pass ``if_match=record.etag`` from the :meth:`get` the edit is based on
        to guard the whole read-modify-write. Without it the current ETag is
        read just before the PUT, which only covers the time between those two
        requests. Whether the tenant honours ``If-Match`` on this route is not
        yet verified live.

        Args:
            scenario_tag_id: Scenario-tag identifier.
            body: Raw or generated replacement payload.
            if_match: ETag the scenario tag must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound scenario-tag record.

        Raises:
            AdminConflictError: When the scenario tag changed since the ETag was read
                (HTTP 412).
            AdminOperationError: When the server rejects the call.
        """
        label = f"scenario tag {scenario_tag_id!r}"
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke(
                self._api.get_scenario_tag_detailed, scenario_tag_id=scenario_tag_id
            ),
        )
        with _update_conflicts(label):
            return cast(
                ScenarioTagRecord | None,
                bind_one(
                    self._invoke(
                        self._api.update_scenario_tags,
                        scenario_tag_id=scenario_tag_id,
                        body=body,
                        if_match=_given(precondition, UNSET),
                    ),
                    ScenarioTagRecord,
                ),
            )

    async def update_async(
        self,
        *,
        scenario_tag_id: str,
        body: Any,
        if_match: str | None = None,
        force: bool = False,
    ) -> ScenarioTagRecord | None:
        """Asynchronously update a scenario tag by id.

        Args:
            scenario_tag_id: Scenario-tag identifier.
            body: Raw or generated replacement payload.
            if_match: ETag the scenario tag must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound scenario-tag record.

        Raises:
            AdminConflictError: When the scenario tag changed since the ETag was read
                (HTTP 412).
            AdminOperationError: When the server rejects the call.
        """
        label = f"scenario tag {scenario_tag_id!r}"
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke_async(
                self._api.get_scenario_tag_detailed_async, scenario_tag_id=scenario_tag_id
            ),
        )
        with _update_conflicts(label):
            return cast(
                ScenarioTagRecord | None,
                bind_one(
                    await self._invoke_async(
                        self._api.update_scenario_tags_async,
                        scenario_tag_id=scenario_tag_id,
                        body=body,
                        if_match=_given(precondition, UNSET),
                    ),
                    ScenarioTagRecord,
                ),
            )

    def delete(self, *, scenario_tag_id: str) -> None:
        """Delete a scenario tag by id.

        The SDK runs no referential pre-check; the server refuses a tag that
        is still in use.

        Args:
            scenario_tag_id: Scenario-tag identifier.

        Raises:
            AdminNotFoundError: When no scenario tag has that id (HTTP 404).
            AdminConflictError: When the server reports a conflict (HTTP 409).
            AdminOperationError: When the server refuses the delete for any
                other reason (HTTP 400).
        """
        pythonize(self._invoke(self._api.delete_scenario_tag, scenario_tag_id=scenario_tag_id))

    async def delete_async(self, *, scenario_tag_id: str) -> None:
        """Asynchronously delete a scenario tag by id.

        Args:
            scenario_tag_id: Scenario-tag identifier.

        Raises:
            AdminNotFoundError: As for :meth:`delete`.
            AdminConflictError: As for :meth:`delete`.
            AdminOperationError: As for :meth:`delete`.
        """
        pythonize(
            await self._invoke_async(
                self._api.delete_scenario_tag_async, scenario_tag_id=scenario_tag_id
            )
        )

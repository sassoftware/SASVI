# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Suppressed scenarios: entities whose scenario firings are muted for a while.

Wraps the alert service's ``/suppressedScenarios`` collection. A suppressed
scenario stops one scenario from raising alerts for one entity until
``time_to_restore``. The spec offers list, get, create and delete; there is no
update operation, so a suppression is replaced by deleting and re-creating it.
"""

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any, ClassVar, cast

import httpx2

from .._errors_build import http_status_error as _http_status_error
from .._errors_build import malformed_success_error as _malformed_success_error
from .._generated.alerts import errors as _alerts_errors
from .._generated.alerts.models.suppressed_scenario_collection_rep import (
    SuppressedScenarioCollectionRep,
)
from .._generated.alerts.models.suppressed_scenario_rep import SuppressedScenarioRep
from .._generated.alerts.types import UNSET
from .._generated_reply import generated_reply, generated_reply_async
from .._service_utils import Page, bind_one, bind_page, paginate, paginate_async, pythonize
from .._typing import JsonObject
from ..api._namespace import _LazyOp
from ..errors import AdminOperationError
from ..handles import raw_int, raw_str
from ._base import (
    _AdminServiceBase,
    _AlertAdminRecord,
    _first_page,
    _resolve_body,
    _TypedInput,
)

if TYPE_CHECKING:
    from .._generated.alerts.api.suppressed_scenarios import (
        create_suppressed_scenarios as _create_op,
    )
else:
    # Imported on first use, so building a client loads none of them.
    _create_op = _LazyOp(
        "sasvi._generated.alerts.api.suppressed_scenarios.create_suppressed_scenarios"
    )

if TYPE_CHECKING:
    from ..api import AlertsAPI

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class SuppressedScenarioInput(_TypedInput):
    """Typed input for creating a suppressed scenario.

    Attributes:
        domain_id: Alert domain the scenario belongs to.
        scenario_id: The scenario to suppress.
        scenario_fired_entity_id: The entity whose firings are suppressed.
        scenario_fired_entity_type: The entity's type name.
        alert_id: Optional alert the suppression was raised from.
        alert_version: Optional version of that alert.
        suppression_comment: Optional operator comment.
        record_correlator: Optional correlator carried on the record.
        time_to_restore: When the suppression ends; an aware ``datetime`` or a
            server-formatted string.
        version: Representation version (``1``).
    """

    _rep_class: ClassVar[type[Any]] = SuppressedScenarioRep

    domain_id: str
    scenario_id: str
    scenario_fired_entity_id: str
    scenario_fired_entity_type: str
    alert_id: str | None = None
    alert_version: int | None = None
    suppression_comment: str | None = None
    record_correlator: str | None = None
    time_to_restore: datetime | str | None = None
    version: int = 1

    def to_payload(self) -> SuppressedScenarioRep:
        """Return the generated ``SuppressedScenarioRep`` (``None`` fields stay ``UNSET``).

        Raises:
            AdminOperationError: When ``time_to_restore`` is a naive datetime.
        """
        return cast(SuppressedScenarioRep, _TypedInput.to_payload(self))


class SuppressedScenarioRecord(_AlertAdminRecord):
    """Curated record for one suppressed scenario."""

    _hidden_raw_keys = frozenset({"links"})

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"suppressed_scenario_id={self.suppressed_scenario_id!r}"]
        if self.scenario_id:
            parts.append(f"scenario_id={self.scenario_id!r}")
        if self.scenario_fired_entity_id:
            parts.append(f"entity={self.scenario_fired_entity_id!r}")
        if self.time_to_restore:
            parts.append(f"time_to_restore={self.time_to_restore!r}")
        return f"SuppressedScenario({', '.join(parts)})"

    @property
    def suppressed_scenario_id(self) -> str | None:
        """The suppression's identifier."""
        return raw_str(self.raw, "suppressed_scenario_id", "suppressedScenarioId", "id")

    @property
    def id(self) -> str | None:
        """The suppression's identifier (alias for ``suppressed_scenario_id``)."""
        return self.suppressed_scenario_id

    @property
    def version(self) -> int | None:
        """The representation version."""
        return raw_int(self.raw, "version")

    @property
    def domain_id(self) -> str | None:
        """The alert domain the scenario belongs to."""
        return raw_str(self.raw, "domain_id", "domainId")

    @property
    def scenario_id(self) -> str | None:
        """The suppressed scenario."""
        return raw_str(self.raw, "scenario_id", "scenarioId")

    @property
    def scenario_fired_entity_id(self) -> str | None:
        """The entity whose firings are suppressed."""
        return raw_str(self.raw, "scenario_fired_entity_id", "scenarioFiredEntityId")

    @property
    def scenario_fired_entity_type(self) -> str | None:
        """The type of the suppressed entity."""
        return raw_str(self.raw, "scenario_fired_entity_type", "scenarioFiredEntityType")

    @property
    def alert_id(self) -> str | None:
        """The alert the suppression was raised from, if any."""
        return raw_str(self.raw, "alert_id", "alertId")

    @property
    def alert_version(self) -> int | None:
        """The version of that alert, if any."""
        return raw_int(self.raw, "alert_version", "alertVersion")

    @property
    def suppression_comment(self) -> str | None:
        """The operator's comment."""
        return raw_str(self.raw, "suppression_comment", "suppressionComment")

    @property
    def record_correlator(self) -> str | None:
        """The record correlator."""
        return raw_str(self.raw, "record_correlator", "recordCorrelator")

    @property
    def time_to_restore(self) -> str | None:
        """When the suppression ends, as the server formats it."""
        return raw_str(self.raw, "time_to_restore", "timeToRestore")

    @property
    def creation_time_stamp(self) -> str | None:
        """When the suppression was created."""
        return raw_str(self.raw, "creation_time_stamp", "creationTimeStamp")

    @property
    def modified_time_stamp(self) -> str | None:
        """When the suppression was last modified."""
        return raw_str(self.raw, "modified_time_stamp", "modifiedTimeStamp")

    @property
    def created_by(self) -> str | None:
        """Who created the suppression."""
        return raw_str(self.raw, "created_by", "createdBy")

    @property
    def modified_by(self) -> str | None:
        """Who last modified the suppression."""
        return raw_str(self.raw, "modified_by", "modifiedBy")

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the suppression."""
        return {
            "suppressed_scenario_id": self.suppressed_scenario_id,
            "version": self.version,
            "domain_id": self.domain_id,
            "scenario_id": self.scenario_id,
            "scenario_fired_entity_id": self.scenario_fired_entity_id,
            "scenario_fired_entity_type": self.scenario_fired_entity_type,
            "alert_id": self.alert_id,
            "alert_version": self.alert_version,
            "suppression_comment": self.suppression_comment,
            "record_correlator": self.record_correlator,
            "time_to_restore": self.time_to_restore,
            "creation_time_stamp": self.creation_time_stamp,
            "modified_time_stamp": self.modified_time_stamp,
            "created_by": self.created_by,
            "modified_by": self.modified_by,
        }


_ERROR_TEXT_MAX_CHARS = 512


def _collection_body(payload: Any) -> SuppressedScenarioCollectionRep:
    """Wrap one suppressed scenario in the version-2 collection the create takes.

    The item goes in as a mapping, so a raw ``body=`` reaches the wire unchanged.
    """
    item = payload.to_dict() if hasattr(payload, "to_dict") else dict(payload)
    collection = SuppressedScenarioCollectionRep(version=2)
    collection.additional_properties["items"] = [item]
    return collection


def _created_from_collection(response: httpx2.Response) -> SuppressedScenarioRep:
    action = "creating the suppressed scenario"
    if response.status_code not in {200, 201}:
        # This raised a bare AdminOperationError, so a 409 was
        # indistinguishable from a 400 and neither carried the server's error
        # code or details. Every other admin failure is typed; this one was not.
        raise _http_status_error(
            "admin", action, status_code=response.status_code, content=response.content
        )
    try:
        data = response.json()
    except ValueError as exc:
        # The create was accepted. An unreadable body means the SDK
        # cannot report what it created, not that it created nothing.
        raise _malformed_success_error(
            "admin", action, status_code=response.status_code, content=response.content
        ) from exc
    items = data.get("items") if isinstance(data, Mapping) and "items" in data else [data]
    if not isinstance(items, list) or not items or not isinstance(items[0], Mapping):
        raise _malformed_success_error(
            "admin", action, status_code=response.status_code, content=response.content
        )
    # A first item that did not fit the model (links: 1) raised a raw
    # TypeError or ValueError with no status, after the create was accepted.
    try:
        return SuppressedScenarioRep.from_dict(dict(items[0]))
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise _malformed_success_error(
            "admin", action, status_code=response.status_code, content=response.content
        ) from exc


class SuppressedScenariosService(_AdminServiceBase):
    """List, inspect, create and delete suppressed scenarios.

    Available as ``client.admin.suppressed_scenarios``. The alert service has
    no update operation for suppressions, so there is no ``update`` here.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def list(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[SuppressedScenarioRecord]:
        """List suppressed scenarios (one page).

        A WARNING is logged when the server reports more suppressions than
        the page holds and neither ``start`` nor ``limit`` was passed.
        :meth:`list_all` reads every page.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression (server default
                ``creationTimeStamp:descending``).
            filter_: Optional filter expression.

        Returns:
            Bound suppression records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # `list_page` predates the WARNING pass, which skipped this
        # service; the first page came back looking complete.
        return _first_page(
            self._list_page(start=start, limit=limit, sort_by=sort_by, filter_=filter_),
            label="suppressed scenarios",
            start=start,
            limit=limit,
        )

    async def list_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[SuppressedScenarioRecord]:
        """Async variant of :meth:`list`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound suppression records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return _first_page(
            await self._list_page_async(start=start, limit=limit, sort_by=sort_by, filter_=filter_),
            label="suppressed scenarios",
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
    ) -> Page[SuppressedScenarioRecord]:
        """Fetch one page, keeping the server's reported collection count.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            One page of bound records with the server's total.
        """
        # `list()` bound straight to a list, which threw the collection
        # envelope away. The paginator then had no total and stopped on the
        # first page the server clamped short of the requested limit.
        return bind_page(
            self._invoke(
                self._api.get_all_suppressed_scenarios,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
            ),
            SuppressedScenarioRecord,
        )

    async def _list_page_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> Page[SuppressedScenarioRecord]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            One page of bound records with the server's total.
        """
        return bind_page(
            await self._invoke_async(
                self._api.get_all_suppressed_scenarios_async,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
            ),
            SuppressedScenarioRecord,
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[SuppressedScenarioRecord]:
        """List every suppressed scenario, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound suppression records across every page.

        Raises:
            AdminOperationError: When ``batch_size`` is not positive or the
                server rejects a page.
        """
        # A server that ignored ``start`` re-served one page forever, so the walk goes
        # through ``paginate``.
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")
        return list(
            paginate(
                lambda start, limit: self._list_page(
                    start=start, limit=limit, sort_by=sort_by, filter_=filter_
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.suppressed_scenario_id,
                label="suppressed scenarios",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[SuppressedScenarioRecord]:
        """Async variant of :meth:`list_all`.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound suppression records across every page.

        Raises:
            AdminOperationError: As for :meth:`list_all`.
        """
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")

        async def fetch(start: int, limit: int) -> Page[SuppressedScenarioRecord]:
            return await self._list_page_async(
                start=start, limit=limit, sort_by=sort_by, filter_=filter_
            )

        return [
            record
            async for record in paginate_async(
                fetch,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.suppressed_scenario_id,
                label="suppressed scenarios",
            )
        ]

    def get(self, *, suppressed_scenario_id: str) -> SuppressedScenarioRecord | None:
        """Fetch one suppressed scenario by id.

        Args:
            suppressed_scenario_id: Suppression identifier.

        Returns:
            The bound record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            SuppressedScenarioRecord | None,
            bind_one(
                self._invoke_or_none(
                    self._api.get_suppressed_scenarios,
                    suppressed_scenario_id=suppressed_scenario_id,
                ),
                SuppressedScenarioRecord,
            ),
        )

    async def get_async(self, *, suppressed_scenario_id: str) -> SuppressedScenarioRecord | None:
        """Async variant of :meth:`get`.

        Args:
            suppressed_scenario_id: Suppression identifier.

        Returns:
            The bound record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            SuppressedScenarioRecord | None,
            bind_one(
                await self._invoke_or_none_async(
                    self._api.get_suppressed_scenarios_async,
                    suppressed_scenario_id=suppressed_scenario_id,
                ),
                SuppressedScenarioRecord,
            ),
        )

    def _generated_client(self) -> Any:
        generated = getattr(self._api, "_client", None)
        if generated is None:
            raise AdminOperationError(
                "Suppressed-scenario creation needs the generated Alerts client",
                remediation="Build the client with SVIClient so client.api.alerts exists.",
            )
        return generated

    def create(
        self,
        *,
        spec: SuppressedScenarioInput | None = None,
        body: Any | None = None,
    ) -> SuppressedScenarioRecord:
        """Create a suppressed scenario.

        The service accepts only ``application/vnd.sas.collection+json;version=2``
        on ``POST /suppressedScenarios`` and answers with a collection, while the
        spec documents a single-item body in two media types that both answer
        415 (live-verified 2026-09-13). The SDK's generator declares the
        collection body, the single item is wrapped in it, and the first item
        of the response is returned.

        Args:
            spec: Typed input.
            body: Advanced escape hatch: a raw ``SuppressedScenarioRep``
                mapping or generated model. Mutually exclusive with ``spec``.

        Returns:
            The created record.

        Raises:
            AdminOperationError: When both or neither argument is given, the
                server rejects the call, or it returns no payload.
        """
        payload = _resolve_body(spec=spec, body=body, noun="suppressed scenario")
        client = self._generated_client()
        # This POST went around the generated operation by hand, because
        # the spec's two single-item media types both answer 415. The generator
        # now declares the collection body the service takes; the reply's status
        # and body are read here, so a 200 or a server error is not lost.
        reply = generated_reply(
            lambda: _create_op.sync_detailed(client=client, body=_collection_body(payload)),
            _alerts_errors,
        )
        return SuppressedScenarioRecord(_created_from_collection(reply.as_response()))

    async def create_async(
        self,
        *,
        spec: SuppressedScenarioInput | None = None,
        body: Any | None = None,
    ) -> SuppressedScenarioRecord:
        """Async variant of :meth:`create`.

        Args:
            spec: Typed input.
            body: Raw payload, mutually exclusive with ``spec``.

        Returns:
            The created record.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        payload = _resolve_body(spec=spec, body=body, noun="suppressed scenario")
        client = self._generated_client()
        reply = await generated_reply_async(
            lambda: _create_op.asyncio_detailed(client=client, body=_collection_body(payload)),
            _alerts_errors,
        )
        return SuppressedScenarioRecord(_created_from_collection(reply.as_response()))

    def delete(self, *, suppressed_scenario_id: str) -> None:
        """Delete a suppressed scenario by id.

        Args:
            suppressed_scenario_id: Suppression identifier.

        Raises:
            AdminNotFoundError: When the suppression does not exist.
            AdminOperationError: When the server rejects the call.
        """
        pythonize(
            self._invoke(
                self._api.delete_suppressed_scenarios, suppressed_scenario_id=suppressed_scenario_id
            )
        )

    async def delete_async(self, *, suppressed_scenario_id: str) -> None:
        """Async variant of :meth:`delete`.

        Args:
            suppressed_scenario_id: Suppression identifier.

        Raises:
            AdminNotFoundError: When the suppression does not exist.
            AdminOperationError: When the server rejects the call.
        """
        pythonize(
            await self._invoke_async(
                self._api.delete_suppressed_scenarios_async,
                suppressed_scenario_id=suppressed_scenario_id,
            )
        )


__all__ = [
    "SuppressedScenarioInput",
    "SuppressedScenarioRecord",
    "SuppressedScenariosService",
]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alert queue configuration records and the ``QueuesService`` handle."""

from __future__ import annotations

import builtins
import dataclasses
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, cast

from .._generated.alerts.models.queue_rep import QueueRep
from .._generated.alerts.types import UNSET
from .._service_utils import Page, bind_one, bind_page, paginate, paginate_async
from ..errors import AdminOperationError
from ..handles import raw_get, raw_str
from ._base import (
    _AdminServiceBase,
    _AlertAdminRecord,
    _bind_with_etag,
    _fill_path_id,
    _first_page,
    _given,
    _given_header,
    _resolve_body,
    _TypedInput,
    _update_conflicts,
)
from ._strategies import StrategyRecord

if TYPE_CHECKING:
    from ..api import AlertsAPI

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class QueueInput(_TypedInput):
    """Typed input for creating or replacing an alert queue.

    Every field maps to the same-named ``QueueRep`` attribute; ``None`` fields
    are left unset so the server applies its defaults. Build one from an
    existing record with :meth:`from_record` and ``dataclasses.replace`` the
    fields to change.

    Attributes:
        queue_name: Display name (required).
        queue_id: Queue id; filled from the path on ``update`` when omitted.
        domain_id: Alert domain the queue belongs to.
        queue_description: Descriptive text.
        user_created_queue: Whether the queue was created by a user.
        queue_priority: Priority relative to other queues.
        queue_status: Lifecycle status (``ACTIVE`` / ``INACTIVE``).
        service_sort_field: Field alerts are served by.
        service_sort_order: Sort order for that field.
        suppress_default_duration: Default suppression duration.
        hold_default_duration: Default hold duration.
        queue_auto_close_days: Days after which alerts auto-close.
        queue_auto_activate_score: Score that reactivates an alert.
        queue_auto_activate_delta: Score delta that reactivates an alert.
        default_process_id: Default workflow process id.
        queue_sticky: Whether alerts stay in the queue once routed.
        accept_manual_alerts: Whether analysts can create alerts here.
        strategy_id: Owning strategy id.
        dispositions: Queue disposition assignments, as raw mappings.
        routing_rule: Routing rule reference.
        auto_disposition_id: Disposition applied automatically.
    """

    _rep_class: ClassVar[type[Any]] = QueueRep

    queue_name: str
    queue_id: str | None = None
    domain_id: str | None = None
    queue_description: str | None = None
    user_created_queue: bool | None = None
    queue_priority: int | None = None
    queue_status: str | None = None
    service_sort_field: str | None = None
    service_sort_order: str | None = None
    suppress_default_duration: int | None = None
    hold_default_duration: int | None = None
    queue_auto_close_days: int | None = None
    queue_auto_activate_score: int | None = None
    queue_auto_activate_delta: int | None = None
    default_process_id: str | None = None
    queue_sticky: bool | None = None
    accept_manual_alerts: bool | None = None
    strategy_id: str | None = None
    dispositions: Sequence[Mapping[str, Any]] | None = None
    routing_rule: str | None = None
    auto_disposition_id: str | None = None

    def to_payload(self) -> QueueRep:
        """Return the generated ``QueueRep`` (``None`` fields stay ``UNSET``)."""
        return cast(QueueRep, _TypedInput.to_payload(self))


# The queue service refuses a create that omits any of these four fields
# with HTTP 400 ("The field ... is required"), though the definition marks none
# of them required. Three have one safe value, the one the service itself puts
# on the default queue it creates with every domain.
_QUEUE_CREATE_DEFAULTS: dict[str, Any] = {
    "user_created_queue": True,
    "queue_status": "ACTIVE",
    "queue_sticky": False,
}
_STRATEGY_LOOKUP_LIMIT = 100


def _queue_create_defaults(spec: QueueInput) -> QueueInput:
    changes = {
        name: value for name, value in _QUEUE_CREATE_DEFAULTS.items() if getattr(spec, name) is None
    }
    return dataclasses.replace(spec, **changes) if changes else spec


def _needs_strategy(spec: QueueInput) -> bool:
    if spec.strategy_id:
        return False
    if not spec.domain_id:
        # Without either id the SDK cannot name a strategy, and the
        # service would refuse the POST with a generic 400.
        raise AdminOperationError(
            f"Queue {spec.queue_name!r} needs a strategy_id, and no domain_id to find one from",
            remediation=(
                "Pass strategy_id=, or pass domain_id= so the domain's default strategy is used."
            ),
        )
    return True


def _default_strategy_id(spec: QueueInput, strategies: Sequence[StrategyRecord]) -> str:
    """Pick the strategy a new queue in ``spec.domain_id`` attaches to.

    Args:
        spec: The queue input; its ``domain_id`` is set.
        strategies: The domain's strategies.

    Returns:
        The id of the domain's default strategy, or of its only strategy.

    Raises:
        AdminOperationError: When the domain has no strategy, or several and
            none is the service-created default.
    """
    defaults = [
        s
        for s in strategies
        if raw_get(s.raw, "userCreatedStrategy", "user_created_strategy") is False
    ]
    chosen = defaults if len(defaults) == 1 else list(strategies)
    if len(chosen) == 1 and chosen[0].strategy_id:
        return chosen[0].strategy_id
    found = ", ".join(sorted(s.strategy_id or "?" for s in strategies)) or "none"
    raise AdminOperationError(
        f"Queue {spec.queue_name!r}: domain {spec.domain_id!r} has no single default strategy "
        f"to attach it to (strategies: {found})",
        remediation="Pass strategy_id= naming the strategy the queue belongs to.",
    )


def _queue_update_spec(queue_id: str, spec: QueueInput | None) -> QueueInput | None:
    return cast(QueueInput | None, _fill_path_id(spec, field="queue_id", value=queue_id))


class QueueRecord(_AlertAdminRecord):
    """Curated record for one alert-management queue."""

    _hidden_raw_keys = frozenset({"links", "dispositions"})

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"queue_id={self.queue_id!r}"]
        if self.queue_name:
            parts.append(f"name={self.queue_name!r}")
        if self.domain_id:
            parts.append(f"domain_id={self.domain_id!r}")
        if self.queue_status:
            parts.append(f"status={self.queue_status!r}")
        return f"Queue({', '.join(parts)})"

    @property
    def queue_id(self) -> str | None:
        """The queue's identifier."""
        return raw_str(self.raw, "queue_id", "queueId", "id")

    @property
    def id(self) -> str | None:
        """The queue's identifier (alias for ``queue_id``)."""
        return self.queue_id

    @property
    def queue_name(self) -> str | None:
        """The queue's display name."""
        return raw_str(self.raw, "queue_name", "queueName")

    @property
    def domain_id(self) -> str | None:
        """The identifier of the alert domain this queue belongs to."""
        # No ``id`` fallback: a payload with only ``id`` would otherwise return
        # the queue's own id as the domain id, silently mis-attributing it.
        return raw_str(self.raw, "domain_id", "domainId")

    @property
    def queue_status(self) -> str | None:
        """The queue's lifecycle status (e.g. active or inactive)."""
        return raw_str(self.raw, "queue_status", "queueStatus")


class QueuesService(_AdminServiceBase):
    """Service for listing and inspecting alert-management queues."""

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def list(
        self,
        *,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[QueueRecord]:
        """List alert queues.

        Reads one page. A WARNING is logged when the server reports more
        queues than the page holds and neither ``start`` nor ``limit``
        was passed. :meth:`list_all` reads every page.

        Args:
            user_id: Optional user id the queues are filtered for.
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
                user_id=user_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="alert queues",
            start=start,
            limit=limit,
            reader="list_all()",
        )

    async def list_async(
        self,
        *,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[QueueRecord]:
        """Async variant of :meth:`list`.

        Args:
            user_id: Optional user id the queues are filtered for.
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
                user_id=user_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="alert queues",
            start=start,
            limit=limit,
            reader="list_all_async()",
        )

    def _list_page(
        self,
        *,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[QueueRecord]:
        """Fetch one page, keeping the server's reported collection count.

        Args:
            user_id: Optional user id the queues are filtered for.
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
                self._api.get_queues,
                user_id=_given(user_id, UNSET),
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            QueueRecord,
        )

    async def _list_page_async(
        self,
        *,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[QueueRecord]:
        """Async variant of :meth:`_list_page`.

        Args:
            user_id: Optional user id the queues are filtered for.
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
                self._api.get_queues_async,
                user_id=_given(user_id, UNSET),
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            QueueRecord,
        )

    def list_all(
        self,
        *,
        user_id: str | None = None,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[QueueRecord]:
        """List every one of the queues, paging until exhausted.

        Args:
            user_id: Optional user id the queues are filtered for.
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
                    user_id=user_id, start=start, limit=limit, sort_by=sort_by, filter_=filter_
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.id,
                label="alert queues",
            )
        )

    async def list_all_async(
        self,
        *,
        user_id: str | None = None,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[QueueRecord]:
        """Async variant of :meth:`list_all`.

        Args:
            user_id: Optional user id the queues are filtered for.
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

        async def fetch(start: int, limit: int) -> Page[QueueRecord]:
            return await self._list_page_async(
                user_id=user_id, start=start, limit=limit, sort_by=sort_by, filter_=filter_
            )

        return [
            record
            async for record in paginate_async(
                fetch,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.id,
                label="alert queues",
            )
        ]

    def get(self, *, queue_id: str) -> QueueRecord | None:
        """Fetch one alert queue by id.

        Args:
            queue_id: Queue identifier.

        Returns:
            The bound queue record, or ``None`` when not found.
        """
        return cast(
            QueueRecord | None,
            _bind_with_etag(
                self._invoke(self._api.get_queue_detailed, queue_id=queue_id),
                QueueRecord,
            ),
        )

    async def get_async(self, *, queue_id: str) -> QueueRecord | None:
        """Asynchronously fetch one alert queue by id.

        Args:
            queue_id: Queue identifier.

        Returns:
            The bound queue record, or ``None`` when not found.
        """
        return cast(
            QueueRecord | None,
            _bind_with_etag(
                await self._invoke_async(self._api.get_queue_detailed_async, queue_id=queue_id),
                QueueRecord,
            ),
        )

    def create(
        self,
        *,
        spec: QueueInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> QueueRecord | None:
        """Create an alert queue.

        The service requires ``user_created_queue``, ``queue_status``,
        ``queue_sticky`` and ``strategy_id`` on a create. A typed ``spec``
        that leaves them unset gets ``True``, ``"ACTIVE"`` and ``False`` for
        the first three, and the default strategy of its ``domain_id`` for
        the last (one extra read). A raw ``body`` is sent as is.

        Args:
            spec: Typed queue input.
            body: Advanced escape hatch: a raw or generated ``QueueRep``
                payload sent as is. Mutually exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created bound queue record.

        Raises:
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec names neither a strategy nor a domain with a
                single default strategy, or the server rejects the call.
        """
        if spec is not None and body is None:
            spec = _queue_create_defaults(spec)
            if _needs_strategy(spec):
                strategies = self._domain_strategies(cast(str, spec.domain_id))
                spec = dataclasses.replace(spec, strategy_id=_default_strategy_id(spec, strategies))
        payload = _resolve_body(spec=spec, body=body, noun="queue")
        return cast(
            QueueRecord | None,
            bind_one(
                self._invoke(
                    self._api.create_queue,
                    body=payload,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                QueueRecord,
            ),
        )

    async def create_async(
        self,
        *,
        spec: QueueInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> QueueRecord | None:
        """Asynchronously create an alert queue.

        Fills the same create defaults as :meth:`create`.

        Args:
            spec: Typed queue input.
            body: Raw or generated ``QueueRep`` payload, mutually exclusive
                with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created bound queue record.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        if spec is not None and body is None:
            spec = _queue_create_defaults(spec)
            if _needs_strategy(spec):
                strategies = await self._domain_strategies_async(cast(str, spec.domain_id))
                spec = dataclasses.replace(spec, strategy_id=_default_strategy_id(spec, strategies))
        payload = _resolve_body(spec=spec, body=body, noun="queue")
        return cast(
            QueueRecord | None,
            bind_one(
                await self._invoke_async(
                    self._api.create_queue_async,
                    body=payload,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                QueueRecord,
            ),
        )

    def _domain_strategies(self, domain_id: str) -> builtins.list[StrategyRecord]:
        return bind_page(
            self._invoke(
                self._api.get_strategies_by_domain,
                domain_id=domain_id,
                limit=_STRATEGY_LOOKUP_LIMIT,
            ),
            StrategyRecord,
        ).items

    async def _domain_strategies_async(self, domain_id: str) -> builtins.list[StrategyRecord]:
        return bind_page(
            await self._invoke_async(
                self._api.get_strategies_by_domain_async,
                domain_id=domain_id,
                limit=_STRATEGY_LOOKUP_LIMIT,
            ),
            StrategyRecord,
        ).items

    def update(
        self,
        *,
        queue_id: str,
        spec: QueueInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> QueueRecord | None:
        """Replace an alert queue by id, guarded by ``If-Match``.

        Pass ``if_match=record.etag`` from the :meth:`get` the edit is based on
        to guard the whole read-modify-write. Without it the queue's current
        ETag is read just before the PUT, which only covers the time between
        those two requests. Whether the tenant honours ``If-Match`` on this
        route is not yet verified live.

        Args:
            queue_id: Queue identifier. Filled into ``spec.queue_id`` when the
                spec leaves it empty.
            spec: Typed replacement.
            body: Advanced escape hatch: a raw or generated ``QueueRep``
                payload sent as is. Mutually exclusive with ``spec``.
            if_match: ETag the queue must still have, from ``QueueRecord.etag``.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound queue record.

        Raises:
            AdminConflictError: When the queue changed since the ETag was read
                (HTTP 412).
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec carries a different id, or the server rejects
                the call.
        """
        payload = _resolve_body(spec=_queue_update_spec(queue_id, spec), body=body, noun="queue")
        label = f"queue {queue_id!r}"
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke(self._api.get_queue_detailed, queue_id=queue_id),
        )
        with _update_conflicts(label):
            result = self._invoke(
                self._api.update_queue,
                queue_id=queue_id,
                body=payload,
                if_match=_given(precondition, UNSET),
            )
        return cast(QueueRecord | None, bind_one(result, QueueRecord))

    async def update_async(
        self,
        *,
        queue_id: str,
        spec: QueueInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> QueueRecord | None:
        """Asynchronously replace an alert queue by id, guarded by ``If-Match``.

        Args:
            queue_id: Queue identifier.
            spec: Typed replacement.
            body: Raw or generated ``QueueRep`` payload, mutually exclusive
                with ``spec``.
            if_match: ETag the queue must still have, from ``QueueRecord.etag``.
                Read just before the PUT when omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound queue record.

        Raises:
            AdminConflictError: As for :meth:`update`.
            AdminOperationError: As for :meth:`update`.
        """
        payload = _resolve_body(spec=_queue_update_spec(queue_id, spec), body=body, noun="queue")
        label = f"queue {queue_id!r}"
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke_async(self._api.get_queue_detailed_async, queue_id=queue_id),
        )
        with _update_conflicts(label):
            result = await self._invoke_async(
                self._api.update_queue_async,
                queue_id=queue_id,
                body=payload,
                if_match=_given(precondition, UNSET),
            )
        return cast(QueueRecord | None, bind_one(result, QueueRecord))

    def delete(self, *, queue_id: str) -> None:
        """Delete an alert queue by id.

        The SDK runs no referential pre-check; the server refuses a queue
        that a disposition still reroutes to, and a soft-deleted disposition
        still counts. Clear that disposition's ``reroute_queue_id`` first.

        Args:
            queue_id: Queue identifier.

        Raises:
            AdminNotFoundError: When no queue has that id (HTTP 404).
            AdminConflictError: When the server reports a conflict (HTTP 409).
            AdminOperationError: When the server refuses the delete for any
                other reason, such as a queue a disposition still reroutes to
                (HTTP 400).
        """
        self._invoke(self._api.delete_queue, queue_id=queue_id)

    async def delete_async(self, *, queue_id: str) -> None:
        """Asynchronously delete an alert queue by id.

        Args:
            queue_id: Queue identifier.

        Raises:
            AdminNotFoundError: As for :meth:`delete`.
            AdminConflictError: As for :meth:`delete`.
            AdminOperationError: As for :meth:`delete`.
        """
        await self._invoke_async(self._api.delete_queue_async, queue_id=queue_id)

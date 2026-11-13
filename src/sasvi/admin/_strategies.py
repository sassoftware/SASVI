# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alert strategy configuration records and the ``StrategiesService`` handle."""

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, Any, ClassVar, cast

from .._generated.alerts.models.strategy_rep import StrategyRep
from .._generated.alerts.types import UNSET
from .._service_utils import (
    Page,
    bind_many,
    bind_one,
    bind_page,
    paginate,
    paginate_async,
    pythonize,
)
from ..errors import AdminOperationError
from ..handles import RawBackedHandle, raw_get, raw_str
from ._base import (
    _AdminServiceBase,
    _AlertAdminRecord,
    _bind_with_etag,
    _fill_path_id,
    _first_page,
    _given,
    _given_header,
    _iso,
    _resolve_body,
    _TypedInput,
    _update_conflicts,
)

if TYPE_CHECKING:
    from ..api import AlertsAPI

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class StrategyInput(_TypedInput):
    """Typed input for creating or replacing an alert strategy.

    ``None`` fields are left unset so the server applies its defaults.

    Attributes:
        strategy_name: Display name (required).
        strategy_id: Strategy id; filled from the path on ``update`` when omitted.
        domain_id: Alert domain the strategy belongs to.
        strategy_description: Descriptive text.
        user_created_strategy: Whether the strategy was created by a user.
        strategy_priority: Priority relative to other strategies.
        strategy_status: Lifecycle status (``ACTIVE`` / ``INACTIVE``).
        presentation_mode: How alerts are presented to analysts.
        auto_service_type: Automatic alert-serving mode.
        all_users: Whether every user can work the strategy.
        group_id: Group allowed to work the strategy when not ``all_users``.
        disp_url_template: URL template opened on disposition.
        disp_document_type_name: Document type created on disposition.
        disp_document_type_id: That document type's id.
        score_range_low: Lower bound of the alert score range.
        score_range_high: Upper bound of the alert score range.
        triage_definition_id: Triage definition used to list alerts.
        triage_definition: Inline triage definition, as a raw mapping.
        generate_workspace: Whether a workspace is generated per alert.
        workspace_level: Depth of the generated workspace.
        solution_id: Owning solution id.
        queues: Queues of the strategy, as raw mappings.
    """

    _rep_class: ClassVar[type[Any]] = StrategyRep

    strategy_name: str
    strategy_id: str | None = None
    domain_id: str | None = None
    strategy_description: str | None = None
    user_created_strategy: bool | None = None
    strategy_priority: int | None = None
    strategy_status: str | None = None
    presentation_mode: str | None = None
    auto_service_type: str | None = None
    all_users: bool | None = None
    group_id: str | None = None
    disp_url_template: str | None = None
    disp_document_type_name: str | None = None
    disp_document_type_id: int | None = None
    score_range_low: int | None = None
    score_range_high: int | None = None
    triage_definition_id: str | None = None
    triage_definition: Mapping[str, Any] | None = None
    generate_workspace: bool | None = None
    workspace_level: int | None = None
    solution_id: str | None = None
    queues: Sequence[Mapping[str, Any]] | None = None

    def to_payload(self) -> StrategyRep:
        """Return the generated ``StrategyRep`` (``None`` fields stay ``UNSET``)."""
        return cast(StrategyRep, _TypedInput.to_payload(self))


def _strategy_update_spec(strategy_id: str, spec: StrategyInput | None) -> StrategyInput | None:
    return cast(StrategyInput | None, _fill_path_id(spec, field="strategy_id", value=strategy_id))


class StrategyRecord(_AlertAdminRecord):
    """Curated record for one alert-generation strategy."""

    _hidden_raw_keys = frozenset({"links", "triageDefinition", "triage_definition"})

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"strategy_id={self.strategy_id!r}"]
        if self.strategy_name:
            parts.append(f"name={self.strategy_name!r}")
        if self.domain_id:
            parts.append(f"domain_id={self.domain_id!r}")
        if self.strategy_status:
            parts.append(f"status={self.strategy_status!r}")
        return f"Strategy({', '.join(parts)})"

    @property
    def strategy_id(self) -> str | None:
        """The strategy's identifier."""
        return raw_str(self.raw, "strategy_id", "strategyId", "id")

    @property
    def id(self) -> str | None:
        """The strategy's identifier (alias for ``strategy_id``)."""
        return self.strategy_id

    @property
    def strategy_name(self) -> str | None:
        """The strategy's display name."""
        return raw_str(self.raw, "strategy_name", "strategyName")

    @property
    def domain_id(self) -> str | None:
        """The identifier of the alert domain this strategy belongs to."""
        return raw_str(self.raw, "domain_id", "domainId")

    @property
    def strategy_status(self) -> str | None:
        """The strategy's lifecycle status (e.g. active or inactive)."""
        return raw_str(self.raw, "strategy_status", "strategyStatus")


def _raw_int(raw: Any, *names: str) -> int | None:
    """Return the first of ``names`` that holds a whole number.

    Args:
        raw: Generated payload or mapping.
        *names: Candidate keys, in order.

    Returns:
        The value as an ``int``, or ``None`` when no key holds one.
    """
    for name in names:
        value = raw_get(raw, name)
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            return value
        if isinstance(value, float) and value.is_integer():
            return int(value)
    return None


def _raw_number(raw: Any, name: str) -> float | None:
    """Return a numeric value as a ``float``.

    Args:
        raw: Generated payload or mapping.
        name: Key to read.

    Returns:
        The value, or ``None`` when it is missing, null or not a number.
    """
    value = raw_get(raw, name)
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


class ScenarioRecord(RawBackedHandle):
    """Curated record for one scenario attached to an alert strategy.

    Keys the service sends beyond the properties below stay reachable through
    ``raw`` and ``raw_dict()``.

    Args:
        raw: Generated ``ScenarioRep`` payload or mapping.
    """

    def __init__(self, raw: Any) -> None:
        """Bind the record to a generated scenario payload.

        Args:
            raw: Generated ``ScenarioRep`` payload or mapping.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"scenario_id={self.scenario_id!r}"]
        if self.scenario_name:
            parts.append(f"name={self.scenario_name!r}")
        if self.strategy_id:
            parts.append(f"strategy_id={self.strategy_id!r}")
        return f"Scenario({', '.join(parts)})"

    @property
    def scenario_id(self) -> str | None:
        """The scenario's identifier."""
        return raw_str(self.raw, "scenario_id", "scenarioId", "id")

    @property
    def id(self) -> str | None:
        """The scenario's identifier (alias for ``scenario_id``)."""
        return self.scenario_id

    @property
    def scenario_name(self) -> str | None:
        """The scenario's display name."""
        return raw_str(self.raw, "scenario_name", "scenarioName")

    @property
    def scenario_description(self) -> str | None:
        """The scenario's descriptive text, or ``None`` when the service sends none."""
        return raw_str(self.raw, "scenario_description", "scenarioDescription")

    @property
    def strategy_id(self) -> str | None:
        """The identifier of the strategy the scenario is attached to."""
        return raw_str(self.raw, "strategy_id", "strategyId")

    @property
    def version(self) -> int | None:
        """The scenario's version number."""
        return _raw_int(self.raw, "version")


class QueueMetricsRecord(RawBackedHandle):
    """Today's alert counts and ages for one queue of a strategy.

    Args:
        raw: Generated ``QueueMetricsRep`` payload or mapping.
    """

    def __init__(self, raw: Any) -> None:
        """Bind the record to a generated queue-metrics payload.

        Args:
            raw: Generated ``QueueMetricsRep`` payload or mapping.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"queue_id={self.queue_id!r}"]
        if self.queue_name:
            parts.append(f"name={self.queue_name!r}")
        parts.append(f"active_alerts={self.active_alerts!r}")
        return f"QueueMetrics({', '.join(parts)})"

    @property
    def queue_id(self) -> str | None:
        """The identifier of the queue the metrics describe."""
        return raw_str(self.raw, "id")

    @property
    def id(self) -> str | None:
        """The identifier of the queue the metrics describe (alias for ``queue_id``)."""
        return self.queue_id

    @property
    def queue_name(self) -> str | None:
        """The queue's display name."""
        return raw_str(self.raw, "name")

    @property
    def active_alerts(self) -> int | None:
        """The number of active alerts in the queue."""
        return _raw_int(self.raw, "active_alerts")

    @property
    def num_serviceable(self) -> int | None:
        """The number of alerts an analyst can be served from the queue."""
        return _raw_int(self.raw, "num_serviceable")

    @property
    def high_count(self) -> int | None:
        """The number of alerts in the high score band."""
        return _raw_int(self.raw, "high_count")

    @property
    def med_count(self) -> int | None:
        """The number of alerts in the medium score band."""
        return _raw_int(self.raw, "med_count")

    @property
    def low_count(self) -> int | None:
        """The number of alerts in the low score band."""
        return _raw_int(self.raw, "low_count")

    @property
    def none_count(self) -> int | None:
        """The number of alerts outside every score band."""
        return _raw_int(self.raw, "none_count")

    @property
    def unscored_count(self) -> int | None:
        """The number of alerts that have no score."""
        return _raw_int(self.raw, "unscored_count")

    @property
    def median_score(self) -> float | None:
        """The median alert score, or ``None`` when the queue has none to report."""
        return _raw_number(self.raw, "median_score")

    @property
    def median_age_hours(self) -> float | None:
        """The median alert age in hours (``median_age`` on the wire)."""
        return _raw_number(self.raw, "median_age")

    @property
    def oldest_age_hours(self) -> float | None:
        """The age of the oldest alert in hours (``oldest`` on the wire)."""
        return _raw_number(self.raw, "oldest")


def _metrics_day(today: date | datetime | str | None) -> str:
    """Render the ``today`` query value of the queue-metrics read.

    Args:
        today: The day the metrics are for. A ``datetime`` names the instant
            the day starts; a ``date`` and ``None`` mean midnight UTC.

    Returns:
        The query value.

    Raises:
        AdminOperationError: When ``today`` is a naive ``datetime``.
    """
    if today is None:
        today = datetime.now(timezone.utc).date()
    if isinstance(today, str | datetime):
        return _iso(today)
    return f"{today.isoformat()}T00:00:00Z"


def _strategy_page_size(batch_size: int, limit: int | None) -> int:
    """Resolve the page size ``list_all`` walks with, refusing one that cannot advance.

    Args:
        batch_size: The plane-wide page size keyword.
        limit: The older spelling, which wins when given.

    Returns:
        The page size to request.

    Raises:
        AdminOperationError: When the page size is not positive.
    """
    page_size = batch_size if limit is None else limit
    if page_size <= 0:
        raise AdminOperationError("batch_size must be greater than 0")
    return page_size


class StrategiesService(_AdminServiceBase):
    """Service for listing and inspecting alert-generation strategies."""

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
    ) -> builtins.list[StrategyRecord]:
        """List alert strategies.

        Reads one page. A WARNING is logged when the server reports more
        strategies than the page holds and neither ``start`` nor ``limit``
        was passed. :meth:`list_all` reads every page.

        Args:
            user_id: Optional user id for strategy filtering.
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound strategy records for one page.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # This service had `list_page` before the WARNING pass, so
        # the pass skipped it and `list()` handed back the server's 10-row
        # default page with nothing to say 27 more existed.
        return _first_page(
            self.list_page(
                user_id=user_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="alert strategies",
            start=start,
            limit=limit,
        )

    def list_page(
        self,
        *,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[StrategyRecord]:
        """Fetch one page of strategies, keeping the server's reported count.

        ``page.items`` holds the records and ``page.total`` the number of
        strategies the server reports for the whole listing.

        Args:
            user_id: Optional user id for strategy filtering.
            start: Optional zero-based page offset.
            limit: Optional maximum number of strategies to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound strategy records with the server's total.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # `list()` used to bind straight to a list, which threw the
        # collection envelope away. The paginator then had no total and stopped
        # on the first page the server clamped short of the requested limit.
        return bind_page(
            self._invoke(
                self._api.get_all_strategies,
                user_id=_given(user_id, UNSET),
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            StrategyRecord,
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
    ) -> builtins.list[StrategyRecord]:
        """Asynchronously list alert strategies.

        Args:
            user_id: Optional user id for strategy filtering.
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound strategy records for one page.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # This twin still bound to a bare list after the sync side moved
        # onto `list_page`, so an async caller had no server count
        # and no `list_all_async` to read past the first page with.
        return _first_page(
            await self.list_page_async(
                user_id=user_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="alert strategies",
            start=start,
            limit=limit,
            reader="list_all_async()",
        )

    async def list_page_async(
        self,
        *,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[StrategyRecord]:
        """Async variant of :meth:`list_page`.

        Args:
            user_id: Optional user id for strategy filtering.
            start: Optional zero-based page offset.
            limit: Optional maximum number of strategies to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound strategy records with the server's total.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return bind_page(
            await self._invoke_async(
                self._api.get_all_strategies_async,
                user_id=_given(user_id, UNSET),
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
                accept_item=_given_header(accept_item, UNSET),
            ),
            StrategyRecord,
        )

    def get(self, *, strategy_id: str) -> StrategyRecord | None:
        """Fetch one alert strategy by id.

        Args:
            strategy_id: Strategy identifier.

        Returns:
            The bound strategy record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # The only single read was the raw `get_strategies` operation,
        # whose `Error2 | StrategyRep | ValidationFailure` result every caller
        # had to unpick, and an unpicked error payload reads like a strategy
        # with no fields.
        return _bind_with_etag(
            self._invoke(self._api.get_strategies_detailed, strategy_id=strategy_id),
            StrategyRecord,
        )

    async def get_async(self, *, strategy_id: str) -> StrategyRecord | None:
        """Asynchronously fetch one alert strategy by id.

        Args:
            strategy_id: Strategy identifier.

        Returns:
            The bound strategy record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return _bind_with_etag(
            await self._invoke_async(
                self._api.get_strategies_detailed_async, strategy_id=strategy_id
            ),
            StrategyRecord,
        )

    def list_all(
        self,
        *,
        user_id: str | None = None,
        batch_size: int = 100,
        max_items: int | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[StrategyRecord]:
        """List every alert strategy, paging until exhausted.

        Args:
            user_id: Optional user id for strategy filtering.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            start: Optional initial zero-based page offset.
            limit: Older spelling of ``batch_size``; wins when given.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound strategy records across all result pages.

        Raises:
            AdminOperationError: When the page size is not positive, or the
                server rejects a page.
            IncompleteListingError: When the listing cannot be finished because
                the server stopped advancing or the page cap was reached. The
                offset to resume from is on the error.
        """
        # Every sibling takes `batch_size`/`max_items`; this one took
        # `limit` as the page size and nothing as a ceiling, so the guide's
        # `list_all(batch_size=25)` was a TypeError here. `limit` stays as the
        # older spelling so existing callers keep working.
        page_size = _strategy_page_size(batch_size, limit)

        # This loop carried its own page cap and repeat guard,
        # and both ended in a WARNING and a truncated list. The shared paginator
        # owns that policy and raises IncompleteListingError, so a caller can
        # tell a complete strategy list from a partial one.
        return list(
            paginate(
                lambda page_start, page_limit: self.list_page(
                    user_id=user_id,
                    start=page_start,
                    limit=page_limit,
                    sort_by=sort_by,
                    filter_=filter_,
                    accept_item=accept_item,
                ),
                page_size=page_size,
                max_items=max_items,
                start=0 if start is None else start,
                id_of=lambda record: record.id,
                label="Strategy",
            )
        )

    async def list_all_async(
        self,
        *,
        user_id: str | None = None,
        batch_size: int = 100,
        max_items: int | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[StrategyRecord]:
        """Async variant of :meth:`list_all`.

        Args:
            user_id: Optional user id for strategy filtering.
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            start: Optional initial zero-based page offset.
            limit: Older spelling of ``batch_size``; wins when given.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound strategy records across all result pages.

        Raises:
            AdminOperationError: As for :meth:`list_all`.
            IncompleteListingError: As for :meth:`list_all`.
        """
        page_size = _strategy_page_size(batch_size, limit)

        async def fetch(page_start: int, page_limit: int) -> Page[StrategyRecord]:
            return await self.list_page_async(
                user_id=user_id,
                start=page_start,
                limit=page_limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            )

        return [
            record
            async for record in paginate_async(
                fetch,
                page_size=page_size,
                max_items=max_items,
                start=0 if start is None else start,
                id_of=lambda record: record.id,
                label="Strategy",
            )
        ]

    def create(
        self,
        *,
        spec: StrategyInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> StrategyRecord | None:
        """Create an alert strategy.

        Args:
            spec: Typed strategy input.
            body: Advanced escape hatch: a raw or generated ``StrategyRep``
                payload sent as is. Mutually exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created bound strategy record.

        Raises:
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, or the server rejects the call.
        """
        payload = _resolve_body(spec=spec, body=body, noun="strategy")
        return cast(
            StrategyRecord | None,
            bind_one(
                self._invoke(
                    self._api.create_strategy,
                    body=payload,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                StrategyRecord,
            ),
        )

    async def create_async(
        self,
        *,
        spec: StrategyInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> StrategyRecord | None:
        """Asynchronously create an alert strategy.

        Args:
            spec: Typed strategy input.
            body: Raw or generated ``StrategyRep`` payload, mutually
                exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created bound strategy record.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        payload = _resolve_body(spec=spec, body=body, noun="strategy")
        return cast(
            StrategyRecord | None,
            bind_one(
                await self._invoke_async(
                    self._api.create_strategy_async,
                    body=payload,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                StrategyRecord,
            ),
        )

    def update(
        self,
        *,
        strategy_id: str,
        spec: StrategyInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        if_unmodified_since: str | None = None,
        force: bool = False,
    ) -> StrategyRecord | None:
        """Replace an alert strategy by id, guarded by ``If-Match``.

        Pass ``if_match=record.etag`` from the :meth:`get` the edit is based on
        to guard the whole read-modify-write. Without it the strategy's current
        ETag is read just before the PUT, which only covers the time between
        those two requests. Whether the tenant honours ``If-Match`` on this
        route is not yet verified live, so the SDK compares the ETags itself.

        Args:
            strategy_id: Strategy identifier. Filled into
                ``spec.strategy_id`` when the spec leaves it empty.
            spec: Typed replacement.
            body: Advanced escape hatch: a raw or generated ``StrategyRep``
                payload sent as is. Mutually exclusive with ``spec``.
            if_match: ETag the strategy must still have, from
                ``StrategyRecord.etag``.
            if_unmodified_since: Optional optimistic-lock timestamp, sent as
                given.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound strategy record.

        Raises:
            AdminConflictError: When the strategy changed since the ETag was
                read (HTTP 412).
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec carries a different id, or the server rejects
                the call.
        """
        payload = _resolve_body(
            spec=_strategy_update_spec(strategy_id, spec), body=body, noun="strategy"
        )
        # `updateStrategy` declares `If-Match` in the spec, so the patch that
        # added `If-Match` to the alert-plane PUTs skipped it, and the stale-ETag
        # check covered only the eight patched routes. This update
        # stayed a blind full-replace PUT: no pre-read, a stale caller ETag sent
        # as given, and no `force`. Two admins editing one strategy overwrote
        # each other, and a strategy routes alerts to queues.
        label = f"strategy {strategy_id!r}"
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke(self._api.get_strategies_detailed, strategy_id=strategy_id),
        )
        with _update_conflicts(label):
            result = self._invoke(
                self._api.update_strategy,
                strategy_id=strategy_id,
                body=payload,
                if_match=_given(precondition, UNSET),
                if_unmodified_since=_given(if_unmodified_since, UNSET),
            )
        return cast(StrategyRecord | None, bind_one(result, StrategyRecord))

    async def update_async(
        self,
        *,
        strategy_id: str,
        spec: StrategyInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        if_unmodified_since: str | None = None,
        force: bool = False,
    ) -> StrategyRecord | None:
        """Asynchronously replace an alert strategy by id, guarded by ``If-Match``.

        Args:
            strategy_id: Strategy identifier.
            spec: Typed replacement.
            body: Raw or generated ``StrategyRep`` payload, mutually
                exclusive with ``spec``.
            if_match: ETag the strategy must still have, from
                ``StrategyRecord.etag``. Read just before the PUT when omitted.
            if_unmodified_since: Optional optimistic-lock timestamp, sent as
                given.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated bound strategy record.

        Raises:
            AdminConflictError: As for :meth:`update`.
            AdminOperationError: As for :meth:`update`.
        """
        payload = _resolve_body(
            spec=_strategy_update_spec(strategy_id, spec), body=body, noun="strategy"
        )
        label = f"strategy {strategy_id!r}"
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            fetch=lambda: self._invoke_async(
                self._api.get_strategies_detailed_async, strategy_id=strategy_id
            ),
        )
        with _update_conflicts(label):
            result = await self._invoke_async(
                self._api.update_strategy_async,
                strategy_id=strategy_id,
                body=payload,
                if_match=_given(precondition, UNSET),
                if_unmodified_since=_given(if_unmodified_since, UNSET),
            )
        return cast(StrategyRecord | None, bind_one(result, StrategyRecord))

    def delete(self, *, strategy_id: str) -> None:
        """Delete an alert strategy by id.

        The SDK runs no referential pre-check; the server refuses a strategy
        that is still in use.

        Args:
            strategy_id: Strategy identifier.

        Raises:
            AdminNotFoundError: When no strategy has that id (HTTP 404).
            AdminConflictError: When the server reports a conflict (HTTP 409).
            AdminOperationError: When the server refuses the delete for any
                other reason (HTTP 400).
        """
        self._invoke(self._api.delete_strategy, strategy_id=strategy_id)

    async def delete_async(self, *, strategy_id: str) -> None:
        """Asynchronously delete an alert strategy by id.

        Args:
            strategy_id: Strategy identifier.

        Raises:
            AdminNotFoundError: As for :meth:`delete`.
            AdminConflictError: As for :meth:`delete`.
            AdminOperationError: As for :meth:`delete`.
        """
        await self._invoke_async(self._api.delete_strategy_async, strategy_id=strategy_id)

    def alerts(
        self,
        *,
        strategy_id: str,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> object | None:
        """List alerts currently associated with one strategy.

        Args:
            strategy_id: Strategy identifier.
            user_id: Optional user id for filtering.
            start: Optional zero-based page offset.
            limit: Optional maximum number of alerts to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            The generated alert collection payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke(
                self._api.get_alerts_by_strategy,
                strategy_id=strategy_id,
                user_id=_given(user_id, UNSET),
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
            )
        )

    async def alerts_async(
        self,
        *,
        strategy_id: str,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> object | None:
        """Asynchronously list alerts currently associated with one strategy.

        Args:
            strategy_id: Strategy identifier.
            user_id: Optional user id for filtering.
            start: Optional zero-based page offset.
            limit: Optional maximum number of alerts to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            The generated alert collection payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_async(
                self._api.get_alerts_by_strategy_async,
                strategy_id=strategy_id,
                user_id=_given(user_id, UNSET),
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
            )
        )

    def extended_alerts(self, *, strategy_id: str, body: Any) -> object | None:
        """Fetch extended alert data for one strategy.

        Args:
            strategy_id: Strategy identifier.
            body: Raw or generated extended-alert request payload.

        Returns:
            The generated extended-alert response payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke(
                self._api.get_extended_alerts_by_strategy,
                strategy_id=strategy_id,
                body=body,
            )
        )

    async def extended_alerts_async(self, *, strategy_id: str, body: Any) -> object | None:
        """Asynchronously fetch extended alert data for one strategy.

        Args:
            strategy_id: Strategy identifier.
            body: Raw or generated extended-alert request payload.

        Returns:
            The generated extended-alert response payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_async(
                self._api.get_extended_alerts_by_strategy_async,
                strategy_id=strategy_id,
                body=body,
            )
        )

    def scenario_fired_events(
        self,
        *,
        strategy_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> object | None:
        """List active scenario-fired events for one strategy.

        Args:
            strategy_id: Strategy identifier.
            start: Optional zero-based page offset.
            limit: Optional maximum number of items to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            The generated scenario-fired-event collection payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke(
                self._api.get_active_scenario_fired_events_by_strategy,
                strategy_id=strategy_id,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
            )
        )

    async def scenario_fired_events_async(
        self,
        *,
        strategy_id: str,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> object | None:
        """Asynchronously list active scenario-fired events for one strategy.

        Args:
            strategy_id: Strategy identifier.
            start: Optional zero-based page offset.
            limit: Optional maximum number of items to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            The generated scenario-fired-event collection payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_async(
                self._api.get_active_scenario_fired_events_by_strategy_async,
                strategy_id=strategy_id,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
                sort_by=_given(sort_by, UNSET),
                filter_=_given(filter_, UNSET),
            )
        )

    def scenarios(
        self,
        *,
        strategy_id: str,
        start: int | None = None,
        limit: int | None = None,
    ) -> Page[ScenarioRecord]:
        """List one page of the scenarios attached to a strategy.

        ``page.items`` holds the records and ``page.total`` the number of
        scenarios the server reports for the strategy. An unknown strategy
        answers an empty page, not an error.

        Args:
            strategy_id: Strategy identifier.
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.

        Returns:
            One page of bound scenario records with the server's total.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # This returned the pythonized collection as `object | None`, and
        # the spec typed its rows as alerts, so a caller got a dict whose rows
        # had to be read by wire key.
        return bind_page(
            self._invoke(
                self._api.get_scenarios_by_strategy,
                strategy_id=strategy_id,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
            ),
            ScenarioRecord,
        )

    async def scenarios_async(
        self,
        *,
        strategy_id: str,
        start: int | None = None,
        limit: int | None = None,
    ) -> Page[ScenarioRecord]:
        """Async variant of :meth:`scenarios`.

        Args:
            strategy_id: Strategy identifier.
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.

        Returns:
            One page of bound scenario records with the server's total.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return bind_page(
            await self._invoke_async(
                self._api.get_scenarios_by_strategy_async,
                strategy_id=strategy_id,
                start=_given(start, UNSET),
                limit=_given(limit, UNSET),
            ),
            ScenarioRecord,
        )

    def queue_metrics(
        self,
        *,
        strategy_id: str,
        today: date | datetime | str | None = None,
    ) -> builtins.list[QueueMetricsRecord]:
        """Read today's alert counts and ages for each queue of a strategy.

        An unknown strategy answers an empty list, not an error.

        Args:
            strategy_id: Strategy identifier.
            today: The day the metrics are for. ``None`` and a ``date`` mean
                midnight UTC of that day. Pass an aware ``datetime`` for the
                instant the day starts in another time zone. A string is sent
                as given.

        Returns:
            One bound record per queue.

        Raises:
            AdminOperationError: When ``today`` is a naive ``datetime``, or the
                server rejects the call.
        """
        # The raw operation requires `today` in a format the spec does
        # not state, and returns rows with no declared field.
        return bind_many(
            self._invoke(
                self._api.get_queue_metrics_by_strategy,
                strategy_id=strategy_id,
                today=_metrics_day(today),
            ),
            QueueMetricsRecord,
        )

    async def queue_metrics_async(
        self,
        *,
        strategy_id: str,
        today: date | datetime | str | None = None,
    ) -> builtins.list[QueueMetricsRecord]:
        """Async variant of :meth:`queue_metrics`.

        Args:
            strategy_id: Strategy identifier.
            today: The day the metrics are for. ``None`` and a ``date`` mean
                midnight UTC of that day. Pass an aware ``datetime`` for the
                instant the day starts in another time zone. A string is sent
                as given.

        Returns:
            One bound record per queue.

        Raises:
            AdminOperationError: As for :meth:`queue_metrics`.
        """
        return bind_many(
            await self._invoke_async(
                self._api.get_queue_metrics_by_strategy_async,
                strategy_id=strategy_id,
                today=_metrics_day(today),
            ),
            QueueMetricsRecord,
        )

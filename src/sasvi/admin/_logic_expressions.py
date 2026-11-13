# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Logic expressions: the conditions that make up an alert routing rule.

Wraps the alert service's ``/logicExpressions`` collection. Each expression
belongs to one routing rule and compares one property (``property_name``)
against ``value_text`` with a ``condition_code`` such as ``EQ``. The spec keeps
``condition_code`` a free string, so no closed set is enforced here.

``PUT /logicExpressions/{id}`` documents 412 and 428 responses but the spec
declares no precondition header. The generator adds ``If-Match`` to the
operation, ``get`` keeps the response ``ETag`` on the record, and ``update``
sends it. The alert service accepts a PUT whose ``If-Match`` names an older
ETag (live-verified 2026-09-18), so ``update`` reads the current ETag just
before the PUT and raises ``AdminConflictError`` itself when the caller's
``if_match`` is stale; a 409 or 412 from the server maps to the same error.
"""

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, cast

from .._generated.alerts.models.logic_expression_rep import LogicExpressionRep
from .._generated.alerts.types import UNSET
from .._service_utils import Page, bind_page, paginate, paginate_async, pythonize
from .._typing import JsonObject
from ..errors import AdminNotFoundError, AdminOperationError
from ..handles import raw_str
from ._base import (
    _AdminServiceBase,
    _AlertAdminRecord,
    _bind_with_etag,
    _fill_path_id,
    _first_page,
    _given,
    _given_header,
    _require_payload,
    _resolve_body,
    _TypedInput,
    _update_conflicts,
)

if TYPE_CHECKING:
    from ..api import AlertsAPI

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class LogicExpressionInput(_TypedInput):
    """Typed input for creating or replacing a logic expression.

    Attributes:
        routing_rule_id: The routing rule the expression belongs to.
        property_name: The alert or event property the condition reads.
        condition_code: The comparison operator (``EQ`` is the only value
            observed; the spec leaves it open).
        value_text: The value compared against, if the condition needs one.
        logic_expression_id: The expression id; filled from the path on
            ``update`` when omitted.
    """

    _rep_class: ClassVar[type[Any]] = LogicExpressionRep

    routing_rule_id: str
    property_name: str
    condition_code: str
    value_text: str | None = None
    logic_expression_id: str | None = None

    def to_payload(self) -> LogicExpressionRep:
        """Return the generated ``LogicExpressionRep`` (``None`` fields stay ``UNSET``)."""
        return cast(LogicExpressionRep, _TypedInput.to_payload(self))


class LogicExpressionRecord(_AlertAdminRecord):
    """Curated record for one logic expression."""

    _hidden_raw_keys = frozenset({"links"})

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"logic_expression_id={self.logic_expression_id!r}"]
        if self.property_name:
            parts.append(f"property={self.property_name!r}")
        if self.condition_code:
            parts.append(f"condition={self.condition_code!r}")
        if self.value_text is not None:
            parts.append(f"value={self.value_text!r}")
        return f"LogicExpression({', '.join(parts)})"

    @property
    def logic_expression_id(self) -> str | None:
        """The expression's identifier."""
        return raw_str(self.raw, "logic_expression_id", "logicExpressionId", "id")

    @property
    def id(self) -> str | None:
        """The expression's identifier (alias for ``logic_expression_id``)."""
        return self.logic_expression_id

    @property
    def routing_rule_id(self) -> str | None:
        """The routing rule the expression belongs to."""
        return raw_str(self.raw, "routing_rule_id", "routingRuleId")

    @property
    def property_name(self) -> str | None:
        """The property the condition reads."""
        return raw_str(self.raw, "property_name", "propertyName")

    @property
    def condition_code(self) -> str | None:
        """The comparison operator."""
        return raw_str(self.raw, "condition_code", "conditionCode")

    @property
    def value_text(self) -> str | None:
        """The value compared against."""
        return raw_str(self.raw, "value_text", "valueText")

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the expression."""
        return {
            "logic_expression_id": self.logic_expression_id,
            "routing_rule_id": self.routing_rule_id,
            "property_name": self.property_name,
            "condition_code": self.condition_code,
            "value_text": self.value_text,
        }


class LogicExpressionsService(_AdminServiceBase):
    """List, inspect, create, replace and delete routing-rule logic expressions.

    Available as ``client.admin.logic_expressions``.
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
        accept_item: str | None = None,
    ) -> builtins.list[LogicExpressionRecord]:
        """List logic expressions (one page).

        A WARNING is logged when the server reports more expressions than the
        page holds and neither ``start`` nor ``limit`` was passed.
        :meth:`list_all` reads every page.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression, e.g. ``eq(routingRuleId,'...')``.
            accept_item: Optional accept header override.

        Returns:
            Bound expression records.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        # `list_page` predates the WARNING pass, which skipped this
        # service; the first page came back looking complete.
        return _first_page(
            self._list_page(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="logic expressions",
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
        accept_item: str | None = None,
    ) -> builtins.list[LogicExpressionRecord]:
        """Async variant of :meth:`list`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound expression records.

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
            label="logic expressions",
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
    ) -> Page[LogicExpressionRecord]:
        """Fetch one page, keeping the server's reported collection count.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound records with the server's total.
        """
        # `list()` bound straight to a list, which threw the collection
        # envelope away. The paginator then had no total and stopped on the
        # first page the server clamped short of the requested limit.
        return bind_page(
            self._invoke(
                self._api.get_collection,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            ),
            LogicExpressionRecord,
        )

    async def _list_page_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[LogicExpressionRecord]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound records with the server's total.
        """
        return bind_page(
            await self._invoke_async(
                self._api.get_collection_async,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            ),
            LogicExpressionRecord,
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[LogicExpressionRecord]:
        """List every logic expression, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound expression records across every page.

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
                id_of=lambda record: record.logic_expression_id,
                label="logic expressions",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[LogicExpressionRecord]:
        """Async variant of :meth:`list_all`.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound expression records across every page.

        Raises:
            AdminOperationError: As for :meth:`list_all`.
        """
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")

        async def fetch(start: int, limit: int) -> Page[LogicExpressionRecord]:
            return await self._list_page_async(
                start=start, limit=limit, sort_by=sort_by, filter_=filter_
            )

        return [
            record
            async for record in paginate_async(
                fetch,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.logic_expression_id,
                label="logic expressions",
            )
        ]

    def get(self, *, logic_expression_id: str) -> LogicExpressionRecord | None:
        """Fetch one logic expression by id.

        Args:
            logic_expression_id: Expression identifier.

        Returns:
            The bound record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            LogicExpressionRecord | None,
            _bind_with_etag(
                self._invoke(
                    self._api.get_logic_expression_detailed, logic_expression_id=logic_expression_id
                ),
                LogicExpressionRecord,
            ),
        )

    async def get_async(self, *, logic_expression_id: str) -> LogicExpressionRecord | None:
        """Async variant of :meth:`get`.

        Args:
            logic_expression_id: Expression identifier.

        Returns:
            The bound record, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            LogicExpressionRecord | None,
            _bind_with_etag(
                await self._invoke_async(
                    self._api.get_logic_expression_detailed_async,
                    logic_expression_id=logic_expression_id,
                ),
                LogicExpressionRecord,
            ),
        )

    def create(
        self,
        *,
        spec: LogicExpressionInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> LogicExpressionRecord:
        """Create a logic expression.

        Args:
            spec: Typed input.
            body: Advanced escape hatch: a raw ``LogicExpressionRep`` mapping
                or generated model. Mutually exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created record.

        Raises:
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the server rejects the call, or it returns no payload.
        """
        payload = _resolve_body(spec=spec, body=body, noun="logic expression")
        result = self._invoke(
            self._api.create_logic_expression,
            body=payload,
            accept_item=_given_header(accept_item, UNSET),
        )
        return LogicExpressionRecord(
            _require_payload(result, action="Creating the logic expression")
        )

    async def create_async(
        self,
        *,
        spec: LogicExpressionInput | None = None,
        body: Any | None = None,
        accept_item: str | None = None,
    ) -> LogicExpressionRecord:
        """Async variant of :meth:`create`.

        Args:
            spec: Typed input.
            body: Raw payload, mutually exclusive with ``spec``.
            accept_item: Optional accept header override.

        Returns:
            The created record.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        payload = _resolve_body(spec=spec, body=body, noun="logic expression")
        result = await self._invoke_async(
            self._api.create_logic_expression_async,
            body=payload,
            accept_item=_given_header(accept_item, UNSET),
        )
        return LogicExpressionRecord(
            _require_payload(result, action="Creating the logic expression")
        )

    @staticmethod
    def _merge_update(
        current: LogicExpressionRecord | None,
        spec: LogicExpressionInput,
        *,
        logic_expression_id: str,
    ) -> LogicExpressionRep:
        if current is None:
            raise AdminNotFoundError(
                f"Logic expression {logic_expression_id!r} was not found",
                remediation="List client.admin.logic_expressions to find the id.",
            )
        merged: dict[str, Any] = dict(cast(Mapping[str, Any], current.raw_dict()))
        merged.update(spec._wire())
        merged["logicExpressionId"] = logic_expression_id
        return LogicExpressionRep.from_dict(merged)

    @staticmethod
    def _update_spec(
        logic_expression_id: str, spec: LogicExpressionInput | None
    ) -> LogicExpressionInput | None:
        return cast(
            LogicExpressionInput | None,
            _fill_path_id(spec, field="logic_expression_id", value=logic_expression_id),
        )

    def update(
        self,
        *,
        logic_expression_id: str,
        spec: LogicExpressionInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> LogicExpressionRecord:
        """Replace a logic expression (``PUT /logicExpressions/{id}``).

        With ``spec`` the current expression is fetched first and the typed
        fields laid over it: the service requires the audit fields
        (``modifiedTimeStamp`` and friends) to be echoed back (live-verified
        2026-09-13), so a bare typed body would be rejected. ``body`` is sent
        as is.

        The PUT carries ``If-Match``. With ``spec`` it is the ETag of the fetch
        the merge is built on. With ``body`` pass ``if_match=record.etag`` from
        the :meth:`get` the body came from; without it the ETag is read just
        before the PUT, which only covers the time between those two requests.
        Whether the tenant honours ``If-Match`` on this route is not yet
        verified live.

        Args:
            logic_expression_id: Expression identifier. Filled into
                ``spec.logic_expression_id`` when the spec leaves it empty.
            spec: Typed replacement.
            body: Advanced escape hatch: a raw ``LogicExpressionRep`` mapping
                or generated model. Mutually exclusive with ``spec``.
            if_match: ETag the expression must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated record.

        Raises:
            AdminConflictError: When the expression changed since the ETag was read
                (HTTP 412).
            AdminNotFoundError: When the expression does not exist.
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec carries a different id, the server rejects the
                call, or it returns no payload.
        """
        typed = self._update_spec(logic_expression_id, spec)
        payload = _resolve_body(spec=typed, body=body, noun="logic expression")
        current: LogicExpressionRecord | None = None
        if typed is not None:
            current = self.get(logic_expression_id=logic_expression_id)
            payload = self._merge_update(current, typed, logic_expression_id=logic_expression_id)
        label = f"logic expression {logic_expression_id!r}"
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            # The merge above is the read this write depends on, so its ETag
            # is the one to guard with.
            current=current,
            fetch=lambda: self._invoke(
                self._api.get_logic_expression_detailed, logic_expression_id=logic_expression_id
            ),
        )
        with _update_conflicts(label):
            result = self._invoke(
                self._api.update,
                logic_expression_id=logic_expression_id,
                body=payload,
                if_match=_given(precondition, UNSET),
            )
        return LogicExpressionRecord(
            _require_payload(result, action="Updating the logic expression")
        )

    async def update_async(
        self,
        *,
        logic_expression_id: str,
        spec: LogicExpressionInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> LogicExpressionRecord:
        """Async variant of :meth:`update`.

        Args:
            logic_expression_id: Expression identifier.
            spec: Typed replacement.
            body: Raw payload, mutually exclusive with ``spec``.
            if_match: ETag the expression must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and overwrite whatever is there. Logs
                a WARNING. Wins over ``if_match``.

        Returns:
            The updated record.

        Raises:
            AdminConflictError: When the expression changed since the ETag was read
                (HTTP 412).
            AdminNotFoundError: When the expression does not exist.
            AdminOperationError: As for :meth:`update`.
        """
        typed = self._update_spec(logic_expression_id, spec)
        payload = _resolve_body(spec=typed, body=body, noun="logic expression")
        current: LogicExpressionRecord | None = None
        if typed is not None:
            current = await self.get_async(logic_expression_id=logic_expression_id)
            payload = self._merge_update(current, typed, logic_expression_id=logic_expression_id)
        label = f"logic expression {logic_expression_id!r}"
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            current=current,
            fetch=lambda: self._invoke_async(
                self._api.get_logic_expression_detailed_async,
                logic_expression_id=logic_expression_id,
            ),
        )
        with _update_conflicts(label):
            result = await self._invoke_async(
                self._api.update_async,
                logic_expression_id=logic_expression_id,
                body=payload,
                if_match=_given(precondition, UNSET),
            )
        return LogicExpressionRecord(
            _require_payload(result, action="Updating the logic expression")
        )

    def delete(self, *, logic_expression_id: str) -> None:
        """Delete a logic expression by id.

        Args:
            logic_expression_id: Expression identifier.

        Raises:
            AdminNotFoundError: When the expression does not exist.
            AdminOperationError: When the server rejects the call.
        """
        pythonize(
            self._invoke(self._api.delete_logic_expression, logic_expression_id=logic_expression_id)
        )

    async def delete_async(self, *, logic_expression_id: str) -> None:
        """Async variant of :meth:`delete`.

        Args:
            logic_expression_id: Expression identifier.

        Raises:
            AdminNotFoundError: When the expression does not exist.
            AdminOperationError: When the server rejects the call.
        """
        pythonize(
            await self._invoke_async(
                self._api.delete_logic_expression_async, logic_expression_id=logic_expression_id
            )
        )


__all__ = [
    "LogicExpressionInput",
    "LogicExpressionRecord",
    "LogicExpressionsService",
]

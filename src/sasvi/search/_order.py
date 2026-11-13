# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Sort order input: how summary and table hits are ordered.

Owns ``Order`` and the ``OrderExpr`` it builds, the ``"field:desc"`` string
shorthand, the coercion of every accepted sort input into one order payload,
and the rule that qualifies an unqualified order field with the search's single
entity type.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Literal, TypeAlias, cast

from .._generated.sand.models.visualization_request_order import VisualizationRequestOrder
from .._typing import JsonObject
from ..errors import (
    InvalidSearchInputError,
)
from ._wire import OrderDirection


@dataclass(frozen=True)
class OrderEntry:
    """One field-direction entry inside a multi-field order expression."""

    name: str
    direction: OrderDirection = "ascending"
    entity_type: str | None = None

    def to_payload(self) -> JsonObject:
        """Render this order entry to a SAND order-field payload."""
        payload: dict[str, Any] = {"name": self.name, "direction": self.direction}
        if self.entity_type is not None:
            payload["entityType"] = self.entity_type
        return payload


@dataclass(frozen=True)
class OrderExpr:
    """Typed sort specification compiled to a SAND ``visualizationRequestOrder``.

    Build via :class:`Order` factories (``Order.relevance()`` / ``Order.doc()``
    / ``Order.field("name", direction="descending")`` /
    ``Order.compose(...)``), or via the string sugar accepted by
    :meth:`Search.sort` (e.g. ``.sort("created:desc,score:desc")``).
    """

    type_: Literal["doc", "score", "field"]
    direction: OrderDirection | None = None
    fields: tuple[OrderEntry, ...] = ()

    def to_payload(self) -> JsonObject:
        """Render this sort spec to a SAND ``visualizationRequestOrder`` payload."""
        payload: dict[str, Any] = {"type": self.type_}
        if self.direction is not None:
            payload["direction"] = self.direction
        if self.fields:
            payload["fields"] = [entry.to_payload() for entry in self.fields]
        return payload

    def to_dict(self) -> JsonObject:  # noqa: D401 — matches the SAND naming pattern
        """Return a snapshot of the order expression."""
        return self.to_payload()


_ORDER_DIRECTION_ALIASES: dict[str, OrderDirection] = {
    "asc": "ascending",
    "ascending": "ascending",
    "desc": "descending",
    "descending": "descending",
}


def _parse_order_direction(token: str) -> OrderDirection:
    normalized = token.strip().lower()
    if normalized in _ORDER_DIRECTION_ALIASES:
        return _ORDER_DIRECTION_ALIASES[normalized]
    raise InvalidSearchInputError(
        f"Invalid sort direction {token!r}; expected one of 'asc'/'ascending'/'desc'/'descending'."
    )


def _parse_sort_string(spec: str) -> OrderExpr:
    """Parse a comma-separated ``field[:direction]`` string into an OrderExpr."""
    entries: list[OrderEntry] = []
    for raw in spec.split(","):
        token = raw.strip()
        if not token:
            continue
        if ":" in token:
            name, direction = token.split(":", 1)
            entries.append(
                OrderEntry(name=name.strip(), direction=_parse_order_direction(direction))
            )
        else:
            entries.append(OrderEntry(name=token))
    if not entries:
        raise InvalidSearchInputError(
            "Empty sort spec; expected 'field' or 'field:dir[,field:dir,...]'."
        )
    if len(entries) == 1 and not entries[0].entity_type:
        # Single-field bare token is still a field-ordered request.
        return OrderExpr(type_="field", fields=(entries[0],))
    return OrderExpr(type_="field", fields=tuple(entries))


class Order:
    """Typed factories for the four SAND order shapes.

    Pair with :meth:`Search.sort` to set the visualization sort order.
    ``Search.sort`` also accepts a string shorthand (e.g.
    ``"created:desc,score:desc"``) and a raw ``VisualizationRequestOrder``
    model for full-control callers.
    """

    @staticmethod
    def relevance() -> OrderExpr:
        """Sort by relevance score (highest first by SAND default)."""
        return OrderExpr(type_="score", direction="descending")

    @staticmethod
    def doc(*, direction: OrderDirection = "ascending") -> OrderExpr:
        """Sort by document/storage order ('insertion order' across the index).

        Args:
            direction: ``"ascending"`` (the default) or ``"descending"``.

        Returns:
            A ``doc`` order expression for :meth:`Search.sort`.
        """
        return OrderExpr(type_="doc", direction=direction)

    @staticmethod
    def field(
        name: str,
        *,
        direction: OrderDirection = "ascending",
        entity_type: str | None = None,
    ) -> OrderExpr:
        """Sort by a single field, optionally qualified to one entity type.

        Args:
            name: Name of the field to sort on.
            direction: ``"ascending"`` (the default) or ``"descending"``.
            entity_type: Entity type the field belongs to, sent as
                ``entityType``. SAND rejects an order field without one. When
                ``None`` and the search is scoped to exactly one entity type,
                that type is filled in when the request is built.

        Returns:
            A ``field`` order expression for :meth:`Search.sort` or
            :meth:`compose`.
        """
        return OrderExpr(
            type_="field",
            fields=(OrderEntry(name=name, direction=direction, entity_type=entity_type),),
        )

    @staticmethod
    def compose(*entries: OrderExpr | OrderEntry) -> OrderExpr:
        """Compose a multi-field sort from per-field ``Order.field(...)`` calls.

        Bare :class:`OrderEntry` instances are accepted too for advanced use.

        Args:
            *entries: ``Order.field(...)`` results or :class:`OrderEntry`
                values, in sort priority order. A field expression holding
                several fields contributes all of them.

        Returns:
            One ``field`` order expression holding every entry in order.

        Raises:
            InvalidSearchInputError: When an entry is not a field order (for
                example ``Order.relevance()``), is of another type, or when no
                entries are given.
        """
        fields: list[OrderEntry] = []
        for entry in entries:
            if isinstance(entry, OrderEntry):
                fields.append(entry)
                continue
            if isinstance(entry, OrderExpr):
                if entry.type_ != "field":
                    raise InvalidSearchInputError(
                        "Order.compose only accepts field-ordered entries; "
                        f"received {entry.type_!r}."
                    )
                fields.extend(entry.fields)
                continue
            raise InvalidSearchInputError(
                "Order.compose accepts Order.field(...) results or OrderEntry instances; "
                f"received {type(entry).__name__!r}."
            )
        if not fields:
            raise InvalidSearchInputError(
                "Order.compose requires at least one Order.field(...) entry."
            )
        return OrderExpr(type_="field", fields=tuple(fields))


OrderInput: TypeAlias = OrderExpr | VisualizationRequestOrder | Mapping[str, Any] | str


def _order_scoped_to_types(
    order: Mapping[str, Any] | None,
    types: tuple[str, ...] | None,
) -> Mapping[str, Any] | None:
    """Qualify unqualified order fields with the search's single entity type.

    SAND resolves an order field against one entity type and rejects the
    request outright when the entry carries no ``entityType``, which is every
    entry the ``"field:desc"`` string shorthand can build. When the search is
    already scoped to exactly one type, that type is the only answer, so it is
    filled in rather than letting the server refuse a sort the caller has
    unambiguously specified.

    Args:
        order: The coerced order payload, or ``None``.
        types: The entity types the search is scoped to, if any.

    Returns:
        The order to send: unchanged unless an entry needed qualifying.
    """
    if order is None or types is None or len(types) != 1:
        return order
    fields = order.get("fields")
    if not isinstance(fields, Sequence) or isinstance(fields, str | bytes):
        return order
    qualified: list[Any] = []
    changed = False
    for entry in fields:
        if isinstance(entry, Mapping) and not entry.get("entityType"):
            qualified.append({**entry, "entityType": types[0]})
            changed = True
        else:
            qualified.append(entry)
    if not changed:
        return order
    return {**order, "fields": qualified}


def _coerce_order_input(value: OrderInput) -> dict[str, Any]:
    """Coerce any accepted sort input into one internal order payload.

    The builder used to keep a ``VisualizationRequestOrder`` or the
    caller's own mapping by reference, so two spellings of the same sort took
    different paths afterwards. ``_order_scoped_to_types`` skips anything that
    is not a ``Mapping``, which meant a generated model reached SAND with no
    ``entityType`` -- a payload SAND rejects outright.
    Converting every accepted form to a plain dict here makes the qualification
    that follows unconditional, and stops the frozen builder aliasing an object
    the caller can still mutate.

    Args:
        value: Any supported sort input.

    Returns:
        A plain dict order payload owned by the builder.

    Raises:
        InvalidSearchInputError: When ``value`` is not a supported sort input.
    """
    if isinstance(value, OrderExpr):
        return value.to_payload()
    if isinstance(value, str):
        return _parse_sort_string(value).to_payload()
    if isinstance(value, VisualizationRequestOrder):
        return cast(dict[str, Any], value.to_dict())
    if isinstance(value, Mapping):
        return deepcopy(dict(value))
    raise InvalidSearchInputError(
        "Expected an OrderExpr, a string (e.g. 'created:desc'), a "
        "VisualizationRequestOrder, or a mapping; "
        f"received {type(value).__name__!r}."
    )


def _coerce_order_payload(order: OrderInput | None) -> dict[str, Any] | None:
    # This accepted only a generated model or a mapping, so
    # SearchVisualization.summary(order=Order.field(...)) and order="x:desc"
    # were refused although Search.sort takes both. One coercer for every
    # sort input.
    if order is None:
        return None
    return _coerce_order_input(order)

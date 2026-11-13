# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""GeoJSON shape management for the SAND configuration namespace.

The handwritten search DSL already consumes stored shape IDs through
``F.geo_shape(id=...)``. This module closes the loop by letting users list,
create, update and delete the stored shape library that those filters refer to,
and by giving ``Shape`` a ``.as_filter()`` shortcut so a freshly-created shape
can drop straight into a ``Search``.
"""

from __future__ import annotations

import builtins
import logging
from collections.abc import Awaitable, Callable, Mapping
from typing import TYPE_CHECKING, Any, cast

from .._generated.sand.models.geo_json_shape import GeoJsonShape
from .._generated.sand.models.geo_json_shape_shape import GeoJsonShapeShape
from .._generated.sand.types import UNSET, Response
from .._service_utils import Page, collection_items, paginate, paginate_async, server_count
from .._typing import JsonObject
from ..errors import AdminConflictError, AdminOperationError, ConflictError, ensure_admin_success
from ..handles import RawBackedHandle, raw_get, raw_str
from ._base import OperationP, _required_path_id, _sand_if_match, admin_scoped

if TYPE_CHECKING:
    from ..api import SandAPI
    from ..search._expressions import GeoShapeFilterExpr

logger = logging.getLogger(__name__)


class Shape(RawBackedHandle):
    """Curated record for one stored GeoJSON shape.

    Args:
        raw: Generated ``GeoJsonShape`` payload or mapping.
    """

    def __init__(self, raw: GeoJsonShape | Mapping[str, Any]) -> None:
        """Bind the record to a generated shape payload.

        Args:
            raw: Generated ``GeoJsonShape`` payload or mapping.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_etag", None)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = []
        if self.id is not None:
            parts.append(f"id={self.id!r}")
        if self.name is not None:
            parts.append(f"name={self.name!r}")
        if self.group is not None:
            parts.append(f"group={self.group!r}")
        return f"Shape({', '.join(parts)})"

    @property
    def id(self) -> str | None:
        """The stored shape's server-assigned identifier."""
        return raw_str(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The shape's human-readable name."""
        return raw_str(self.raw, "name")

    @property
    def group(self) -> str | None:
        """The shape's logical grouping label, if any."""
        return raw_str(self.raw, "group")

    @property
    def solution(self) -> str | None:
        """The solution scope the shape belongs to."""
        return raw_str(self.raw, "solution")

    @property
    def geometry(self) -> JsonObject | None:
        """Return the GeoJSON geometry as a plain dict, or ``None`` when unset."""
        shape = raw_get(self.raw, "shape")
        if shape is None:
            return None
        if hasattr(shape, "to_dict"):
            return cast(JsonObject, shape.to_dict())
        if isinstance(shape, Mapping):
            return cast(JsonObject, dict(shape))
        return None

    @property
    def version(self) -> int | None:
        """ETag captured at fetch/update time, if any."""
        etag = cast(
            str | None,
            object.__getattribute__(self, "_etag") if hasattr(self, "_etag") else None,
        )
        if etag is None:
            return None
        try:
            return int(etag)
        except (TypeError, ValueError):
            return None

    def as_filter(self, relation: str = "within") -> GeoShapeFilterExpr:
        """Return a search-DSL filter targeting this stored shape by id.

        Args:
            relation: Spatial relation forwarded to SAND. One of ``"within"``,
                ``"contains"``, ``"intersects"``, or ``"disjoint"``.

        Returns:
            A ``GeoShapeFilterExpr`` that can be passed to ``Search.filter(...)``.

        Raises:
            AdminOperationError: If this shape has no id (i.e. it has not been
                persisted yet).
        """
        if self.id is None:
            raise AdminOperationError(
                "Shape has no id; create the shape on the server before using as_filter()."
            )
        from ..search._expressions import GeoShapeFilterExpr

        return GeoShapeFilterExpr(relation=relation, id=self.id)


class ShapesService:
    """Service for the SAND-hosted reusable GeoJSON shape library.

    The underlying endpoints are ``/admin/config/shapes``. Updates use the
    server's ETag for optimistic concurrency; the service captures the ETag
    on read and attaches ``If-Match`` on write, mirroring the reference-list
    pattern.

    Args:
        sand_api: Generated SAND API namespace.
    """

    def __init__(self, *, sand_api: SandAPI) -> None:
        """Bind the service to a generated SAND API namespace.

        Args:
            sand_api: Generated SAND API namespace.
        """
        self._sand_api = admin_scoped(sand_api)

    def __repr__(self) -> str:
        """Return a debug representation."""
        return "ShapesService()"

    def list(
        self,
        *,
        group: str | None = None,
        name_contains: str | None = None,
        sort_by: str | None = None,
        page_size: int = 50,
        max_items: int | None = None,
    ) -> builtins.list[Shape]:
        """List stored shapes, paginated transparently.

        Args:
            group: Optional exact-or-contains group filter. SAND's filter
                grammar supports only ``contains`` and ``and`` on ``name``/
                ``group``, so the value is rendered as a ``contains`` clause.
                The match is case-sensitive.
            name_contains: Optional ``contains`` filter on the shape name.
                The match is case-sensitive.
            sort_by: Optional sort criterion forwarded as-is.
            page_size: Page size used while paginating.
            max_items: Optional cap on the total number of shapes returned.

        Returns:
            A list of ``Shape`` records.

        Raises:
            IncompleteListingError: When the listing cannot be finished
                because the server stopped advancing or the page cap was
                reached. The partial result and the offset to resume from are
                on the error.
            AdminOperationError: When the server rejects a page.
        """
        filter_expr = _build_filter(group=group, name_contains=name_contains)

        def fetch_page(start: int, limit: int) -> Page[Shape]:
            page = ensure_admin_success(
                self._sand_api.get_shapes(
                    start=start,
                    limit=limit,
                    sort_by=sort_by if sort_by is not None else UNSET,
                    filter_=filter_expr if filter_expr is not None else UNSET,
                )
            )
            return _shape_page(page)

        # This loop carried its own page cap and repeat guard,
        # and both ended in a WARNING and a truncated list -- a caller could not
        # tell a complete library from a partial one. The shared paginator
        # already owns that policy and raises IncompleteListingError instead.
        return [
            shape
            for shape in paginate(
                fetch_page,
                page_size=page_size,
                max_items=max_items,
                id_of=lambda shape: shape.id,
                label="Shape",
            )
        ]

    async def list_async(
        self,
        *,
        group: str | None = None,
        name_contains: str | None = None,
        sort_by: str | None = None,
        page_size: int = 50,
        max_items: int | None = None,
    ) -> builtins.list[Shape]:
        """Async variant of :meth:`list`.

        Args:
            group: Optional ``contains`` filter on the group label.
            name_contains: Optional ``contains`` filter on the shape name.
            sort_by: Optional sort criterion forwarded as-is.
            page_size: Page size used while paginating.
            max_items: Optional cap on the total number of shapes returned.

        Returns:
            A list of ``Shape`` records.

        Raises:
            IncompleteListingError: As for :meth:`list`.
            AdminOperationError: As for :meth:`list`.
        """
        filter_expr = _build_filter(group=group, name_contains=name_contains)

        async def fetch_page(start: int, limit: int) -> Page[Shape]:
            page = ensure_admin_success(
                await self._sand_api.get_shapes_async(
                    start=start,
                    limit=limit,
                    sort_by=sort_by if sort_by is not None else UNSET,
                    filter_=filter_expr if filter_expr is not None else UNSET,
                )
            )
            return _shape_page(page)

        return [
            shape
            async for shape in paginate_async(
                fetch_page,
                page_size=page_size,
                max_items=max_items,
                id_of=lambda shape: shape.id,
                label="Shape",
            )
        ]

    def get(self, *, shape_id: str) -> Shape | None:
        """Fetch one shape by id, capturing its ETag for later updates.

        Args:
            shape_id: Server-assigned shape identifier.

        Returns:
            The bound ``Shape``, or ``None`` if no shape with that id exists.
        """
        _required_path_id("shape_id", shape_id)  # This service bypasses `_call`.
        payload, etag = self._detailed_call(self._sand_api.get_shape_detailed, shape_id=shape_id)
        parsed = ensure_admin_success(payload, missing_is_none=True)
        if parsed is None:
            return None
        return _bind_shape(parsed, etag)

    async def get_async(self, *, shape_id: str) -> Shape | None:
        """Async variant of :meth:`get`.

        Args:
            shape_id: Server-assigned shape identifier.

        Returns:
            The bound ``Shape``, or ``None`` if no shape with that id exists.
        """
        _required_path_id("shape_id", shape_id)
        payload, etag = await self._detailed_call_async(
            self._sand_api.get_shape_detailed_async, shape_id=shape_id
        )
        parsed = ensure_admin_success(payload, missing_is_none=True)
        if parsed is None:
            return None
        return _bind_shape(parsed, etag)

    def _detailed_call(
        self,
        operation: Callable[OperationP, Response[Any]],
        *args: OperationP.args,
        **kwargs: OperationP.kwargs,
    ) -> tuple[Any, str | None]:
        """Call a ``*_detailed`` facade operation, keeping the response ``ETag``.

        Args:
            operation: Bound ``*_detailed`` operation, e.g.
                ``self._sand_api.update_shape_detailed``.
            *args: Unused; generated operations are keyword-only.
            **kwargs: The operation's keywords.

        Returns:
            The parsed payload and the response ``ETag``, or ``None`` when the
            server sent none.
        """
        return _parsed_and_etag(operation(*args, **kwargs))

    async def _detailed_call_async(
        self,
        operation: Callable[OperationP, Awaitable[Response[Any]]],
        *args: OperationP.args,
        **kwargs: OperationP.kwargs,
    ) -> tuple[Any, str | None]:
        """Async variant of :meth:`_detailed_call`.

        Args:
            operation: Bound ``*_detailed_async`` operation.
            *args: Unused; generated operations are keyword-only.
            **kwargs: The operation's keywords.

        Returns:
            The parsed payload and the response ``ETag``.
        """
        return _parsed_and_etag(await operation(*args, **kwargs))

    def create(
        self,
        *,
        name: str,
        geometry: Mapping[str, Any],
        group: str | None = None,
        solution: str | None = None,
        shape_id: str | None = None,
    ) -> Shape:
        """Create a new stored shape.

        Args:
            name: Human-readable shape name.
            geometry: GeoJSON geometry (or geometry collection) as a mapping.
            group: Optional logical grouping label.
            solution: Optional solution scope; defaults server-side to
                ``"default"``.
            shape_id: Optional client-supplied id. Conflicts on the server
                surface as ``AdminOperationError``.

        Returns:
            The created ``Shape``.

        Raises:
            AdminOperationError: If the server accepts the request but returns
                no shape payload, or rejects a conflicting ``shape_id``.
        """
        body = _build_shape_body(
            name=name,
            geometry=geometry,
            group=group,
            solution=solution,
            shape_id=shape_id,
        )
        # `createShape` answers with an ETag and the service dropped it,
        # so the next `update` had to re-read the shape it had just created.
        payload, etag = self._detailed_call(self._sand_api.create_shape_detailed, body=body)
        created = ensure_admin_success(payload)
        if created is None:
            raise AdminOperationError(f"Shape creation for {name!r} returned no payload")
        return _bind_shape(created, etag)

    async def create_async(
        self,
        *,
        name: str,
        geometry: Mapping[str, Any],
        group: str | None = None,
        solution: str | None = None,
        shape_id: str | None = None,
    ) -> Shape:
        """Async variant of :meth:`create`.

        Args:
            name: Human-readable shape name.
            geometry: GeoJSON geometry (or geometry collection) as a mapping.
            group: Optional logical grouping label.
            solution: Optional solution scope.
            shape_id: Optional client-supplied id.

        Returns:
            The created ``Shape``.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        body = _build_shape_body(
            name=name,
            geometry=geometry,
            group=group,
            solution=solution,
            shape_id=shape_id,
        )
        payload, etag = await self._detailed_call_async(
            self._sand_api.create_shape_detailed_async, body=body
        )
        created = ensure_admin_success(payload)
        if created is None:
            raise AdminOperationError(f"Shape creation for {name!r} returned no payload")
        return _bind_shape(created, etag)

    def update(self, shape: Shape) -> Shape:
        """Persist edits to a shape, using its captured ETag for concurrency.

        Args:
            shape: Modified ``Shape`` previously returned by ``get`` or
                ``create``. Edit the underlying ``GeoJsonShape`` payload before
                calling, or pass a freshly-constructed payload with the
                target id.

        Returns:
            The updated ``Shape``, carrying the ETag the server returned as
            ``version``.

        Raises:
            AdminConflictError: When the shape changed since it was read
                (HTTP 409 or 412).
            AdminOperationError: When the shape has no id, no longer exists,
                its payload is a mapping the shape model rejects, or the
                server sent no ``ETag`` to read; SAND requires ``If-Match``
                on this route, so nothing is sent in that case.
        """
        shape_id = _required_shape_id(shape)
        etag = _etag_of(shape)
        if etag is None:
            etag = _etag_of(_existing(shape_id, self.get(shape_id=shape_id)))
        body = _update_body(shape, etag)
        try:
            payload, new_etag = self._detailed_call(
                self._sand_api.update_shape_detailed,
                shape_id=shape_id,
                body=body,
                if_match=_sand_if_match(etag),
            )
            updated = ensure_admin_success(payload)
        except AdminOperationError as exc:
            raise _update_error(shape_id, exc) from exc
        return _bind_shape(_updated_payload(shape_id, updated), new_etag)

    async def update_async(self, shape: Shape) -> Shape:
        """Async variant of :meth:`update`.

        Args:
            shape: Modified ``Shape`` previously returned by ``get_async`` or
                ``create_async``, or a freshly-constructed payload with the
                target id.

        Returns:
            The updated ``Shape``, carrying the ETag the server returned as
            ``version``.

        Raises:
            AdminConflictError: As for :meth:`update`.
            AdminOperationError: As for :meth:`update`.
        """
        shape_id = _required_shape_id(shape)
        etag = _etag_of(shape)
        if etag is None:
            etag = _etag_of(_existing(shape_id, await self.get_async(shape_id=shape_id)))
        body = _update_body(shape, etag)
        try:
            payload, new_etag = await self._detailed_call_async(
                self._sand_api.update_shape_detailed_async,
                shape_id=shape_id,
                body=body,
                if_match=_sand_if_match(etag),
            )
            updated = ensure_admin_success(payload)
        except AdminOperationError as exc:
            raise _update_error(shape_id, exc) from exc
        return _bind_shape(_updated_payload(shape_id, updated), new_etag)

    def delete(self, *, shape_id: str) -> None:
        """Delete one shape by id.

        Args:
            shape_id: Server-assigned shape identifier.

        Raises:
            AdminNotFoundError: When no shape of that id exists (HTTP 404).
            AdminOperationError: When the server refuses the delete.
        """
        _required_path_id("shape_id", shape_id)
        ensure_admin_success(self._sand_api.delete_shape(shape_id=shape_id))

    async def delete_async(self, *, shape_id: str) -> None:
        """Async variant of :meth:`delete`.

        Args:
            shape_id: Server-assigned shape identifier.

        Raises:
            AdminNotFoundError: As for :meth:`delete`.
            AdminOperationError: As for :meth:`delete`.
        """
        _required_path_id("shape_id", shape_id)
        ensure_admin_success(await self._sand_api.delete_shape_async(shape_id=shape_id))

    def delete_all(self) -> None:
        """Delete every stored shape. Use with care.

        Raises:
            AdminOperationError: When the server refuses the delete.
        """
        ensure_admin_success(self._sand_api.delete_shapes())

    async def delete_all_async(self) -> None:
        """Async variant of :meth:`delete_all`.

        Raises:
            AdminOperationError: As for :meth:`delete_all`.
        """
        ensure_admin_success(await self._sand_api.delete_shapes_async())


def _parsed_and_etag(response: Any) -> tuple[Any, str | None]:
    """Split a ``*_detailed`` response into its parsed payload and ``ETag``."""
    headers = getattr(response, "headers", None)
    etag = headers.get("ETag") if headers is not None else None
    return getattr(response, "parsed", response), etag


def _shape_page(page: Any) -> Page[Shape]:
    """Bind one ``GET /admin/config/shapes`` answer into a page."""
    items = collection_items(page)
    return Page(
        items=[Shape(cast(GeoJsonShape, item)) for item in items],
        total=server_count(page),
        consumed=len(items),
    )


def _required_shape_id(shape: Shape) -> str:
    """Return the id an update targets.

    Raises:
        AdminOperationError: When the shape has no id.
    """
    if shape.id is None:
        raise AdminOperationError("Cannot update a shape without an id")
    return shape.id


def _existing(shape_id: str, fetched: Shape | None) -> Shape:
    """Return the re-read shape, refusing a missing one.

    Raises:
        AdminOperationError: When the shape no longer exists.
    """
    if fetched is None:
        raise AdminOperationError(f"Shape {shape_id!r} no longer exists on the server")
    return fetched


def _update_body(shape: Shape, etag: str | None) -> GeoJsonShape:
    """Return the model an update sends, once an ETag is in hand.

    Raises:
        AdminOperationError: When no ETag could be read, or the shape wraps a
            mapping the model rejects.
    """
    if etag is None:
        # The generated binding requires `if_match`, so a re-read
        # without an ETag raised a bare TypeError from inside the client.
        raise AdminOperationError(
            f"Shape {shape.id!r}: server returned no ETag, and the update requires If-Match. "
            "Nothing was sent.",
            remediation=(
                "SAND sends an ETag on GET /admin/config/shapes/{id}; check for a proxy "
                "that strips the header."
            ),
        )
    return _shape_payload(shape)


def _update_error(shape_id: str, exc: AdminOperationError) -> AdminOperationError:
    """Map a refused update onto the conflict type when the status says so."""
    # Branch on the status, not on message text.
    if isinstance(exc, ConflictError) or exc.status_code in {409, 412}:
        return AdminConflictError(
            f"Concurrent modification detected on shape {shape_id!r}: refresh and retry.",
            status_code=exc.status_code,
        )
    return exc


def _updated_payload(shape_id: str, updated: Any) -> Any:
    """Return the update's payload, refusing an empty one.

    Raises:
        AdminOperationError: When the server sent no body.
    """
    if updated is None:
        raise AdminOperationError(f"Shape update for {shape_id!r} returned no payload")
    return updated


def _etag_of(shape: Shape) -> str | None:
    """Return the ETag a shape record captured, or ``None``."""
    return cast(
        str | None,
        object.__getattribute__(shape, "_etag") if hasattr(shape, "_etag") else None,
    )


def _bind_shape(payload: Any, etag: str | None) -> Shape:
    """Bind a generated shape payload and attach the response ETag."""
    shape = Shape(cast(GeoJsonShape, payload))
    object.__setattr__(shape, "_etag", etag)
    return shape


def _shape_payload(shape: Shape) -> GeoJsonShape:
    """Return the generated model an update sends for ``shape``.

    Raises:
        AdminOperationError: When the record wraps a mapping the model rejects.
    """
    raw = shape.raw
    if not isinstance(raw, Mapping):
        return cast(GeoJsonShape, raw)
    # `Shape(mapping)` is documented, but the generated request builder
    # calls `body.to_dict()`, so a mapping failed with a bare AttributeError
    # before anything was sent. The service bypasses `_AdminServiceBase._call`
    # and with it the conversion, so it converts here.
    try:
        return GeoJsonShape.from_dict(dict(raw))
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise AdminOperationError(
            f"Shape {shape.id!r}: the mapping does not fit GeoJsonShape ({exc}). Nothing was sent.",
            remediation="Pass a Shape from get() or create(), or a mapping shaped like one.",
        ) from exc


def _build_filter(*, group: str | None, name_contains: str | None) -> str | None:
    """Render the SAND filter expression for shape listing.

    SAND only supports ``contains`` and ``and`` on ``name`` and ``group``.
    """
    # The values were wrapped in double quotes, and SAND takes everything
    # after the comma as the text to find, quotes included. Every filtered
    # listing therefore came back empty. The value goes out as given: spaces,
    # commas and parentheses match literally, and SAND has no escape character
    # (live-verified 2026-10-02).
    clauses: list[str] = []
    if group is not None:
        clauses.append(f"contains(group,{group})")
    if name_contains is not None:
        clauses.append(f"contains(name,{name_contains})")
    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return "and(" + ",".join(clauses) + ")"


def _build_shape_body(
    *,
    name: str,
    geometry: Mapping[str, Any],
    group: str | None,
    solution: str | None,
    shape_id: str | None,
) -> GeoJsonShape:
    geometry_payload = GeoJsonShapeShape()
    geometry_payload.additional_properties = dict(geometry)
    body = GeoJsonShape(name=name, shape=geometry_payload)
    if group is not None:
        body.group = group
    if solution is not None:
        body.solution = solution
    if shape_id is not None:
        body.id = shape_id
    return body

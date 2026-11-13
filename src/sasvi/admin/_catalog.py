# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Icon, solution, and search-type catalog admin services."""

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import quote

from .._errors_build import http_status_error as _http_status_error
from .._errors_build import malformed_success_error as _malformed_success_error
from .._generated.datahub.types import UNSET
from .._generated.sand import errors as _sand_errors
from .._generated_reply import generated_reply, generated_reply_async
from .._service_utils import (
    Page,
    bind_many,
    bind_one,
    paginate,
    paginate_async,
    pythonize,
    server_count,
)
from .._typing import JsonObject
from ..api._namespace import _LazyOp
from ..errors import (
    AdminNotFoundError,
    AdminOperationError,
)
from ..handles import RawBackedHandle, raw_get, raw_int, raw_str, raw_to_python
from ._base import (
    _AdminServiceBase,
    _first_page,
    _required_path_id,
    _sand_if_match,
    _update_conflicts,
)
from ._records import IconDecorationRecord, IconRecord, SearchTypeRecord

if TYPE_CHECKING:
    from .._generated.sand.api.configuration import get_type as _get_type_op
    from .._generated.sand.api.configuration import get_types as _get_types_op
else:
    # Imported on first use, so building a client loads none of them.
    _get_type_op = _LazyOp("sasvi._generated.sand.api.configuration.get_type")
    _get_types_op = _LazyOp("sasvi._generated.sand.api.configuration.get_types")

if TYPE_CHECKING:
    from ..api import DatahubAPI, SandAPI

logger = logging.getLogger(__name__)

_DEFAULT_SEARCH_TYPE_PAGE = 20


class SearchTypesService(_AdminServiceBase):
    """Service for SAND search-type configuration records.

    Args:
        sand_api: Generated SAND API namespace used for configuration calls.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: SandAPI

    def __init__(self, *, sand_api: Any) -> None:
        """Bind the service to a generated SAND API namespace.

        Args:
            sand_api: Generated SAND API namespace.
        """
        super().__init__(api=sand_api)

    @staticmethod
    def _read_response(response: Any, action: str) -> Any:
        if response.status_code == 200:
            try:
                return response.json()
            except ValueError as exc:
                raise _malformed_success_error(
                    "admin", action, status_code=response.status_code, content=response.content
                ) from exc
        if response.status_code == 404:
            # The body was parsed into the SAND error model and the
            # status read from it, so a 404 with a list body raised a bare
            # TypeError and one without `httpStatusCode` raised instead of
            # returning None. The response status is what says "not found".
            return None
        # The local branch dropped the server's error code and
        # remediation, and produced a message shape no other admin failure
        # uses. The shared converter keeps both and picks the typed subclass.
        raise _http_status_error(
            "admin", action, status_code=response.status_code, content=response.content
        )

    # The type reads answer with a bare list or a single object
    # depending on the tenant, which the generated models do not cover, so they
    # were sent by hand. The generated operations send the same requests, and
    # the reply's status, body and ETag are read here whatever the model parsed.

    def _types_payload(self, params: Mapping[str, Any]) -> Any:
        client = cast(Any, self._api._client)
        reply = generated_reply(
            lambda: _get_types_op.sync_detailed(client=client, **params), _sand_errors
        )
        return self._read_response(reply.as_response(), "GET /admin/config/types")

    async def _types_payload_async(self, params: Mapping[str, Any]) -> Any:
        client = cast(Any, self._api._client)
        reply = await generated_reply_async(
            lambda: _get_types_op.asyncio_detailed(client=client, **params), _sand_errors
        )
        return self._read_response(reply.as_response(), "GET /admin/config/types")

    def _type_payload(self, name: str) -> tuple[Any, str | None]:
        client = cast(Any, self._api._client)
        reply = generated_reply(
            lambda: _get_type_op.sync_detailed(name, client=client), _sand_errors
        )
        action = f"GET /admin/config/types/{quote(name, safe='')}"
        return self._read_response(reply.as_response(), action), reply.headers.get("ETag")

    async def _type_payload_async(self, name: str) -> tuple[Any, str | None]:
        client = cast(Any, self._api._client)
        reply = await generated_reply_async(
            lambda: _get_type_op.asyncio_detailed(name, client=client), _sand_errors
        )
        action = f"GET /admin/config/types/{quote(name, safe='')}"
        return self._read_response(reply.as_response(), action), reply.headers.get("ETag")

    @staticmethod
    def _page_params(
        start: int | None, limit: int | None, names_only: bool | None
    ) -> dict[str, Any]:
        return {
            "start": start if start is not None else 0,
            "limit": limit if limit is not None else _DEFAULT_SEARCH_TYPE_PAGE,
            "names_only": names_only if names_only is not None else False,
        }

    @staticmethod
    def _page_from_payload(payload: Any) -> Page[SearchTypeRecord]:
        """Bind one ``/admin/config/types`` answer into a page.

        Args:
            payload: Decoded JSON body, or ``None`` for a 404.

        Returns:
            The bound rows. The total is the envelope's ``count``; a bare-list
            answer carries none.

        Raises:
            AdminOperationError: When the body is neither a collection nor a list.
        """
        if payload is None:
            return Page(items=[])
        if isinstance(payload, Mapping) and isinstance(payload.get("items", []), list):
            rows, total = payload.get("items", []), server_count(payload)
        elif isinstance(payload, list):
            rows, total = payload, None
        else:
            raise AdminOperationError("Configuration operation failed")
        return Page(
            items=[
                SearchTypeRecord(item if isinstance(item, Mapping) else {"name": item})
                for item in rows
                if isinstance(item, (Mapping, str))
            ],
            total=total,
            consumed=len(rows),
        )

    def list(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        names_only: bool | None = None,
    ) -> builtins.list[SearchTypeRecord]:
        """List SAND type configurations.

        Reads one page of 20 unless ``limit`` says otherwise. A WARNING is
        logged when the server reports more types than the page holds and
        neither ``start`` nor ``limit`` was passed. :meth:`list_all` reads
        every page.

        Args:
            start: Optional zero-based page offset.
            limit: Optional maximum number of types to return.
            names_only: Whether only names should be returned.

        Returns:
            Bound search-type records for one page.

        Raises:
            AdminOperationError: When the server rejects the call or answers
                with a body that is not a collection.
        """
        return _first_page(
            self._list_page(start=start, limit=limit, names_only=names_only),
            label="search types",
            start=start,
            limit=limit,
            reader="list_all()",
        )

    async def list_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        names_only: bool | None = None,
    ) -> builtins.list[SearchTypeRecord]:
        """Async variant of :meth:`list`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional maximum number of types to return.
            names_only: Whether only names should be returned.

        Returns:
            Bound search-type records for one page.

        Raises:
            AdminOperationError: As for :meth:`list`.
        """
        return _first_page(
            await self._list_page_async(start=start, limit=limit, names_only=names_only),
            label="search types",
            start=start,
            limit=limit,
            reader="list_all_async()",
        )

    def _list_page(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        names_only: bool | None = None,
    ) -> Page[SearchTypeRecord]:
        """Fetch one page, keeping the server's reported collection count.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size; 20 when omitted.
            names_only: Whether only names should be returned.

        Returns:
            One page of bound records with the server's total when it sent one.
        """
        # `list()` asked for 20 rows and returned the items alone. On a
        # tenant with 57 search types the caller got 20 and no count to notice
        # the other 37 by.
        return self._page_from_payload(
            self._types_payload(self._page_params(start, limit, names_only))
        )

    async def _list_page_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        names_only: bool | None = None,
    ) -> Page[SearchTypeRecord]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size; 20 when omitted.
            names_only: Whether only names should be returned.

        Returns:
            One page of bound records with the server's total when it sent one.
        """
        return self._page_from_payload(
            await self._types_payload_async(self._page_params(start, limit, names_only))
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        names_only: bool | None = None,
    ) -> builtins.list[SearchTypeRecord]:
        """List every SAND type configuration, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            names_only: Whether only names should be returned.

        Returns:
            Bound search-type records across every page.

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
                    start=start, limit=limit, names_only=names_only
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.name,
                label="search types",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        names_only: bool | None = None,
    ) -> builtins.list[SearchTypeRecord]:
        """Async variant of :meth:`list_all`.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            names_only: Whether only names should be returned.

        Returns:
            Bound search-type records across every page.

        Raises:
            AdminOperationError: As for :meth:`list_all`.
            IncompleteListingError: As for :meth:`list_all`.
        """
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")

        async def fetch(start: int, limit: int) -> Page[SearchTypeRecord]:
            return await self._list_page_async(start=start, limit=limit, names_only=names_only)

        return [
            record
            async for record in paginate_async(
                fetch,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.name,
                label="search types",
            )
        ]

    def get(self, *, name: str) -> SearchTypeRecord | None:
        """Fetch one SAND type configuration by name, keeping its ``ETag``.

        Args:
            name: Search type name.

        Returns:
            The search type record with ``etag`` set, or ``None`` when not found.
        """
        _required_path_id("name", name)  # This request formats its own path.
        payload, etag = self._type_payload(name)
        return self._bind_type(payload, etag)

    async def get_async(self, *, name: str) -> SearchTypeRecord | None:
        """Async variant of :meth:`get`.

        Args:
            name: Search type name.

        Returns:
            The search type record with ``etag`` set, or ``None`` when not found.
        """
        _required_path_id("name", name)
        payload, etag = await self._type_payload_async(name)
        return self._bind_type(payload, etag)

    @staticmethod
    def _bind_type(payload: Any, etag: str | None) -> SearchTypeRecord | None:
        if payload is None:
            return None
        if not isinstance(payload, Mapping):
            raise AdminOperationError("Configuration operation failed")
        record = SearchTypeRecord(payload)
        # `get` dropped the response headers, so a caller had no ETag
        # for the If-Match that `updateType` requires.
        object.__setattr__(record, "_etag", etag)
        return record

    @staticmethod
    def _required_if_match(name: str, current: SearchTypeRecord | None) -> str:
        """Return the ETag ``updateType`` must send, read from a fresh ``get``.

        Args:
            name: Search type name.
            current: The record a ``get`` just returned.

        Returns:
            The ETag.

        Raises:
            AdminNotFoundError: When the search type does not exist.
            AdminOperationError: When the server sent no ``ETag``.
        """
        if current is None:
            raise AdminNotFoundError(f"Search type {name!r} does not exist")
        if current.etag is None:
            raise AdminOperationError(
                f"Search type {name!r}: server returned no ETag, and the update requires If-Match",
                remediation="Pass if_match= explicitly.",
            )
        return current.etag

    def create(self, *, body: Any, validate_only: bool = False) -> SearchTypeRecord | None:
        """Create a SAND type configuration.

        Args:
            body: Raw or generated type-definition payload.
            validate_only: Whether to validate without persisting.

        Returns:
            The bound search-type record, or ``None`` when the server sent no
            body.

        Raises:
            AdminOperationError: When the server rejects the definition.
        """
        return cast(
            SearchTypeRecord | None,
            bind_one(
                self._invoke(self._api.create_type, body=body, validate_only=validate_only),
                SearchTypeRecord,
            ),
        )

    async def create_async(
        self, *, body: Any, validate_only: bool = False
    ) -> SearchTypeRecord | None:
        """Asynchronously create a SAND type configuration.

        Args:
            body: Raw or generated type-definition payload.
            validate_only: Whether to validate without persisting.

        Returns:
            The bound search-type record, or ``None`` when the server sent no
            body.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        return cast(
            SearchTypeRecord | None,
            bind_one(
                await self._invoke_async(
                    self._api.create_type_async, body=body, validate_only=validate_only
                ),
                SearchTypeRecord,
            ),
        )

    def update(
        self,
        *,
        name: str,
        body: Any,
        validate_only: bool = False,
        wait_for_refresh: bool = False,
        if_match: str | None = None,
    ) -> SearchTypeRecord | None:
        """Update a SAND type configuration.

        Args:
            name: Search type name.
            body: Raw or generated replacement payload.
            validate_only: Whether to validate without persisting.
            wait_for_refresh: Whether the service should wait for index refresh.
            if_match: ETag the type must still have, from
                ``SearchTypeRecord.etag``. SAND requires the header, so it is
                read with a :meth:`get` just before the PUT when omitted, which
                only covers the time between those two requests.

        Returns:
            The bound search-type record, or ``None`` when the server sent no
            body.

        Raises:
            AdminNotFoundError: When no ETag was passed and the type does not
                exist.
            AdminConflictError: When the type changed since the ETag was read
                (HTTP 412).
            AdminOperationError: When the server rejects the call, or sent no
                ``ETag`` to read.
        """
        # SAND requires If-Match on `updateType`, so an update without
        # one never reached the server: the generated operation raised a bare
        # TypeError for the missing argument.
        if if_match is None:
            if_match = self._required_if_match(name, self.get(name=name))
        with _update_conflicts(f"search type {name!r}"):
            return cast(
                SearchTypeRecord | None,
                bind_one(
                    self._invoke(
                        self._api.update_type,
                        type_=name,
                        body=body,
                        validate_only=validate_only,
                        wait_for_refresh=wait_for_refresh,
                        if_match=_sand_if_match(if_match),
                    ),
                    SearchTypeRecord,
                ),
            )

    async def update_async(
        self,
        *,
        name: str,
        body: Any,
        validate_only: bool = False,
        wait_for_refresh: bool = False,
        if_match: str | None = None,
    ) -> SearchTypeRecord | None:
        """Asynchronously update a SAND type configuration.

        Args:
            name: Search type name.
            body: Raw or generated replacement payload.
            validate_only: Whether to validate without persisting.
            wait_for_refresh: Whether the service should wait for index refresh.
            if_match: ETag the type must still have, from
                ``SearchTypeRecord.etag``. SAND requires the header, so it is
                read with a :meth:`get` just before the PUT when omitted, which
                only covers the time between those two requests.

        Returns:
            The bound search-type record, or ``None`` when the server sent no
            body.

        Raises:
            AdminNotFoundError: When no ETag was passed and the type does not
                exist.
            AdminConflictError: When the type changed since the ETag was read
                (HTTP 412).
            AdminOperationError: When the server rejects the call, or sent no
                ``ETag`` to read.
        """
        # SAND requires If-Match on `updateType`, so an update without
        # one never reached the server: the generated operation raised a bare
        # TypeError for the missing argument.
        if if_match is None:
            if_match = self._required_if_match(name, await self.get_async(name=name))
        with _update_conflicts(f"search type {name!r}"):
            return cast(
                SearchTypeRecord | None,
                bind_one(
                    await self._invoke_async(
                        self._api.update_type_async,
                        type_=name,
                        body=body,
                        validate_only=validate_only,
                        wait_for_refresh=wait_for_refresh,
                        if_match=_sand_if_match(if_match),
                    ),
                    SearchTypeRecord,
                ),
            )

    def delete(self, *, name: str) -> None:
        """Delete a SAND type configuration by name.

        Args:
            name: Search type name.

        Raises:
            AdminNotFoundError: When no type of that name exists (HTTP 404).
            AdminOperationError: When the server refuses the delete.
        """
        pythonize(self._invoke(self._api.delete_type, type_=name))

    async def delete_async(self, *, name: str) -> None:
        """Asynchronously delete a SAND type configuration by name.

        Args:
            name: Search type name.

        Raises:
            AdminNotFoundError: As for :meth:`delete`.
            AdminOperationError: As for :meth:`delete`.
        """
        pythonize(await self._invoke_async(self._api.delete_type_async, type_=name))


class IconsService(_AdminServiceBase):
    """Service for icon metadata and binary content lookups.

    Args:
        datahub_api: Generated Data Hub API namespace used for icon calls.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: DatahubAPI

    def __init__(self, *, datahub_api: Any) -> None:
        """Bind the service to a generated Data Hub API namespace.

        Args:
            datahub_api: Generated Data Hub API namespace.
        """
        super().__init__(api=datahub_api)

    def list(self, *, object_type_name: str | None = None) -> builtins.list[IconRecord]:
        """List icon metadata, optionally scoped to one object type.

        Args:
            object_type_name: Optional entity/object type name.

        Returns:
            Bound icon records.
        """
        return cast(
            builtins.list[IconRecord],
            bind_many(
                self._invoke(
                    self._api.get_all_icons,
                    object_type_name=object_type_name if object_type_name is not None else UNSET,
                ),
                IconRecord,
            ),
        )

    async def list_async(self, *, object_type_name: str | None = None) -> builtins.list[IconRecord]:
        """Async variant of :meth:`list`.

        Args:
            object_type_name: Optional entity/object type name.

        Returns:
            Bound icon records.
        """
        return cast(
            builtins.list[IconRecord],
            bind_many(
                await self._invoke_async(
                    self._api.get_all_icons_async,
                    object_type_name=object_type_name if object_type_name is not None else UNSET,
                ),
                IconRecord,
            ),
        )

    def get(self, *, name: str) -> IconRecord | None:
        """Fetch icon metadata by icon name.

        Args:
            name: Icon name.

        Returns:
            The bound icon record, or ``None`` when not found.
        """
        return cast(
            IconRecord | None,
            bind_one(self._invoke_or_none(self._api.get_icon_metadata, name=name), IconRecord),
        )

    async def get_async(self, *, name: str) -> IconRecord | None:
        """Async variant of :meth:`get`.

        Args:
            name: Icon name.

        Returns:
            The bound icon record, or ``None`` when not found.
        """
        return cast(
            IconRecord | None,
            bind_one(
                await self._invoke_or_none_async(self._api.get_icon_metadata_async, name=name),
                IconRecord,
            ),
        )

    def bytes(self, *, name: str) -> builtins.bytes | object | None:
        """Fetch raw icon bytes by icon name.

        Args:
            name: Icon name.

        Returns:
            The icon's bytes (the image file), ``None`` when the server sent
            no body, or the parsed payload when the generated operation
            decoded a non-binary answer.

        Raises:
            AdminNotFoundError: When no icon of that name exists (HTTP 404).
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            builtins.bytes | object | None,
            pythonize(self._invoke(self._api.get_icon_bytes, name=name)),
        )

    async def bytes_async(self, *, name: str) -> builtins.bytes | object | None:
        """Async variant of :meth:`bytes`.

        Args:
            name: Icon name.

        Returns:
            As for :meth:`bytes`.

        Raises:
            AdminNotFoundError: As for :meth:`bytes`.
            AdminOperationError: As for :meth:`bytes`.
        """
        return cast(
            builtins.bytes | object | None,
            pythonize(await self._invoke_async(self._api.get_icon_bytes_async, name=name)),
        )

    def bytes_by_name(self, *, object_type_name: str) -> builtins.bytes | object | None:
        """Fetch raw icon bytes for an object type's default icon.

        Args:
            object_type_name: Entity/object type name.

        Returns:
            The icon's bytes, ``None`` when the server sent no body, or the
            parsed payload when the generated operation decoded a non-binary
            answer.

        Raises:
            AdminNotFoundError: When the object type has no icon (HTTP 404).
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            builtins.bytes | object | None,
            pythonize(
                self._invoke(self._api.get_icon_bytes_by_name, object_type_name=object_type_name)
            ),
        )

    async def bytes_by_name_async(self, *, object_type_name: str) -> builtins.bytes | object | None:
        """Async variant of :meth:`bytes_by_name`.

        Args:
            object_type_name: Entity/object type name.

        Returns:
            As for :meth:`bytes_by_name`.

        Raises:
            AdminNotFoundError: As for :meth:`bytes_by_name`.
            AdminOperationError: As for :meth:`bytes_by_name`.
        """
        return cast(
            builtins.bytes | object | None,
            pythonize(
                await self._invoke_async(
                    self._api.get_icon_bytes_by_name_async, object_type_name=object_type_name
                )
            ),
        )

    def decoration(self, *, object_type_name: str) -> IconDecorationRecord | None:
        """Fetch icon decoration metadata for an object type.

        Args:
            object_type_name: Entity/object type name.

        Returns:
            The bound icon-decoration record, or ``None`` when not found.
        """
        return cast(
            IconDecorationRecord | None,
            bind_one(
                self._invoke_or_none(
                    self._api.get_icon_decoration, object_type_name=object_type_name
                ),
                IconDecorationRecord,
            ),
        )

    async def decoration_async(self, *, object_type_name: str) -> IconDecorationRecord | None:
        """Async variant of :meth:`decoration`.

        Args:
            object_type_name: Entity/object type name.

        Returns:
            The bound icon-decoration record, or ``None`` when not found.
        """
        return cast(
            IconDecorationRecord | None,
            bind_one(
                await self._invoke_or_none_async(
                    self._api.get_icon_decoration_async, object_type_name=object_type_name
                ),
                IconDecorationRecord,
            ),
        )


class SolutionPublishRecord(RawBackedHandle):
    """Result of one solution publish: counts and the items that failed.

    Args:
        raw: Generated ``SolutionPublishResult`` payload or mapping.
    """

    def __init__(self, raw: Any) -> None:
        """Bind the record to a generated publish-result payload.

        Args:
            raw: Generated ``SolutionPublishResult`` payload or mapping.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a debug representation."""
        return (
            f"SolutionPublishRecord(solution_name={self.solution_name!r}, "
            f"successful={self.successful!r}, failed={self.failed!r})"
        )

    @property
    def solution_name(self) -> str | None:
        """The published solution's name."""
        return raw_str(self.raw, "solution_name", "solutionName")

    @property
    def solution_label(self) -> str | None:
        """The published solution's localized label."""
        return raw_str(self.raw, "solution_label", "solutionLabel")

    @property
    def successful(self) -> int | None:
        """How many items the server published."""
        return raw_int(self.raw, "successful")

    @property
    def failed(self) -> int | None:
        """How many items the server could not publish."""
        return raw_int(self.raw, "failed")

    @property
    def results(self) -> builtins.list[JsonObject]:
        """The per-item results as plain dicts, as the server listed them."""
        items = raw_get(self.raw, "results", default=[])
        if not isinstance(items, list):
            return []
        return [
            cast(JsonObject, raw_to_python(item))
            for item in items
            if isinstance(raw_to_python(item), dict)
        ]

    @property
    def errors(self) -> builtins.list[JsonObject]:
        """Every error the server reported, one dict per failed item error.

        Each dict carries the item's ``type``, ``name`` and ``label`` next to
        the error's own ``name`` and ``message``.
        """
        flattened: builtins.list[JsonObject] = []
        for item in self.results:
            raw_errors = item.get("errors", [])
            if not isinstance(raw_errors, list):
                continue
            for error in raw_errors:
                if not isinstance(error, dict):
                    continue
                flattened.append({
                    "type": item.get("type"),
                    "name": error.get("name", item.get("name")),
                    "label": item.get("label"),
                    "message": error.get("message"),
                })
        return flattened

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the publish result."""
        return {
            "solution_name": self.solution_name,
            "solution_label": self.solution_label,
            "successful": self.successful,
            "failed": self.failed,
            "results": self.results,
            "errors": self.errors,
        }


def _publish_failure(solution_name: str, record: SolutionPublishRecord) -> AdminOperationError:
    """Build the error a publish with failed items raises."""
    lines = [
        f"{error.get('type') or 'item'} {error.get('name')!r}: "
        f"{error.get('message') or 'no message'}"
        for error in record.errors
    ]
    if not lines:
        lines = [
            f"{item.get('type') or 'item'} {item.get('name')!r}: failed"
            for item in record.results
            if isinstance(item.get("failed"), int) and cast(int, item.get("failed")) > 0
        ]
    total = (record.successful or 0) + (record.failed or 0)
    return AdminOperationError(
        f"Publishing solution {solution_name!r} failed for {record.failed} of {total} items: "
        + "; ".join(lines),
        details=tuple(lines),
        raw=record.raw_dict(),
        remediation="Fix the listed items and publish again; the successful items are published.",
    )


class SolutionsService(_AdminServiceBase):
    """Service for solution publishing operations.

    Args:
        datahub_api: Generated Data Hub API namespace used for solution calls.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: DatahubAPI

    def __init__(self, *, datahub_api: Any) -> None:
        """Bind the service to a generated Data Hub API namespace.

        Args:
            datahub_api: Generated Data Hub API namespace.
        """
        super().__init__(api=datahub_api)

    def publish(
        self, *, solution_name: str, body: Any | None = None
    ) -> SolutionPublishRecord | None:
        """Publish a solution's configuration (``POST /solutions/{name}/publish``).

        The operation is synchronous: the server answers with the counts once
        every item has been tried.

        Args:
            solution_name: Solution name.
            body: Optional raw payload. The spec says the request body is
                empty, so an empty JSON object is sent when omitted.

        Returns:
            The publish result, or ``None`` when the server sent no body.

        Raises:
            AdminOperationError: When the server rejects the call, or when it
                answers 200 with ``failed > 0``; the message and ``details``
                then name every failed item, and ``raw`` holds the result.
        """
        # `body` was required although the spec says it is empty, and
        # a result with `failed > 0` came back as a plain dict, so a script
        # that checked only for an exception believed the publish succeeded.
        payload = pythonize(
            self._invoke(
                self._api.solution_publish,
                solution_name=solution_name,
                body={} if body is None else body,
            )
        )
        return _publish_record(solution_name, payload)

    async def publish_async(
        self, *, solution_name: str, body: Any | None = None
    ) -> SolutionPublishRecord | None:
        """Async variant of :meth:`publish`.

        Args:
            solution_name: Solution name.
            body: Optional raw payload; an empty JSON object when omitted.

        Returns:
            The publish result, or ``None`` when the server sent no body.

        Raises:
            AdminOperationError: As for :meth:`publish`.
        """
        payload = pythonize(
            await self._invoke_async(
                self._api.solution_publish_async,
                solution_name=solution_name,
                body={} if body is None else body,
            )
        )
        return _publish_record(solution_name, payload)


def _publish_record(solution_name: str, payload: object | None) -> SolutionPublishRecord | None:
    """Bind a publish answer and refuse one that reports failed items."""
    if payload is None:
        return None
    record = SolutionPublishRecord(payload)
    if (record.failed or 0) > 0:
        raise _publish_failure(solution_name, record)
    return record

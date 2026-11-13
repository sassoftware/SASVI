# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Sheets, insights and workspaces of a bound top-level document.

Reads the document's sheets (hydrating workspace graphs through
``_document_runtime_workspace_graph``), copies sheets in from another document,
and creates, updates and deletes insights and workspaces. Every write goes
through :meth:`DocumentSheetOperations._write_sheets`, which computes the patch
from the sheets as they are under the document lock. The payloads it sends are
built by the pure functions in ``_document_runtime_sheet_builders``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, cast

from ._document_runtime_metadata import DocumentRuntimeError, _snapshot_version
from ._document_runtime_sheet_builders import (
    _WORKSPACE_COPY_EXCLUDED_FIELDS,
    _new_insight_payload,
    _new_workspace_payload,
    _normalized_sheet_operations,
    _normalized_sheet_payload,
    _sheet_ids,
    find_created_sheet,
    find_sheet,
)
from ._document_runtime_sheets import (
    _json_compatible,
    _sanitize_sheet_cell_payload,
    _sanitize_sheet_payload,
    _sheet_type,
)
from ._document_runtime_state import DocumentRuntimeState
from ._document_runtime_workspace_graph import (
    hydrate_workspace_graph,
    hydrate_workspace_graph_async,
)
from ._document_write import RawJsonPatchWrite, WriteRequest, locked_write, locked_write_async
from ._generated.datahub.models.enriched_document import EnrichedDocument
from ._generated.datahub.models.sheet import Sheet
from ._generated.datahub.models.sheet_copy_selection import SheetCopySelection
from ._generated.datahub.types import Unset
from .errors import ensure_datahub_success
from .insights.models import Insight, InsightCreate, InsightUpdate


class DocumentSheetOperations(DocumentRuntimeState):
    """Sheet, insight and workspace operations of a bound top-level document."""

    def list_sheets(self, *, sheet_type: str | None = None) -> list[Sheet]:
        """List worksheet/notesheet payloads attached to the current document.

        Args:
            sheet_type: Optional VI sheet type filter such as ``"NOTESHEET"``
                or ``"WORKSHEET"``.

        Returns:
            Generated sheet payloads.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_sheets(
                object_type_name=self.document_type,
                object_id=self.document_id,
            )
        )
        if result is None:
            return []
        sheets = [
            hydrate_workspace_graph(
                sheet,
                sand_api=self.sand_api,
                document_type=self.document_type,
                document_id=self.document_id,
            )
            for sheet in cast(list[Sheet], result)
        ]
        if sheet_type is None:
            return sheets
        return [sheet for sheet in sheets if _sheet_type(sheet) == sheet_type]

    async def list_sheets_async(self, *, sheet_type: str | None = None) -> list[Sheet]:
        """Asynchronously list worksheet/notesheet payloads attached to the document.

        Args:
            sheet_type: Optional VI sheet type filter such as ``"NOTESHEET"``
                or ``"WORKSHEET"``.

        Returns:
            Generated sheet payloads.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_sheets_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
            )
        )
        if result is None:
            return []
        sheets = [
            await hydrate_workspace_graph_async(
                sheet,
                sand_api=self.sand_api,
                document_type=self.document_type,
                document_id=self.document_id,
            )
            for sheet in cast(list[Sheet], result)
        ]
        if sheet_type is None:
            return sheets
        return [sheet for sheet in sheets if _sheet_type(sheet) == sheet_type]

    def get_sheet(self, *, sheet_id: int, sheet_type: str | None = None) -> Sheet | None:
        """Fetch one sheet by id and optional type.

        Args:
            sheet_id: Sheet identifier.
            sheet_type: Optional VI sheet type filter.

        Returns:
            The matching generated sheet payload, or ``None`` when not found.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_sheet(
                object_type_name=self.document_type,
                object_id=self.document_id,
                sheet_id=str(sheet_id),
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        sheet = hydrate_workspace_graph(
            cast(Sheet, result),
            sand_api=self.sand_api,
            document_type=self.document_type,
            document_id=self.document_id,
        )
        if sheet_type is not None and _sheet_type(sheet) != sheet_type:
            return None
        return sheet

    async def get_sheet_async(
        self, *, sheet_id: int, sheet_type: str | None = None
    ) -> Sheet | None:
        """Asynchronously fetch one sheet by id and optional type.

        Args:
            sheet_id: Sheet identifier.
            sheet_type: Optional VI sheet type filter.

        Returns:
            The matching generated sheet payload, or ``None`` when not found.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_sheet_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
                sheet_id=str(sheet_id),
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        sheet = await hydrate_workspace_graph_async(
            cast(Sheet, result),
            sand_api=self.sand_api,
            document_type=self.document_type,
            document_id=self.document_id,
        )
        if sheet_type is not None and _sheet_type(sheet) != sheet_type:
            return None
        return sheet

    def list_sheets_for(
        self,
        *,
        document_type: str,
        document_id: str,
        sheet_type: str | None = None,
    ) -> list[Sheet]:
        """List the sheets of another document without hydrating them.

        Used to verify a sheet-copy source; the payloads are the server's raw
        sheets, so workspace graphs are not synthesized.

        Args:
            document_type: Entity type name of the source document.
            document_id: Identifier of the source document.
            sheet_type: Optional VI sheet type filter.

        Returns:
            Generated sheet payloads; empty when the document has none or does
            not exist.
        """
        result = ensure_datahub_success(
            self.datahub_api.get_sheets(object_type_name=document_type, object_id=document_id),
            missing_is_none=True,
        )
        sheets = cast(list[Sheet], result or [])
        if sheet_type is None:
            return sheets
        return [sheet for sheet in sheets if _sheet_type(sheet) == sheet_type]

    async def list_sheets_for_async(
        self,
        *,
        document_type: str,
        document_id: str,
        sheet_type: str | None = None,
    ) -> list[Sheet]:
        """Asynchronously list the sheets of another document without hydrating them.

        Args:
            document_type: Entity type name of the source document.
            document_id: Identifier of the source document.
            sheet_type: Optional VI sheet type filter.

        Returns:
            Generated sheet payloads; empty when the document has none or does
            not exist.
        """
        result = ensure_datahub_success(
            await self.datahub_api.get_sheets_async(
                object_type_name=document_type, object_id=document_id
            ),
            missing_is_none=True,
        )
        sheets = cast(list[Sheet], result or [])
        if sheet_type is None:
            return sheets
        return [sheet for sheet in sheets if _sheet_type(sheet) == sheet_type]

    def copy_sheets(
        self,
        *,
        source_type: str,
        source_id: str,
        sheet_ids: Sequence[int],
    ) -> EnrichedDocument:
        """Copy sheets from another document onto the current document.

        Args:
            source_type: Entity type name of the document that owns the sheets.
            source_id: Identifier of the document that owns the sheets.
            sheet_ids: Identifiers of the sheets to copy.

        Returns:
            The refreshed generated document snapshot including the copies.

        Raises:
            DocumentRuntimeError: If the current document type is read-only or
                the copy returned no payload.
        """
        self.assert_mutable("update")
        result = ensure_datahub_success(
            self.datahub_api.create_sheets_copies(
                object_type_name=self.document_type,
                object_id=self.document_id,
                body=SheetCopySelection(
                    sheet_ids=list(sheet_ids),
                    object_type_name=source_type,
                    object_id=source_id,
                ),
            )
        )
        if result is None:
            raise DocumentRuntimeError("Sheet copy returned no payload")
        self.snapshot = cast(EnrichedDocument, result)
        return self.snapshot

    async def copy_sheets_async(
        self,
        *,
        source_type: str,
        source_id: str,
        sheet_ids: Sequence[int],
    ) -> EnrichedDocument:
        """Asynchronously copy sheets from another document onto the current document.

        Args:
            source_type: Entity type name of the document that owns the sheets.
            source_id: Identifier of the document that owns the sheets.
            sheet_ids: Identifiers of the sheets to copy.

        Returns:
            The refreshed generated document snapshot including the copies.

        Raises:
            DocumentRuntimeError: If the current document type is read-only or
                the copy returned no payload.
        """
        await self.assert_mutable_async("update")
        result = ensure_datahub_success(
            await self.datahub_api.create_sheets_copies_async(
                object_type_name=self.document_type,
                object_id=self.document_id,
                body=SheetCopySelection(
                    sheet_ids=list(sheet_ids),
                    object_type_name=source_type,
                    object_id=source_id,
                ),
            )
        )
        if result is None:
            raise DocumentRuntimeError("Sheet copy returned no payload")
        self.snapshot = cast(EnrichedDocument, result)
        return self.snapshot

    def create_insight(self, *, insight: InsightCreate) -> Insight:
        """Create a new insight sheet under the current document.

        Args:
            insight: Handwritten insight creation payload.

        Returns:
            The created handwritten insight model.
        """
        payload = _new_insight_payload(
            name=insight.name,
            cells=insight.cells,
            ux_state=insight.ux_state,
            tab_order=insight.tab_order,
        )
        existing_ids: set[int] = set()

        def append(current_sheets: Sequence[Sheet]) -> list[dict[str, Any]]:
            existing_ids.update(_sheet_ids(current_sheets))
            # Send the FULL sheets array as the value of a single add /sheets
            # op, matching what the SAS Visual Investigator UI does. The
            # server's /sheets/- append code path silently downgrades NOTESHEET
            # → WORKSHEET on this tenant; only the full-array replace preserves
            # the type.
            existing_payloads = [sheet.to_dict() for sheet in current_sheets]
            return [{"op": "add", "path": "/sheets", "value": [*existing_payloads, payload]}]

        result = self._write_sheets(operation="Insight create", build=append)
        created = find_created_sheet(
            result=result,
            existing_ids=existing_ids,
            sheet_type="NOTESHEET",
        )
        if created is not None:
            return Insight.model_validate(created.to_dict())

        # Fallback for partial server responses: refresh and look for the new
        # NOTESHEET among the freshly-fetched sheets.
        refreshed = self.refresh()
        created = find_created_sheet(
            result=refreshed,
            existing_ids=existing_ids,
            sheet_type="NOTESHEET",
        )
        if created is not None:
            return Insight.model_validate(created.to_dict())

        raise DocumentRuntimeError(
            f"Insight {insight.name!r} was created (PATCH succeeded) but the server "
            "did not return it and a follow-up refresh found no new NOTESHEET. "
            "Verify the document state."
        )

    async def create_insight_async(self, *, insight: InsightCreate) -> Insight:
        """Asynchronously create a new insight sheet under the current document.

        Same locked write as :meth:`create_insight`.

        Args:
            insight: Handwritten insight creation payload.

        Returns:
            The created handwritten insight model.
        """
        payload = _new_insight_payload(
            name=insight.name,
            cells=insight.cells,
            ux_state=insight.ux_state,
            tab_order=insight.tab_order,
        )
        existing_ids: set[int] = set()

        def append(current_sheets: Sequence[Sheet]) -> list[dict[str, Any]]:
            existing_ids.update(_sheet_ids(current_sheets))
            # Full /sheets replace-array shape; see create_insight for rationale.
            existing_payloads = [sheet.to_dict() for sheet in current_sheets]
            return [{"op": "add", "path": "/sheets", "value": [*existing_payloads, payload]}]

        result = await self._write_sheets_async(operation="Insight create", build=append)
        created = find_created_sheet(
            result=result,
            existing_ids=existing_ids,
            sheet_type="NOTESHEET",
        )
        if created is not None:
            return Insight.model_validate(created.to_dict())

        # Fallback for partial server responses: refresh and look for the new
        # NOTESHEET among the freshly-fetched sheets.
        refreshed = await self.refresh_async()
        created = find_created_sheet(
            result=refreshed,
            existing_ids=existing_ids,
            sheet_type="NOTESHEET",
        )
        if created is not None:
            return Insight.model_validate(created.to_dict())

        raise DocumentRuntimeError(
            f"Insight {insight.name!r} was created (PATCH succeeded) but the server "
            "did not return it and a follow-up refresh found no new NOTESHEET. "
            "Verify the document state."
        )

    def update_insight(self, *, insight_id: int, insight: InsightUpdate) -> Insight:
        """Update one existing insight sheet by id.

        Args:
            insight_id: Insight sheet identifier.
            insight: Handwritten insight update payload.

        Returns:
            The updated handwritten insight model.
        """
        payload: dict[str, Any] = {}

        def replace(current_sheets: Sequence[Sheet]) -> list[dict[str, Any]]:
            index, current = find_sheet(
                current_sheets,
                sheet_id=insight_id,
                sheet_type="NOTESHEET",
                owner=f"{self.document_type}/{self.document_id}",
            )
            # The sheet's own cells went through the typed-model round
            # trip, which stored a colleague's LIVE cell back as Static, moved a
            # LIVE network cell's networkData under result and injected model
            # defaults into every untouched STATIC cell. The stored cells are
            # only sanitized; the cells in ``insight`` are the caller's typed
            # models, which the model validator normalized at construction.
            payload.update(_sanitize_sheet_payload(current.to_dict()))
            payload.update(insight.model_dump(by_alias=True, exclude_none=True))
            raw_cells = payload.get("cells")
            if isinstance(raw_cells, Sequence) and not isinstance(raw_cells, str | bytes):
                payload["cells"] = [
                    _sanitize_sheet_cell_payload(cast(Mapping[str, Any], cell))
                    if isinstance(cell, Mapping)
                    else _json_compatible(cell)
                    for cell in raw_cells
                ]
            payload["id"] = insight_id
            payload["type"] = "NOTESHEET"
            return [{"op": "replace", "path": f"/sheets/{index}", "value": payload}]

        self._write_sheets(operation="Insight update", build=replace)
        updated = self.get_sheet(sheet_id=insight_id, sheet_type="NOTESHEET")
        if updated is None:
            return Insight.model_validate(payload)
        return Insight.model_validate(updated.to_dict())

    async def update_insight_async(self, *, insight_id: int, insight: InsightUpdate) -> Insight:
        """Asynchronously update one existing insight sheet by id.

        Same locked write as :meth:`update_insight`.

        Args:
            insight_id: Insight sheet identifier.
            insight: Handwritten insight update payload.

        Returns:
            The updated handwritten insight model.
        """
        payload: dict[str, Any] = {}

        def replace(current_sheets: Sequence[Sheet]) -> list[dict[str, Any]]:
            index, current = find_sheet(
                current_sheets,
                sheet_id=insight_id,
                sheet_type="NOTESHEET",
                owner=f"{self.document_type}/{self.document_id}",
            )
            # See ``update_insight``. The stored cells are only sanitized.
            payload.update(_sanitize_sheet_payload(current.to_dict()))
            payload.update(insight.model_dump(by_alias=True, exclude_none=True))
            raw_cells = payload.get("cells")
            if isinstance(raw_cells, Sequence) and not isinstance(raw_cells, str | bytes):
                payload["cells"] = [
                    _sanitize_sheet_cell_payload(cast(Mapping[str, Any], cell))
                    if isinstance(cell, Mapping)
                    else _json_compatible(cell)
                    for cell in raw_cells
                ]
            payload["id"] = insight_id
            payload["type"] = "NOTESHEET"
            return [{"op": "replace", "path": f"/sheets/{index}", "value": payload}]

        await self._write_sheets_async(operation="Insight update", build=replace)
        updated = await self.get_sheet_async(sheet_id=insight_id, sheet_type="NOTESHEET")
        if updated is None:
            return Insight.model_validate(payload)
        return Insight.model_validate(updated.to_dict())

    def delete_sheet(self, *, sheet_id: int, sheet_type: str) -> None:
        """Delete one sheet by id and type.

        Args:
            sheet_id: Sheet identifier.
            sheet_type: VI sheet type such as ``"NOTESHEET"`` or
                ``"WORKSHEET"``.
        """

        def remove(current_sheets: Sequence[Sheet]) -> list[dict[str, Any]]:
            index, _ = find_sheet(
                current_sheets,
                sheet_id=sheet_id,
                sheet_type=sheet_type,
                owner=f"{self.document_type}/{self.document_id}",
            )
            return [{"op": "remove", "path": f"/sheets/{index}"}]

        self._write_sheets(operation="Sheet delete", build=remove)

    async def delete_sheet_async(self, *, sheet_id: int, sheet_type: str) -> None:
        """Asynchronously delete one sheet by id and type.

        Args:
            sheet_id: Sheet identifier.
            sheet_type: VI sheet type such as ``"NOTESHEET"`` or
                ``"WORKSHEET"``.
        """

        def remove(current_sheets: Sequence[Sheet]) -> list[dict[str, Any]]:
            index, _ = find_sheet(
                current_sheets,
                sheet_id=sheet_id,
                sheet_type=sheet_type,
                owner=f"{self.document_type}/{self.document_id}",
            )
            return [{"op": "remove", "path": f"/sheets/{index}"}]

        await self._write_sheets_async(operation="Sheet delete", build=remove)

    def update_sheet_payload(
        self,
        *,
        sheet_id: int,
        sheet_type: str,
        payload: Mapping[str, Any] | None = None,
        merge: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    ) -> Sheet:
        """Write one sheet, either merged onto its current state or replaced outright.

        Pass exactly one of ``merge`` and ``payload``.

        Args:
            sheet_id: Sheet identifier.
            sheet_type: VI sheet type such as ``"NOTESHEET"`` or
                ``"WORKSHEET"``.
            payload: Raw sheet payload that REPLACES the whole sheet. Every
                cell, node and field a colleague saved since the caller read
                the sheet is overwritten. Use it only when the caller means to
                replace the sheet.
            merge: Receives the sheet's own payload as the service returned it
                under the document lock (never a hydrated workspace graph) and
                returns the payload to write. It runs under the lock, so it
                must be pure computation with no I/O. An exception it raises
                aborts the write, releases the lock and reaches the caller.

        Returns:
            The updated generated sheet payload.

        Raises:
            DocumentRuntimeError: If both or neither of ``merge`` and
                ``payload`` are given, or the sheet no longer exists.
        """
        if (payload is None) == (merge is None):
            raise DocumentRuntimeError(
                "update_sheet_payload takes exactly one of payload= and merge="
            )
        written: dict[str, Any] = {}
        if payload is not None:
            written.update(_normalized_sheet_payload(payload, sheet_id, sheet_type))

        def replace(current_sheets: Sequence[Sheet]) -> list[dict[str, Any]]:
            index, current = find_sheet(
                current_sheets,
                sheet_id=sheet_id,
                sheet_type=sheet_type,
                owner=f"{self.document_type}/{self.document_id}",
            )
            # A handle used to pass the payload it held, which can be
            # hours old, so a colleague's cell edit on the same sheet was
            # reverted. ``merge`` applies the caller's change to the sheet as
            # it is under the lock instead.
            if merge is not None:
                merged = merge(_sanitize_sheet_payload(current.to_dict()))
                # The build can run again inside one lock window (the retry without ``If-Match``).
                written.clear()
                # The merged sheet holds the service's own cells plus the
                # caller's change, which the handle normalized before the lock.
                # Materializing them all here rewrote a colleague's LIVE cell
                # to Static on every write.
                written.update(
                    _normalized_sheet_payload(merged, sheet_id, sheet_type, materialize_cells=False)
                )
            # Full /sheets replace-array shape; see create_insight for
            # rationale. ``replace /sheets/{index}`` silently no-ops workspace
            # internals on this tenant (added nodes/links don't persist).
            sheet_payloads: list[dict[str, Any]] = [sheet.to_dict() for sheet in current_sheets]
            sheet_payloads[index] = written
            return [{"op": "add", "path": "/sheets", "value": sheet_payloads}]

        self._write_sheets(operation="Sheet update", build=replace)
        updated = self.get_sheet(sheet_id=sheet_id, sheet_type=sheet_type)
        if updated is None:
            return Sheet.from_dict(written)
        return updated

    def create_workspace(
        self,
        *,
        name: str,
        cells: Sequence[Mapping[str, Any]] | None = None,
        tab_order: int | None = None,
        extra: Mapping[str, Any] | None = None,
        source_sheet_id: int | None = None,
    ) -> Sheet:
        """Create a new workspace sheet under the current document.

        Args:
            name: Workspace sheet name.
            cells: Optional initial worksheet cell payloads.
            tab_order: Optional worksheet tab order.
            extra: Additional raw worksheet payload fields.
            source_sheet_id: Optional workspace to copy. Its cells and sheet
                fields are read from the document under the lock, so the copy
                carries the graph the service stores, never a hydrated one.
                ``cells`` and ``extra`` are laid over what is copied.

        Returns:
            The created generated worksheet payload.

        Raises:
            DocumentOperationError: If ``source_sheet_id`` is not a workspace of
                this document.
        """
        existing_ids: set[int] = set()

        def append(current_sheets: Sequence[Sheet]) -> list[dict[str, Any]]:
            existing_ids.update(_sheet_ids(current_sheets))
            copied_cells = cells
            copied_extra: dict[str, Any] = dict(extra or {})
            if source_sheet_id is not None:
                # duplicate() sent the cells the handle held. With SAND
                # configured those were hydrated, and the strip then removed
                # the whole nodes/links/numNodes members from the copy, stored
                # state included. The source is read under the lock instead.
                _index, source = find_sheet(
                    current_sheets,
                    sheet_id=source_sheet_id,
                    sheet_type="WORKSHEET",
                    owner=f"{self.document_type}/{self.document_id}",
                )
                source_payload = _sanitize_sheet_payload(source.to_dict())
                source_cells = source_payload.get("cells")
                if copied_cells is None and isinstance(source_cells, list):
                    copied_cells = [cell for cell in source_cells if isinstance(cell, Mapping)]
                copied_extra = {
                    key: value
                    for key, value in source_payload.items()
                    if key not in _WORKSPACE_COPY_EXCLUDED_FIELDS
                } | copied_extra
            # The tab order follows the sheets that exist now, so the payload
            # is built here rather than before the lock.
            payload = _new_workspace_payload(
                name=name,
                cells=copied_cells,
                extra=copied_extra,
                tab_order=tab_order,
                existing_sheets=current_sheets,
            )
            # Full /sheets replace-array shape; see create_insight for rationale.
            existing_payloads = [sheet.to_dict() for sheet in current_sheets]
            return [{"op": "add", "path": "/sheets", "value": [*existing_payloads, payload]}]

        result = self._write_sheets(operation="Workspace create", build=append)
        created = find_created_sheet(
            result=result,
            existing_ids=existing_ids,
            sheet_type="WORKSHEET",
        )
        if created is not None:
            return created

        # Fallback for partial server responses: refresh and look for the new
        # WORKSHEET among the freshly-fetched sheets.
        refreshed = self.refresh()
        created = find_created_sheet(
            result=refreshed,
            existing_ids=existing_ids,
            sheet_type="WORKSHEET",
        )
        if created is not None:
            return created
        raise DocumentRuntimeError(
            f"Workspace {name!r} was created (PATCH succeeded) but the server did "
            "not return it and a follow-up refresh found no new WORKSHEET. "
            "Verify the document state."
        )

    async def create_workspace_async(
        self,
        *,
        name: str,
        cells: Sequence[Mapping[str, Any]] | None = None,
        tab_order: int | None = None,
        extra: Mapping[str, Any] | None = None,
        source_sheet_id: int | None = None,
    ) -> Sheet:
        """Asynchronously create a new workspace sheet under the current document.

        Same locked write as :meth:`create_workspace`.

        Args:
            name: Workspace sheet name.
            cells: Optional initial worksheet cell payloads.
            tab_order: Optional worksheet tab order.
            extra: Additional raw worksheet payload fields.
            source_sheet_id: Optional workspace to copy, read under the lock.

        Returns:
            The created generated worksheet payload.

        Raises:
            DocumentOperationError: If ``source_sheet_id`` is not a workspace of
                this document.
        """
        existing_ids: set[int] = set()

        def append(current_sheets: Sequence[Sheet]) -> list[dict[str, Any]]:
            existing_ids.update(_sheet_ids(current_sheets))
            copied_cells = cells
            copied_extra: dict[str, Any] = dict(extra or {})
            if source_sheet_id is not None:
                # See ``create_workspace``; the source is read under the lock.
                _index, source = find_sheet(
                    current_sheets,
                    sheet_id=source_sheet_id,
                    sheet_type="WORKSHEET",
                    owner=f"{self.document_type}/{self.document_id}",
                )
                source_payload = _sanitize_sheet_payload(source.to_dict())
                source_cells = source_payload.get("cells")
                if copied_cells is None and isinstance(source_cells, list):
                    copied_cells = [cell for cell in source_cells if isinstance(cell, Mapping)]
                copied_extra = {
                    key: value
                    for key, value in source_payload.items()
                    if key not in _WORKSPACE_COPY_EXCLUDED_FIELDS
                } | copied_extra
            payload = _new_workspace_payload(
                name=name,
                cells=copied_cells,
                extra=copied_extra,
                tab_order=tab_order,
                existing_sheets=current_sheets,
            )
            existing_payloads = [sheet.to_dict() for sheet in current_sheets]
            return [{"op": "add", "path": "/sheets", "value": [*existing_payloads, payload]}]

        result = await self._write_sheets_async(operation="Workspace create", build=append)
        created = find_created_sheet(
            result=result,
            existing_ids=existing_ids,
            sheet_type="WORKSHEET",
        )
        if created is not None:
            return created

        # Fallback for partial server responses: refresh and look for the new
        # WORKSHEET among the freshly-fetched sheets.
        refreshed = await self.refresh_async()
        created = find_created_sheet(
            result=refreshed,
            existing_ids=existing_ids,
            sheet_type="WORKSHEET",
        )
        if created is not None:
            return created
        raise DocumentRuntimeError(
            f"Workspace {name!r} was created (PATCH succeeded) but the server did "
            "not return it and a follow-up refresh found no new WORKSHEET. "
            "Verify the document state."
        )

    def _write_sheets(
        self,
        *,
        operation: str,
        build: Callable[[Sequence[Sheet]], list[dict[str, Any]]],
    ) -> EnrichedDocument:
        """Apply one sheet change, computed from the sheets as they are under the lock.

        Every sheet write used to list the sheets, then take the lock,
        then send a change computed from that earlier list. The full-array
        writes replaced ``/sheets`` with a stale copy, so a sheet a colleague
        saved in between was deleted; the indexed writes patched whatever had
        moved into that position. The ETag was read under the lock, so
        ``If-Match`` always matched and could never catch it. The same ordering
        had been fixed for child documents only.

        ``build`` now receives the sheets read under the lock, after the ETag,
        and returns the JSON Patch. They are the service's own payloads, not
        hydrated ones: a synthesized workspace graph must not be written back
        into a sheet the caller never touched.

        Args:
            operation: Short description for log lines and error text.
            build: Turns the current sheets into JSON Patch operations. It runs
                under the lock and must not perform I/O.

        Returns:
            The document after the write.
        """

        def read() -> tuple[EnrichedDocument, list[Sheet]]:
            # The snapshot is captured here, under the lock, so a
            # concurrent refresh() cannot swap it before the version fallback.
            # The sheets and the fallback version came from two reads,
            # ``/sheets`` here and the document in ``version_of``, so every
            # sheet write on a tenant without ETags paid an extra round trip.
            # The document payload carries the same raw, unhydrated sheets, so
            # one read under the lock serves both. ``/sheets`` is read only when
            # the document comes back without a sheet array.
            document = self.refresh()
            sheets = document.sheets
            if isinstance(sheets, Unset):
                sheets = self.list_sheets_for(
                    document_type=self.document_type, document_id=self.document_id
                )
            return document, list(sheets)

        def version_of(state: tuple[EnrichedDocument, list[Sheet]]) -> int | None:
            # On a tenant that sends no ETag the fallback version came
            # from the handle's snapshot, which is as old as the handle. Every
            # sheet write from a handle bound before the document's last write
            # 412'd, was re-sent without a precondition and logged a warning
            # about overwriting a concurrent edit, although the sheet array
            # itself had been read fresh under the lock. The version now comes
            # from the document read made under the lock (the same read
            # that supplied the sheets).
            return _snapshot_version(state[0])

        def request(
            state: tuple[EnrichedDocument, list[Sheet]], _if_match: str | None
        ) -> WriteRequest:
            # Runtime-level transport exception: sheet updates are sent as raw
            # JSON Patch because the generated Data Hub patch binding does not
            # model the notesheet/worksheet payload quirks well enough.
            return RawJsonPatchWrite(_normalized_sheet_operations(build(state[1])))

        written = locked_write(
            self.datahub_api,
            document_type=self.document_type,
            document_id=self.document_id,
            operation=operation,
            read=read,
            build=request,
            version_of=version_of,
            # Some tenants expose no ETag, the fallback ``version`` is a logical
            # revision counter rather than the token the service checks, and
            # the first attempt 412s. The retry (logged) stays inside
            # this lock window.
            allow_missing_if_match=True,
        )
        if written.document is None:
            return self.refresh()
        self.snapshot = written.document
        return self.snapshot

    async def _write_sheets_async(
        self,
        *,
        operation: str,
        build: Callable[[Sequence[Sheet]], list[dict[str, Any]]],
    ) -> EnrichedDocument:
        """Asynchronously apply one sheet change under the document lock.

        The async twin of :meth:`_write_sheets`: lock, ETag, read, build, send
        and unlock run in the same order through :func:`locked_write_async`.

        Args:
            operation: Short description for log lines and error text.
            build: Turns the current sheets into JSON Patch operations. It runs
                under the lock and must not perform I/O.

        Returns:
            The document after the write.
        """

        async def read() -> tuple[EnrichedDocument, list[Sheet]]:
            # See ``_write_sheets``. One document read under the
            # lock supplies both the sheets and the fallback version.
            document = await self.refresh_async()
            sheets = document.sheets
            if isinstance(sheets, Unset):
                sheets = await self.list_sheets_for_async(
                    document_type=self.document_type, document_id=self.document_id
                )
            return document, list(sheets)

        def version_of(state: tuple[EnrichedDocument, list[Sheet]]) -> int | None:
            # The version comes from the document read under the lock.
            return _snapshot_version(state[0])

        def request(
            state: tuple[EnrichedDocument, list[Sheet]], _if_match: str | None
        ) -> WriteRequest:
            # Runtime-level transport exception: see ``_write_sheets``.
            return RawJsonPatchWrite(_normalized_sheet_operations(build(state[1])))

        written = await locked_write_async(
            self.datahub_api,
            document_type=self.document_type,
            document_id=self.document_id,
            operation=operation,
            read=read,
            build=request,
            version_of=version_of,
            # The retry without If-Match (logged) stays inside this lock
            # window, as in ``_write_sheets``.
            allow_missing_if_match=True,
        )
        if written.document is None:
            return await self.refresh_async()
        self.snapshot = written.document
        return self.snapshot

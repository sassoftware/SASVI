# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The document runtime's own writes go through ``locked_write``.

``tests/test_locked_write.py`` proves the primitive. These prove the field
patch, the delete and the child rewrite are actually on it, by checking at the
runtime's own entry points the two failures the hand-written copies had: an
unlock failure that replaced the write's outcome, and an async unlock that
cancellation cut short.
"""

from __future__ import annotations

import asyncio
import logging
from types import SimpleNamespace
from typing import Any

import pytest

from sasvi._document_runtime_children import _rewrite_children_locked
from sasvi._document_runtime_core import DocumentRuntime
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi.errors import ConflictError, DocumentConflictError, TransientError


def _document(title: str, **extra: Any) -> EnrichedDocument:
    return EnrichedDocument.from_dict({
        "id": "d",
        "objectTypeName": "case",
        "fieldValues": {"title": title, "version": 3, **extra},
        "sheets": [],
    })


class Datahub:
    """A Data Hub whose unlock always fails, with a switch for a stale write."""

    def __init__(self, *, conflict: bool = False, hang: bool = False) -> None:
        self.conflict = conflict
        self.hang = hang
        self.log: list[str] = []

    def create_document_lock(self, **_kw: Any) -> dict[str, Any]:
        self.log.append("LOCK")
        return {}

    async def create_document_lock_async(self, **kw: Any) -> dict[str, Any]:
        return self.create_document_lock(**kw)

    def headers_for_document_detailed(self, **_kw: Any) -> SimpleNamespace:
        return SimpleNamespace(headers={"ETag": '"1"'}, status_code=200, content=b"")

    async def headers_for_document_detailed_async(self, **kw: Any) -> SimpleNamespace:
        return self.headers_for_document_detailed(**kw)

    def get_document(self, **_kw: Any) -> EnrichedDocument:
        return _document("old", child=[{"id": "c1", "fieldValues": {"name": "a"}}])

    def patch_document(self, **_kw: Any) -> EnrichedDocument:
        self.log.append("PATCH")
        if self.conflict:
            raise DocumentConflictError("412 precondition failed", status_code=412)
        return _document("NEW")

    async def patch_document_async(self, **kw: Any) -> EnrichedDocument:
        if self.hang:
            self.log.append("PATCH(start)")
            await asyncio.Event().wait()
        return self.patch_document(**kw)

    def update_internal_document(self, *, body: EnrichedDocument, **_kw: Any) -> EnrichedDocument:
        self.log.append("PUT")
        return body

    def delete_internal_document(self, **_kw: Any) -> None:
        self.log.append("DELETE")

    async def delete_internal_document_async(self, **kw: Any) -> None:
        if self.hang:
            self.log.append("DELETE(start)")
            await asyncio.Event().wait()
        self.delete_internal_document(**kw)

    def delete_document_lock(self, **_kw: Any) -> None:
        self.log.append("UNLOCK")
        if not self.hang:
            raise TransientError("connection reset during unlock")

    async def delete_document_lock_async(self, **kw: Any) -> None:
        for _ in range(3):
            await asyncio.sleep(0)
        self.delete_document_lock(**kw)


def _runtime(api: Datahub) -> DocumentRuntime:
    runtime = DocumentRuntime(
        datahub_api=api,  # type: ignore[arg-type]
        document_type="case",
        document_id="d",
        snapshot=_document("old"),
    )
    runtime.entity_type_mode = "MANAGED"
    return runtime


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_a_field_update_survives_a_failed_unlock(
    kind: str, caplog: pytest.LogCaptureFixture
) -> None:
    """It used to raise TransientError and leave the handle on the old title."""
    runtime = _runtime(Datahub())

    with caplog.at_level(logging.WARNING, logger="sasvi._document_write"):
        if kind == "sync":
            result = runtime._apply_patch_operations(operations=[])
        else:
            result = asyncio.run(runtime._apply_patch_operations_async(operations=[]))

    assert result.to_dict()["fieldValues"]["title"] == "NEW"
    assert runtime.snapshot.to_dict()["fieldValues"]["title"] == "NEW"
    assert "Failed to release the document lock on case/d" in caplog.text


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_a_conflict_survives_a_failed_unlock(kind: str) -> None:
    """It used to arrive as TransientError, so ``except ConflictError`` never fired."""
    runtime = _runtime(Datahub(conflict=True))

    with pytest.raises(ConflictError) as caught:
        if kind == "sync":
            runtime._apply_patch_operations(operations=[])
        else:
            asyncio.run(runtime._apply_patch_operations_async(operations=[]))

    assert caught.value.status_code == 412


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_a_delete_survives_a_failed_unlock(kind: str) -> None:
    api = Datahub()
    runtime = _runtime(api)

    if kind == "sync":
        runtime.delete()
    else:
        asyncio.run(runtime.delete_async())

    assert api.log == ["LOCK", "DELETE", "UNLOCK"]


def test_a_child_rewrite_survives_a_failed_unlock() -> None:
    api = Datahub()

    parent, children = _rewrite_children_locked(
        datahub_api=api,  # type: ignore[arg-type]
        parent_type="case",
        parent_id="d",
        child_type="child",
        mutate=lambda current: [*current, {"id": "c2", "fieldValues": {"name": "b"}}],
    )

    assert [child["id"] for child in children[:1]] == ["c1"]
    assert len(parent.to_dict()["fieldValues"]["child"]) == 2
    assert api.log == ["LOCK", "PUT", "UNLOCK"]


@pytest.mark.parametrize("entry", ["update", "delete"])
def test_a_twice_cancelled_async_write_still_releases_the_lock(entry: str) -> None:
    """A second cancel used to cancel the unlock, leaving the document locked."""

    async def scenario() -> list[str]:
        api = Datahub(hang=True)
        runtime = _runtime(api)
        call = (
            runtime._apply_patch_operations_async(operations=[])
            if entry == "update"
            else runtime.delete_async()
        )
        task = asyncio.ensure_future(call)
        while not any(step.endswith("(start)") for step in api.log):
            await asyncio.sleep(0)
        task.cancel()
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        for _ in range(10):
            await asyncio.sleep(0)
        return api.log

    assert asyncio.run(scenario())[-1] == "UNLOCK"

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Insight and workspace sheet copies between documents (workstream 5.8)."""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.datahub.models.sheet import Sheet
from sasvi._generated.datahub.models.sheet_copy_selection import SheetCopySelection
from sasvi.documents import InsightHandle, WorkspaceHandle
from sasvi.errors import DocumentOperationError
from tests.test_insights import FakeDatahubAPI, _make_sheet, client_document


class _CopyAPI(FakeDatahubAPI):
    """Serves one sheet set for the bound document and another for ``source-1``."""

    def __init__(self) -> None:
        super().__init__(sheets=[_make_sheet(sheet_id=1, name="Existing", tab_order=0)])
        self.source_sheets = [
            _make_sheet(sheet_id=10, name="Src Notes", type_="NOTESHEET", tab_order=0),
            _make_sheet(sheet_id=11, name="Src Work", type_="WORKSHEET", tab_order=1),
            _make_sheet(sheet_id=12, name="Src Notes 2", type_="NOTESHEET", tab_order=2),
        ]

    def get_sheets(self, **kwargs: Any) -> list[Sheet]:
        self.calls.append(("get_sheets", kwargs))
        if kwargs["object_id"] == "source-1":
            return list(self.source_sheets)
        return list(self.sheets)

    async def get_sheets_async(self, **kwargs: Any) -> list[Sheet]:
        self.calls.append(("get_sheets_async", kwargs))
        return self.get_sheets(**kwargs)

    def create_sheets_copies(self, **kwargs: Any) -> EnrichedDocument:
        self.calls.append(("create_sheets_copies", kwargs))
        body = cast(SheetCopySelection, kwargs["body"])
        assert body.object_id == "source-1"
        next_id = max(cast(int, sheet.id) for sheet in self.sheets) + 1
        for sheet_id in cast(list[int], body.sheet_ids):
            source = next(sheet for sheet in self.source_sheets if sheet.id == sheet_id)
            payload = source.to_dict()
            payload["id"] = next_id
            payload["tabOrder"] = len(self.sheets)
            self.sheets.append(Sheet.from_dict(payload))
            next_id += 1
        return self.get_document(
            entity_type_name=kwargs["object_type_name"], document_id=kwargs["object_id"]
        )

    async def create_sheets_copies_async(self, **kwargs: Any) -> EnrichedDocument:
        self.calls.append(("create_sheets_copies_async", kwargs))
        return self.create_sheets_copies(**kwargs)


def _calls(api: Any, name: str) -> list[dict[str, Any]]:
    return [kwargs for op, kwargs in api.calls if op == name]


def test_insights_copy_from_verifies_type_and_returns_new_handles() -> None:
    api = _CopyAPI()
    document = client_document(api)

    copied = document.insights.copy_from(("investigation", "source-1"), insight_ids=[12, 10])

    assert [type(item) for item in copied] == [InsightHandle, InsightHandle]
    assert [item.name for item in copied] == ["Src Notes 2", "Src Notes"]
    assert [item.id for item in copied] == [2, 3]
    call = _calls(api, "create_sheets_copies")[0]
    assert call["object_type_name"] == "alerts" and call["object_id"] == "alert-1"
    assert cast(SheetCopySelection, call["body"]).to_dict() == {
        "sheetIds": [12, 10],
        "objectTypeName": "investigation",
        "objectId": "source-1",
    }
    assert {item.id for item in document.insights.list()} == {1, 2, 3}


def test_copy_from_rejects_wrong_type_self_and_empty() -> None:
    api = _CopyAPI()
    document = client_document(api)

    with pytest.raises(DocumentOperationError, match="not insights of"):
        document.insights.copy_from(("investigation", "source-1"), insight_ids=[11])
    with pytest.raises(DocumentOperationError, match="onto itself"):
        document.insights.copy_from(("alerts", "alert-1"), insight_ids=[1])
    with pytest.raises(DocumentOperationError, match="at least one"):
        document.insights.copy_from(("investigation", "source-1"), insight_ids=[])
    with pytest.raises(DocumentOperationError, match=r"insight_ids\[0\]"):
        document.insights.copy_from(("investigation", "source-1"), insight_ids=cast(Any, ["10"]))
    with pytest.raises(DocumentOperationError, match="not workspaces of"):
        document.workspaces.copy_from(("investigation", "source-1"), workspace_ids=[10])
    assert not _calls(api, "create_sheets_copies")


def test_workspaces_copy_from_returns_workspace_handles() -> None:
    api = _CopyAPI()
    document = client_document(api)

    copied = document.workspaces.copy_from(("investigation", "source-1"), workspace_ids=[11])

    assert len(copied) == 1
    assert isinstance(copied[0], WorkspaceHandle)
    assert copied[0].name == "Src Work"
    assert cast(SheetCopySelection, _calls(api, "create_sheets_copies")[0]["body"]).sheet_ids == [
        11
    ]


def test_copy_from_async_twins_use_async_copy_op() -> None:
    api = _CopyAPI()
    document = client_document(api)

    async def _run() -> None:
        insights = await document.insights.copy_from_async(
            ("investigation", "source-1"), insight_ids=[10]
        )
        assert [item.name for item in insights] == ["Src Notes"]
        workspaces = await document.workspaces.copy_from_async(
            ("investigation", "source-1"), workspace_ids=[11]
        )
        assert [item.name for item in workspaces] == ["Src Work"]
        with pytest.raises(DocumentOperationError, match="onto itself"):
            await document.insights.copy_from_async(("alerts", "alert-1"), insight_ids=[1])

    asyncio.run(_run())

    assert len(_calls(api, "create_sheets_copies_async")) == 2
    assert _calls(api, "get_sheets_async")


class _RacingCopyAPI(_CopyAPI):
    """A colleague adds a sheet on the same document while the copy runs."""

    def __init__(self, colleague_name: str) -> None:
        super().__init__()
        self.colleague_name = colleague_name

    def create_sheets_copies(self, **kwargs: Any) -> EnrichedDocument:
        colleague = _make_sheet(
            sheet_id=99, name=self.colleague_name, type_="NOTESHEET", tab_order=9
        )
        self.sheets.append(colleague)
        return super().create_sheets_copies(**kwargs)


def test_a_colleagues_new_sheet_is_not_returned_as_a_copy() -> None:
    document = client_document(_RacingCopyAPI("Colleague sheet"))
    copied = document.insights.copy_from(("investigation", "source-1"), insight_ids=[10])
    assert [item.name for item in copied] == ["Src Notes"]


def test_an_indistinguishable_new_sheet_raises_instead_of_guessing() -> None:
    document = client_document(_RacingCopyAPI("Src Notes"))
    with pytest.raises(DocumentOperationError, match="cannot tell which are the copies"):
        document.insights.copy_from(("investigation", "source-1"), insight_ids=[10])


def test_async_copy_ignores_a_colleagues_sheet() -> None:
    document = client_document(_RacingCopyAPI("Colleague sheet"))

    async def run() -> Any:
        return await document.insights.copy_from_async(
            ("investigation", "source-1"), insight_ids=[10]
        )

    copied = asyncio.run(run())
    assert [item.name for item in copied] == ["Src Notes"]

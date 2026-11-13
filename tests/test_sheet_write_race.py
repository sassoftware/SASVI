# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A sheet write never deletes or overwrites a colleague's sheet.

Every sheet write used to list the sheets, then take the lock, then send a
change computed from the earlier list. Here a colleague saves a sheet in that
gap, at the moment the SDK asks for the lock. The ETag is read under the lock,
so ``If-Match`` matches and cannot catch it: the only defence is to read the
sheets under the lock too. Each test fails against the old ordering.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from tests.test_insights import FakeDatahubAPI, _make_sheet, client_document

MINE = 11
COLLEAGUE = 99


def _server(*, colleague_first: bool) -> FakeDatahubAPI:
    """A document with one insight, where a colleague saves another mid-write.

    Args:
        colleague_first: Insert the colleague's sheet *before* ours, so every
            array index the SDK computed earlier now names a different sheet.
    """
    mine = _make_sheet(sheet_id=MINE, name="Mine", type_="NOTESHEET", tab_order=0)
    workspace = _make_sheet(sheet_id=12, name="Canvas", type_="WORKSHEET", tab_order=1)
    api = FakeDatahubAPI(sheets=[mine, workspace])
    take_lock = api.create_document_lock

    def lock_after_a_colleague_saved(**kwargs: Any) -> Any:
        if not any(getattr(sheet, "id", None) == COLLEAGUE for sheet in api.sheets):
            theirs = _make_sheet(
                sheet_id=COLLEAGUE, name="COLLEAGUE", type_="NOTESHEET", tab_order=2
            )
            api.sheets.insert(0, theirs) if colleague_first else api.sheets.append(theirs)
        return take_lock(**kwargs)

    api.create_document_lock = lock_after_a_colleague_saved  # type: ignore[method-assign]
    return api


def _names(api: FakeDatahubAPI) -> list[str]:
    return [str(getattr(sheet, "name", None)) for sheet in api.sheets]


def _create_insight(document: Any) -> None:
    document.insights.create(name="New Insight")


def _create_workspace(document: Any) -> None:
    document.workspaces.create(name="New Canvas")


def _rename_insight(document: Any) -> None:
    document.insights.get(insight_id=MINE).update(name="Mine, renamed")


def _rename_workspace(document: Any) -> None:
    document.workspaces.get(workspace_id=12).update(name="Canvas, renamed")


def _delete_insight(document: Any) -> None:
    document.insights.get(insight_id=MINE).delete()


WRITES: dict[str, Callable[[Any], None]] = {
    "create_insight": _create_insight,
    "create_workspace": _create_workspace,
    "update_insight": _rename_insight,
    "update_workspace": _rename_workspace,
    "delete_insight": _delete_insight,
}


@pytest.mark.parametrize("colleague_first", [False, True], ids=["appended", "inserted-first"])
@pytest.mark.parametrize("write", WRITES, ids=list(WRITES))
def test_a_colleagues_sheet_survives_every_sheet_write(write: str, colleague_first: bool) -> None:
    api = _server(colleague_first=colleague_first)

    WRITES[write](client_document(api))

    assert "COLLEAGUE" in _names(api), _names(api)


@pytest.mark.parametrize("colleague_first", [False, True], ids=["appended", "inserted-first"])
def test_an_update_lands_on_the_sheet_it_named_not_on_its_old_index(
    colleague_first: bool,
) -> None:
    api = _server(colleague_first=colleague_first)

    _rename_insight(client_document(api))

    assert sorted(_names(api)) == ["COLLEAGUE", "Canvas", "Mine, renamed"]


@pytest.mark.parametrize("colleague_first", [False, True], ids=["appended", "inserted-first"])
def test_a_delete_removes_the_sheet_it_named_not_its_old_index(colleague_first: bool) -> None:
    api = _server(colleague_first=colleague_first)

    _delete_insight(client_document(api))

    assert sorted(_names(api)) == ["COLLEAGUE", "Canvas"]


def test_a_new_workspace_is_ordered_after_the_colleagues_sheet() -> None:
    """The tab order follows the sheets that exist under the lock."""
    api = _server(colleague_first=False)

    _create_workspace(client_document(api))

    created = next(sheet for sheet in api.sheets if getattr(sheet, "name", None) == "New Canvas")
    assert created.to_dict()["tabOrder"] == 3


def test_a_sheet_deleted_by_a_colleague_is_reported_and_nothing_is_written() -> None:
    mine = _make_sheet(sheet_id=MINE, name="Mine", type_="NOTESHEET", tab_order=0)
    api = FakeDatahubAPI(sheets=[mine])
    document = client_document(api)
    handle = document.insights.get(insight_id=MINE)
    take_lock = api.create_document_lock

    def lock_after_a_colleague_deleted(**kwargs: Any) -> Any:
        api.sheets.clear()
        return take_lock(**kwargs)

    api.create_document_lock = lock_after_a_colleague_deleted  # type: ignore[method-assign]

    with pytest.raises(Exception, match="was not found") as caught:
        handle.update(name="Mine, renamed")

    from sasvi.errors import DocumentOperationError

    assert isinstance(caught.value, DocumentOperationError)
    assert api.sheets == []
    assert api.document_locked is False

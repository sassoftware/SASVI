# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A stale insight handle never reverts a colleague's cell edit.

Sheet writes read the sheets under the lock, but the insight handle still built
the replacement sheet from the payload it held, which can be hours old. Here a
colleague edits the same insight at the moment the SDK asks for the lock. Each
handle operation must apply only its own change to the sheet as it is under the
lock. Each test fails against the held-payload write.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from sasvi.errors import DocumentOperationError
from tests.test_insights import FakeDatahubAPI, _make_sheet, client_document

INSIGHT = 11


def _text(cell_id: int, contents: str, *, row: int) -> dict[str, Any]:
    return {"id": cell_id, "type": "TEXT", "contents": contents, "row": row, "position": 0}


def _server(colleague: Callable[[dict[str, Any]], None]) -> FakeDatahubAPI:
    """One insight with two cells, which a colleague changes as the lock is taken."""
    sheet = _make_sheet(
        sheet_id=INSIGHT,
        name="Findings",
        cells=[_text(1, "first", row=0), _text(2, "second", row=1)],
    )
    api = FakeDatahubAPI(sheets=[sheet])
    take_lock = api.create_document_lock
    done: list[bool] = []

    def lock_after_a_colleague_saved(**kwargs: Any) -> Any:
        if not done:
            done.append(True)
            payload = api.sheets[0].to_dict()
            colleague(payload)
            api.sheets[0] = type(api.sheets[0]).from_dict(payload)
        return take_lock(**kwargs)

    api.create_document_lock = lock_after_a_colleague_saved  # type: ignore[method-assign]
    apply = api._apply

    def counted_apply(operation: Any) -> None:
        api.calls.append(("patch_operation", {"path": operation.path}))
        apply(operation)

    api._apply = counted_apply  # type: ignore[method-assign]
    return api


def _cells(api: FakeDatahubAPI) -> list[dict[str, Any]]:
    return list(api.sheets[0].to_dict()["cells"])


def _contents(api: FakeDatahubAPI) -> list[Any]:
    return [cell.get("contents") for cell in _cells(api)]


def _patches(api: FakeDatahubAPI) -> int:
    return sum(1 for name, _ in api.calls if name == "patch_operation")


def _unlocks(api: FakeDatahubAPI) -> int:
    return sum(1 for name, _ in api.calls if name == "delete_document_lock")


def _locks(api: FakeDatahubAPI) -> int:
    return sum(1 for name, _ in api.calls if name == "create_document_lock")


def _colleague_adds_a_cell(payload: dict[str, Any]) -> None:
    payload["cells"].append(_text(3, "colleague", row=2))


def _colleague_edits_the_first_cell(payload: dict[str, Any]) -> None:
    payload["cells"][0]["contents"] = "first, edited by a colleague"


def _colleague_deletes_the_second_cell(payload: dict[str, Any]) -> None:
    payload["cells"] = [cell for cell in payload["cells"] if cell["id"] != 2]


def test_add_cell_on_a_stale_handle_keeps_the_colleagues_new_cell() -> None:
    api = _server(_colleague_adds_a_cell)
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    created = insight.cells.add_text(contents="mine")

    assert _contents(api) == ["first", "second", "colleague", "mine"]
    assert _patches(api) == 1
    mine = _cells(api)[-1]
    # The row comes from the cells under the lock, below the colleague's row 2.
    assert (mine["row"], mine["position"]) == (3, 0)
    assert created.contents == "mine"
    assert created.id == mine["id"]
    layout = api.sheets[0].to_dict()["uxState"]["cellLayout"]
    assert [entry["row"] for entry in layout] == [0, 1, 2, 3]
    assert _unlocks(api) == _locks(api) == 1


def test_a_rename_on_a_stale_handle_keeps_the_colleagues_cell_edit() -> None:
    api = _server(_colleague_edits_the_first_cell)
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    insight.update(name="Findings, renamed")

    assert api.sheets[0].to_dict()["name"] == "Findings, renamed"
    assert _contents(api) == ["first, edited by a colleague", "second"]
    assert insight.name == "Findings, renamed"
    assert _unlocks(api) == _locks(api) == 1


def test_a_cell_update_on_a_stale_handle_keeps_the_colleagues_edit_of_another_cell() -> None:
    api = _server(_colleague_edits_the_first_cell)
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    insight.cells.update(cell_id=2, contents="second, edited by me")

    assert _contents(api) == ["first, edited by a colleague", "second, edited by me"]
    assert _unlocks(api) == _locks(api) == 1


def test_a_cell_update_changes_only_the_keys_the_caller_named() -> None:
    def colleague_moves_the_second_cell(payload: dict[str, Any]) -> None:
        payload["cells"][1]["row"] = 7

    api = _server(colleague_moves_the_second_cell)
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    insight.cells.update(cell_id=2, contents="second, edited by me")

    second = _cells(api)[1]
    assert (second["contents"], second["row"]) == ("second, edited by me", 7)


def test_remove_cell_on_a_stale_handle_keeps_the_colleagues_new_cell() -> None:
    api = _server(_colleague_adds_a_cell)
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    insight.cells.remove(cell_id=1)

    assert _contents(api) == ["second", "colleague"]
    assert _unlocks(api) == _locks(api) == 1


def test_move_cell_on_a_stale_handle_reorders_the_cells_under_the_lock() -> None:
    api = _server(_colleague_adds_a_cell)
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    insight.cells.move(cell_id=1, position=2)

    assert _contents(api) == ["second", "colleague", "first"]
    # The moved cells take the layout slots in their new order.
    assert [(cell["row"], cell["position"]) for cell in _cells(api)] == [(0, 0), (1, 0), (2, 0)]
    assert _unlocks(api) == _locks(api) == 1


def test_move_reorders_the_rows_the_sheet_renders_by() -> None:
    """A move used to renumber ``position`` and leave ``row`` alone, so the
    rendered order (row-major) never changed."""
    api = _server(_colleague_adds_a_cell)
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    moved = insight.cells.move(cell_id=3, position=0)

    by_render_order = sorted(_cells(api), key=lambda cell: (cell["row"], cell["position"]))
    assert [cell["contents"] for cell in by_render_order] == ["colleague", "first", "second"]
    assert (moved.row, moved.position) == (0, 0)
    layout = api.sheets[0].to_dict()["uxState"]["cellLayout"]
    assert [(entry["row"], entry["position"]) for entry in layout] == [(0, 0), (1, 0), (2, 0)]


def test_move_keeps_a_layout_with_two_cells_on_one_row() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=INSIGHT,
                name="Findings",
                cells=[
                    {"id": 1, "type": "TEXT", "contents": "a", "row": 0, "position": 0},
                    {"id": 2, "type": "TEXT", "contents": "b", "row": 0, "position": 1},
                    {"id": 3, "type": "TEXT", "contents": "c", "row": 1, "position": 0},
                ],
            )
        ]
    )
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    insight.cells.move(cell_id=3, position=0)

    # The grid keeps its shape (two cells on row 0, one on row 1); the cells
    # fill it in their new order.
    assert [(cell["contents"], cell["row"], cell["position"]) for cell in _cells(api)] == [
        ("c", 0, 0),
        ("a", 0, 1),
        ("b", 1, 0),
    ]


def _remove(insight: Any) -> None:
    insight.cells.remove(cell_id=2)


def _move(insight: Any) -> None:
    insight.cells.move(cell_id=2, position=0)


def _update(insight: Any) -> None:
    insight.cells.update(cell_id=2, contents="second, edited by me")


@pytest.mark.parametrize("edit", [_remove, _move, _update], ids=["remove", "move", "update"])
def test_an_edit_of_a_cell_a_colleague_deleted_raises_and_writes_nothing(
    edit: Callable[[Any], None],
) -> None:
    api = _server(_colleague_deletes_the_second_cell)
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    with pytest.raises(DocumentOperationError, match="Cell 2 "):
        edit(insight)

    assert _contents(api) == ["first"]
    assert _patches(api) == 0
    assert _unlocks(api) == _locks(api) == 1
    assert api.document_locked is False


# --- A write never re-materializes the cells it does not name ----------
#
# Every insight write ran the typed-model round trip over every cell of the
# sheet, so a colleague's LIVE visualization was stored back as Static, a LIVE
# network cell lost its top-level networkData/zoomLevel to a nested result, and
# untouched STATIC cells gained model defaults (documents: [], style: {}, ...).

LIVE_NETWORK = {
    "id": 1,
    "type": "LIVE",
    "visualizationType": "Network",
    "row": 0,
    "position": 0,
    "documents": [{"type": "alerts", "id": "alert-1", "uniqueId": "alerts#alert-1"}],
    "resultsPerPage": 0,
    "networkData": {
        "links": [{"id": "relationship-1", "source": "a", "target": "b"}],
        "nodes": {"alerts~alert-1": {"id": "alerts~alert-1"}},
        "numNodes": 1,
    },
    "zoomLevel": 2,
}
LIVE_MAP = {
    "id": 2,
    "type": "LIVE",
    "visualizationType": "Map",
    "row": 1,
    "position": 0,
    "documents": [{"type": "location", "id": "L-1", "uniqueId": "location#L-1"}],
    "filterModel": {"facets": {}},
    "resultsPerPage": 25,
}
STATIC_MAP = {
    "id": 3,
    "type": "STATIC",
    "visualizationType": "Map",
    "row": 2,
    "position": 0,
    "result": {"mapResults": {"featureCount": 1}, "zoom": 18},
}


def _visualization_server() -> tuple[FakeDatahubAPI, list[dict[str, Any]]]:
    """A sheet with two LIVE and one STATIC cell; returns the api and the sent cells."""
    cells = [dict(LIVE_NETWORK), dict(LIVE_MAP), dict(STATIC_MAP), _text(9, "theirs", row=3)]
    sheet = _make_sheet(sheet_id=INSIGHT, name="Findings", cells=cells)
    api = FakeDatahubAPI(sheets=[sheet])
    sent: list[dict[str, Any]] = []
    apply = api._apply

    def capturing_apply(operation: Any) -> None:
        value = operation.value
        sheets = value if isinstance(value, list) else [value]
        for item in sheets:
            if isinstance(item, dict) and item.get("id") == INSIGHT:
                sent.extend(cell for cell in item.get("cells", []) if isinstance(cell, dict))
        apply(operation)

    api._apply = capturing_apply  # type: ignore[method-assign]
    return api, sent


def _wire_form(seed: dict[str, Any]) -> dict[str, Any]:
    """The seed as it goes on the wire: only the type casing changes."""
    return {**seed, "type": {"LIVE": "Live", "STATIC": "Static"}[seed["type"]]}


def _add_text(document: Any) -> None:
    document.insights.get(insight_id=INSIGHT).cells.add_text(contents="<p>mine</p>")


def _rename(document: Any) -> None:
    document.insights.get(insight_id=INSIGHT).update(name="Renamed")


def _remove_their_cell(document: Any) -> None:
    document.insights.get(insight_id=INSIGHT).cells.remove(cell_id=9)


def _update_their_cell(document: Any) -> None:
    document.insights.get(insight_id=INSIGHT).cells.update(cell_id=9, contents="<p>edited</p>")


def _service_update(document: Any) -> None:
    from sasvi.insights import InsightUpdate

    document.insights.update(insight_id=INSIGHT, insight=InsightUpdate(name="Renamed"))


def _service_update_async(document: Any) -> None:
    import asyncio

    from sasvi.insights import InsightUpdate

    asyncio.run(
        document.insights.update_async(insight_id=INSIGHT, insight=InsightUpdate(name="Renamed"))
    )


@pytest.mark.parametrize(
    "write",
    [
        _add_text,
        _rename,
        _remove_their_cell,
        _update_their_cell,
        _service_update,
        _service_update_async,
    ],
    ids=[
        "add_text",
        "update_name",
        "remove",
        "cell_update",
        "insights_update",
        "insights_update_async",
    ],
)
def test_a_write_stores_the_cells_it_did_not_name_as_they_were(
    write: Callable[[Any], None],
) -> None:
    api, sent = _visualization_server()

    write(client_document(api))

    wire = {cell["id"]: cell for cell in sent}
    assert wire[1] == _wire_form(LIVE_NETWORK)
    assert wire[2] == _wire_form(LIVE_MAP)
    assert wire[3] == _wire_form(STATIC_MAP)
    # The generated Sheet model stores the type in its enum form.
    stored = {cell["id"]: cell for cell in _cells(api)}
    assert (stored[1], stored[2], stored[3]) == (LIVE_NETWORK, LIVE_MAP, STATIC_MAP)


def test_a_cell_the_caller_supplies_is_still_normalized() -> None:
    """A LIVE workspace cell passed to ``cells.add`` becomes the static snapshot it always was."""
    api, sent = _visualization_server()
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    insight.add_cell({**LIVE_NETWORK, "id": 10})

    added = sent[-1]
    assert added["type"] == "Static"
    network = added["result"]["networkData"]
    assert sorted(network["nodes"]) == ["alerts~alert-1"]
    assert [link["id"] for link in network["links"]] == ["relationship-1"]
    assert "networkData" not in added


def _server_ordered_sheet() -> FakeDatahubAPI:
    """A sheet after one move, as the server returns it: cells in id order.

    Cell 3 was moved to the front, so it holds row 0, but the server lists
    the cells by id rather than in the order the SDK wrote them.
    """
    return FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=INSIGHT,
                name="Findings",
                cells=[_text(1, "a", row=1), _text(2, "b", row=2), _text(3, "c", row=0)],
            )
        ]
    )


def test_cells_list_follows_the_rendered_order_not_the_array_order() -> None:
    """The server's id-ordered array made a landed move look lost."""
    insight = client_document(_server_ordered_sheet()).insights.get(insight_id=INSIGHT)

    assert [cell.id for cell in insight.cells.list()] == [3, 1, 2]
    assert [cell["id"] for cell in insight.raw_cells] == [1, 2, 3]


def test_a_second_move_counts_positions_in_the_rendered_order() -> None:
    """The target index was taken from the array order, which scrambled rows."""
    api = _server_ordered_sheet()
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    insight.cells.move(cell_id=2, position=0)

    by_render_order = sorted(_cells(api), key=lambda cell: (cell["row"], cell["position"]))
    assert [cell["contents"] for cell in by_render_order] == ["b", "c", "a"]
    assert [cell.id for cell in insight.cells.list()] == [2, 3, 1]


def test_a_sheet_with_an_unplaced_cell_keeps_its_sheet_order() -> None:
    """With a cell that has no row the rendered order is unknown; nothing is reordered."""
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=INSIGHT,
                name="Findings",
                cells=[
                    {"id": 1, "type": "TEXT", "contents": "loose"},
                    _text(2, "placed", row=0),
                ],
            )
        ]
    )
    insight = client_document(api).insights.get(insight_id=INSIGHT)

    assert [cell.id for cell in insight.cells.list()] == [1, 2]

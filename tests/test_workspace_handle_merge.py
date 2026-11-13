# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A stale workspace handle never reverts a colleague's node or edge.

The workspace handle built the replacement sheet from the payload it held. That
payload is as old as the handle, and when SAND is configured it also carries a
synthesized graph the service never stored. Here a colleague edits the same
workspace at the moment the SDK asks for the lock. Each handle operation must
apply only its own change to the service's own sheet as it is under the lock.
Each race test fails against the held-payload write.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import pytest

from sasvi._generated.sand.models.graph import Graph
from sasvi.errors import DocumentOperationError
from tests.test_insights import FakeDatahubAPI, FakeSandAPI, _make_sheet, client_document

WORKSPACE = 41
ALERT = "alerts~alert-1"
SUPPLIER = "supplier~S-1"
PERSON = "person~P-1"


def _count_patches(api: FakeDatahubAPI) -> None:
    apply = api._apply

    def counted_apply(operation: Any) -> None:
        api.calls.append(("patch_operation", {"path": operation.path}))
        apply(operation)

    api._apply = counted_apply  # type: ignore[method-assign]


def _with_colleague(api: FakeDatahubAPI, colleague: Callable[[dict[str, Any]], None]) -> None:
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
    _count_patches(api)


def _network_server(colleague: Callable[[dict[str, Any]], None]) -> FakeDatahubAPI:
    """A workspace with a stored network graph, which a colleague changes at lock time."""
    sheet = _make_sheet(
        sheet_id=WORKSPACE,
        name="Canvas",
        type_="WORKSHEET",
        cells=[
            {
                "id": 42,
                "type": "LIVE",
                "visualizationType": "Network",
                "documents": [
                    {"type": "alerts", "id": "alert-1", "uniqueId": "alerts#alert-1"},
                    {"type": "supplier", "id": "S-1", "uniqueId": "supplier#S-1"},
                ],
                "networkData": {
                    "links": [{"id": "relationship-1", "source": ALERT, "target": SUPPLIER}],
                    "nodes": {
                        ALERT: {"id": ALERT, "type": "alerts", "x": 1, "y": 2},
                        SUPPLIER: {"id": SUPPLIER, "type": "supplier", "x": 3, "y": 4},
                    },
                    "numNodes": 2,
                    "options": {"layout": {"charge": -3000}},
                },
            }
        ],
    )
    api = FakeDatahubAPI(sheets=[sheet])
    _with_colleague(api, colleague)
    return api


def _cell(api: FakeDatahubAPI) -> dict[str, Any]:
    return dict(api.sheets[0].to_dict()["cells"][0])


def _node_ids(api: FakeDatahubAPI) -> list[str]:
    return sorted(_cell(api)["networkData"]["nodes"])


def _link_ids(api: FakeDatahubAPI) -> list[str]:
    return sorted(link["id"] for link in _cell(api)["networkData"]["links"])


def _document_ids(api: FakeDatahubAPI) -> list[str]:
    return sorted(item["uniqueId"] for item in _cell(api)["documents"])


def _count(api: FakeDatahubAPI, name: str) -> int:
    return sum(1 for call, _ in api.calls if call == name)


def _lock_is_released(api: FakeDatahubAPI) -> bool:
    return _count(api, "delete_document_lock") == _count(api, "create_document_lock") > 0


def _colleague_adds_a_node_and_an_edge(payload: dict[str, Any]) -> None:
    cell = payload["cells"][0]
    cell["documents"].append({"type": "person", "id": "P-1", "uniqueId": "person#P-1"})
    network = cell["networkData"]
    network["nodes"][PERSON] = {"id": PERSON, "type": "person", "x": 9, "y": 9}
    network["numNodes"] = 3
    network["links"].append({"id": "relationship-9", "source": ALERT, "target": PERSON})


def _colleague_moves_the_supplier(payload: dict[str, Any]) -> None:
    payload["cells"][0]["networkData"]["nodes"][SUPPLIER]["x"] = 300


def _colleague_deletes_the_supplier(payload: dict[str, Any]) -> None:
    cell = payload["cells"][0]
    cell["documents"] = [item for item in cell["documents"] if item["id"] != "S-1"]
    network = cell["networkData"]
    del network["nodes"][SUPPLIER]
    network["numNodes"] = 1
    network["links"] = []


def _workspace(api: FakeDatahubAPI, **kwargs: Any) -> Any:
    workspace = client_document(api, **kwargs).workspaces.get(workspace_id=WORKSPACE)
    assert workspace is not None
    return workspace


def test_add_node_on_a_stale_handle_keeps_the_colleagues_node_and_edge() -> None:
    api = _network_server(_colleague_adds_a_node_and_an_edge)
    workspace = _workspace(api)

    node = workspace.nodes.add_entity(
        entity_type_name="organisation", document_id="O-1", color="red"
    )

    assert node.id == "organisation~O-1"
    assert _node_ids(api) == sorted([ALERT, SUPPLIER, PERSON, "organisation~O-1"])
    assert _cell(api)["networkData"]["numNodes"] == 4
    assert _link_ids(api) == ["relationship-1", "relationship-9"]
    assert _document_ids(api) == sorted([
        "alerts#alert-1",
        "supplier#S-1",
        "person#P-1",
        "organisation#O-1",
    ])
    assert _lock_is_released(api)


def test_add_edge_on_a_stale_handle_keeps_the_colleagues_node_and_edge() -> None:
    api = _network_server(_colleague_adds_a_node_and_an_edge)
    workspace = _workspace(api)

    edge = workspace.relationships.add(source_id=SUPPLIER, target_id=ALERT, relationship_id="mine")

    assert edge.id == "mine"
    assert _link_ids(api) == ["mine", "relationship-1", "relationship-9"]
    assert _node_ids(api) == sorted([ALERT, SUPPLIER, PERSON])
    assert _lock_is_released(api)


def test_a_rename_on_a_stale_handle_keeps_the_colleagues_node_and_edge() -> None:
    api = _network_server(_colleague_adds_a_node_and_an_edge)
    workspace = _workspace(api)

    workspace.update(name="Canvas, renamed")

    assert api.sheets[0].to_dict()["name"] == "Canvas, renamed"
    assert _node_ids(api) == sorted([ALERT, SUPPLIER, PERSON])
    assert _link_ids(api) == ["relationship-1", "relationship-9"]
    assert _lock_is_released(api)


def test_a_layout_change_on_a_stale_handle_keeps_the_colleagues_node_and_edge() -> None:
    api = _network_server(_colleague_adds_a_node_and_an_edge)
    workspace = _workspace(api)

    workspace.layout.set({"charge": -1500})

    assert _cell(api)["networkData"]["options"]["layout"] == {"charge": -1500}
    assert _node_ids(api) == sorted([ALERT, SUPPLIER, PERSON])
    assert _link_ids(api) == ["relationship-1", "relationship-9"]


def test_a_node_style_changes_only_the_keys_the_caller_named() -> None:
    api = _network_server(_colleague_moves_the_supplier)
    workspace = _workspace(api)

    workspace.nodes.get(node_id=SUPPLIER).style(color="red")

    supplier = _cell(api)["networkData"]["nodes"][SUPPLIER]
    assert (supplier["color"], supplier["x"]) == ("red", 300)


def test_an_edge_update_keeps_the_colleagues_new_edge() -> None:
    api = _network_server(_colleague_adds_a_node_and_an_edge)
    workspace = _workspace(api)

    workspace.relationships.get(relationship_id="relationship-1").update(label="pays")

    links = {link["id"]: link for link in _cell(api)["networkData"]["links"]}
    assert links["relationship-1"]["label"] == "pays"
    assert "relationship-9" in links


def test_remove_node_on_a_stale_handle_keeps_the_colleagues_node_and_edge() -> None:
    api = _network_server(_colleague_adds_a_node_and_an_edge)
    workspace = _workspace(api)

    workspace.nodes.remove(node_id=SUPPLIER)

    assert _node_ids(api) == sorted([ALERT, PERSON])
    assert _cell(api)["networkData"]["numNodes"] == 2
    # The supplier's own edge goes with it. The colleague's edge stays.
    assert _link_ids(api) == ["relationship-9"]
    assert _document_ids(api) == ["alerts#alert-1", "person#P-1"]
    assert _count(api, "patch_operation") == 1


def _remove_node(workspace: Any) -> None:
    workspace.nodes.remove(node_id=SUPPLIER)


def _style_node(workspace: Any) -> None:
    workspace.nodes.get(node_id=SUPPLIER).style(color="red")


def _remove_edge(workspace: Any) -> None:
    workspace.relationships.remove(relationship_id="relationship-1")


def _update_edge(workspace: Any) -> None:
    workspace.relationships.get(relationship_id="relationship-1").update(label="pays")


@pytest.mark.parametrize(
    ("edit", "named"),
    [
        (_remove_node, SUPPLIER),
        (_style_node, SUPPLIER),
        (_remove_edge, "relationship-1"),
        (_update_edge, "relationship-1"),
    ],
    ids=["remove-node", "style-node", "remove-edge", "update-edge"],
)
def test_an_edit_of_a_node_or_edge_a_colleague_deleted_raises_and_writes_nothing(
    edit: Callable[[Any], None], named: str
) -> None:
    api = _network_server(_colleague_deletes_the_supplier)
    workspace = _workspace(api)

    with pytest.raises(DocumentOperationError, match=named):
        edit(workspace)

    assert _node_ids(api) == [ALERT]
    assert _count(api, "patch_operation") == 0
    assert _lock_is_released(api)


# --- a hydrated handle: the graph it holds was synthesized from SAND ---------


def _hydrated_server(colleague: Callable[[dict[str, Any]], None]) -> tuple[FakeDatahubAPI, Any]:
    """A workspace that stores only its documents. SAND supplies nodes and edges."""
    sheet = _make_sheet(
        sheet_id=WORKSPACE,
        name="Canvas",
        type_="WORKSHEET",
        cells=[
            {
                "id": 42,
                "type": "LIVE",
                "visualizationType": "Network",
                "documents": [
                    {"type": "alerts", "id": "alert-1", "uniqueId": "alerts#alert-1"},
                    {"type": "supplier", "id": "S-1", "uniqueId": "supplier#S-1"},
                ],
            }
        ],
    )
    api = FakeDatahubAPI(sheets=[sheet])
    _with_colleague(api, colleague)
    sand = FakeSandAPI(
        Graph.from_dict({
            "vertices": [
                {"id": "alert-1", "type": "alerts", "label": "Alert 1"},
                {"id": "S-1", "type": "supplier", "label": "Supplier 1"},
            ],
            "edges": [
                {
                    "id": "edge-1",
                    "type": "social_link",
                    "label": "Related",
                    "endpoints": [
                        {"id": "alert-1", "type": "alerts"},
                        {"id": "S-1", "type": "supplier"},
                    ],
                }
            ],
        })
    )
    return api, sand


def _colleague_adds_a_document(payload: dict[str, Any]) -> None:
    payload["cells"][0]["documents"].append({
        "type": "person",
        "id": "P-1",
        "uniqueId": "person#P-1",
    })


def _nothing(payload: dict[str, Any]) -> None:
    return None


def test_add_node_on_a_hydrated_handle_writes_no_synthesized_graph() -> None:
    api, sand = _hydrated_server(_colleague_adds_a_document)
    workspace = _workspace(api, sand_api=sand)
    assert len(workspace.nodes.list()) == 2

    workspace.nodes.add_entity(entity_type_name="organisation", document_id="O-1", color="red")

    network = _cell(api)["networkData"]
    # Only the caller's node is stored. The SAND nodes and the SAND edge are not.
    assert sorted(network["nodes"]) == ["organisation~O-1"]
    assert network["nodes"]["organisation~O-1"]["color"] == "red"
    assert "links" not in network
    assert not [key for key in network if key.startswith("__sasvi")]
    assert _document_ids(api) == sorted([
        "alerts#alert-1",
        "supplier#S-1",
        "person#P-1",
        "organisation#O-1",
    ])


def test_styling_a_synthesized_node_stores_that_node_only() -> None:
    api, sand = _hydrated_server(_nothing)
    workspace = _workspace(api, sand_api=sand)

    styled = workspace.nodes.get(node_id=SUPPLIER).style(color="red")

    network = _cell(api)["networkData"]
    assert sorted(network["nodes"]) == [SUPPLIER]
    assert network["nodes"][SUPPLIER]["color"] == "red"
    assert "links" not in network
    assert styled.color == "red"
    assert styled.label == "Supplier 1"


def test_styling_a_synthesized_node_whose_document_a_colleague_removed_raises() -> None:
    def colleague_removes_the_supplier(payload: dict[str, Any]) -> None:
        cell = payload["cells"][0]
        cell["documents"] = [item for item in cell["documents"] if item["id"] != "S-1"]

    api, sand = _hydrated_server(colleague_removes_the_supplier)
    workspace = _workspace(api, sand_api=sand)

    with pytest.raises(DocumentOperationError, match=SUPPLIER):
        workspace.nodes.get(node_id=SUPPLIER).style(color="red")

    assert _count(api, "patch_operation") == 0
    assert _lock_is_released(api)


def test_removing_a_synthesized_node_removes_its_document() -> None:
    api, sand = _hydrated_server(_colleague_adds_a_document)
    workspace = _workspace(api, sand_api=sand)

    workspace.nodes.remove(node_id=SUPPLIER)

    assert _document_ids(api) == ["alerts#alert-1", "person#P-1"]
    assert "nodes" not in _cell(api).get("networkData", {})


# --- duplicate() copies the stored graph, not the hydrated one -------


def _stored_graph_with_sand(
    colleague: Callable[[dict[str, Any]], None],
) -> tuple[FakeDatahubAPI, Any]:
    """A workspace that stores nodes and a link, read through SAND hydration."""
    api = _network_server(colleague)
    sand = FakeSandAPI(
        Graph.from_dict({
            "vertices": [
                {"id": "alert-1", "type": "alerts", "label": "Alert 1"},
                {"id": "S-1", "type": "supplier", "label": "Supplier 1"},
            ],
            "edges": [
                {
                    "id": "edge-1",
                    "type": "social_link",
                    "label": "Related",
                    "endpoints": [
                        {"id": "alert-1", "type": "alerts"},
                        {"id": "S-1", "type": "supplier"},
                    ],
                }
            ],
        })
    )
    return api, sand


def _copy_cell(api: FakeDatahubAPI, name: str) -> dict[str, Any]:
    sheet = next(sheet.to_dict() for sheet in api.sheets if sheet.to_dict()["name"] == name)
    return dict(sheet["cells"][0])


def test_duplicate_of_a_hydrated_handle_keeps_the_stored_nodes_and_links() -> None:
    api, sand = _stored_graph_with_sand(_colleague_adds_a_node_and_an_edge)
    workspace = _workspace(api, sand_api=sand)
    assert "edge-1" in [link.id for link in workspace.relationships.list()]

    copy = workspace.duplicate(name="Copy")

    network = _copy_cell(api, "Copy")["networkData"]
    # The stored nodes keep their positions, the stored link survives, and the
    # node the colleague added under the lock is on the copy too.
    assert sorted(network["nodes"]) == [ALERT, PERSON, SUPPLIER]
    assert (network["nodes"][ALERT]["x"], network["nodes"][ALERT]["y"]) == (1, 2)
    assert sorted(link["id"] for link in network["links"]) == ["relationship-1", "relationship-9"]
    assert network["numNodes"] == 3
    assert network["options"] == {"layout": {"charge": -3000}}
    assert not [key for key in network if key.startswith("__sasvi")]
    assert copy.id != WORKSPACE
    assert copy.name == "Copy"
    assert _lock_is_released(api)


def test_duplicate_keeps_the_sheet_fields_of_the_source() -> None:
    api, sand = _stored_graph_with_sand(_nothing)
    workspace = _workspace(api, sand_api=sand)

    workspace.duplicate(name="Copy")

    original = api.sheets[0].to_dict()
    copy = next(sheet.to_dict() for sheet in api.sheets if sheet.to_dict()["name"] == "Copy")
    assert copy["type"] == "WORKSHEET"
    assert copy["tabOrder"] == original["tabOrder"] + 1
    assert copy["id"] != original["id"]


# --- Node writes the server drops, and re-adding a node that exists ----


class _StylingDroppingServer(FakeDatahubAPI):
    """A server that stores node membership but drops styling and labels."""

    def _normalize_sheet_payload(self, payload: Any) -> dict[str, Any]:
        normalized = super()._normalize_sheet_payload(payload)
        for cell in normalized.get("cells", []):
            network = cell.get("networkData") if isinstance(cell, dict) else None
            if isinstance(network, dict) and isinstance(network.get("nodes"), dict):
                for node in network["nodes"].values():
                    for key in ("color", "nodeShape", "userDefinedLabel", "scale"):
                        node.pop(key, None)
        return normalized


def test_a_node_write_the_server_drops_is_logged_as_a_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    api = _StylingDroppingServer(sheets=_network_server(_nothing).sheets)
    workspace = _workspace(api)
    node = workspace.nodes.get(node_id=ALERT)

    with caplog.at_level(logging.WARNING, logger="sasvi"):
        styled = node.style(color="red", node_shape="circle")
        relabelled = styled.update(label="My label")

    assert styled.color is None
    assert relabelled.label is None
    warnings = [record.getMessage() for record in caplog.records if record.levelno >= 30]
    assert len(warnings) == 2
    assert ALERT in warnings[0] and "color" in warnings[0] and "nodeShape" in warnings[0]
    assert "userDefinedLabel" in warnings[1]


def test_a_node_write_the_server_keeps_logs_nothing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    api = _network_server(_nothing)
    workspace = _workspace(api)

    with caplog.at_level(logging.WARNING, logger="sasvi"):
        styled = workspace.nodes.get(node_id=ALERT).style(color="red")

    assert styled.color == "red"
    assert not [record for record in caplog.records if record.levelno >= 30]


def test_adding_a_node_that_exists_applies_the_arguments() -> None:
    api = _network_server(_nothing)
    workspace = _workspace(api)

    node = workspace.nodes.add_entity(
        entity_type_name="supplier",
        document_id="S-1",
        label="Key supplier",
        color="blue",
        position=(99, 98),
    )

    stored = _cell(api)["networkData"]["nodes"][SUPPLIER]
    assert (stored["x"], stored["y"], stored["userXY"]) == (99, 98, True)
    assert (stored["color"], stored["userDefinedLabel"]) == ("blue", "Key supplier")
    assert (node.label, node.color) == ("Key supplier", "blue")
    assert _node_ids(api) == [ALERT, SUPPLIER]
    assert _count(api, "patch_operation") == 1


def test_adding_a_node_that_exists_without_arguments_writes_nothing() -> None:
    api = _network_server(_nothing)
    workspace = _workspace(api)

    node = workspace.nodes.add_entity(entity_type_name="supplier", document_id="S-1")

    assert node.id == SUPPLIER
    assert _count(api, "patch_operation") == 0


# --- a workspace that keeps nodes and relationships on the sheet itself ------


def _sheet_graph_server(colleague: Callable[[dict[str, Any]], None]) -> FakeDatahubAPI:
    sheet = _make_sheet(
        sheet_id=WORKSPACE,
        name="Canvas",
        type_="WORKSHEET",
        nodes=[{"id": "node-1", "type": "entity"}, {"id": "node-2", "type": "entity"}],
        relationships=[{"id": "relationship-1", "sourceId": "node-1", "targetId": "node-2"}],
    )
    api = FakeDatahubAPI(sheets=[sheet])
    _with_colleague(api, colleague)
    return api


def _colleague_adds_node_3_and_relationship_2(payload: dict[str, Any]) -> None:
    payload["nodes"].append({"id": "node-3", "type": "entity", "label": "colleague"})
    payload["relationships"].append({
        "id": "relationship-2",
        "sourceId": "node-1",
        "targetId": "node-3",
        "label": "colleague",
    })


def test_a_generated_id_never_takes_the_id_of_a_colleagues_node_or_edge() -> None:
    api = _sheet_graph_server(_colleague_adds_node_3_and_relationship_2)
    workspace = _workspace(api)

    node = workspace.nodes.add_entity(entity_type_name="person", document_id="P-1")

    payload = api.sheets[0].to_dict()
    assert [item["id"] for item in payload["nodes"]] == ["node-1", "node-2", "node-3", "node-4"]
    assert payload["nodes"][2]["label"] == "colleague"
    assert node.id == "node-4"

    edge = workspace.relationships.add(source_id="node-1", target_id="node-4")
    assert edge.id == "relationship-3"


def test_remove_node_on_a_sheet_graph_keeps_the_colleagues_node_and_edge() -> None:
    api = _sheet_graph_server(_colleague_adds_node_3_and_relationship_2)
    workspace = _workspace(api)

    workspace.nodes.remove(node_id="node-2")

    payload = api.sheets[0].to_dict()
    assert [item["id"] for item in payload["nodes"]] == ["node-1", "node-3"]
    assert [item["id"] for item in payload["relationships"]] == ["relationship-2"]

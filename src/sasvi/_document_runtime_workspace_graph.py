# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Hydration of a workspace's network graph from SAND.

A stored workspace (``WORKSHEET``) network cell often lists only the documents
on the canvas, not the nodes and links between them. :func:`hydrate_workspace_graph`
asks SAND for the graph around those documents and merges its vertices and
edges into the cell, keeping every node and link the cell already stores.

The merged payload is tagged with ``HYDRATED_MARKER`` and the ids SAND alone
supplied, so the sheet sanitizer can strip the synthesized state before a
write. Only :func:`workspace_graph_from_documents` and its async twin send a
request; the rest is pure payload work.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from typing import Any, cast

from ._document_runtime_sheets import (
    HYDRATED_MARKER,
    SYNTHESIZED_IDS_KEY,
    _json_compatible,
    _sanitize_sheet_payload,
    _sheet_type,
)
from ._generated.datahub.models.sheet import Sheet
from ._generated.datahub.types import UNSET
from ._generated.sand.models.graph import Graph
from ._generated.sand.models.graph_request import GraphRequest
from .api import SandAPI
from .errors import SearchOperationError, ensure_search_success

logger = logging.getLogger(__name__)


def hydrate_workspace_graph(
    sheet: Sheet,
    *,
    sand_api: SandAPI | None,
    document_type: str,
    document_id: str,
) -> Sheet:
    """Return ``sheet`` with its network cells' graphs filled in from SAND.

    Args:
        sheet: A sheet as the Data Hub returned it.
        sand_api: Generated SAND namespace; without one nothing is hydrated.
        document_type: Entity type name of the document that owns the sheet.
        document_id: Identifier of the document that owns the sheet.

    Returns:
        A new sheet when a network cell gained graph state, else ``sheet``
        itself. A sheet that is not a workspace is returned unchanged.
    """
    if sand_api is None or _sheet_type(sheet) != "WORKSHEET":
        return sheet

    payload = _sanitize_sheet_payload(sheet.to_dict())
    cells = payload.get("cells")
    if not isinstance(cells, list):
        return sheet

    changed = False
    hydrated_cells: list[dict[str, Any]] = []
    for raw_cell in cells:
        if not isinstance(raw_cell, dict):
            hydrated_cells.append(raw_cell)
            continue
        hydrated_cell = _hydrate_network_cell(
            raw_cell, sand_api=sand_api, document_type=document_type, document_id=document_id
        )
        changed = changed or hydrated_cell is not raw_cell
        hydrated_cells.append(hydrated_cell)

    if not changed:
        return sheet

    payload["cells"] = hydrated_cells
    return Sheet.from_dict(payload)


async def hydrate_workspace_graph_async(
    sheet: Sheet,
    *,
    sand_api: SandAPI | None,
    document_type: str,
    document_id: str,
) -> Sheet:
    """Asynchronously return ``sheet`` with its network cells' graphs filled in.

    Args:
        sheet: A sheet as the Data Hub returned it.
        sand_api: Generated SAND namespace; without one nothing is hydrated.
        document_type: Entity type name of the document that owns the sheet.
        document_id: Identifier of the document that owns the sheet.

    Returns:
        A new sheet when a network cell gained graph state, else ``sheet``
        itself. A sheet that is not a workspace is returned unchanged.
    """
    if sand_api is None or _sheet_type(sheet) != "WORKSHEET":
        return sheet

    payload = _sanitize_sheet_payload(sheet.to_dict())
    cells = payload.get("cells")
    if not isinstance(cells, list):
        return sheet

    changed = False
    hydrated_cells: list[dict[str, Any]] = []
    for raw_cell in cells:
        if not isinstance(raw_cell, dict):
            hydrated_cells.append(raw_cell)
            continue
        hydrated_cell = await _hydrate_network_cell_async(
            raw_cell, sand_api=sand_api, document_type=document_type, document_id=document_id
        )
        changed = changed or hydrated_cell is not raw_cell
        hydrated_cells.append(hydrated_cell)

    if not changed:
        return sheet

    payload["cells"] = hydrated_cells
    return Sheet.from_dict(payload)


def _hydrate_network_cell(
    cell: dict[str, Any],
    *,
    sand_api: SandAPI | None,
    document_type: str,
    document_id: str,
) -> dict[str, Any]:
    documents = _network_cell_documents(cell)
    if documents is None:
        return cell
    graph = workspace_graph_from_documents(
        documents, sand_api=sand_api, document_type=document_type, document_id=document_id
    )
    if graph is None:
        return cell
    return _merge_graph_into_cell(cell, documents, graph)


async def _hydrate_network_cell_async(
    cell: dict[str, Any],
    *,
    sand_api: SandAPI | None,
    document_type: str,
    document_id: str,
) -> dict[str, Any]:
    documents = _network_cell_documents(cell)
    if documents is None:
        return cell
    graph = await workspace_graph_from_documents_async(
        documents, sand_api=sand_api, document_type=document_type, document_id=document_id
    )
    if graph is None:
        return cell
    return _merge_graph_into_cell(cell, documents, graph)


def _network_cell_documents(cell: dict[str, Any]) -> list[Any] | None:
    """Return the documents of a network cell that can be hydrated, else ``None``."""
    if cell.get("visualizationType") != "Network":
        return None
    documents = cell.get("documents")
    if not isinstance(documents, list) or not documents:
        return None
    return documents


def _merge_graph_into_cell(
    cell: dict[str, Any], documents: list[Any], graph: Graph
) -> dict[str, Any]:
    """Return a copy of a network cell with ``graph`` merged into its network data."""
    network_data = cell.get("networkData")
    if isinstance(network_data, dict):
        raw_nodes = network_data.get("nodes", {})
        raw_links = network_data.get("links", [])
    else:
        network_data = {}
        raw_nodes = {}
        raw_links = []

    hydrated = cast(dict[str, Any], _json_compatible(cell))
    hydrated_network_data = cast(dict[str, Any], _json_compatible(network_data))
    hydrated_network_data["nodes"] = _merge_workspace_nodes(
        existing=raw_nodes,
        graph_nodes=_graph_nodes_payload(graph, documents),
    )
    hydrated_network_data["links"] = _merge_workspace_links(
        existing=raw_links,
        graph_links=_graph_links_payload(graph),
    )

    current_nodes = hydrated_network_data.get("nodes", {})
    if isinstance(current_nodes, dict):
        hydrated_network_data["numNodes"] = len(current_nodes)
    elif isinstance(current_nodes, list):
        hydrated_network_data["numNodes"] = len(current_nodes)
    # Tag the hydrated payload so _sanitize_sheet_cell_payload can
    # strip the SDK-injected nodes / links / numNodes on write-back.
    hydrated_network_data[HYDRATED_MARKER] = True
    hydrated_network_data[SYNTHESIZED_IDS_KEY] = {
        "nodes": sorted(
            _graph_item_ids(hydrated_network_data["nodes"]) - _graph_item_ids(raw_nodes)
        ),
        "links": sorted(
            _graph_item_ids(hydrated_network_data["links"]) - _graph_item_ids(raw_links)
        ),
    }
    hydrated["networkData"] = hydrated_network_data
    return hydrated


def _graph_item_ids(items: Any) -> set[str]:
    """Ids of workspace nodes or links, stored as an id-keyed mapping or as a list."""
    if isinstance(items, Mapping):
        return {key for key in items if isinstance(key, str)}
    if isinstance(items, Sequence) and not isinstance(items, str | bytes):
        return {
            cast(str, item["id"])
            for item in items
            if isinstance(item, Mapping) and isinstance(item.get("id"), str)
        }
    return set()


def _merge_workspace_nodes(
    *,
    existing: Any,
    graph_nodes: Mapping[str, dict[str, Any]],
) -> dict[str, dict[str, Any]] | list[dict[str, Any]]:
    if isinstance(existing, dict):
        merged = {
            cast(str, node_id): cast(dict[str, Any], _json_compatible(node))
            for node_id, node in existing.items()
            if isinstance(node_id, str) and isinstance(node, dict)
        }
        for node_id, payload in graph_nodes.items():
            merged.setdefault(node_id, cast(dict[str, Any], _json_compatible(payload)))
        return merged

    if isinstance(existing, list):
        merged_list: list[dict[str, Any]] = [
            cast(dict[str, Any], _json_compatible(node))
            for node in existing
            if isinstance(node, dict)
        ]
        seen_ids = {
            cast(str, node.get("id")) for node in merged_list if isinstance(node.get("id"), str)
        }
        for node_id, payload in graph_nodes.items():
            if node_id in seen_ids:
                continue
            merged_list.append(cast(dict[str, Any], _json_compatible(payload)))
        return merged_list

    return cast(dict[str, dict[str, Any]], _json_compatible(graph_nodes))


def _merge_workspace_links(
    *,
    existing: Any,
    graph_links: Sequence[dict[str, Any]],
) -> list[dict[str, Any]]:
    merged = (
        [
            cast(dict[str, Any], _json_compatible(link))
            for link in existing
            if isinstance(link, dict)
        ]
        if isinstance(existing, list)
        else []
    )
    seen_keys = {_workspace_link_key(link) for link in merged}
    for link in graph_links:
        key = _workspace_link_key(link)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        merged.append(cast(dict[str, Any], _json_compatible(link)))
    return merged


def _workspace_link_key(payload: Mapping[str, Any]) -> tuple[str, str, str]:
    link_id = payload.get("id")
    if isinstance(link_id, str) and link_id:
        return ("id", link_id, "")
    source = payload.get("sourceId", payload.get("source"))
    target = payload.get("targetId", payload.get("target"))
    return (
        cast(str, source) if isinstance(source, str) else "",
        cast(str, target) if isinstance(target, str) else "",
        cast(str, payload.get("type")) if isinstance(payload.get("type"), str) else "",
    )


def workspace_graph_from_documents(
    documents: Sequence[Any],
    *,
    sand_api: SandAPI | None,
    document_type: str,
    document_id: str,
) -> Graph | None:
    """Ask SAND for the graph around the documents on a workspace canvas.

    A search failure is logged and answered with ``None``, so the workspace is
    still returned, without its graph.

    Args:
        documents: The cell's ``documents`` entries, each with a ``type`` and
            an ``id``. Malformed and repeated entries are skipped.
        sand_api: Generated SAND namespace; without one nothing is sent.
        document_type: Entity type name of the document that owns the
            workspace, for the log line.
        document_id: Identifier of the document that owns the workspace, for
            the log line.

    Returns:
        The graph, or ``None`` when there is no SAND namespace, no usable
        document, no result, or the search failed.
    """
    if sand_api is None:
        return None
    request = _graph_request(documents)
    if request is None:
        return None
    try:
        result = ensure_search_success(sand_api.graph_search(body=request))
    except SearchOperationError as exc:
        _log_graph_failure(document_type, document_id, exc)
        return None
    if result is None:
        return None
    return cast(Graph, result)


async def workspace_graph_from_documents_async(
    documents: Sequence[Any],
    *,
    sand_api: SandAPI | None,
    document_type: str,
    document_id: str,
) -> Graph | None:
    """Asynchronously ask SAND for the graph around the documents on a canvas.

    See :func:`workspace_graph_from_documents`.

    Args:
        documents: The cell's ``documents`` entries, each with a ``type`` and
            an ``id``. Malformed and repeated entries are skipped.
        sand_api: Generated SAND namespace; without one nothing is sent.
        document_type: Entity type name of the document that owns the
            workspace, for the log line.
        document_id: Identifier of the document that owns the workspace, for
            the log line.

    Returns:
        The graph, or ``None`` when there is no SAND namespace, no usable
        document, no result, or the search failed.
    """
    if sand_api is None:
        return None
    request = _graph_request(documents)
    if request is None:
        return None
    try:
        result = ensure_search_success(await sand_api.graph_search_async(body=request))
    except SearchOperationError as exc:
        _log_graph_failure(document_type, document_id, exc)
        return None
    if result is None:
        return None
    return cast(Graph, result)


def _graph_request(documents: Sequence[Any]) -> GraphRequest | None:
    """Build the SAND graph request for a canvas's documents, or ``None`` when none is usable."""
    object_ids: list[dict[str, str]] = []
    vertex_types: list[str] = []
    seen: set[tuple[str, str]] = set()
    for item in documents:
        if not isinstance(item, Mapping):
            continue
        type_name = item.get("type")
        object_id = item.get("id")
        if not isinstance(type_name, str) or not isinstance(object_id, str):
            continue
        key = (type_name, object_id)
        if key in seen:
            continue
        seen.add(key)
        object_ids.append({"type": type_name, "id": object_id})
        if type_name not in vertex_types:
            vertex_types.append(type_name)

    if not object_ids:
        return None
    return GraphRequest.from_dict({
        "version": 2,
        "query": {"type": "object", "objectIds": object_ids},
        "vertexTypes": vertex_types,
    })


def _log_graph_failure(document_type: str, document_id: str, exc: Exception) -> None:
    # A search outage left workspaces unhydrated with nothing in
    # the logs to say why their graph was empty.
    logger.warning(
        "Hydrating the workspace graph of %s/%s failed (%s); the workspace is "
        "returned without its graph.",
        document_type,
        document_id,
        exc,
    )


def _graph_nodes_payload(
    graph: Graph,
    documents: Sequence[Any],
) -> dict[str, dict[str, Any]]:
    nodes: dict[str, dict[str, Any]] = {}
    for vertex in getattr(graph, "vertices", []) or []:
        vertex_id = getattr(vertex, "id", UNSET)
        vertex_type = getattr(vertex, "type_", UNSET)
        if not isinstance(vertex_id, str) or not isinstance(vertex_type, str):
            continue
        node_id = f"{vertex_type}~{vertex_id}"
        payload: dict[str, Any] = {
            "id": node_id,
            "type": vertex_type,
            "entityTypeName": vertex_type,
            "documentId": vertex_id,
        }
        label = getattr(vertex, "label", UNSET)
        if isinstance(label, str) and label:
            payload["label"] = label
        nodes[node_id] = payload

    # If SAND omits isolated vertices, preserve visibility of all workspace documents.
    for item in documents:
        if not isinstance(item, Mapping):
            continue
        type_name = item.get("type")
        object_id = item.get("id")
        if not isinstance(type_name, str) or not isinstance(object_id, str):
            continue
        node_id = f"{type_name}~{object_id}"
        nodes.setdefault(
            node_id,
            {
                "id": node_id,
                "type": type_name,
                "entityTypeName": type_name,
                "documentId": object_id,
            },
        )
    return nodes


def _graph_links_payload(graph: Graph) -> list[dict[str, Any]]:
    links: list[dict[str, Any]] = []
    for edge in getattr(graph, "edges", []) or []:
        endpoints = getattr(edge, "endpoints", UNSET)
        if not isinstance(endpoints, list) or len(endpoints) < 2:
            continue
        source = _graph_endpoint_node_id(endpoints[0])
        target = _graph_endpoint_node_id(endpoints[1])
        if source is None or target is None:
            continue
        payload: dict[str, Any] = {
            "id": getattr(edge, "id", UNSET)
            if isinstance(getattr(edge, "id", UNSET), str)
            else f"{source}->{target}",
            "source": source,
            "target": target,
        }
        label = getattr(edge, "label", UNSET)
        if isinstance(label, str) and label:
            payload["label"] = label
        type_name = getattr(edge, "type_", UNSET)
        if isinstance(type_name, str) and type_name:
            payload["type"] = type_name
        links.append(payload)
    return links


def _graph_endpoint_node_id(endpoint: Any) -> str | None:
    type_name = getattr(endpoint, "type_", UNSET)
    object_id = getattr(endpoint, "id", UNSET)
    if not isinstance(type_name, str) or not isinstance(object_id, str):
        return None
    return f"{type_name}~{object_id}"

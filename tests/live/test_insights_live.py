# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Insights and workspaces — manifest-parametrized live round-trips.

Merged from the legacy ``test_live_investigation_insights_and_workspaces``
(deep insight/workspace assertions), the dynamic insight module (lifecycle
plus document-driven cell factories, with the post-create ``refresh()``
before mutating endpoints) and the dynamic workspace module (node /
relationship / style / layout round-trip).

All cell payloads built from literal ``fieldValues`` dicts (map/timeline) are
protocol shapes, not tenant-data shapes — the field names never have to exist
on the manifest entity, so every factory is safe for any ``manifest_entity``.
"""

from __future__ import annotations

import pytest

from sasvi import InsightCellHandle, InsightHandle
from sasvi.documents import Document
from sasvi.entities import BaseVIEntity
from sasvi.insights import InsightCell

from .support import CleanupRegistry

pytestmark = [pytest.mark.live, pytest.mark.live_data]


def _register_insight_cleanup(
    cleanup_registry: CleanupRegistry,
    document: Document,
    insight_id: str,
) -> None:
    """Delete the insight on teardown unless the test already removed it."""

    def _delete_insight() -> None:
        if document.insights.get(insight_id=insight_id) is not None:
            document.insights.delete(insight_id=insight_id)

    cleanup_registry.add(f"delete-insight:{insight_id}", _delete_insight)


def test_live_insight_lifecycle(
    manifest_entity: str,
    managed_document: Document,
    cleanup_registry: CleanupRegistry,
    sdt_token,
) -> None:
    # Pick up the post-create version before mutating endpoints (412 otherwise).
    managed_document.refresh()

    insight = managed_document.insights.create(
        name=f"Insight {sdt_token()}",
        cells=[
            InsightCell.text("<p>Live suite</p>"),
            InsightCell.summary(
                result={
                    "summary": {
                        "hitCount": 1,
                        "results": [
                            {
                                "id": managed_document.document_id,
                                "label": "Live Summary",
                                "typeLabel": manifest_entity,
                                "fields": [
                                    {
                                        "name": "Status",
                                        "fieldName": "status",
                                        "formattedValue": "Open",
                                    }
                                ],
                            }
                        ],
                    }
                }
            ),
        ],
    )
    _register_insight_cleanup(cleanup_registry, managed_document, insight.id)

    insight.cells.add_text(contents="<p>More text</p>", width=6)
    insight.refresh()
    assert isinstance(insight, InsightHandle)
    cells = insight.cells.list()
    assert isinstance(cells[0], InsightCellHandle)
    assert len(cells) >= 3
    assert cells[0].to_dict()["type"] is not None

    # Move had no live reference. The last cell goes first and the
    # re-listed order proves the sheet write landed.
    last_cell_id = cells[-1].id
    assert last_cell_id is not None
    moved = insight.cells.move(cell_id=last_cell_id, position=0)
    assert moved.id == last_cell_id
    assert insight.cells.list()[0].id == last_cell_id

    # The SheetHandle cell verbs (public since the G5 remediation) each write the
    # whole sheet; add one cell, move it to the front, then remove it again.
    insight.add_cell(InsightCell.text("<p>Handle cell</p>"))
    insight.refresh()
    added_id = insight.cells.list()[-1].id
    assert added_id is not None
    insight.move_cell(added_id, 0)
    insight.refresh()
    assert insight.cells.list()[0].id == added_id
    insight.remove_cell(added_id)
    insight.refresh()
    assert added_id not in [cell.id for cell in insight.cells.list()]

    markdown = insight.to_markdown()
    assert "Live suite" in markdown
    assert "Live Summary" in markdown
    assert "Status: Open" in markdown

    insight_payload = insight.to_dict()
    assert insight_payload["id"] == insight.id

    refetched = managed_document.insights.get(insight_id=insight.id)
    assert refetched is not None
    assert refetched.id == insight.id

    managed_document.insights.delete(insight_id=insight.id)
    assert managed_document.insights.get(insight_id=insight.id) is None


# live-waiver: InsightCellsManager.add_image -- an image cell needs an image
# attachment, and the manifest declares no file category on any sdt_ type (the
# image tests in test_documents_live skip for the same reason).
# live-waiver: InsightCellsManager.add_map, InsightCellsManager.add_network,
# InsightCellsManager.add_summary, InsightCellsManager.add_table,
# InsightCellsManager.add_text_analytics, InsightCellsManager.add_timeline,
# InsightCellsManager.add_map_from_documents, InsightCellsManager.add_network_from_documents,
# InsightCellsManager.add_summary_from_documents, InsightCellsManager.add_table_from_documents,
# InsightCellsManager.add_timeline_from_documents -- every builder goes through the
# one _create path that add_text above and create(cells=[InsightCell.summary(...)])
# in the lifecycle test send live; the per-type result payloads are pinned in
# tests/test_insights.py and the from_documents variants only pre-fill them
# from the documents the test below passes.
def test_live_insight_cells_from_documents(
    manifest_entity: str,
    managed_document: Document,
) -> None:
    """Document-driven cell factories serialize to usable wire payloads.

    The cells are not pushed into a live insight — the goal is the factory
    protocol itself, for every manifest entity shape.
    """
    managed_document.refresh()

    # The cell builders return BaseVIEntity subclasses; naming the base
    # records that a tenant round-tripped one.
    table_cell = InsightCell.table_from_documents(
        documents=[managed_document],
        columns=["_label"],
    )
    assert isinstance(table_cell, BaseVIEntity)
    summary_cell = InsightCell.summary_from_documents(
        documents=[managed_document],
        fields=["_label"],
    )
    map_cell = InsightCell.map_from_documents(
        documents=[
            {
                "type": managed_document.document_type,
                "id": managed_document.document_id,
                "displayLabel": managed_document.label,
                "fieldValues": {"latitude": "35.8024", "longitude": "-78.6522"},
            }
        ],
        latitude_field="latitude",
        longitude_field="longitude",
    )
    timeline_cell = InsightCell.timeline_from_documents(
        documents=[
            {
                "type": managed_document.document_type,
                "id": managed_document.document_id,
                "displayLabel": managed_document.label,
                "fieldValues": {"created_dttm": "2026-02-27T17:26:38.518Z"},
            }
        ],
        events=["created_dttm"],
    )
    network_cell = InsightCell.network_from_documents(
        documents=[
            {
                "type": managed_document.document_type,
                "id": managed_document.document_id,
                "displayLabel": managed_document.label,
            }
        ],
    )

    for cell in (table_cell, summary_cell, map_cell, timeline_cell, network_cell):
        payload = cell.to_vi_dict()
        assert payload["type"] == "STATIC"
        assert payload.get("visualizationType") in {
            "Table",
            "Summary",
            "Map",
            "Timeline",
            "Network",
        }
        assert payload.get("result") is not None


# This was an expected failure from 2026-07 ("relationships.add fails
# read-back"). A workspace edit used to be two or three separate sheet writes, each
# built from the handle's held copy. It is now one write merged onto the sheet read
# under the lock, and the lifecycle passes on the provisioned sdt_ types (tier-3 run,
# 2026-09-18). The marker is gone so that a regression fails.
def test_live_workspace_lifecycle(
    manifest_entity: str,
    managed_document: Document,
    secondary_managed_document: Document,
    cleanup_registry: CleanupRegistry,
    sdt_token,
) -> None:
    # Pick up the post-create versions before mutating endpoints (412 otherwise).
    managed_document.refresh()
    secondary_managed_document.refresh()

    workspace = managed_document.workspaces.create(name=f"Workspace {sdt_token()}")
    workspace_id = workspace.id

    def _delete_workspace() -> None:
        if managed_document.workspaces.get(workspace_id=workspace_id) is not None:
            managed_document.workspaces.delete(workspace_id=workspace_id)

    cleanup_registry.add(f"delete-workspace:{workspace_id}", _delete_workspace)

    first_node = workspace.nodes.add_document(managed_document, position=(120, 180))
    second_node = workspace.nodes.add_document(secondary_managed_document, position=(320, 180))
    link = workspace.relationships.add(
        source_id=first_node.id,
        target_id=second_node.id,
        label="linked",
    )

    # Style + layout protocol — should round-trip without error.
    first_node.style(
        color="rgba(255, 230, 153, 1)",
        border_color="rgba(42, 209, 209, 1)",
        border_width=2,
        node_shape="circle",
        scale=1.2,
    )
    workspace.layout.set({"charge": -2500, "linkDistance": 120, "linkStrength": 0.3})
    workspace.refresh()

    workspace_payload = workspace.to_dict()
    assert workspace_payload["id"] == workspace_id

    node_ids = {node.id for node in workspace.nodes.list()}
    relationship_ids = {relationship.id for relationship in workspace.relationships.list()}
    assert first_node.id in node_ids
    assert second_node.id in node_ids
    assert link.id in relationship_ids

    resolved_node = workspace.nodes.get(node_id=first_node.id)
    assert resolved_node is not None
    assert resolved_node.document is not None
    assert resolved_node.to_dict()["id"] == first_node.id
    resolved_link = workspace.relationships.get(relationship_id=link.id)
    assert resolved_link is not None
    assert resolved_link.to_dict()["id"] == link.id
    assert managed_document.workspaces.get(workspace_id=workspace_id) is not None

    # add_relationship and duplicate had no live reference. The node
    # manager's add_relationship is the same POST as relationships.add above;
    # the duplicate is a second workspace that carries the copied nodes.
    second_link = workspace.nodes.add_relationship(
        source_id=second_node.id, target_id=first_node.id, label="linked back"
    )
    assert workspace.relationships.get(relationship_id=second_link.id) is not None

    duplicate = workspace.duplicate(name=f"Workspace copy {sdt_token()}")
    duplicate_id = duplicate.id

    def _delete_duplicate() -> None:
        if managed_document.workspaces.get(workspace_id=duplicate_id) is not None:
            managed_document.workspaces.delete(workspace_id=duplicate_id)

    cleanup_registry.add(f"delete-workspace:{duplicate_id}", _delete_duplicate)
    assert duplicate_id != workspace_id
    assert {node.id for node in duplicate.nodes.list()} == node_ids
    managed_document.workspaces.delete(workspace_id=duplicate_id)
    assert managed_document.workspaces.get(workspace_id=duplicate_id) is None

    managed_document.workspaces.delete(workspace_id=workspace_id)
    assert managed_document.workspaces.get(workspace_id=workspace_id) is None

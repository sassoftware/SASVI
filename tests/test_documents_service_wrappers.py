# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi._generated.datahub.models.bulk_condition_evaluation_request import (
    BulkConditionEvaluationRequest,
)
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.sheet import Sheet
from sasvi.documents import DocumentCollection, RelationshipCreateInput, RelationshipLinkRecord
from sasvi.documents._document import _node_document_lookup
from sasvi.documents.service import WorkspaceHandle
from sasvi.errors import DocumentOperationError
from tests.test_admin_service_wrappers import _GeneratedClient, _HTTPRecorder
from tests.test_capabilities import FakeChildDocumentsAPI
from tests.test_document_runtime import _SheetRuntimeOpsStub
from tests.test_insights import FakeDatahubAPI, FakeFilesAPI, FakeFoldersAPI, client_document


def _with_server_id(link: Any) -> Any:
    """Echo a created link the way Data Hub does, with the id the server assigned."""
    link.id = "link-new"
    return link


def test_documents_service_insight_cell_handles_cover_visualization_specific_properties() -> None:
    api = FakeDatahubAPI(
        sheets=[
            Sheet.from_dict({
                "id": 71,
                "name": "Investigation overview",
                "type": "NOTESHEET",
                "cells": [
                    {"id": 72, "type": "TEXT", "contents": "Intro"},
                    {
                        "id": 73,
                        "type": "STATIC",
                        "visualizationType": "Table",
                        "documents": [{"type": "alerts", "id": "alert-1"}],
                        "filterModel": {"type": "terms", "field": "status", "terms": ["OPEN"]},
                        "resultsPerPage": 10,
                        "visualizationOptions": {"showToolbar": True},
                        "result": {
                            "tableResults": {
                                "columnHeadings": [
                                    {"field": "_label", "label": "Label", "type": "text"}
                                ],
                                "data": [{"id": "4073", "_label": "JBJA78588222548726"}],
                            }
                        },
                    },
                    {
                        "id": 74,
                        "type": "STATIC",
                        "visualizationType": "Summary",
                        "result": {
                            "summary": {
                                "hitCount": 1,
                                "results": [
                                    {
                                        "id": "4074",
                                        "label": "XLNX99801294394729",
                                        "fields": [
                                            {
                                                "fieldName": "iban",
                                                "formattedValue": "US94UXWK05959121245435",
                                                "type": "text",
                                            }
                                        ],
                                    }
                                ],
                            }
                        },
                    },
                    {
                        "id": 75,
                        "type": "STATIC",
                        "visualizationType": "Map",
                        "result": {
                            "initialView": {"viewCoordinates": [[35.8, -78.65], [35.7, -78.64]]},
                            "mapResults": {
                                "featureCount": 1,
                                "features": {"type": "FeatureCollection", "features": []},
                            },
                            "tileProvider": "SAS Open Street Map",
                            "zoom": 18,
                        },
                    },
                    {
                        "id": 76,
                        "type": "STATIC",
                        "visualizationType": "Timeline",
                        "result": {
                            "timelineResults": {
                                "eventCount": 1,
                                "swimLaneEntries": [
                                    {
                                        "eventId": "alerts#1#0#0",
                                        "eventCategory": "Alert Created",
                                        "startTimestamp": "2026-02-27T17:26:38.518Z",
                                    }
                                ],
                                "swimLanes": [
                                    {
                                        "id": "alerts#1",
                                        "label": "Alert 1",
                                        "objectId": "1",
                                        "objectType": "alerts",
                                    }
                                ],
                            },
                            "timelineViewRange": {
                                "start": "2026-02-27T17:26:38.516Z",
                                "end": "2026-02-27T17:26:38.518Z",
                            },
                        },
                    },
                    {
                        "id": 77,
                        "type": "STATIC",
                        "visualizationType": "Network",
                        "result": {
                            "networkData": {
                                "links": [
                                    {
                                        "id": "relationship-1",
                                        "source": "alerts~1",
                                        "target": "supplier~S-1",
                                    }
                                ],
                                "nodes": {
                                    "alerts~1": {
                                        "id": "alerts~1",
                                        "type": "alerts",
                                        "x": 1,
                                        "y": 2,
                                    }
                                },
                                "numNodes": 1,
                            },
                            "zoomLevel": 1,
                        },
                    },
                    {
                        "id": 78,
                        "type": "STATIC",
                        "visualizationType": "TextAnalytics",
                        "result": {"topics": [{"label": "supplier risk"}]},
                    },
                    {
                        "id": 79,
                        "type": "LIVE",
                        "visualizationType": "Map",
                        "documents": [
                            {"type": "location", "id": "11349", "uniqueId": "location#11349"}
                        ],
                        "result": {
                            "mapResults": {
                                "featureCount": 1,
                                "features": {"type": "FeatureCollection", "features": []},
                            },
                            "tileProvider": "ESRI World Imagery",
                            "zoom": 18,
                        },
                    },
                    {
                        "id": 80,
                        "type": "LIVE",
                        "visualizationType": "Network",
                        "documents": [
                            {
                                "type": "alerts",
                                "id": "alert-1",
                                "uniqueId": "alerts#alert-1",
                            }
                        ],
                        "networkData": {
                            "links": [
                                {
                                    "id": "relationship-1",
                                    "source": "alerts~alert-1",
                                    "target": "supplier~S-1",
                                }
                            ],
                            "nodes": {
                                "alerts~alert-1": {
                                    "id": "alerts~alert-1",
                                    "type": "alerts",
                                    "x": 1,
                                    "y": 2,
                                }
                            },
                            "numNodes": 1,
                        },
                        "zoomLevel": 2,
                    },
                ],
            })
        ]
    )

    insight = client_document(api).insights.get(insight_id=71)
    assert insight is not None

    cells = insight.cells
    assert "InsightCellsManager" in repr(cells)
    assert cells.get(cell_id=9999) is None

    handles = cells.list()
    assert handles[0].contents == "Intro"
    assert handles[1].documents[0].type == "alerts"
    assert handles[1].documents[0].id == "alert-1"
    assert handles[1].filter_model.field == "status"
    assert handles[1].filter_model.terms == ["OPEN"]
    assert handles[1].results_per_page == 10
    assert handles[1].visualization_options.to_vi_dict()["showToolbar"] is True
    assert handles[1].cell is not None
    assert handles[1].result is not None
    assert handles[1].table_result is not None
    assert handles[2].cell is not None
    assert handles[2].result is not None
    assert handles[2].summary_result is not None
    assert handles[3].cell is not None
    assert handles[3].result is not None
    assert handles[3].map_result is not None
    assert handles[3].initial_view is not None
    assert handles[3].tile_provider == "SAS Open Street Map"
    assert handles[4].cell is not None
    assert handles[4].result is not None
    assert handles[4].timeline_result is not None
    assert handles[4].timeline_view_range is not None
    assert handles[5].cell is not None
    assert handles[5].result is not None
    assert handles[5].network_data is not None
    assert list(handles[5].nodes) == ["alerts~1"]
    assert len(handles[5].links) == 1
    assert handles[5].zoom_level == 1
    assert handles[6].cell is not None
    assert handles[6].result is not None
    assert handles[7].cell is not None
    assert handles[7].documents[0].type == "location"
    assert handles[7].documents[0].id == "11349"
    assert handles[7].documents[0].unique_id == "location#11349"
    assert handles[7].result is not None
    assert handles[8].cell is not None
    assert handles[8].documents[0].type == "alerts"
    assert handles[8].documents[0].id == "alert-1"
    assert handles[8].documents[0].unique_id == "alerts#alert-1"
    assert handles[8].network_data is not None
    assert handles[8].network_data is not None
    assert handles[8].zoom_level == 2


def test_documents_service_workspace_wrappers_cover_node_relationship_and_layout_paths() -> None:
    api = FakeDatahubAPI(field_values={"title": "Workspace node document"})
    runtime = _SheetRuntimeOpsStub()
    runtime.datahub_api = cast(Any, api)
    runtime.files_api = cast(Any, FakeFilesAPI(api))
    runtime.folders_api = cast(Any, FakeFoldersAPI(api))
    runtime.sand_api = None
    runtime.sheet = {
        "id": 41,
        "name": "Workspace",
        "type": "WORKSHEET",
        "cells": [
            {
                "id": 1,
                "visualizationType": "Network",
                "networkData": {
                    "nodes": {
                        "alerts~alert-1": {
                            "type": "alerts",
                            "userDefinedLabel": "Alert One",
                            "x": 1,
                            "y": 2,
                            "nodeShape": "circle",
                            "borderColor": "#111111",
                            "borderWidth": 2,
                            "color": "#eeeeee",
                            "scale": 1.5,
                        }
                    },
                    "links": [],
                    "options": {"layout": {"name": "grid"}},
                },
            }
        ],
    }

    # The owning document supplies the node lookup. A handle built by hand
    # passes the one a collection-less Document would.
    workspace = WorkspaceHandle(
        cast(Any, runtime),
        runtime.sheet,
        document_lookup=_node_document_lookup(cast(Any, runtime), None),
    )
    assert workspace.layout.get() == {"name": "grid"}
    assert workspace._next_graph_id(prefix="node") == "node-1"

    node = workspace.nodes.get(node_id="alerts~alert-1")
    assert node is not None
    assert "WorkspaceNode" in repr(node)
    assert node.entity_type_name == "alerts"
    assert node.document_id == "alert-1"
    assert node.label == "Alert One"
    assert node.position == {"x": 1, "y": 2}
    assert node.node_shape == "circle"
    assert node.border_color == "#111111"
    assert node.border_width == 2
    assert node.color == "#eeeeee"
    assert node.scale == 1.5
    assert node.document is not None
    assert node.document.label == "Workspace node document"
    assert node.to_dict()["label"] == "Alert One"
    assert node.to_dict()["entity_type_name"] == "alerts"
    assert node.raw_dict()["userDefinedLabel"] == "Alert One"

    node.style(
        color="#ff0000",
        border_color="#00ff00",
        border_width=4,
        node_shape="square",
        scale=2,
    )
    with pytest.raises(AttributeError, match="not autosavable on WorkspaceNode"):
        node.position = {"x": 9, "y": 10}

    node.update(position={"x": 9, "y": 10})
    assert workspace.nodes.get(node_id="alerts~alert-1") is not None
    refreshed_node = node.refresh()
    assert refreshed_node.position == {"x": 9, "y": 10}
    assert refreshed_node.node_shape == "square"
    assert refreshed_node.border_color == "#00ff00"
    with pytest.raises(AttributeError, match="not autosavable on WorkspaceNode"):
        refreshed_node.label = "Updated Alert"

    refreshed_node.update(label="Updated Alert")
    assert refreshed_node.refresh().label == "Updated Alert"
    assert workspace.nodes.get(node_id="alerts~alert-1") is not None
    assert workspace.nodes.get(node_id="alerts~alert-1").raw_dict()["userDefinedLabel"] == (
        "Updated Alert"
    )
    assert workspace.nodes.get(node_id="alerts~alert-1").to_dict()["label"] == "Updated Alert"

    relationship = workspace.relationships.add(
        source_id="alerts~alert-1",
        target_id="supplier~S-1",
        label="Linked",
        color="#123456",
        visible=True,
    )
    assert relationship.label == "Linked"
    assert relationship.source_id == "alerts~alert-1"
    assert relationship.target_id == "supplier~S-1"
    assert relationship.payload["color"] == "#123456"
    assert relationship.styling["color"] == "#123456"
    assert relationship.to_dict()["source_id"] == "alerts~alert-1"
    assert relationship.to_dict()["target_id"] == "supplier~S-1"
    with pytest.raises(AttributeError, match="not autosavable on WorkspaceRelationship"):
        relationship.label = "Updated"

    relationship.update(label="Updated")
    assert relationship.refresh().label == "Updated"
    assert workspace.relationships.list()[0].to_dict()["label"] == "Updated"
    assert workspace.to_dict()["relationships"][0]["label"] == "Updated"
    workspace.relationships.remove(relationship_id=cast(str, relationship.id))
    assert workspace.relationships.get(relationship_id=cast(str, relationship.id)) is None

    custom_link = workspace.relationships.add(
        source_id="alerts~alert-1",
        target_id="supplier~S-1",
        color="rgba(157, 43, 18, 1)",
        dash_type="dotted",
        width=3,
        custom=True,
    )
    assert custom_link.is_custom is True
    assert custom_link.is_custom is True
    assert custom_link.source_id == "alerts~alert-1"
    assert custom_link.target_id == "supplier~S-1"
    assert custom_link.styling == {
        "color": "rgba(157, 43, 18, 1)",
        "dash_type": "dotted",
        "width": 3,
        "default_arrow_type": "target",
    }
    assert custom_link.raw_dict()["isCustom"] is True
    assert custom_link.raw_dict()["userAdded"] is True
    assert custom_link.raw_dict()["new"] is True

    workspace.layout.set({"name": "force"})
    assert workspace.layout.get() == {"name": "force"}
    assert workspace.to_dict()["layout"] == {"name": "force"}
    assert workspace.to_dict()["nodes"][0]["label"] == "Updated Alert"
    assert workspace.to_dict()["relationships"][0]["is_custom"] is True

    runtime.sheet = {
        "id": 42,
        "name": "Plain workspace",
        "type": "WORKSHEET",
        "jsonLayout": '{"layout":"tree"}',
        "nodes": [],
        "relationships": [],
        "cells": [],
    }
    plain_workspace = WorkspaceHandle(cast(Any, runtime), runtime.sheet)
    assert plain_workspace.layout.get() == {"layout": "tree"}
    plain_workspace.layout.set("raw-layout")
    assert plain_workspace.layout.get() == "raw-layout"
    assert plain_workspace.to_dict()["layout"] == "raw-layout"
    runtime.sheet.pop("layout", None)
    runtime.sheet["jsonLayout"] = "not-json"
    raw_workspace = WorkspaceHandle(cast(Any, runtime), runtime.sheet)
    assert raw_workspace.layout.get() == "not-json"
    assert raw_workspace.to_dict()["layout"] == "not-json"


def test_documents_service_document_and_child_wrappers_cover_attribute_and_mapping_paths() -> None:
    api = FakeDatahubAPI(field_values={"title": "Before", "status": "OPEN"})
    document = client_document(api)
    runtime = cast(Any, document)._runtime
    updates: list[dict[str, Any]] = []

    def _update_field_values(mapping: dict[str, Any]) -> None:
        updates.append(dict(mapping))
        api.field_values.update(mapping)
        runtime.snapshot.field_values.additional_properties.update(mapping)

    runtime.update_field_values = _update_field_values
    runtime.refresh = lambda: None
    runtime.delete = lambda: api.calls.append(("delete_runtime", {}))
    runtime.entity_type_mode = None
    runtime.entity_type = lambda: EntityType.from_dict({"name": "alerts", "type": "MANAGED"})
    runtime.is_external = lambda: False
    api.get_is_document_locked = lambda **kwargs: True  # type: ignore[assignment]

    # Field values are not attributes: only ``fields`` and ``get_field`` reach them.
    assert "status" not in dir(document)
    assert document.fields["status"] == "OPEN"
    with pytest.raises(AttributeError, match=r"'status' is a field.*\.fields\['status'\]"):
        _ = document.status
    with pytest.raises(AttributeError, match=r"read document fields with \.fields"):
        _ = document.missing_field
    with pytest.raises(AttributeError, match="not autosavable on Document"):
        document.status = "CLOSED"
    document.set_field("status", "CLOSED")
    assert updates[-1] == {"status": "CLOSED"}
    assert document.document_type == "alerts"
    assert document.document_id == "alert-1"
    assert document.fetch_entity_type_mode() == "MANAGED"
    assert document.checkout_state() == {
        "is_checked_out_by_me": True,
        "checkout_status": "checked_out_by_me",
    }
    assert document.refresh() is document
    document.delete()
    assert document.raw_dict()["id"] == "alert-1"
    assert document.to_dict()["fields"]["status"] == "CLOSED"
    with pytest.raises(Exception, match="workflow task lookup requires workflows support"):
        document.current_tasks()

    import sasvi.workflows.service as workflows_service

    object.__setattr__(document, "_workflows_api", object())
    object.__setattr__(document, "_documents", DocumentCollection(datahub_api=cast(Any, api)))
    object.__setattr__(document, "_current_username", "analyst")

    original_list = workflows_service.WorkflowTasksService.list_all
    workflows_service.WorkflowTasksService.list_all = lambda self, **kwargs: [kwargs]  # type: ignore[method-assign]
    try:
        tasks = document.current_tasks(include_only_workable_tasks=True)
    finally:
        workflows_service.WorkflowTasksService.list_all = original_list  # type: ignore[method-assign]
    assert tasks[0]["include_only_workable_tasks"] is True
    assert "entityName" in tasks[0]["filter"]
    assert "entityInstanceId" in tasks[0]["filter"]

    child_api = FakeChildDocumentsAPI()
    documents = DocumentCollection(datahub_api=cast(Any, child_api))
    parent = documents.get(entity_type_name="investigation", document_id="investigation-1")
    assert parent is not None
    assert "ChildrenManager" in repr(parent.children)
    child_collection = parent.children.of("participant")
    assert "ChildDocumentCollection" in repr(child_collection)
    child = child_collection.get(child_id="participant-1")
    assert child is not None

    child_runtime = cast(Any, child)._runtime
    child_updates: list[dict[str, Any]] = []
    child_runtime.update_field_values = lambda mapping: child_updates.append(dict(mapping))
    child_runtime.refresh = lambda: None
    child_runtime.delete = lambda: child_api.calls.append(("delete_child_runtime", {}))
    child_runtime.entity_type_mode = None
    child_runtime.entity_type = lambda: EntityType.from_dict({
        "name": "participant",
        "type": "MANAGED",
    })
    child_runtime.is_external = lambda: False

    assert "name" not in dir(child)
    assert child.fields["name"] == "Alice"
    assert child.get_field("name") == "Alice"
    with pytest.raises(AttributeError, match=r"'name' is a field.*\.get_field\('name'\)"):
        _ = child.name
    with pytest.raises(AttributeError, match=r"read document fields with \.fields"):
        _ = child.missing_field
    with pytest.raises(AttributeError, match="not autosavable on ChildDocument"):
        child.role = "Witness"
    child.set_field("role", "Witness")
    assert child_updates[-1] == {"role": "Witness"}
    child.clear_fields("role")
    assert child_updates[-1] == {"role": None}
    assert child.require_field("name") == "Alice"
    with pytest.raises(KeyError, match="missing_field"):
        child.require_field("missing_field")
    assert child.parent_type == "investigation"
    assert child.parent_id == "investigation-1"
    assert child.child_type == "participant"
    assert child.child_id == "participant-1"
    assert child.fetch_entity_type_mode() == "MANAGED"
    assert child.refresh() is child
    child.delete()
    assert child.raw_dict()["id"] == "participant-1"
    assert child.to_dict()["fields"]["name"] == "Alice"
    assert "ChildDocument(" in repr(child)

    with pytest.raises(Exception, match="was not found"):
        parent.children.of("participant").delete(child_id="missing")


def test_documents_service_document_conditions_list_and_evaluate() -> None:
    api = FakeDatahubAPI(field_values={"title": "Condition target"})

    def _entity_type(**kwargs: Any) -> EntityType:
        api.calls.append(("get_stored_object_by_name", kwargs))
        return EntityType.from_dict({
            "name": kwargs["name"],
            "type": "MANAGED",
            "styles": [
                {"id": "style-1", "conditionId": "condition-1", "evaluationOrder": 1},
                {"id": "style-2", "conditionId": "condition-2", "evaluationOrder": 2},
                {"id": "style-3"},
            ],
        })

    def _evaluate(**kwargs: Any) -> dict[str, Any]:
        api.calls.append(("create_condition_evaluations", kwargs))
        # The body must be the generated model. This used to be a plain
        # dict, which the operation's `body.to_dict()` could not serialize, so
        # the call raised AttributeError against every real tenant.
        body = kwargs["body"]
        assert isinstance(body, BulkConditionEvaluationRequest)
        responses: list[dict[str, Any]] = []
        for request in body.requests:
            requested = request.to_dict()
            if request.condition_id == "condition-1":
                responses.append({"requested": requested, "result": True})
            else:
                responses.append({
                    "requested": requested,
                    "errorCode": "failed",
                    "errorMessage": "Condition failed",
                })
        return {"responses": responses}

    api.get_stored_object_by_name = _entity_type  # type: ignore[assignment]
    api.create_condition_evaluations = _evaluate  # type: ignore[assignment]

    document = client_document(api)
    configured = document.conditions.list()
    assert [item.condition_id for item in configured] == ["condition-1", "condition-2"]
    assert configured[0].to_dict()["evaluation_order"] == 1

    all_results = document.conditions.evaluate()
    assert [item.condition_id for item in all_results] == ["condition-1", "condition-2"]
    assert all_results[0].result is True
    assert all_results[1].error_code == "failed"
    assert all_results[1].requested_object_id == "alert-1"

    filtered_results = document.conditions.evaluate(condition_ids=["condition-2"])
    assert [item.condition_id for item in filtered_results] == ["condition-2"]
    # The request is asserted through the model's own serialization, which is
    # what the operation puts on the wire.
    last_body = next(
        kwargs["body"]
        for name, kwargs in reversed(api.calls)
        if name == "create_condition_evaluations"
    )
    assert last_body.to_dict() == {
        "requests": [
            {
                "conditionId": "condition-2",
                "objectTypeName": "alerts",
                "objectId": "alert-1",
            }
        ]
    }


def test_documents_service_document_event_item_helpers_return_empty_lists_without_metadata() -> (
    None
):
    api = FakeDatahubAPI()

    def _entity_type(**kwargs: Any) -> EntityType:
        api.calls.append(("get_stored_object_by_name", kwargs))
        return EntityType.from_dict({
            "name": kwargs["name"],
            "type": "MANAGED",
            "styles": [],
        })

    api.get_stored_object_by_name = _entity_type  # type: ignore[assignment]

    document = client_document(api)

    assert document.location_items() == []
    assert document.time_items() == []
    assert document.time_location_items() == []


def test_documents_service_document_event_item_helpers_return_empty_lists_without_entity_type() -> (
    None
):
    document = client_document(FakeDatahubAPI())
    object.__setattr__(document._runtime, "entity_type", lambda: None)

    assert document.location_items() == []
    assert document.time_items() == []
    assert document.time_location_items() == []


def test_documents_service_document_event_item_helpers_mirror_entity_type_metadata() -> None:
    api = FakeDatahubAPI()

    def _entity_type(**kwargs: Any) -> EntityType:
        api.calls.append(("get_stored_object_by_name", kwargs))
        return EntityType.from_dict({
            "name": kwargs["name"],
            "type": "MANAGED",
            "styles": [],
        })

    def _search_type(request: httpx2.Request) -> httpx2.Response:
        # The search-type read goes over the wire. The facade seam that
        # let this test patch `get_type` is gone.
        assert request.url.path.endswith("/admin/config/types/alerts")
        return httpx2.Response(200, json=_SEARCH_TYPE)

    _SEARCH_TYPE = {
        "name": "alerts",
        "config": {
            "events": [
                {
                    "root": "/",
                    "fields": {
                        "longitude": "longitude",
                        "latitude": "latitude",
                    },
                    "requiredFields": ["latitude", "longitude"],
                },
                {
                    "root": "/participant",
                    "fields": {
                        "pointTimestamp": "occurred_at",
                    },
                },
                {
                    "root": "/participant",
                    "fields": {
                        "geoJson": "participant_geo",
                        "pointTimestamp": "participant_time",
                    },
                },
            ]
        },
    }

    api.get_stored_object_by_name = _entity_type  # type: ignore[assignment]
    sand_api = SimpleNamespace(
        _client=SimpleNamespace(
            get_httpx_client=lambda: httpx2.Client(
                base_url="https://viya.example.test/svi-sand",
                transport=httpx2.MockTransport(_search_type),
            )
        )
    )

    document = client_document(api, sand_api=sand_api)

    location_items = document.location_items()
    time_items = document.time_items()
    time_location_items = document.time_location_items()

    assert len(location_items) == 1
    assert location_items[0].fields.latitude == "latitude"
    assert location_items[0].required_fields == ("latitude", "longitude")
    assert len(time_items) == 1
    assert time_items[0].fields.point_timestamp == "occurred_at"
    assert time_items[0].child_entity_name == "participant"
    assert len(time_location_items) == 1
    assert time_location_items[0].fields.geo_json == "participant_geo"
    assert time_location_items[0].is_child_based is True


def test_document_relationship_helpers_create_and_discover_links() -> None:
    api = FakeDatahubAPI()
    api._client = _GeneratedClient(
        _HTTPRecorder(
            httpx2.Response(
                200,
                json=[
                    {
                        "id": "rel-type-1",
                        "name": "organisation",
                        "qualifiedName": "supplier__organisation",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                        "fields": [{"name": "role", "label": "Role"}],
                    }
                ],
            ),
            httpx2.Response(
                200,
                json=[
                    {
                        "id": "rel-type-1",
                        "name": "organisation",
                        "qualifiedName": "supplier__organisation",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                        "fields": [{"name": "role", "label": "Role"}],
                    }
                ],
            ),
            httpx2.Response(
                200,
                json=[
                    {
                        "id": "rel-type-1",
                        "name": "organisation",
                        "qualifiedName": "supplier__organisation",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                        "fields": [{"name": "role", "label": "Role"}],
                    }
                ],
            ),
            httpx2.Response(
                200,
                json=[
                    {
                        "id": "rel-type-1",
                        "name": "organisation",
                        "qualifiedName": "supplier__organisation",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                        "fields": [{"name": "role", "label": "Role"}],
                    }
                ],
            ),
            httpx2.Response(
                200,
                json=[
                    {
                        "id": "rel-type-1",
                        "name": "organisation",
                        "qualifiedName": "supplier__organisation",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                        "fields": [{"name": "role", "label": "Role"}],
                    }
                ],
            ),
        )
    )
    created_payloads: list[dict[str, Any]] = []
    api.create_new_internal_relationship_link = lambda **kwargs: (  # type: ignore[assignment]
        created_payloads.append(kwargs["body"].to_dict()) or _with_server_id(kwargs["body"])
    )

    documents = DocumentCollection(
        datahub_api=cast(Any, api),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    supplier = documents.get(entity_type_name="supplier", document_id="sup-1")
    assert supplier is not None

    choices = documents.relationships.between(
        from_document=supplier,
        to_document=("organisation", "org-1"),
    )
    assert len(choices) == 1
    assert choices[0].qualified_name == "supplier__organisation"
    assert (
        documents.relationships.for_types(
            from_type="supplier",
            to_type="organisation",
        )[0].name
        == "organisation"
    )

    created = documents.relationships.create(
        from_document=supplier,
        to_document=("organisation", "org-1"),
        field_values={"role": "owner"},
    )
    assert isinstance(created, RelationshipLinkRecord)
    assert created.relationship_type_name == "organisation"
    assert created.qualified_type_name == "supplier__organisation"
    assert created.field_values is not None
    assert created.field_values.to_dict()["role"] == "owner"
    assert created_payloads[-1]["fromObjectTypeName"] == "supplier"
    assert created_payloads[-1]["toObjectTypeName"] == "organisation"

    reversed_created = supplier.relationships.create(
        ("organisation", "org-2"),
        relationship="supplier__organisation",
        field_values={"role": "reviewer"},
    )
    assert reversed_created.relationship_type_name == "organisation"
    assert created_payloads[-1]["fromObjectId"] == "sup-1"
    assert created_payloads[-1]["toObjectId"] == "org-2"

    flipped = documents.relationships.create(
        from_document=("organisation", "org-3"),
        to_document=supplier,
        relationship="supplier__organisation",
    )
    assert flipped.relationship_type_name == "organisation"
    assert created_payloads[-1]["fromObjectTypeName"] == "supplier"
    assert created_payloads[-1]["fromObjectId"] == "sup-1"
    assert created_payloads[-1]["toObjectTypeName"] == "organisation"
    assert created_payloads[-1]["toObjectId"] == "org-3"


def test_document_relationship_helpers_raise_clear_errors_for_ambiguity_and_invalid_choices() -> (
    None
):
    api = FakeDatahubAPI()
    api._client = _GeneratedClient(
        _HTTPRecorder(
            httpx2.Response(
                200,
                json=[
                    {
                        "id": "rel-type-1",
                        "name": "organisation",
                        "qualifiedName": "supplier__organisation",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                    },
                    {
                        "id": "rel-type-2",
                        "name": "headquarters",
                        "qualifiedName": "supplier__headquarters",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                    },
                ],
            ),
            httpx2.Response(
                200,
                json=[
                    {
                        "id": "rel-type-1",
                        "name": "organisation",
                        "qualifiedName": "supplier__organisation",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                    },
                    {
                        "id": "rel-type-2",
                        "name": "headquarters",
                        "qualifiedName": "supplier__headquarters",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                    },
                ],
            ),
            httpx2.Response(200, json=[]),
            httpx2.Response(200, json=[]),
        )
    )
    api.create_new_internal_relationship_link = lambda **kwargs: _with_server_id(kwargs["body"])  # type: ignore[assignment]

    documents = DocumentCollection(
        datahub_api=cast(Any, api),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    supplier = documents.get(entity_type_name="supplier", document_id="sup-1")
    assert supplier is not None

    with pytest.raises(DocumentOperationError, match="Multiple relationship types exist"):
        documents.relationships.create(
            from_document=supplier,
            to_document=("organisation", "org-1"),
        )

    explicit = documents.relationships.create(
        from_document=supplier,
        to_document=("organisation", "org-1"),
        relationship="organisation",
    )
    assert explicit.relationship_type_name == "organisation"

    with pytest.raises(DocumentOperationError, match="No relationship type exists"):
        documents.relationships.create(
            from_document=supplier,
            to_document=("employee", "emp-1"),
        )

    with pytest.raises(DocumentOperationError, match="is not valid between"):
        documents.relationships.create(
            from_document=supplier,
            to_document=("employee", "emp-1"),
            relationship="organisation",
        )


def test_document_relationship_manager_create_supports_raw_and_handwritten_modes() -> None:
    api = FakeDatahubAPI()
    api._client = _GeneratedClient(
        _HTTPRecorder(
            httpx2.Response(
                200,
                json=[
                    {
                        "id": "rel-type-1",
                        "name": "organisation",
                        "qualifiedName": "supplier__organisation",
                        "fromObjectName": "supplier",
                        "toObjectName": "organisation",
                    }
                ],
            )
        )
    )
    created_payloads: list[dict[str, Any]] = []
    api.create_new_internal_relationship_link = lambda **kwargs: (  # type: ignore[assignment]
        created_payloads.append(kwargs["body"].to_dict()) or _with_server_id(kwargs["body"])
    )

    documents = DocumentCollection(
        datahub_api=cast(Any, api),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )
    supplier = documents.get(entity_type_name="supplier", document_id="sup-1")
    assert supplier is not None

    raw_payload = {
        "@type": "DocumentLink",
        "relationshipTypeName": "organisation",
        "qualifiedTypeName": "supplier__organisation",
        "fromObjectTypeName": "supplier",
        "fromObjectId": "sup-1",
        "toObjectTypeName": "organisation",
        "toObjectId": "org-raw",
    }
    created = supplier.relationships.create(body=raw_payload)
    assert created.to_dict()["toObjectId"] == "org-raw"
    assert created_payloads[-1]["toObjectId"] == "org-raw"

    handwritten = supplier.relationships.create(("organisation", "org-typed"))
    assert handwritten.to_dict()["toObjectId"] == "org-typed"
    assert created_payloads[-1]["toObjectId"] == "org-typed"

    with pytest.raises(DocumentOperationError, match="Use either body or"):
        supplier.relationships.create(
            ("organisation", "org-conflict"),
            body=raw_payload,
        )

    with pytest.raises(DocumentOperationError, match="Use either body or"):
        supplier.relationships.create(
            body=raw_payload,
            relationship="supplier__organisation",
        )

    with pytest.raises(DocumentOperationError, match="Use either body or"):
        supplier.relationships.create(
            body=raw_payload,
            field_values={"role": "owner"},
        )

    with pytest.raises(
        DocumentOperationError,
        match="requires either body or a target document reference",
    ):
        supplier.relationships.create()


def test_relationship_create_input_exports_curated_and_raw_payload_views() -> None:
    request = RelationshipCreateInput(
        from_document=("supplier", "sup-1"),
        to_document=("organisation", "org-1"),
        relationship="supplier__organisation",
        field_values={"role": "owner"},
        valid_from="2026-05-12T00:00:00Z",
    )
    assert request.to_dict() == {
        "from_document": {
            "document_type": "supplier",
            "document_id": "sup-1",
            "label": None,
        },
        "to_document": {
            "document_type": "organisation",
            "document_id": "org-1",
            "label": None,
        },
        "relationship": "supplier__organisation",
        "field_values": {"role": "owner"},
        "valid_from": "2026-05-12T00:00:00Z",
        "valid_to": None,
    }
    with pytest.raises(DocumentOperationError, match="requires a resolved relationship payload"):
        request.raw_dict()

    resolved = request._with_resolved_payload({
        "relationshipTypeName": "organisation",
        "qualifiedTypeName": "supplier__organisation",
        "fromObjectTypeName": "supplier",
        "fromObjectId": "sup-1",
        "toObjectTypeName": "organisation",
        "toObjectId": "org-1",
        "fieldValues": {"role": "owner"},
        "validFrom": "2026-05-12T00:00:00Z",
        "@type": "DocumentLink",
    })
    assert resolved.raw_dict()["qualifiedTypeName"] == "supplier__organisation"


def test_documents_create_raises_typed_error_on_unexpected_status() -> None:
    # API-2: an unexpected status from the raw POST /documents call must surface a
    # typed DocumentOperationError (with the HTTP status and body), not the raw
    # generated UnexpectedStatus transport exception.
    api = FakeDatahubAPI(field_values={"title": "New document"})
    api._client = _GeneratedClient(_HTTPRecorder(httpx2.Response(500, text="upstream boom")))
    documents = DocumentCollection(
        datahub_api=cast(Any, api),
        files_api=cast(Any, FakeFilesAPI(api)),
        folders_api=cast(Any, FakeFoldersAPI(api)),
    )

    with pytest.raises(DocumentOperationError) as excinfo:
        documents.create(entity_type_name="supplier", field_values={"title": "New document"})

    error = excinfo.value
    assert error.status_code == 500
    assert "upstream boom" in error.details[0]

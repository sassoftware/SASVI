# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for ``client.workflows.definitions`` and bound ``WorkflowDefinition``."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._generated.workflows.models.error_2 import Error2 as WorkflowError2
from sasvi._generated.workflows.models.workflow_rep import WorkflowRep
from sasvi.admin._implementation import ConfigDomain
from sasvi.auth import StaticTokenProvider
from sasvi.errors import WorkflowNotFoundError, WorkflowOperationError
from sasvi.workflows import (
    WorkflowDefinition,
    WorkflowDefinitionsService,
    WorkflowDocumentRef,
    WorkflowsService,
)

from .test_capabilities import FakeWorkflowsAPI


class AsyncDefinitionsAPI(FakeWorkflowsAPI):
    """Adds the ``*_async`` twins so the async service paths hit the same fake."""

    async def get_workflows_async(self, **kwargs: Any) -> Any:
        return self.get_workflows(**kwargs)

    async def get_workflow_async(self, **kwargs: Any) -> Any:
        return self.get_workflow(**kwargs)

    async def delete_workflow_async(self, **kwargs: Any) -> Any:
        return self.delete_workflow(**kwargs)

    async def get_workflow_revisions_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_revisions(**kwargs)

    async def get_workflow_revision_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_revision(**kwargs)

    async def start_workflow_process_async(self, **kwargs: Any) -> Any:
        return self.start_workflow_process(**kwargs)

    async def start_workflow_process_by_name_async(self, **kwargs: Any) -> Any:
        return self.start_workflow_process_by_name(**kwargs)


def _service(api: FakeWorkflowsAPI | None = None) -> WorkflowDefinitionsService:
    return WorkflowDefinitionsService(workflows_api=cast(Any, api or FakeWorkflowsAPI()))


# ---------------------------------------------------------------------------
# Input dataclasses and helpers
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# WorkflowDefinition wrapper
# ---------------------------------------------------------------------------


def test_definition_new_properties_and_to_dict() -> None:
    definition = WorkflowDefinition(FakeWorkflowsAPI().definition_detail)
    assert definition.workflow_version == 3
    assert definition.entity_id == 7
    assert definition.use_for_auto_start is False
    assert definition.start_on_new_entity_instance is False
    assert definition.created_by == "designer"
    assert definition.updated_by == "designer"
    assert definition.xml_model is None
    assert definition.entity_defined_variable_names == ["investigation_status"]
    snapshot = definition.to_dict()
    assert snapshot["workflow_version"] == 3
    assert snapshot["entity_defined_variable_names"] == ["investigation_status"]
    assert "xml_model" not in snapshot
    assert "links" not in snapshot
    assert definition.raw_dict()["links"][0]["rel"] == "self"

    with_xml = WorkflowDefinition({"id": "wf-x", "xmlModel": "<bpmn/>"})
    assert with_xml.xml_model == "<bpmn/>"
    assert with_xml.raw_dict()["xmlModel"] == "<bpmn/>"


def test_unbound_definition_cannot_start_or_refresh() -> None:
    definition = WorkflowDefinition(FakeWorkflowsAPI().definition)
    with pytest.raises(WorkflowOperationError, match="not bound"):
        definition.start(document_id="inv-1")
    with pytest.raises(WorkflowOperationError, match="not bound"):
        definition.refresh()
    idless = WorkflowDefinition({"name": "x"}, _workflows_api=cast(Any, FakeWorkflowsAPI()))
    with pytest.raises(WorkflowOperationError, match="has no id"):
        idless.refresh()


# ---------------------------------------------------------------------------
# list / get / get_by_name
# ---------------------------------------------------------------------------


def test_list_passes_filter_only_when_given() -> None:
    api = FakeWorkflowsAPI()
    service = _service(api)
    service.list(limit=5)
    service.list(filter="eq(entityName,'investigation')")
    assert api.calls == [
        ("get_workflows", {"start": 0, "limit": 5}),
        (
            "get_workflows",
            {"start": 0, "limit": 20, "filter_": "eq(entityName,'investigation')"},
        ),
    ]
    with pytest.raises(WorkflowOperationError, match="batch_size"):
        service.list_all(batch_size=0)
    assert [d.id for d in service.list_all(batch_size=1)] == ["wf-1"]


def test_get_returns_bound_definition_and_none_on_404() -> None:
    api = FakeWorkflowsAPI()
    service = _service(api)
    definition = service.get(definition_id="wf-1", include_xml_model=True)
    assert definition is not None
    assert definition.id == "wf-1"
    assert definition._workflows_api is api
    assert api.calls == [("get_workflow", {"workflow_id": "wf-1", "include_xml_model": True})]
    assert service.get(definition_id="missing") is None


def test_get_by_name_requires_exact_match() -> None:
    class PrefixAPI(FakeWorkflowsAPI):
        def get_workflows(self, **kwargs: Any) -> Any:
            self.calls.append(("get_workflows", kwargs))
            items = [
                WorkflowRep.from_dict({"id": "wf-2", "name": "investigation_workflow_v2"}),
                self.definition,
            ]
            return type("Collection", (), {"items": items})()

    api = PrefixAPI()
    service = _service(api)
    found = service.get_by_name(name="investigation_workflow")
    assert found is not None and found.id == "wf-1"
    assert api.calls[-1] == (
        "get_workflows",
        {"filter_": "eq(name,'investigation_workflow')", "limit": 20},
    )
    assert service.get_by_name(name="investigation_workflow_v") is None
    with pytest.raises(WorkflowOperationError, match="must not be empty"):
        service.get_by_name(name="")


# ---------------------------------------------------------------------------
# update / delete
# ---------------------------------------------------------------------------


def test_delete_returns_none_and_maps_404() -> None:
    api = FakeWorkflowsAPI()
    service = _service(api)
    assert service.delete(definition_id="wf-1") is None
    assert api.calls == [("delete_workflow", {"workflow_id": "wf-1"})]
    with pytest.raises(WorkflowNotFoundError):
        service.delete(definition_id="missing")


# ---------------------------------------------------------------------------
# revisions
# ---------------------------------------------------------------------------


def test_revisions_filter_string_and_paging() -> None:
    api = FakeWorkflowsAPI()
    service = _service(api)
    revisions = service.revisions(name="investigation_workflow")
    assert [r.id for r in revisions] == ["wf-1", "wf-1-rev2"]
    assert all(r._workflows_api is api for r in revisions)
    assert api.calls[-1] == (
        "get_workflow_revisions",
        {
            "start": 0,
            "limit": 20,
            "sort_by": "workflowVersion:descending",
            "filter_": "eq(name,'investigation_workflow')",
        },
    )

    service.revisions(name="investigation_workflow", filter="eq(enabled,true)")
    assert api.calls[-1][1]["filter_"] == "and(eq(name,'investigation_workflow'),eq(enabled,true))"

    service.revisions()
    assert "filter_" not in api.calls[-1][1]
    assert [r.id for r in service.revisions()] == ["wf-1", "wf-1-rev2", "wf-other"]

    api.calls.clear()
    everything = service.revisions_all(name="investigation_workflow", batch_size=1)
    assert [r.id for r in everything] == ["wf-1", "wf-1-rev2"]
    assert [call[1]["start"] for call in api.calls] == [0, 1, 2]
    with pytest.raises(WorkflowOperationError, match="batch_size"):
        service.revisions_all(batch_size=0)


def test_revision_returns_bound_definition_and_none() -> None:
    api = FakeWorkflowsAPI()
    service = _service(api)
    revision = service.revision(revision_id="wf-1-rev2")
    assert revision is not None
    assert revision.workflow_version == 2
    assert revision._workflows_api is api
    assert api.calls == [
        ("get_workflow_revision", {"workflow_id": "wf-1-rev2", "include_xml_model": False})
    ]
    assert service.revision(revision_id="missing") is None


# ---------------------------------------------------------------------------
# starting processes
# ---------------------------------------------------------------------------


def test_bound_definition_starts_by_id_with_entity_validation() -> None:
    api = FakeWorkflowsAPI()
    definition = _service(api).get(definition_id="wf-1")
    assert definition is not None
    instance = definition.start(document_id="inv-1", variables={"WF_OWNER": "analyst"})
    assert instance.id == "process-3"
    assert instance.workflow_name == "investigation_workflow"
    start_call = api.calls[-1]
    assert start_call[0] == "start_workflow_process"
    assert start_call[1]["workflow_id"] == "wf-1"
    context = start_call[1]["body"][0]
    assert context.entity_instance_id == "inv-1"
    assert context.additional_properties["entityTypeName"] == "investigation"
    assert context.variables.to_dict() == {"WF_OWNER": "analyst"}

    with pytest.raises(WorkflowOperationError, match="targets 'investigation', not 'person'"):
        definition.start(document_ref=("person", "person-1"))
    with pytest.raises(WorkflowOperationError, match="not both"):
        definition.start(document_ref=("investigation", "inv-1"), document_id="inv-1")
    with pytest.raises(WorkflowOperationError, match="either body or"):
        definition.start(document_id="inv-1", body={"documentId": "inv-1"})
    with pytest.raises(WorkflowOperationError, match="requires document_ref"):
        definition.start()

    api.calls.clear()
    definition.start(body={"entityTypeName": "investigation", "documentId": "inv-9"})
    assert api.calls == [
        ("start_workflow_process", {"workflow_id": "wf-1", "body": api.calls[0][1]["body"]})
    ]


def test_definition_refresh_reloads_and_raises_when_gone() -> None:
    api = FakeWorkflowsAPI()
    definition = _service(api).get(definition_id="wf-1")
    assert definition is not None
    api.calls.clear()
    assert definition.refresh() is definition
    assert api.calls == [("get_workflow", {"workflow_id": "wf-1", "include_xml_model": False})]

    api.definition_detail = WorkflowError2(http_status_code=404, version=2, message="gone")
    with pytest.raises(WorkflowNotFoundError, match="was not found"):
        definition.refresh()


def test_workflows_service_start_by_definition_id_and_selector_validation() -> None:
    api = FakeWorkflowsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))
    instance = service.start(definition_id="wf-1", document_id="inv-1")
    assert instance.id == "process-3"
    assert [op for op, _ in api.calls] == ["get_workflow", "start_workflow_process"]

    with pytest.raises(WorkflowOperationError, match="exactly one of workflow_name"):
        service.start(document_id="inv-1")
    with pytest.raises(WorkflowOperationError, match="exactly one of workflow_name"):
        service.start(workflow_name="investigation_workflow", definition_id="wf-1")
    with pytest.raises(WorkflowNotFoundError, match="was not found"):
        service.start(definition_id="missing", document_id="inv-1")
    with pytest.raises(WorkflowNotFoundError, match="was not found"):
        service.start(workflow_name="missing_workflow", document_id="inv-1")

    api.calls.clear()
    service.start(workflow_name="investigation_workflow", document_id="inv-1")
    assert [op for op, _ in api.calls] == ["get_workflows", "start_workflow_process_by_name"]

    api.calls.clear()
    service.start(definition_id="wf-1", body={"documentId": "inv-1"})
    assert [op for op, _ in api.calls] == ["start_workflow_process"]


def test_definitions_are_mounted_on_runtime_and_admin_services() -> None:
    api = FakeWorkflowsAPI()
    runtime = WorkflowsService(workflows_api=cast(Any, api))
    assert isinstance(runtime.definitions, WorkflowDefinitionsService)
    domain = ConfigDomain(
        datahub_api=SimpleNamespace(),
        sand_api=SimpleNamespace(),
        alerts_api=SimpleNamespace(),
        workflows_api=api,
    )
    assert isinstance(domain.workflows, WorkflowDefinitionsService)
    assert domain.workflows.list()[0].id == "wf-1"

    config = SVIConfig(
        base_url="https://viya.example.test",
        sync_httpx_args={"transport": httpx2.MockTransport(lambda r: httpx2.Response(200))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda r: httpx2.Response(200))},
    )
    with SVIClient(config=config, auth=StaticTokenProvider("token")) as client:
        assert isinstance(client.workflows.definitions, WorkflowDefinitionsService)
        assert isinstance(client.admin.workflows, WorkflowDefinitionsService)


# ---------------------------------------------------------------------------
# async twins
# ---------------------------------------------------------------------------


def test_async_list_get_and_get_by_name() -> None:
    api = AsyncDefinitionsAPI()
    service = _service(api)

    async def scenario() -> None:
        listed = await service.list_async(filter="eq(enabled,true)")
        assert listed[0]._workflows_api is api
        assert api.calls[-1][1]["filter_"] == "eq(enabled,true)"
        assert [d.id for d in await service.list_all_async(batch_size=1)] == ["wf-1"]
        with pytest.raises(WorkflowOperationError, match="batch_size"):
            await service.list_all_async(batch_size=0)
        fetched = await service.get_async(definition_id="wf-1")
        assert fetched is not None and fetched.id == "wf-1"
        assert await service.get_async(definition_id="missing") is None
        by_name = await service.get_by_name_async(name="investigation_workflow")
        assert by_name is not None and by_name.id == "wf-1"
        assert await service.get_by_name_async(name="nope") is None
        with pytest.raises(WorkflowOperationError, match="must not be empty"):
            await service.get_by_name_async(name="")

    asyncio.run(scenario())


def test_async_delete_and_revisions() -> None:
    api = AsyncDefinitionsAPI()
    service = _service(api)

    async def scenario() -> None:
        assert await service.delete_async(definition_id="wf-1") is None
        with pytest.raises(WorkflowNotFoundError):
            await service.delete_async(definition_id="missing")

        revisions = await service.revisions_async(name="investigation_workflow", filter="eq(a,1)")
        assert [r.id for r in revisions] == ["wf-1", "wf-1-rev2"]
        assert api.calls[-1][1]["filter_"] == "and(eq(name,'investigation_workflow'),eq(a,1))"
        everything = await service.revisions_all_async(name="investigation_workflow", batch_size=1)
        assert [r.id for r in everything] == ["wf-1", "wf-1-rev2"]
        with pytest.raises(WorkflowOperationError, match="batch_size"):
            await service.revisions_all_async(batch_size=0)
        revision = await service.revision_async(revision_id="wf-1-rev2")
        assert revision is not None and revision.workflow_version == 2
        assert await service.revision_async(revision_id="missing") is None

    asyncio.run(scenario())


def test_async_definition_start_refresh_and_service_start() -> None:
    api = AsyncDefinitionsAPI()
    service = WorkflowsService(workflows_api=cast(Any, api))

    async def scenario() -> None:
        definition = await service.definitions.get_async(definition_id="wf-1")
        assert definition is not None
        instance = await definition.start_async(document_ref=("investigation", "inv-1"))
        assert instance.id == "process-3"
        assert api.calls[-1][0] == "start_workflow_process"
        with pytest.raises(WorkflowOperationError, match="targets 'investigation'"):
            await definition.start_async(document_ref=WorkflowDocumentRef("person", "p-1"))
        with pytest.raises(WorkflowOperationError, match="either body or"):
            await definition.start_async(document_id="inv-1", body={})
        assert await definition.refresh_async() is definition
        unbound = WorkflowDefinition(api.definition)
        with pytest.raises(WorkflowOperationError, match="not bound"):
            await unbound.start_async(document_id="inv-1")
        with pytest.raises(WorkflowOperationError, match="not bound"):
            await unbound.refresh_async()

        started = await service.start_async(definition_id="wf-1", document_id="inv-1")
        assert started.id == "process-3"
        by_name = await service.start_async(
            workflow_name="investigation_workflow", document_id="inv-1"
        )
        assert by_name.id == "process-1"
        assert api.calls[-1][0] == "start_workflow_process_by_name"
        with pytest.raises(WorkflowOperationError, match="exactly one of workflow_name"):
            await service.start_async(document_id="inv-1")
        with pytest.raises(WorkflowNotFoundError):
            await service.start_async(definition_id="missing", document_id="inv-1")
        with pytest.raises(WorkflowNotFoundError):
            await service.start_async(workflow_name="missing", document_id="inv-1")

        api.definition_detail = WorkflowError2(http_status_code=404, version=2, message="gone")
        with pytest.raises(WorkflowNotFoundError):
            await definition.refresh_async()

    asyncio.run(scenario())

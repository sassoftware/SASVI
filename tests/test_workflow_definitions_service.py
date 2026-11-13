# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for ``client.workflows.definitions`` and bound ``WorkflowDefinition``."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig, WorkflowDefinitionUpdate, WorkflowVariableDefinition
from sasvi._generated.workflows.models.error_2 import Error2 as WorkflowError2
from sasvi._generated.workflows.models.workflow_rep import WorkflowRep
from sasvi._generated.workflows.types import UNSET
from sasvi.admin._implementation import ConfigDomain
from sasvi.auth import StaticTokenProvider
from sasvi.errors import WorkflowNotFoundError, WorkflowOperationError, WorkflowStateError
from sasvi.workflows import (
    WorkflowDefinition,
    WorkflowDefinitionsService,
    WorkflowDocumentRef,
    WorkflowsService,
)
from sasvi.workflows.service import _apply_definition_update, _epoch_millis, _http_date

from .test_capabilities import FakeWorkflowsAPI

LAST_UPDATED_MS = int(datetime(2026, 3, 1, 10, 0, tzinfo=timezone.utc).timestamp() * 1000)


class AsyncDefinitionsAPI(FakeWorkflowsAPI):
    """Adds the ``*_async`` twins so the async service paths hit the same fake."""

    async def get_workflows_async(self, **kwargs: Any) -> Any:
        return self.get_workflows(**kwargs)

    async def get_workflow_async(self, **kwargs: Any) -> Any:
        return self.get_workflow(**kwargs)

    async def update_workflow_async(self, **kwargs: Any) -> Any:
        return self.update_workflow(**kwargs)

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


def test_variable_definition_dict_shapes_and_validation() -> None:
    variable = WorkflowVariableDefinition(
        name="WF_OWNER", type="USER_GROUP", label="Owner", default_value="analyst"
    )
    assert variable.to_dict() == {
        "name": "WF_OWNER",
        "type": "USER_GROUP",
        "label": "Owner",
        "default_value": "analyst",
        "id": None,
        "is_entity": False,
    }
    assert variable.raw_dict() == {
        "name": "WF_OWNER",
        "type": "USER_GROUP",
        "isEntity": False,
        "label": "Owner",
        "defaultValue": "analyst",
    }
    with pytest.raises(WorkflowOperationError, match="name must not be empty"):
        WorkflowVariableDefinition(name=" ", type="STRING")
    with pytest.raises(WorkflowOperationError, match="type must not be empty"):
        WorkflowVariableDefinition(name="X", type="")


def test_definition_update_is_empty_and_raw_dict() -> None:
    assert WorkflowDefinitionUpdate().is_empty()
    changes = WorkflowDefinitionUpdate(
        label="Renamed",
        enabled=False,
        variables=[WorkflowVariableDefinition(name="WF_NOTE", type="STRING")],
    )
    assert not changes.is_empty()
    assert changes.raw_dict() == {
        "label": "Renamed",
        "enabled": False,
        "userDefinedProcessVariables": [
            {"name": "WF_NOTE", "type": "STRING", "isEntity": False},
        ],
    }
    assert changes.to_dict()["variables"] == [
        {
            "name": "WF_NOTE",
            "type": "STRING",
            "label": None,
            "default_value": None,
            "id": None,
            "is_entity": False,
        }
    ]
    assert changes.to_dict()["description"] is None


def test_apply_definition_update_sends_only_the_spec_update_shape() -> None:
    """PUT /workflows/{id} rejects name, entity and audit fields even unchanged.

    Live-verified 2026-09-13: ``name``/``entityName``/``entityId``/``entityLabel``/
    ``workflowVersion`` answer 400 84033, the audit fields 400 84047, and an
    unchanged ``graphicalModel`` mints a new version. The body is therefore the
    spec's ``updateWorkflowRequest`` shape plus the requested changes only.
    """
    current = FakeWorkflowsAPI().definition_detail
    merged = _apply_definition_update(current, WorkflowDefinitionUpdate(label="Renamed"))
    assert isinstance(merged, WorkflowRep)
    assert merged.label == "Renamed"
    assert merged.id == current.id
    assert merged.entity_name is UNSET
    assert merged.name is UNSET
    assert merged.workflow_version is UNSET
    assert merged.links is UNSET
    assert merged.resource_strings is UNSET
    assert merged.graphical_model is UNSET
    sent = merged.to_dict()
    assert "lastUpdatedAt" not in sent
    assert set(sent) <= {"id", "label", "description", "solutionName", "enabled", "useForAutoStart"}

    with_model = _apply_definition_update(
        current, WorkflowDefinitionUpdate(graphical_model="{}", enabled=False)
    )
    assert with_model.to_dict()["graphicalModel"] == "{}"
    assert with_model.to_dict()["enabled"] is False


LAST_UPDATED_HTTP_DATE = "Sun, 01 Mar 2026 10:00:00 GMT"


def test_http_date_floors_to_the_second_and_passes_http_dates_through() -> None:
    """The service wants an RFC 7231 date, not the spec's epoch millis (live 2026-09-13)."""
    assert _http_date(LAST_UPDATED_MS) == LAST_UPDATED_HTTP_DATE
    assert _http_date(LAST_UPDATED_MS + 754) == LAST_UPDATED_HTTP_DATE  # floored
    assert _http_date("2026-03-01T10:00:00.754Z") == LAST_UPDATED_HTTP_DATE
    assert _http_date(datetime(2026, 3, 1, 10, 0, 0, 999000, tzinfo=timezone.utc)) == (
        LAST_UPDATED_HTTP_DATE
    )
    assert _http_date(LAST_UPDATED_HTTP_DATE) == LAST_UPDATED_HTTP_DATE
    assert _http_date(None) is None


def test_http_date_accepts_rfc2822_offsets_and_epoch_seconds() -> None:
    # RFC 2822 dates with a numeric offset are normalized to GMT.
    assert _http_date("Sun, 01 Mar 2026 12:00:00 +0200") == LAST_UPDATED_HTTP_DATE
    assert _http_date("Sun, 1 Mar 2026 10:00:00 -0000") == LAST_UPDATED_HTTP_DATE
    assert _http_date("2026-03-01T12:00:00+02:00") == LAST_UPDATED_HTTP_DATE
    # Below 10**11 a number is epoch seconds, at or above it milliseconds.
    assert _http_date(LAST_UPDATED_MS // 1000) == LAST_UPDATED_HTTP_DATE
    assert _http_date(str(LAST_UPDATED_MS // 1000)) == LAST_UPDATED_HTTP_DATE
    assert _http_date(10**11 - 1) == _http_date((10**11 - 1) * 1000)
    assert _http_date(10**11) == "Sat, 03 Mar 1973 09:46:40 GMT"


@pytest.mark.parametrize("bad", ["not-a-date", "", "   ", "Mon, 99 Foo 2026", True, object()])
def test_http_date_refuses_unreadable_values_instead_of_dropping_them(bad: object) -> None:
    # Returning None here made update() derive a fresh precondition and
    # silently overwrite the concurrent edit the caller's timestamp guarded.
    with pytest.raises(WorkflowOperationError, match="if_unmodified_since"):
        _http_date(bad)


def test_update_with_unreadable_precondition_sends_nothing() -> None:
    api = FakeWorkflowsAPI()
    with pytest.raises(WorkflowOperationError, match="no request was sent"):
        _service(api).update(
            definition_id="wf-1",
            changes=WorkflowDefinitionUpdate(enabled=False),
            if_unmodified_since="last tuesday",
        )
    assert api.calls == []


def test_epoch_millis_accepts_the_shapes_last_updated_at_arrives_in() -> None:
    aware = datetime(2026, 3, 1, 10, 0, tzinfo=timezone.utc)
    assert _epoch_millis(aware) == LAST_UPDATED_MS
    assert _epoch_millis(datetime(2026, 3, 1, 10, 0)) == LAST_UPDATED_MS
    assert _epoch_millis("2026-03-01T10:00:00Z") == LAST_UPDATED_MS
    assert _epoch_millis(str(LAST_UPDATED_MS)) == LAST_UPDATED_MS
    assert _epoch_millis(LAST_UPDATED_MS) == LAST_UPDATED_MS
    assert _epoch_millis(float(LAST_UPDATED_MS)) == LAST_UPDATED_MS
    assert _epoch_millis(None) is None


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


def test_update_merges_changes_and_derives_if_unmodified_since() -> None:
    api = FakeWorkflowsAPI()
    updated = _service(api).update(
        definition_id="wf-1", changes=WorkflowDefinitionUpdate(label="Renamed")
    )
    assert updated.label == "Renamed"
    assert updated.workflow_version == 4
    assert updated._workflows_api is api
    ops = [op for op, _ in api.calls]
    assert ops == ["get_workflow", "update_workflow"]
    put_kwargs = api.calls[1][1]
    sent = put_kwargs["body"]
    assert isinstance(sent, WorkflowRep)
    assert sent.id == "wf-1"
    assert sent.entity_name is UNSET
    assert sent.label == "Renamed"
    assert sent.links is UNSET
    assert sent.resource_strings is UNSET
    # The precondition is derived from the fetched lastUpdatedAt so a
    # concurrent edit fails with 412 instead of being overwritten. It goes out
    # as an HTTP-date because the service rejects the spec's integer form.
    assert put_kwargs["if_unmodified_since"] == LAST_UPDATED_HTTP_DATE


def test_update_explicit_precondition_wins_and_body_skips_the_fetch() -> None:
    api = FakeWorkflowsAPI()
    service = _service(api)
    service.update(
        definition_id="wf-1",
        changes=WorkflowDefinitionUpdate(enabled=False),
        if_unmodified_since=1234,
    )
    # The explicit value wins and is rendered as an HTTP-date. A
    # number below 10**11 is epoch seconds, so 1234 is 00:20:34, not 1.234 s.
    assert api.calls[-1][1]["if_unmodified_since"] == "Thu, 01 Jan 1970 00:20:34 GMT"

    api.calls.clear()
    service.update(definition_id="wf-1", body={"id": "wf-1", "name": "investigation_workflow"})
    assert [op for op, _ in api.calls] == ["update_workflow"]
    assert api.calls[0][1]["if_unmodified_since"] is UNSET
    assert isinstance(api.calls[0][1]["body"], WorkflowRep)

    api.calls.clear()
    service.update(
        definition_id="wf-1",
        body=api.definition_detail,
        if_unmodified_since="Thu, 01 Jan 1970 00:00:07 GMT",
    )
    assert api.calls[0][1]["body"] is api.definition_detail
    assert api.calls[0][1]["if_unmodified_since"] == "Thu, 01 Jan 1970 00:00:07 GMT"


def test_update_rejects_conflicting_or_empty_inputs_and_maps_errors() -> None:
    service = _service()
    with pytest.raises(WorkflowOperationError, match="exactly one"):
        service.update(definition_id="wf-1")
    with pytest.raises(WorkflowOperationError, match="exactly one"):
        service.update(definition_id="wf-1", changes=WorkflowDefinitionUpdate(label="x"), body={})
    with pytest.raises(WorkflowOperationError, match="no changes"):
        service.update(definition_id="wf-1", changes=WorkflowDefinitionUpdate())
    with pytest.raises(WorkflowOperationError, match="WorkflowRep or a dict"):
        service.update(definition_id="wf-1", body="<xml/>")
    with pytest.raises(WorkflowNotFoundError):
        service.update(definition_id="missing", changes=WorkflowDefinitionUpdate(label="x"))
    with pytest.raises(WorkflowNotFoundError):
        service.update(definition_id="missing", body={"id": "missing"})

    class StaleAPI(FakeWorkflowsAPI):
        def update_workflow(self, **kwargs: Any) -> Any:
            self.calls.append(("update_workflow", kwargs))
            return WorkflowError2(http_status_code=412, version=2, message="stale")

    with pytest.raises(WorkflowStateError, match="stale"):
        _service(StaleAPI()).update(
            definition_id="wf-1", changes=WorkflowDefinitionUpdate(label="x")
        )

    class NoPreconditionAPI(FakeWorkflowsAPI):
        def update_workflow(self, **kwargs: Any) -> Any:
            self.calls.append(("update_workflow", kwargs))
            return WorkflowError2(http_status_code=428, version=2, message="precondition")

    with pytest.raises(WorkflowOperationError, match="precondition") as excinfo:
        _service(NoPreconditionAPI()).update(definition_id="wf-1", body={"id": "wf-1"})
    assert not isinstance(excinfo.value, WorkflowStateError)


def test_update_sends_if_unmodified_since_header_on_the_wire() -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            return httpx2.Response(
                200,
                json={
                    "id": "wf-1",
                    "name": "investigation_workflow",
                    "entityName": "investigation",
                    "lastUpdatedAt": "2026-03-01T10:00:00Z",
                    "links": [{"rel": "self", "href": "/x"}],
                },
            )
        seen["method"] = request.method
        seen["path"] = request.url.path
        seen["header"] = request.headers.get("If-Unmodified-Since")
        seen["body"] = request.content
        return httpx2.Response(
            200, json={"id": "wf-1", "name": "investigation_workflow", "label": "Renamed"}
        )

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    with SVIClient(config=config, auth=StaticTokenProvider("token")) as client:
        updated = client.workflows.definitions.update(
            definition_id="wf-1", changes=WorkflowDefinitionUpdate(label="Renamed")
        )
    assert updated.label == "Renamed"
    assert seen["method"] == "PUT"
    assert seen["path"].endswith("/workflows/wf-1")
    # The derived precondition reaches the wire as epoch milliseconds.
    assert seen["header"] == LAST_UPDATED_HTTP_DATE
    assert b'"links"' not in seen["body"]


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


def test_async_update_delete_and_revisions() -> None:
    api = AsyncDefinitionsAPI()
    service = _service(api)

    async def scenario() -> None:
        updated = await service.update_async(
            definition_id="wf-1", changes=WorkflowDefinitionUpdate(label="Renamed")
        )
        assert updated.label == "Renamed"
        assert api.calls[-1][1]["if_unmodified_since"] == LAST_UPDATED_HTTP_DATE
        await service.update_async(
            definition_id="wf-1",
            changes=WorkflowDefinitionUpdate(label="x"),
            if_unmodified_since=99,
        )
        # 99 is epoch seconds.
        assert api.calls[-1][1]["if_unmodified_since"] == "Thu, 01 Jan 1970 00:01:39 GMT"
        with pytest.raises(WorkflowOperationError, match="if_unmodified_since"):
            await service.update_async(
                definition_id="wf-1",
                changes=WorkflowDefinitionUpdate(label="x"),
                if_unmodified_since="yesterday-ish",
            )
        await service.update_async(definition_id="wf-1", body={"id": "wf-1"})
        assert api.calls[-1][1]["if_unmodified_since"] is UNSET
        with pytest.raises(WorkflowOperationError, match="exactly one"):
            await service.update_async(definition_id="wf-1")
        with pytest.raises(WorkflowNotFoundError):
            await service.update_async(
                definition_id="missing", changes=WorkflowDefinitionUpdate(label="x")
            )
        with pytest.raises(WorkflowNotFoundError):
            await service.update_async(definition_id="missing", body={"id": "missing"})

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

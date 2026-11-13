# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for ``client.admin.indexing`` (search index jobs and SAND indices)."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, cast

import httpx2
import pytest

from sasvi import IndexingJob, IndexingRequest, SVIClient, SVIConfig
from sasvi._generated.datahub.models.job import Job
from sasvi._generated.sand.models.error_2 import Error2 as SandError2
from sasvi._generated.sand.models.index import Index
from sasvi._generated.sand.models.index_format_upgrade_response import IndexFormatUpgradeResponse
from sasvi._generated.sand.models.operation_request import OperationRequest
from sasvi._generated.sand.models.operation_response import OperationResponse
from sasvi.admin import (
    ConfigDomain,
    IndexFormatVersion,
    IndexingService,
    IndexingTaskStatus,
    IndexOperationResult,
    RelationshipIndexTarget,
    SearchIndex,
    TypeIndexStatus,
)
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminNotFoundError, AdminOperationError
from tests import shared_loop

SINCE = datetime(2023, 8, 8, 10, 33, 54, 614000, tzinfo=timezone.utc)

# The three examples published on POST /admin/asyncJobs in the datahub spec,
# plus the job/task ``name`` the SDK always sends (the generated Task model
# requires it).
FULL_EXAMPLE: dict[str, Any] = {
    "version": 1,
    "name": "Data indexing",
    "parameters": {"type": "SEARCH_INDEX_LOADER"},
}
EXAMPLE_TASKS: list[dict[str, Any]] = [
    {
        "version": 1,
        "name": "LOAD_DOCUMENT:entity",
        "parameters": {"type": "LOAD_DOCUMENT", "name": "entity"},
    },
    {
        "version": 1,
        "name": "LOAD_LINK:relationship",
        "parameters": {
            "type": "LOAD_LINK",
            "name": "relationship",
            "fromObjectName": "from_entity",
        },
    },
    {
        "version": 1,
        "name": "LOAD_TRANSACTION:transaction",
        "parameters": {"type": "LOAD_TRANSACTION", "name": "transaction"},
    },
]
INCREMENTAL_EXAMPLE: dict[str, Any] = {
    "version": 1,
    "name": "Data indexing",
    "parameters": {
        "type": "SEARCH_INDEX_LOADER",
        "filters": [{"type": "incrementalLoad", "startTime": "2023-08-08T10:33:54.614Z"}],
    },
    "tasks": EXAMPLE_TASKS,
}
SCOPED_EXAMPLE: dict[str, Any] = {
    "version": 1,
    "name": "Data indexing",
    "parameters": {"type": "SEARCH_INDEX_LOADER", "indexAssociatedObjects": False},
    "tasks": EXAMPLE_TASKS,
}


class FakeDatahubAPI:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def _submit(self, name: str, kwargs: dict[str, Any]) -> Job:
        self.calls.append((name, kwargs))
        job = kwargs["body"]
        assert isinstance(job, Job)
        echo = {
            **job.to_dict(),
            "id": "job-1",
            "status": "pending",
            "startedBy": "admin",
            "startedAt": "2026-09-12T10:00:00Z",
        }
        return Job.from_dict(echo)

    def create_async_job(self, **kwargs: Any) -> Job:
        return self._submit("create_async_job", kwargs)

    async def create_async_job_async(self, **kwargs: Any) -> Job:
        return self._submit("create_async_job_async", kwargs)


def _generated_sand_client(handler: Any, *, raise_on_unexpected_status: bool = True) -> Any:
    """A real generated SAND client on the hardened transport, answered by ``handler``.

    The index writes go through the generated bindings, so the per-call
    timeout and the status handling are only exercised on the real client.
    """
    from sasvi._generated.sand.client import Client
    from sasvi._runtime import build_generated_client

    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url="https://example.test",
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
        raise_on_unexpected_status=raise_on_unexpected_status,
    )
    return build_generated_client(
        Client,
        config=config,
        service_name="sand",
        default_path="/svi-sand",
        token_provider=StaticTokenProvider("token"),
    )


class FakeSandAPI:
    def __init__(self, *, index_count: int = 2, raise_on_unexpected_status: bool = True) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.index_count = index_count
        # The index writes run through the generated bindings on the real
        # client, so they are recorded as wire requests, not facade calls.
        self.requests: list[httpx2.Request] = []
        self._client = _generated_sand_client(
            self._handle_operation, raise_on_unexpected_status=raise_on_unexpected_status
        )

    def _handle_operation(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        assert request.method == "POST"
        if request.url.path == "/svi-sand/admin/indices":
            return self._handle_create_indices(request)
        if request.url.path.startswith("/svi-sand/admin/indices/"):
            return self._handle_create_index(request)
        assert request.url.path == "/svi-sand/admin/operations"
        payload = json.loads(request.content)
        if payload.get("parameters", {}).get("type") == "missing":
            return httpx2.Response(
                404, json={"message": "No object type was found", "httpStatusCode": 404}
            )
        if payload.get("parameters", {}).get("type") == "broken":
            return httpx2.Response(500, text="<html>boom</html>")
        # Live-verified shape: the server echoes the operation only (never the
        # parameters) and, without a type, keys ``results`` by type.
        response: dict[str, Any] = {"operation": payload["operation"]}
        if payload["operation"] == "refreshConfiguration":
            if payload.get("parameters", {}).get("type"):
                response["results"] = {"refreshRequired": False, "reindexRequired": True}
            else:
                response["results"] = {
                    "person": {"refreshRequired": False, "reindexRequired": True},
                    "case": {"refreshRequired": False, "reindexRequired": False},
                }
        return httpx2.Response(200, json=response)

    def _handle_create_indices(self, request: httpx2.Request) -> httpx2.Response:
        # ensure_indices goes through httpx2 too (per-call timeout, 2026-09-13).
        limit = int(request.url.params["limit"])
        count = min(self.index_count, limit)
        items = [{"version": 1, "type": f"type{i}", "name": f"type{i}_v2"} for i in range(count)]
        return httpx2.Response(200, json={"items": items, "count": count})

    def _handle_create_index(self, request: httpx2.Request) -> httpx2.Response:
        type_name = request.url.path.rsplit("/", 1)[1]
        if type_name == "missing":
            return httpx2.Response(404, json={"message": "No such type", "httpStatusCode": 404})
        if type_name == "broken":
            return httpx2.Response(500, text="<html>boom</html>")
        return httpx2.Response(201, json={"version": 1, "type": type_name, "name": "person_v3"})

    def _index(self, name: str, kwargs: dict[str, Any]) -> Index | SandError2:
        self.calls.append((name, kwargs))
        if kwargs["type_"] == "missing":
            return SandError2(http_status_code=404, message="No such type")
        return Index.from_dict({"version": 1, "type": kwargs["type_"], "name": "person_v3"})

    def get_index_name(self, **kwargs: Any) -> Index | SandError2:
        return self._index("get_index_name", kwargs)

    async def get_index_name_async(self, **kwargs: Any) -> Index | SandError2:
        return self._index("get_index_name_async", kwargs)

    def _operation(self, name: str, kwargs: dict[str, Any]) -> OperationResponse:
        self.calls.append((name, kwargs))
        body = kwargs["body"]
        assert isinstance(body, OperationRequest)
        payload = body.to_dict()
        if payload["operation"] == "refreshConfiguration":
            payload["results"] = {"version": 1, "refreshRequired": False, "reindexRequired": True}
        return OperationResponse.from_dict(payload)

    def admin_operation(self, **kwargs: Any) -> OperationResponse:
        return self._operation("admin_operation", kwargs)

    async def admin_operation_async(self, **kwargs: Any) -> OperationResponse:
        return self._operation("admin_operation_async", kwargs)

    def _format_version(self, name: str) -> IndexFormatUpgradeResponse:
        self.calls.append((name, {}))
        return IndexFormatUpgradeResponse.from_dict({
            "indexFormatVersion": 7,
            "upgradeRequired": False,
        })

    def get_index_format_version(self) -> IndexFormatUpgradeResponse:
        return self._format_version("get_index_format_version")

    async def get_index_format_version_async(self) -> IndexFormatUpgradeResponse:
        return self._format_version("get_index_format_version_async")


def _service(*, index_count: int = 2) -> tuple[IndexingService, FakeDatahubAPI, FakeSandAPI]:
    datahub = FakeDatahubAPI()
    sand = FakeSandAPI(index_count=index_count)
    return IndexingService(datahub_api=datahub, sand_api=sand), datahub, sand


# --- IndexingRequest ----------------------------------------------------------


def test_full_request_matches_spec_example() -> None:
    request = IndexingRequest.full()
    assert request.to_payload() == FULL_EXAMPLE
    assert request.raw_dict() == FULL_EXAMPLE
    assert request.tasks() == []
    assert request.targets_count == 0
    assert request.to_dict()["mode"] == "full"


def test_incremental_request_matches_spec_example() -> None:
    request = IndexingRequest.incremental(
        since=SINCE,
        entities=["entity"],
        relationships=[("relationship", "from_entity")],
        transactions=["transaction"],
    )
    assert request.to_payload() == INCREMENTAL_EXAMPLE
    assert request.relationships == (RelationshipIndexTarget("relationship", "from_entity"),)
    assert request.targets_count == 3
    snapshot = request.to_dict()
    assert snapshot["since"] == "2023-08-08T10:33:54.614Z"
    assert snapshot["relationships"] == [{"name": "relationship", "from_entity": "from_entity"}]
    assert json.loads(json.dumps(snapshot)) == snapshot


def test_scoped_request_without_associated_objects_matches_spec_example() -> None:
    request = IndexingRequest.scoped(
        entities=["entity"],
        relationships=[RelationshipIndexTarget(name="relationship", from_entity="from_entity")],
        transactions=["transaction"],
        index_associated_objects=False,
    )
    assert request.to_payload() == SCOPED_EXAMPLE
    # The server default (true) is not spelled out, matching the spec examples.
    assert "indexAssociatedObjects" not in cast(
        dict[str, Any], IndexingRequest.scoped(entities=["entity"]).to_payload()["parameters"]
    )


def test_request_serializes_optional_fields_and_normalizes_whitespace() -> None:
    request = IndexingRequest.scoped(
        entities=[" person "],
        name=" Nightly ",
        description="desc",
        tags=["ops", "nightly"],
    )
    payload = request.to_payload()
    assert payload["name"] == "Nightly"
    assert payload["description"] == "desc"
    assert payload["tags"] == ["ops", "nightly"]
    assert request.entities == ("person",)
    assert request.to_dict()["tags"] == ["ops", "nightly"]


def test_request_rejects_naive_since() -> None:
    """A naive datetime would shift the incremental window by the local offset."""
    with pytest.raises(AdminOperationError, match="UTC offset") as excinfo:
        IndexingRequest.incremental(since=datetime(2023, 8, 8, 10, 33, 54))
    assert excinfo.value.remediation is not None
    assert "timezone.utc" in excinfo.value.remediation


@pytest.mark.parametrize(
    ("factory", "message"),
    [
        (lambda: IndexingRequest(mode="incremental"), "needs since="),
        (lambda: IndexingRequest(mode="full", since=SINCE), "only applies to incremental"),
        (lambda: IndexingRequest.scoped(), "at least one entity"),
        (lambda: IndexingRequest.scoped(entities=["  "]), "entity name must be a non-empty"),
        (
            lambda: IndexingRequest.scoped(relationships=[("rel", "")]),
            "relationship from_entity must be",
        ),
        (lambda: IndexingRequest.scoped(transactions=[""]), "transaction name must be"),
        (lambda: IndexingRequest.full(name=""), "job name must be"),
        (
            lambda: IndexingRequest(mode="full", index_associated_objects=False),
            "does not apply to a full",
        ),
        (lambda: IndexingRequest(mode="bogus"), "Unknown indexing mode"),  # type: ignore[arg-type]
        (lambda: IndexingRequest(mode="incremental", since="2023"), "must be a datetime"),  # type: ignore[arg-type]
    ],
)
def test_request_validation_errors(factory: Any, message: str) -> None:
    with pytest.raises(AdminOperationError, match=message):
        factory()


def test_relationship_target_coerce_accepts_tuples_targets_and_mappings() -> None:
    target = RelationshipIndexTarget("knows", "person")
    assert RelationshipIndexTarget.coerce(target) is target
    assert RelationshipIndexTarget.coerce(("knows", "person")) == target
    assert RelationshipIndexTarget.coerce({"name": "knows", "from_entity": "person"}) == target
    assert target.to_dict() == {"name": "knows", "from_entity": "person"}
    with pytest.raises(AdminOperationError, match="Expected RelationshipIndexTarget"):
        RelationshipIndexTarget.coerce("knows")  # type: ignore[arg-type]
    with pytest.raises(AdminOperationError, match="relationship name must be"):
        RelationshipIndexTarget.coerce(("", "person"))


# --- start -------------------------------------------------------------------


def _assert_submitted_job(job: IndexingJob, request: IndexingRequest | None) -> None:
    assert job.id == "job-1"
    assert job.status == "pending"
    assert job.name == "Data indexing"
    assert job.started_by == "admin"
    assert job.started_at == datetime(2026, 9, 12, 10, 0, tzinfo=timezone.utc)
    assert job.ended_at is None
    assert job.request is request
    assert not hasattr(job, "refresh")
    snapshot = job.to_dict()
    assert snapshot["started_at"] == "2026-09-12T10:00:00Z"
    assert json.loads(json.dumps(snapshot)) == snapshot


def test_start_full_submits_job_and_wraps_response() -> None:
    service, datahub, _sand = _service()

    job = service.start_full()

    (call,) = datahub.calls
    assert call[0] == "create_async_job"
    assert isinstance(call[1]["body"], Job)
    assert call[1]["new"] == "true"
    assert call[1]["body"].to_dict() == FULL_EXAMPLE
    _assert_submitted_job(job, job.request)
    assert job.request is not None and job.request.mode == "full"
    assert job.tasks == []
    assert "tasks=0" in repr(job)


def test_start_full_async_submits_job() -> None:
    service, datahub, _sand = _service()

    job = asyncio.run(service.start_full_async(name="Nightly", tags=["ops"]))

    (call,) = datahub.calls
    assert call[0] == "create_async_job_async"
    assert call[1]["new"] == "true"
    assert call[1]["body"].to_dict()["tags"] == ["ops"]
    assert job.name == "Nightly"


def test_start_incremental_and_start_for_build_tasks() -> None:
    service, datahub, _sand = _service()

    incremental = service.start_incremental(
        since=SINCE,
        entities=["entity"],
        relationships=[("relationship", "from_entity")],
        transactions=["transaction"],
    )
    scoped = service.start_for(
        entities=["entity"],
        relationships=[("relationship", "from_entity")],
        transactions=["transaction"],
        index_associated_objects=False,
    )
    asyncio.run(service.start_incremental_async(since=SINCE, entities=["entity"]))
    asyncio.run(service.start_for_async(entities=["entity"]))

    assert datahub.calls[0][1]["body"].to_dict() == INCREMENTAL_EXAMPLE
    assert datahub.calls[1][1]["body"].to_dict() == SCOPED_EXAMPLE
    assert [name for name, _ in datahub.calls[2:]] == [
        "create_async_job_async",
        "create_async_job_async",
    ]
    assert [task.task_type for task in incremental.tasks] == [
        "LOAD_DOCUMENT",
        "LOAD_LINK",
        "LOAD_TRANSACTION",
    ]
    assert incremental.tasks[1] == IndexingTaskStatus(
        name="LOAD_LINK:relationship",
        task_type="LOAD_LINK",
        object_name="relationship",
        status=None,
        message=None,
    )
    assert scoped.request is not None and scoped.request.index_associated_objects is False
    assert scoped.to_dict()["tasks"][0]["object_name"] == "entity"


def test_start_accepts_raw_body_and_rejects_both_or_neither() -> None:
    service, datahub, _sand = _service()

    job = service.start(body={"version": 1, "parameters": {"type": "SEARCH_INDEX_LOADER"}})
    assert job.request is None
    assert job.to_dict()["request"] is None
    model = Job.from_dict({"version": 1, "parameters": {"type": "SEARCH_INDEX_LOADER"}})
    asyncio.run(service.start_async(body=model))
    assert datahub.calls[1][1]["body"] is model

    with pytest.raises(AdminOperationError, match="not both"):
        service.start(request=IndexingRequest.full(), body={"version": 1})
    with pytest.raises(AdminOperationError, match="payload is required"):
        service.start()
    with pytest.raises(AdminOperationError, match="not a valid Job payload"):
        service.start(body={"parameters": {}})
    with pytest.raises(AdminOperationError, match="must be a Job model or a mapping"):
        service.start(body="job")
    assert len(datahub.calls) == 2


def test_indexing_job_reads_task_status_from_mapping() -> None:
    job = IndexingJob({
        "id": "job-9",
        "status": "running",
        "startedAt": "not-a-date",
        "tasks": [
            {
                "name": "LOAD_DOCUMENT:person",
                "status": "running",
                "message": "42%",
                "parameters": {"type": "LOAD_DOCUMENT", "name": "person"},
            },
            {"name": "odd"},
        ],
    })
    assert job.started_at is None
    assert job.tasks[0].status == "running"
    assert job.tasks[0].message == "42%"
    assert job.tasks[1].task_type is None
    assert IndexingTaskStatus.from_task("nope").name is None  # type: ignore[arg-type]


# --- wire shape --------------------------------------------------------------


def test_start_sends_json_lists_and_booleans_over_the_wire() -> None:
    """Regression guard: filters stays a JSON array, indexAssociatedObjects a JSON bool."""
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        body = json.loads(request.content)
        return httpx2.Response(201, json={**body, "id": "job-7", "status": "pending"})

    transport = httpx2.MockTransport(handler)
    client = SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )

    job = client.admin.indexing.start_incremental(
        since=SINCE, entities=["person"], index_associated_objects=False
    )

    (request,) = requests
    assert request.method == "POST"
    assert str(request.url) == "https://viya.example.test/svi-datahub/admin/asyncJobs?new=true"
    sent = json.loads(request.content)
    assert sent["parameters"]["filters"] == [
        {"type": "incrementalLoad", "startTime": "2023-08-08T10:33:54.614Z"}
    ]
    assert sent["parameters"]["indexAssociatedObjects"] is False
    assert sent["tasks"][0]["parameters"] == {"type": "LOAD_DOCUMENT", "name": "person"}
    assert job.id == "job-7"
    assert job.tasks[0].object_name == "person"


# --- indices -----------------------------------------------------------------


def test_ensure_indices_makes_one_post_and_warns_when_the_page_is_full(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """POST /admin/indices creates indices, so it is never paged."""
    service, _datahub, sand = _service(index_count=3)

    with caplog.at_level(logging.WARNING, logger="sasvi.admin._indexing"):
        indices = service.ensure_indices(searchable=False, limit=5, timeout=42.0)
    assert caplog.records == []
    assert sand.calls == []
    (request,) = sand.requests
    assert request.method == "POST"
    assert request.url.path == "/svi-sand/admin/indices"
    assert dict(request.url.params) == {"searchable": "false", "start": "0", "limit": "5"}
    assert request.extensions["timeout"]["read"] == 42.0
    assert [index.type_name for index in indices] == ["type0", "type1", "type2"]
    assert indices[0].name == "type0_v2"
    assert indices[0].version == 1
    assert indices[0].to_dict() == {"type_name": "type0", "name": "type0_v2", "version": 1}
    assert "type0" in repr(indices[0])

    with caplog.at_level(logging.WARNING, logger="sasvi.admin._indexing"):
        full_page = service.ensure_indices(limit=3)
    assert len(full_page) == 3
    assert len(sand.requests) == 2
    assert any("creates indices on every call" in record.message for record in caplog.records)

    with pytest.raises(AdminOperationError, match="limit must be greater than 0"):
        service.ensure_indices(limit=0)
    with pytest.raises(ValueError, match="timeout"):
        service.ensure_indices(timeout=0)
    with pytest.raises(ValueError, match="timeout"):
        service.ensure_index(type_name="type0", timeout=0)
    with pytest.raises(ValueError, match="timeout"):
        asyncio.run(service.ensure_indices_async(timeout=-1))
    with pytest.raises(ValueError, match="timeout"):
        asyncio.run(service.ensure_index_async(type_name="type0", timeout=0))
    assert len(sand.requests) == 2


def test_ensure_index_returns_index_and_maps_404() -> None:
    service, _datahub, sand = _service()

    index = service.ensure_index(type_name="person", searchable=False)
    assert isinstance(index, SearchIndex)
    assert index.name == "person_v3"
    assert sand.calls == []
    request = sand.requests[-1]
    assert request.url.path == "/svi-sand/admin/indices/person"
    assert dict(request.url.params) == {"searchable": "false"}
    assert request.extensions["timeout"]["read"] == 300.0

    with pytest.raises(AdminNotFoundError):
        service.ensure_index(type_name="missing")
    with pytest.raises(AdminOperationError, match="Ensuring the index"):
        service.ensure_index(type_name="broken")
    # Type names are path-quoted.
    service.ensure_index(type_name="a b/c")
    assert sand.requests[-1].url.raw_path == b"/svi-sand/admin/indices/a%20b%2Fc?searchable=true"


def _sent(sand: FakeSandAPI) -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(sand.requests[-1].content))


def test_make_searchable_sends_operation_body() -> None:
    service, _datahub, sand = _service()

    result = service.make_searchable(type_name="person")
    assert _sent(sand) == {
        "version": 1,
        "operation": "makeIndexSearchable",
        "parameters": {"type": "person"},
    }
    request = sand.requests[-1]
    assert request.headers["Content-Type"] == "application/vnd.sas.sand.operation.request+json"
    assert request.headers["Accept"] == "application/json"
    assert request.extensions["timeout"]["read"] == 300.0
    assert isinstance(result, IndexOperationResult)
    assert result.operation == "makeIndexSearchable"
    assert result.type_name == "person"
    assert result.refresh_required is None
    assert result.to_dict()["operation"] == "makeIndexSearchable"
    assert result.raw_dict()["operation"] == "makeIndexSearchable"

    service.make_searchable()
    assert _sent(sand)["parameters"] == {}
    assert sand.calls == []  # the generated operation, not the facade


def test_refresh_configuration_always_sends_status_only() -> None:
    service, _datahub, sand = _service()

    result = service.refresh_configuration()
    assert _sent(sand) == {
        "version": 1,
        "operation": "refreshConfiguration",
        "parameters": {"statusOnly": False, "waitForRefresh": False},
    }
    # The server does not echo the parameters: type/status_only come from the request.
    assert result.type_name is None
    assert result.status_only is False
    # All-types results are keyed by type; the flags aggregate with any().
    assert [status.type_name for status in result.by_type] == ["person", "case"]
    assert result.by_type[0] == TypeIndexStatus("person", False, True)
    assert result.refresh_required is False
    assert result.reindex_required is True
    assert result.to_dict()["by_type"][1] == {
        "type_name": "case",
        "refresh_required": False,
        "reindex_required": False,
    }

    status = service.refresh_configuration(
        type_name="person", status_only=True, wait=True, timeout=42
    )
    assert _sent(sand)["parameters"] == {
        "type": "person",
        "statusOnly": True,
        "waitForRefresh": True,
    }
    assert sand.requests[-1].extensions["timeout"]["read"] == 42.0
    assert status.type_name == "person"
    assert status.status_only is True
    assert status.by_type == ()
    assert status.reindex_required is True

    empty = IndexOperationResult.from_raw({"operation": "refreshConfiguration"})
    assert (empty.refresh_required, empty.reindex_required, empty.type_name) == (None, None, None)


def test_operations_map_errors_and_validate_timeout() -> None:
    """A per-call timeout is mandatory and positive; HTTP failures map to the admin family."""
    service, _datahub, sand = _service()

    with pytest.raises(AdminNotFoundError, match="No object type"):
        service.make_searchable(type_name="missing")
    with pytest.raises(AdminOperationError, match="boom") as excinfo:
        service.refresh_configuration(type_name="broken")
    assert excinfo.value.status_code == 500
    with pytest.raises(ValueError, match="timeout"):
        service.make_searchable(timeout=0)
    with pytest.raises(ValueError, match="timeout"):
        service.refresh_configuration(timeout=float("nan"))

    bare = IndexingService(datahub_api=FakeDatahubAPI(), sand_api=object())
    with pytest.raises(AdminOperationError, match="generated SAND client"):
        bare.make_searchable()


def test_index_name_and_format_version() -> None:
    service, _datahub, sand = _service()

    index = service.index_name(type_name="person")
    assert index is not None and index.type_name == "person"
    assert service.index_name(type_name="missing") is None
    assert sand.calls[-1] == ("get_index_name", {"type_": "missing"})

    version = service.format_version()
    assert version == IndexFormatVersion(index_format_version=7, upgrade_required=False)
    assert version.to_dict() == {"index_format_version": 7, "upgrade_required": False}


def test_async_twins_call_the_async_operations() -> None:
    service, _datahub, sand = _service(index_count=1)

    async def run() -> None:
        indices = await service.ensure_indices_async(searchable=False)
        assert len(indices) == 1
        index = await service.ensure_index_async(type_name="person")
        assert index.type_name == "person"
        with pytest.raises(AdminNotFoundError):
            await service.ensure_index_async(type_name="missing")
        promoted = await service.make_searchable_async(type_name="person")
        assert promoted.operation == "makeIndexSearchable"
        refreshed = await service.refresh_configuration_async(status_only=True)
        assert refreshed.reindex_required is True
        assert await service.index_name_async(type_name="missing") is None
        named = await service.index_name_async(type_name="person")
        assert named is not None
        assert (await service.format_version_async()).index_format_version == 7

    asyncio.run(run())
    assert [name for name, _ in sand.calls] == [
        "get_index_name_async",
        "get_index_name_async",
        "get_index_format_version_async",
    ]
    assert [request.url.path for request in sand.requests[:3]] == [
        "/svi-sand/admin/indices",
        "/svi-sand/admin/indices/person",
        "/svi-sand/admin/indices/missing",
    ]
    assert [json.loads(request.content)["operation"] for request in sand.requests[3:]] == [
        "makeIndexSearchable",
        "refreshConfiguration",
    ]


def test_config_domain_wires_indexing() -> None:
    domain = ConfigDomain(
        datahub_api=FakeDatahubAPI(),
        sand_api=FakeSandAPI(),
        alerts_api=None,
        workflows_api=None,
    )
    assert "indexing" in domain.managers()
    assert isinstance(domain.indexing, IndexingService)
    assert repr(domain.indexing) == "IndexingService()"
    assert domain.indexing.format_version().index_format_version == 7


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_server_error_raises_with_unexpected_statuses_off(mode: str) -> None:
    """An undocumented status parses to ``None`` when the flag is off.

    The writes read the reply's status, so a 500 still raises instead of
    reading as a successful write.
    """
    service, _datahub, sand = _service()
    sand._client = _generated_sand_client(
        lambda request: httpx2.Response(500, text="<html>boom</html>"),
        raise_on_unexpected_status=False,
    )

    def call(name: str, **kwargs: Any) -> Any:
        if mode == "sync":
            return getattr(service, name)(**kwargs)
        return shared_loop.run(getattr(service, f"{name}_async")(**kwargs))

    for name, kwargs in (
        ("ensure_indices", {}),
        ("ensure_index", {"type_name": "person"}),
        ("make_searchable", {"type_name": "person"}),
        ("refresh_configuration", {}),
    ):
        with pytest.raises(AdminOperationError) as excinfo:
            call(name, **kwargs)
        assert excinfo.value.status_code == 500, name

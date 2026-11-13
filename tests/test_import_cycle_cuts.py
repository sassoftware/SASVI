# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The cuts that take modules out of the large runtime import cycle.

The condition records sit below the document runtime, so the runtime
imports them at module level and ``sasvi.admin`` re-exports the same classes.

``sasvi.workflows`` checks a document handle against a protocol and calls
the named two-step update on it, so it no longer imports ``sasvi.documents``.
``JobHandle``, the relationship-type reader and the admin error scope sit below
``sasvi.admin`` and ``sasvi.documents``, so neither imports the other for them. A
workspace node resolves its document through a lookup its owning document
supplies, which removes the last edge of the documents cycle. The client injects
the entity event metadata reader, so ``sasvi.documents`` imports nothing from
``sasvi.admin``.

Every handwritten module is also imported cold, one interpreter per module. A
cycle held apart by a function-level import breaks only for the entry point
that reaches it first, so ``import sasvi`` passing proves nothing about
``import sasvi.documents.workspaces``.
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Any, cast

import pytest

from sasvi._protocols import DocumentHandleProtocol, PreparedUpdateProtocol
from sasvi.documents import Document, DocumentCollection
from sasvi.documents.service import WorkspaceHandle
from sasvi.errors import DocumentOperationError, WorkflowOperationError
from sasvi.workflows.service import WorkflowDocumentRef, _normalize_workflow_document_ref
from tests import shared_loop
from tests import test_import_layers as layers
from tests.test_insights import FakeDatahubAPI, _make_sheet
from tests.test_workflow_complete_ordering import _PUT, _names, _task

_SOURCE = pathlib.Path(__file__).resolve().parent.parent / "src" / "sasvi"


def _runtime_targets(importer: str) -> set[str]:
    edges, _ = layers._scan(_SOURCE)
    return {
        edge.imported for edge in edges if edge.importer == importer and edge.kind != layers.TYPING
    }


def test_the_condition_records_have_one_definition_below_the_runtime() -> None:
    import sasvi._condition_records as records
    import sasvi.admin as admin
    import sasvi.admin._conditions as conditions
    import sasvi.admin.service as admin_service

    for name in ("ConfiguredConditionRecord", "DocumentConditionEvaluationResult"):
        defined = getattr(records, name)
        assert getattr(admin, name) is defined
        assert getattr(admin_service, name) is defined
        assert getattr(conditions, name) is defined


def test_the_condition_records_module_imports_nothing_above_the_foundation() -> None:
    assert _runtime_targets("_condition_records") == {"_typing"}


def test_the_document_runtime_does_not_import_admin() -> None:
    """A deferred import counts: it only postpones the cycle to the first call."""
    runtime_modules = sorted(
        path.stem for path in _SOURCE.glob("_document_runtime*.py") if path.is_file()
    )
    assert "_document_runtime_core" in runtime_modules
    for module in runtime_modules:
        reached = {target for target in _runtime_targets(module) if target.startswith("admin")}
        assert reached == set(), f"{module} imports {sorted(reached)}"


def test_workflows_does_not_import_documents_at_runtime() -> None:
    reached = {
        target
        for target in _runtime_targets("workflows.service")
        if target.split(".", 1)[0] in {"documents", "_document_runtime", "admin"}
    }
    assert reached == set(), sorted(reached)


def test_a_bound_document_satisfies_both_protocols() -> None:
    task, _ = _task(FakeDatahubAPI())
    documents = cast(Any, task._documents)
    document = documents.get(entity_type_name="alerts", document_id="alert-1")
    assert isinstance(document, DocumentHandleProtocol)
    assert isinstance(document, PreparedUpdateProtocol)
    assert _normalize_workflow_document_ref(document) == WorkflowDocumentRef(
        entity_type_name="alerts", document_id="alert-1"
    )


def test_a_value_that_is_no_document_handle_is_still_refused() -> None:
    with pytest.raises(WorkflowOperationError, match="document_ref must be"):
        _normalize_workflow_document_ref(cast(Any, "alerts/alert-1"))


class _TwoStepHandle:
    """A document handle that is not a ``Document`` and offers the two steps."""

    document_type = "alerts"
    document_id = "alert-1"

    def __init__(self, calls: list[tuple[str, dict[str, Any]]], *, refuse: bool) -> None:
        self._calls = calls
        self._refuse = refuse

    def update(self, mapping: Mapping[str, Any]) -> object:
        raise AssertionError("the two-step update must be used when the handle has one")

    async def update_async(self, mapping: Mapping[str, Any]) -> object:
        raise AssertionError("the two-step update must be used when the handle has one")

    def prepare_update(self, mapping: Mapping[str, Any]) -> Sequence[Any]:
        self._calls.append(("prepare", dict(mapping)))
        if self._refuse:
            raise DocumentOperationError("Unknown field 'status'")
        return [dict(mapping)]

    async def prepare_update_async(self, mapping: Mapping[str, Any]) -> Sequence[Any]:
        return self.prepare_update(mapping)

    def apply_update(self, operations: Sequence[Any]) -> object:
        self._calls.append(("apply", {"operations": list(operations)}))
        return self

    async def apply_update_async(self, operations: Sequence[Any]) -> object:
        return self.apply_update(operations)


class _Lookup:
    def __init__(self, handle: _TwoStepHandle) -> None:
        self._handle = handle

    def get(self, **kwargs: Any) -> _TwoStepHandle:
        return self._handle

    async def get_async(self, **kwargs: Any) -> _TwoStepHandle:
        return self._handle


def _complete(task: Any, mode: str, **kwargs: Any) -> Any:
    if mode == "sync":
        return task.complete(**kwargs)
    return shared_loop.run(task.complete_async(**kwargs))


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_completion_validates_any_two_step_handle_before_the_put(mode: str) -> None:
    calls: list[tuple[str, dict[str, Any]]] = []
    task, task_calls = _task(None, documents=_Lookup(_TwoStepHandle(calls, refuse=True)))

    with pytest.raises(DocumentOperationError, match="Unknown field"):
        _complete(task, mode, action={"id": "approve"}, document_field_values={"status": "x"})

    assert _PUT not in _names(task_calls)
    assert [name for name, _ in calls] == ["prepare"]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_completion_writes_the_prepared_patch_after_the_put(mode: str) -> None:
    calls: list[tuple[str, dict[str, Any]]] = []
    task, task_calls = _task(None, documents=_Lookup(_TwoStepHandle(calls, refuse=False)))

    _complete(task, mode, action={"id": "approve"}, document_field_values={"title": "After"})

    assert _PUT in _names(task_calls)
    assert calls == [
        ("prepare", {"title": "After"}),
        ("apply", {"operations": [{"title": "After"}]}),
    ]


def test_the_admin_package_does_not_import_documents_at_runtime() -> None:
    """``IndexingJob`` subclasses ``JobHandle``, which now sits below both."""
    edges, _ = layers._scan(_SOURCE)
    reached = sorted(
        f"{edge.importer}:{edge.line} -> {edge.imported}"
        for edge in edges
        if edge.kind != layers.TYPING
        and edge.importer.split(".", 1)[0] == "admin"
        and edge.imported.split(".", 1)[0] in {"documents", "_document_runtime"}
    )
    assert reached == []


def test_document_relationships_do_not_import_admin() -> None:
    reached = {
        target
        for target in _runtime_targets("documents._relationships")
        if target.split(".", 1)[0] == "admin"
    }
    assert reached == set(), sorted(reached)


def test_the_moved_names_keep_one_definition_and_every_import_path() -> None:
    import sasvi._admin_scope as scope
    import sasvi._job_handle as job_handle
    import sasvi._relationship_types as relationship_types
    import sasvi.admin as admin
    import sasvi.admin._base as admin_base
    import sasvi.admin._relationship_types as admin_relationship_types
    import sasvi.documents as documents
    import sasvi.documents._bulk as bulk
    from sasvi.admin._indexing import IndexingJob

    assert documents.JobHandle is job_handle.JobHandle
    assert bulk.JobHandle is job_handle.JobHandle
    assert issubclass(IndexingJob, job_handle.JobHandle)
    assert admin_base.admin_scoped is scope.admin_scoped
    for name in relationship_types.__all__:
        defined = getattr(relationship_types, name)
        assert getattr(admin_relationship_types, name) is defined
        assert getattr(admin, name) is defined


def test_the_lower_modules_import_nothing_from_a_feature_package() -> None:
    for module in ("_job_handle", "_admin_scope", "_relationship_types"):
        reached = {
            target
            for target in _runtime_targets(module)
            if target.split(".", 1)[0] in {"admin", "documents", "workflows", "alerts", "search"}
        }
        assert reached == set(), f"{module} imports {sorted(reached)}"


def test_the_relationship_reader_still_raises_admin_errors() -> None:
    """The documents layer got admin-family errors from this reader before the move."""
    from sasvi._admin_scope import _AdminScopedAPI
    from sasvi.documents._relationships import DocumentRelationshipsService

    service = DocumentRelationshipsService(datahub_api=cast(Any, FakeDatahubAPI()))

    assert isinstance(service._relationship_types._datahub_api, _AdminScopedAPI)


def _workspace_node(document: Any) -> Any:
    workspace = document.workspaces.get(workspace_id=31)
    assert workspace is not None
    node = workspace.nodes.get(node_id="node-1")
    assert node is not None
    return node


def _workspace_api() -> FakeDatahubAPI:
    return FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=31,
                name="Workspace",
                type_="WORKSHEET",
                nodes=[{"id": "node-1", "entityTypeName": "alerts", "documentId": "alert-1"}],
            )
        ]
    )


def test_a_workspace_node_resolves_through_the_collection_that_bound_its_document() -> None:
    """The node's document used to come from a collection with no workflows namespace."""
    api = _workspace_api()
    workflows_api = object()
    documents = DocumentCollection(
        datahub_api=cast(Any, api), workflows_api=cast(Any, workflows_api)
    )
    document = documents.get(entity_type_name="alerts", document_id="alert-1")

    resolved = _workspace_node(document).document

    assert resolved is not None
    assert resolved._documents is documents
    assert resolved._workflows_api is workflows_api
    duplicate = document.workspaces.get(workspace_id=31).duplicate(name="Copy")
    assert object.__getattribute__(duplicate, "_document_lookup") is not None


def test_a_document_bound_without_a_collection_still_resolves_its_nodes() -> None:
    api = _workspace_api()
    bound = DocumentCollection(datahub_api=cast(Any, api)).get(
        entity_type_name="alerts", document_id="alert-1"
    )
    assert bound is not None
    standalone = Document(bound._runtime)

    resolved = _workspace_node(standalone).document

    assert resolved is not None
    assert (resolved.document_type, resolved.document_id) == ("alerts", "alert-1")


def test_a_workspace_handle_built_without_a_lookup_refuses_with_a_typed_error() -> None:
    api = _workspace_api()
    bound = DocumentCollection(datahub_api=cast(Any, api)).get(
        entity_type_name="alerts", document_id="alert-1"
    )
    assert bound is not None
    workspace = WorkspaceHandle(bound._runtime, cast(Any, _workspace_node(bound)._owner.payload))

    with pytest.raises(DocumentOperationError, match="requires documents support"):
        _ = workspace.nodes.list()[0].document


def test_the_workspace_module_does_not_import_the_collection() -> None:
    assert "documents.collections" not in _runtime_targets("documents.workspaces")
    assert "documents._document" not in _runtime_targets("documents.workspaces")


def test_the_documents_package_does_not_import_admin_at_runtime() -> None:
    edges, _ = layers._scan(_SOURCE)
    reached = sorted(
        f"{edge.importer}:{edge.line} -> {edge.imported}"
        for edge in edges
        if edge.kind != layers.TYPING
        and (
            edge.importer.split(".", 1)[0] == "documents"
            or edge.importer.startswith("_document_runtime")
        )
        and edge.imported.split(".", 1)[0] == "admin"
    )
    assert reached == []


_EVENT_METHODS = ["location_items", "time_items", "time_location_items"]


class _EventMetadata:
    def __init__(self) -> None:
        self.seen: list[tuple[str, Any]] = []

    def location_items(self, entity_type: Any) -> list[Any]:
        self.seen.append(("location_items", entity_type))
        return ["location"]

    def time_items(self, entity_type: Any) -> list[Any]:
        self.seen.append(("time_items", entity_type))
        return ["time"]

    def time_location_items(self, entity_type: Any) -> list[Any]:
        self.seen.append(("time_location_items", entity_type))
        return ["time-location"]


@pytest.mark.parametrize("method", _EVENT_METHODS)
def test_event_items_come_from_the_injected_provider(method: str) -> None:
    api = FakeDatahubAPI()
    provider = _EventMetadata()
    documents = DocumentCollection(
        datahub_api=cast(Any, api), entity_event_metadata=cast(Any, provider)
    )
    document = documents.get(entity_type_name="alerts", document_id="alert-1")
    assert document is not None

    items = getattr(document, method)()

    assert items == [method.removesuffix("_items").replace("_", "-")]
    assert [name for name, _ in provider.seen] == [method]
    assert getattr(provider.seen[0][1], "name", None) == "alerts"


@pytest.mark.parametrize("method", _EVENT_METHODS)
def test_a_collection_without_the_provider_refuses_before_any_request(method: str) -> None:
    api = FakeDatahubAPI()
    document = DocumentCollection(datahub_api=cast(Any, api)).get(
        entity_type_name="alerts", document_id="alert-1"
    )
    assert document is not None
    before = list(api.calls)

    with pytest.raises(DocumentOperationError, match="requires entity metadata support"):
        getattr(document, method)()

    assert api.calls == before


@pytest.mark.parametrize("method", _EVENT_METHODS)
def test_the_client_wires_the_admin_provider_into_its_documents(method: str) -> None:
    import httpx2

    from sasvi import SVIClient, SVIConfig
    from sasvi.admin import EntityEventItem
    from sasvi.auth import StaticTokenProvider

    def handler(request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        if path == "/svi-datahub/documents/person/p1":
            return httpx2.Response(
                200, json={"id": "p1", "objectTypeName": "person", "fieldValues": {}}
            )
        if path == "/svi-datahub/admin/storedObjects":
            return httpx2.Response(200, json={"name": "person", "type": "MANAGED", "fields": []})
        if path == "/svi-sand/admin/config/types/person":
            return httpx2.Response(
                200,
                json={
                    "name": "person",
                    "config": {
                        "events": [
                            {"root": "/", "fields": {"longitude": "lon", "latitude": "lat"}},
                            {"root": "/", "fields": {"pointTimestamp": "seen_at"}},
                            {
                                "root": "/",
                                "fields": {"geoJson": "shape", "pointTimestamp": "seen_at"},
                            },
                        ]
                    },
                },
            )
        return httpx2.Response(404, json={"message": f"unrouted {path}"})

    transport = {"transport": httpx2.MockTransport(handler)}
    config = SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args=transport,
        async_httpx_args=transport,
    )
    with SVIClient(config=config, auth=StaticTokenProvider("fictional-token")) as client:
        document = client.documents.get(entity_type_name="person", document_id="p1")
        assert document is not None
        items = getattr(document, method)()

    assert [type(item) for item in items] == [EntityEventItem]
    assert [item.kind for item in items] == [method.removesuffix("_items")]


def _handwritten_modules() -> list[str]:
    names = []
    for name in layers._modules(_SOURCE):
        if name.split(".", 1)[0] in layers._EXEMPT or name == "__main__":
            continue
        names.append("sasvi" if name == "__init__" else f"sasvi.{name}")
    return sorted(names)


def _cold_import(module: str) -> tuple[str, int, str]:
    environment = {**os.environ, "PYTHONPATH": str(_SOURCE.parent)}
    finished = subprocess.run(
        [sys.executable, "-c", f"import {module}"],
        capture_output=True,
        text=True,
        env=environment,
        timeout=110,
        check=False,
    )
    return module, finished.returncode, finished.stderr


@pytest.mark.timeout(900)
def test_every_handwritten_module_imports_cold() -> None:
    """``python -c "import sasvi.<module>"`` works for each module on its own."""
    modules = _handwritten_modules()
    assert len(modules) > 100, len(modules)
    assert "sasvi.documents.workspaces" in modules
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as pool:
        outcomes = list(pool.map(_cold_import, modules))
    failed = [
        f"{module}: {stderr.strip().splitlines()[-1] if stderr.strip() else 'no output'}"
        for module, code, stderr in outcomes
        if code != 0
    ]
    assert not failed, "these modules do not import on their own:\n  " + "\n  ".join(failed)

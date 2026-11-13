# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Listings read to the end when a server clamps its pages.

Four reads stopped after one page or at a short page although the server's own
count said rows remained: a child refresh, ``documents.get_many``, the
historical scenario-fired-event lookup and the completed-workflow listing. The
completed-workflow walk also mistook two full pages of one process's history
for a server re-serving the same page.
"""

from __future__ import annotations

import asyncio
import copy
from typing import Any, cast

import httpx2
import pytest

from sasvi._generated.datahub.models.document_id_request import DocumentIdRequest
from sasvi._generated.datahub.models.enriched_document_collection import (
    EnrichedDocumentCollection,
)
from sasvi.workflows import WorkflowsService

from .test_child_write_precondition import PARENT_PATH, FakeDataHub, _client, _parent
from .test_document_reads import _doc, _documents, _ReadsAPI

# --- child refresh ----------------------------------------------------------


class _ManyChildren(FakeDataHub):
    """41 children, and a related-documents endpoint that serves at most 40."""

    def __init__(self) -> None:
        super().__init__(mode="if_match")
        self.state["fieldValues"]["child"] = [
            {
                "id": f"c{index}",
                "objectTypeName": "child",
                "fieldValues": {"child_id": f"c{index}", "name": f"n{index}"},
            }
            for index in range(41)
        ]

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET" and request.url.path == f"{PARENT_PATH}/child":
            start = int(request.url.params.get("start", 0))
            limit = min(int(request.url.params.get("limit", 40)), 40)
            children = self.children
            return httpx2.Response(
                200,
                json={
                    "items": copy.deepcopy(children[start : start + limit]),
                    "count": len(children),
                    "start": start,
                },
            )
        return super().handler(request)


def test_a_child_past_the_first_page_refreshes() -> None:
    server = _ManyChildren()
    with _client(server) as client:
        child = _parent(client).children.of("child").get(child_id="c40")
        assert child is not None
        assert child.refresh().child_id == "c40"


# --- get_many ---------------------------------------------------------------


class _ClampingReads(_ReadsAPI):
    """Serves at most two documents per id-lookup page, honouring start."""

    def get_filtered_document_collection(self, **kwargs: Any) -> EnrichedDocumentCollection:
        body = kwargs["body"]
        if not isinstance(body, DocumentIdRequest):
            return super().get_filtered_document_collection(**kwargs)
        self.calls.append(("get_filtered_document_collection", kwargs))
        ids = [doc_id for doc_id in cast(list[str], body.document_ids) if doc_id in self.known]
        start = cast(int, body.start)
        return EnrichedDocumentCollection.from_dict({
            "items": [_doc(doc_id) for doc_id in ids[start : start + 2]],
            "count": len(ids),
        })


def test_get_many_reads_a_clamped_chunk_to_the_end() -> None:
    documents = _documents(_ClampingReads())
    ids = [f"doc-{index}" for index in range(1, 7)]
    found = documents.get_many(entity_type_name="investigation", document_ids=ids)
    assert [item.document_id for item in found] == ids


def test_get_many_async_reads_a_clamped_chunk_to_the_end() -> None:
    documents = _documents(_ClampingReads())
    ids = [f"doc-{index}" for index in range(1, 7)]

    async def run() -> Any:
        return await documents.get_many_async(entity_type_name="investigation", document_ids=ids)

    assert [item.document_id for item in asyncio.run(run())] == ids


# --- completed workflows ----------------------------------------------------


def _completed_process(process_id: str) -> dict[str, Any]:
    return {"id": process_id, "workflowName": "wf", "state": "COMPLETE"}


class _Processes:
    """A process collection that clamps every page to ``clamp`` items."""

    def __init__(self, rows: list[dict[str, Any]], *, clamp: int) -> None:
        self.rows = rows
        self.clamp = clamp
        self.calls: list[dict[str, Any]] = []

    def get_workflow_processes(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        start, limit = kwargs["start"], min(kwargs["limit"], self.clamp)
        return type(
            "Collection", (), {"items": self.rows[start : start + limit], "count": len(self.rows)}
        )()

    async def get_workflow_processes_async(self, **kwargs: Any) -> Any:
        return self.get_workflow_processes(**kwargs)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_completed_listing_honours_the_count_after_a_short_page(mode: str) -> None:
    # The completed view now pages the state-filtered process collection.
    api = _Processes([_completed_process(f"p{index}") for index in range(3)], clamp=2)
    service = WorkflowsService(workflows_api=cast(Any, api))
    if mode == "sync":
        instances = service.list_all(filter="completed", batch_size=5)
    else:
        instances = asyncio.run(service.list_all_async(filter="completed", batch_size=5))
    assert [instance.id for instance in instances] == ["p0", "p1", "p2"]
    assert all(call["filter_"] == "eq(state,'COMPLETE')" for call in api.calls)


# --- historical scenario-fired events ---------------------------------------


def test_a_scenario_fired_event_past_a_clamped_page_is_found() -> None:
    from sasvi._generated.alerts.models.extended_scenario_fired_event_collection_rep import (
        ExtendedScenarioFiredEventCollectionRep,
    )
    from sasvi._generated.alerts.models.extended_scenario_fired_event_rep import (
        ExtendedScenarioFiredEventRep,
    )
    from sasvi.alerts import AlertsService

    from .test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI

    class _ClampedEvents(FakeAlertsAPI):
        def get_extended_scenario_fired_events(
            self, **kwargs: Any
        ) -> ExtendedScenarioFiredEventCollectionRep:
            self.calls.append(("get_extended_scenario_fired_events", kwargs))
            rows = [
                ExtendedScenarioFiredEventRep(
                    alert_id=kwargs["alert_id"],
                    alerting_event_id=f"event-{index}",
                    scenario_fired_event_id=f"hist-{index}",
                    scenario_id="scenario-1",
                )
                for index in range(3)
            ]
            start = kwargs.get("start", 0)
            collection = ExtendedScenarioFiredEventCollectionRep(items=rows[start : start + 2])
            collection.additional_properties["count"] = len(rows)
            return collection

    service = AlertsService(
        alerts_api=cast(Any, _ClampedEvents()), datahub_api=cast(Any, FakeAlertDocumentsAPI())
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    event = alert.scenario_fired_events.get(scenario_fired_event_id="hist-2")
    assert event is not None
    assert event.id == "hist-2"

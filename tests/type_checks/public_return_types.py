# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The return types the handwritten surface promises a type checker.

`py.typed` ships, so every public return annotation is API. A handful of sites
were pinned (`Document.raw`, `WorkflowTask.complete`, one workflows facade
operation). This module pins one entry point per service and handle, the async
twins, the pagination element types, and one operation on each of the seven
`client.api.*` facades.

Nothing here runs: it is checked, not executed. An `assert_type` fails the gate
when a return type changes shape in either direction. Each `type: ignore` below
silences an error that exists only while the annotation is narrow, and
`warn_unused_ignores` fails the gate once that error stops being reported, which
is what happens if a return type widens to `Any` or loses its `None`.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import assert_type

import httpx2

from sasvi import SVIClient
from sasvi._generated.alerts.models.alert_rep import AlertRep
from sasvi._generated.alerts.models.error_2 import Error2 as AlertsError2
from sasvi._generated.alerts.models.validation_failure import ValidationFailure
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.files.models.error_2 import Error2 as FilesError2
from sasvi._generated.files.models.file_resource import FileResource
from sasvi._generated.folders.models.delegate_collection import DelegateCollection
from sasvi._generated.sand.models.error_2 import Error2 as SandError2
from sasvi._generated.transport.models.error_response import ErrorResponse
from sasvi._generated.transport.types import File
from sasvi._generated.workflows.models.error_2 import Error2 as WorkflowsError2
from sasvi._generated.workflows.models.workflow_rep_resource_collection import (
    WorkflowRepResourceCollection,
)
from sasvi.admin import AlertDispositionOption, QueueRecord
from sasvi.alerts import Alert, AlertDispositionResult
from sasvi.documents import Document
from sasvi.reference_lists import ReferenceListRecord
from sasvi.search import Search, SearchHit, SearchResults
from sasvi.types import JsonObject
from sasvi.workflows.service import WorkflowTask

# ---------------------------------------------------------------------------
# documents
# ---------------------------------------------------------------------------


def check_documents_service(client: SVIClient) -> None:
    """A read can miss, a create cannot, a listing is a list of handles."""
    assert_type(client.documents.get(entity_type_name="person", document_id="1"), Document | None)
    assert_type(client.documents.create(entity_type_name="person", field_values={}), Document)
    assert_type(client.documents.list(entity_type_name="person"), list[Document])


async def check_documents_service_async(client: SVIClient) -> None:
    """The async twins return the same types."""
    assert_type(
        await client.documents.get_async(entity_type_name="person", document_id="1"),
        Document | None,
    )
    assert_type(
        await client.documents.create_async(entity_type_name="person", field_values={}),
        Document,
    )
    assert_type(await client.documents.list_async(entity_type_name="person"), list[Document])


def check_document_handle(document: Document) -> None:
    """Handle writes return the handle, and the lock calls say what they report."""
    assert_type(document.update({"name": "x"}), Document)
    assert_type(document.refresh(), Document)
    assert_type(document.checkout_state(), JsonObject)
    assert_type(document.release_lock(), bool)


async def check_document_handle_async(document: Document) -> None:
    """The async twins return the same types."""
    assert_type(await document.update_async({"name": "x"}), Document)
    assert_type(await document.refresh_async(), Document)
    assert_type(await document.checkout_state_async(), JsonObject)
    assert_type(await document.release_lock_async(), bool)


# ---------------------------------------------------------------------------
# alerts
# ---------------------------------------------------------------------------


def check_alerts(client: SVIClient, alert: Alert) -> None:
    """An alert read can miss. A disposition returns its result record."""
    assert_type(client.alerts.get(alert_id="a"), Alert | None)
    assert_type(client.alerts.list(limit=5), list[Alert])
    assert_type(alert.disposition(disposition_id="d"), AlertDispositionResult)
    assert_type(alert.disposition_options(), list[AlertDispositionOption])


async def check_alerts_async(client: SVIClient, alert: Alert) -> None:
    """The async twins return the same types."""
    assert_type(await client.alerts.get_async(alert_id="a"), Alert | None)
    assert_type(await alert.disposition_async(disposition_id="d"), AlertDispositionResult)
    assert_type(await alert.disposition_options_async(), list[AlertDispositionOption])


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------


def check_search(client: SVIClient, results: SearchResults, hit: SearchHit) -> None:
    """A search builds a `Search`, pages are `SearchResults`, elements are hits."""
    assert_type(client.search.text("smith"), Search)
    assert_type(client.search.text("smith").summary(limit=5), SearchResults)
    assert_type(client.search.text("smith").table(limit=5), SearchResults)
    assert_type(client.search.text("smith").iter(), Iterator[SearchHit])
    assert_type(results.iter_all(), Iterator[SearchHit])
    assert_type(iter(results), Iterator[SearchHit])
    assert_type(hit.hydrate(), Document | Alert | None)
    assert_type(results.hydrate_all(), list[Document | Alert | None])


async def check_search_async(client: SVIClient, results: SearchResults, hit: SearchHit) -> None:
    """The async twins return the same types, and the async iterators say so."""
    assert_type(await client.search.text("smith").summary_async(limit=5), SearchResults)
    assert_type(await client.search.text("smith").table_async(limit=5), SearchResults)
    assert_type(client.search.text("smith").iter_async(), AsyncIterator[SearchHit])
    assert_type(results.iter_all_async(), AsyncIterator[SearchHit])
    assert_type(await hit.hydrate_async(), Document | Alert | None)
    assert_type(await results.hydrate_all_async(), list[Document | Alert | None])


# ---------------------------------------------------------------------------
# workflows, admin, custom
# ---------------------------------------------------------------------------


def check_workflow_tasks(client: SVIClient, task: WorkflowTask) -> None:
    """A task read can miss. Completing a task returns the task."""
    assert_type(client.workflows.tasks.get(task_id="t"), WorkflowTask | None)
    assert_type(client.workflows.tasks.list(limit=5), list[WorkflowTask])
    assert_type(task.complete(action="Approve"), WorkflowTask)


async def check_workflow_tasks_async(client: SVIClient) -> None:
    """The async twins return the same types."""
    assert_type(await client.workflows.tasks.get_async(task_id="t"), WorkflowTask | None)
    assert_type(await client.workflows.tasks.list_async(limit=5), list[WorkflowTask])


def check_admin(client: SVIClient) -> None:
    """Admin listings return records, and a reference-list read can miss."""
    assert_type(client.admin.queues.list(limit=5), list[QueueRecord])
    assert_type(client.admin.queues.list_all(), list[QueueRecord])
    assert_type(client.admin.reference_lists.get(name="colors"), ReferenceListRecord | None)


async def check_admin_async(client: SVIClient) -> None:
    """The async twins return the same types."""
    assert_type(await client.admin.queues.list_async(limit=5), list[QueueRecord])
    assert_type(await client.admin.queues.list_all_async(), list[QueueRecord])
    assert_type(
        await client.admin.reference_lists.get_async(name="colors"), ReferenceListRecord | None
    )


async def check_custom(client: SVIClient) -> None:
    """The escape hatch returns the HTTPX response, sync and async."""
    assert_type(client.custom.get("/svi-datahub/ping"), httpx2.Response)
    assert_type(await client.custom.get_async("/svi-datahub/ping"), httpx2.Response)


# ---------------------------------------------------------------------------
# one operation on each raw facade
# ---------------------------------------------------------------------------


def check_one_operation_per_facade(client: SVIClient) -> None:
    """Each facade returns the generated operation's own union."""
    assert_type(
        client.api.alerts.get_alert(alert_id="a"),
        AlertRep | AlertsError2 | ValidationFailure | None,
    )
    assert_type(
        client.api.datahub.get_document(entity_type_name="person", document_id="1"),
        EnrichedDocument | SasError | None,
    )
    assert_type(client.api.files.get_file(file_id="f"), FilesError2 | FileResource | None)
    assert_type(client.api.folders.get_delegate_info(), DelegateCollection | None)
    assert_type(client.api.sand.get_analytics_job_state(job_id="j"), SandError2 | str | None)
    assert_type(client.api.transport.export_all(), ErrorResponse | File | None)
    assert_type(
        client.api.workflows.get_workflows(limit=5),
        WorkflowsError2 | WorkflowRepResourceCollection | None,
    )


async def check_one_async_operation_per_facade(client: SVIClient) -> None:
    """The `_async` proxies are awaitable and yield the same unions."""
    assert_type(
        await client.api.alerts.get_alert_async(alert_id="a"),
        AlertRep | AlertsError2 | ValidationFailure | None,
    )
    assert_type(
        await client.api.datahub.get_document_async(entity_type_name="person", document_id="1"),
        EnrichedDocument | SasError | None,
    )
    assert_type(
        await client.api.files.get_file_async(file_id="f"), FilesError2 | FileResource | None
    )
    assert_type(await client.api.folders.get_delegate_info_async(), DelegateCollection | None)


# ---------------------------------------------------------------------------
# negative cases: each ignore goes stale if the annotation widens
# ---------------------------------------------------------------------------


def check_a_read_that_can_miss_is_not_a_bare_handle(client: SVIClient, alert: Alert) -> None:
    """Dropping `| None` from a getter, or returning `Any`, makes these ignores unused."""
    client.documents.get(entity_type_name="person", document_id="1").refresh()  # type: ignore[union-attr]
    client.alerts.get(alert_id="a").disposition_options()  # type: ignore[union-attr]
    client.workflows.tasks.get(task_id="t").complete(action="Approve")  # type: ignore[union-attr]
    _ = client.admin.reference_lists.get(name="colors").name  # type: ignore[union-attr]


def check_handles_and_pages_are_not_any(
    client: SVIClient, document: Document, results: SearchResults, hit: SearchHit
) -> None:
    """An `Any` return would accept every one of these."""
    _ = client.documents.list(entity_type_name="person").no_such_attribute  # type: ignore[attr-defined]
    _ = client.admin.queues.list_all()[0].no_such_attribute  # type: ignore[attr-defined]
    _ = client.search.text("smith").summary().no_such_attribute  # type: ignore[attr-defined]
    _ = client.custom.get("/x").no_such_attribute  # type: ignore[attr-defined]
    _ = document.release_lock().no_such_attribute  # type: ignore[attr-defined]
    hit.hydrate().refresh()  # type: ignore[union-attr]
    results.hydrate_all()[0].refresh()  # type: ignore[union-attr]
    for found in results.iter_all():
        _ = found.no_such_attribute  # type: ignore[attr-defined]


def check_raw_payloads_are_not_any(client: SVIClient) -> None:
    """A facade result is a union that includes the error model and `None`."""
    _ = client.api.datahub.get_document(entity_type_name="person", document_id="1").id  # type: ignore[union-attr]
    _ = client.api.alerts.get_alert(alert_id="a").alert_id  # type: ignore[union-attr]
    _ = client.api.transport.export_all().payload  # type: ignore[union-attr]

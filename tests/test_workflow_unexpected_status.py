# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Wire-level tests: workflow statuses the generated parsers do not model stay typed.

The generated Workflows operations only parse some documented statuses
(the selection endpoints parse 400 but not 403/404/409, ``DELETE /workflows``
parses 404 but not 400/409, single suspend/resume parse 400/404 but not 409).
Everything else escaped as ``sasvi._generated.workflows.errors.UnexpectedStatus``.
These tests drive the real generated client through ``httpx2.MockTransport``.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._generated.workflows.errors import UnexpectedStatus
from sasvi.admin._implementation import ConfigDomain
from sasvi.auth import StaticTokenProvider
from sasvi.errors import (
    SVIError,
    WorkflowNotFoundError,
    WorkflowOperationError,
    WorkflowStateError,
)

ERROR_BODY = {"message": "refused by server", "details": ["detail one"], "errorCode": 1234}


def _config(handler: Callable[[httpx2.Request], httpx2.Response]) -> SVIConfig:
    transport = httpx2.MockTransport(handler)
    return SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )


def _always(status: int, body: Any = ERROR_BODY) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if isinstance(body, str):
            return httpx2.Response(status, text=body)
        return httpx2.Response(status, json=body)

    return handler


SyncCall = Callable[[SVIClient], object]
AsyncCall = Callable[[SVIClient], Awaitable[object]]

# (label, sync call, async call, status the generated parser does not model)
CASES: list[tuple[str, SyncCall, AsyncCall, int]] = []
for _status in (403, 404, 409):
    CASES += [
        (
            "suspend_many",
            lambda c: c.workflows.suspend_many(instance_ids=["p-1"]),
            lambda c: c.workflows.suspend_many_async(instance_ids=["p-1"]),
            _status,
        ),
        (
            "resume_many",
            lambda c: c.workflows.resume_many(instance_ids=["p-1"]),
            lambda c: c.workflows.resume_many_async(instance_ids=["p-1"]),
            _status,
        ),
        (
            "cancel_many",
            lambda c: c.workflows.cancel_many(instance_ids=["p-1"]),
            lambda c: c.workflows.cancel_many_async(instance_ids=["p-1"]),
            _status,
        ),
        (
            "claim_many",
            lambda c: c.workflows.tasks.claim_many(task_ids=["t-1"], assignee="u"),
            lambda c: c.workflows.tasks.claim_many_async(task_ids=["t-1"], assignee="u"),
            _status,
        ),
        (
            "release_many",
            lambda c: c.workflows.tasks.release_many(task_ids=["t-1"]),
            lambda c: c.workflows.tasks.release_many_async(task_ids=["t-1"]),
            _status,
        ),
        (
            "release_many(administrator)",
            lambda c: c.workflows.tasks.release_many(task_ids=["t-1"], administrator=True),
            lambda c: c.workflows.tasks.release_many_async(task_ids=["t-1"], administrator=True),
            _status,
        ),
    ]
for _status in (400, 409):
    CASES.append((
        "definitions.delete",
        lambda c: c.workflows.definitions.delete(definition_id="wf-1"),
        lambda c: c.workflows.definitions.delete_async(definition_id="wf-1"),
        _status,
    ))
CASES += [
    (
        "suspend",
        lambda c: c.workflows.suspend(instance_id="p-1"),
        lambda c: c.workflows.suspend_async(instance_id="p-1"),
        409,
    ),
    (
        "resume",
        lambda c: c.workflows.resume(instance_id="p-1"),
        lambda c: c.workflows.resume_async(instance_id="p-1"),
        409,
    ),
    (
        "cancel",
        lambda c: c.workflows.cancel(instance_id="p-1"),
        lambda c: c.workflows.cancel_async(instance_id="p-1"),
        409,
    ),
]

_EXPECTED: dict[int, type[WorkflowOperationError]] = {
    400: WorkflowOperationError,
    403: WorkflowOperationError,
    404: WorkflowNotFoundError,
    409: WorkflowStateError,
}


def _assert_typed(error: BaseException, status: int) -> None:
    assert type(error) is _EXPECTED[status]
    assert isinstance(error, SVIError)
    assert not isinstance(error, UnexpectedStatus)
    assert isinstance(error, WorkflowOperationError)
    assert error.status_code == status
    assert "refused by server" in str(error)


@pytest.mark.parametrize(
    ("label", "sync_call", "status"),
    [(label, sync_call, status) for label, sync_call, _, status in CASES],
    ids=[f"{label}-{status}" for label, _, _, status in CASES],
)
def test_sync_unmodeled_status_raises_typed_workflow_error(
    label: str, sync_call: SyncCall, status: int
) -> None:
    with SVIClient(config=_config(_always(status)), auth=StaticTokenProvider("t")) as client:
        with pytest.raises(WorkflowOperationError) as excinfo:
            sync_call(client)
    error = excinfo.value
    _assert_typed(error, status)
    # Translated from the generated exception, keeping the body's fields.
    # Bulk calls add one link (the chunk-progress rewrap) before the original.
    cause = error.__cause__
    while isinstance(cause, WorkflowOperationError):
        cause = cause.__cause__
    assert isinstance(cause, UnexpectedStatus)
    assert error.details == ("detail one",)
    assert error.error_code == "1234"
    assert error.raw == cause.content


@pytest.mark.parametrize(
    ("label", "async_call", "status"),
    [(label, async_call, status) for label, _, async_call, status in CASES],
    ids=[f"{label}-{status}" for label, _, _, status in CASES],
)
def test_async_unmodeled_status_raises_typed_workflow_error(
    label: str, async_call: AsyncCall, status: int
) -> None:
    async def scenario() -> BaseException:
        config = _config(_always(status))
        async with SVIClient(config=config, auth=StaticTokenProvider("t")) as client:
            with pytest.raises(WorkflowOperationError) as excinfo:
                await async_call(client)
        return excinfo.value

    _assert_typed(asyncio.run(scenario()), status)


def test_non_json_body_is_kept_verbatim_as_detail() -> None:
    handler = _always(403, "<html>forbidden by proxy</html>")
    with SVIClient(config=_config(handler), auth=StaticTokenProvider("t")) as client:
        with pytest.raises(WorkflowOperationError) as excinfo:
            client.workflows.cancel_many(instance_ids=["p-1"])
    error = excinfo.value
    assert type(error) is WorkflowOperationError
    assert error.status_code == 403
    assert error.details == ("<html>forbidden by proxy</html>",)
    assert "HTTP 403" in str(error)


def _fail_second_request(
    status: int,
) -> tuple[Callable[[httpx2.Request], httpx2.Response], list[int]]:
    sizes: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sizes.append(len(json.loads(request.content)["resources"]))
        if len(sizes) == 1:
            return httpx2.Response(204)
        # The generated parser models 400 as Error2, which needs these fields.
        return httpx2.Response(status, json={**ERROR_BODY, "httpStatusCode": status, "version": 2})

    return handler, sizes


@pytest.mark.parametrize(("status", "expected"), [(409, WorkflowStateError), (400, None)])
def test_sync_chunk_failure_reports_already_applied_ids(
    status: int, expected: type[WorkflowOperationError] | None
) -> None:
    handler, sizes = _fail_second_request(status)
    ids = [f"p-{index}" for index in range(150)]
    with SVIClient(config=_config(handler), auth=StaticTokenProvider("t")) as client:
        with pytest.raises(WorkflowOperationError) as excinfo:
            client.workflows.suspend_many(instance_ids=ids)
    error = excinfo.value
    assert sizes == [100, 50]
    # Both the unmodeled (409) and the generated-parsed (400) failure
    # say how much of the batch the server already applied.
    assert "chunk 2 of 2 failed" in str(error)
    assert "100 of 150 ids" in str(error)
    assert error.status_code == status
    if expected is not None:
        assert type(error) is expected


def test_async_chunk_failure_reports_already_applied_ids() -> None:
    handler, sizes = _fail_second_request(404)
    ids = [f"t-{index}" for index in range(101)]

    async def scenario() -> WorkflowOperationError:
        async with SVIClient(config=_config(handler), auth=StaticTokenProvider("t")) as client:
            with pytest.raises(WorkflowOperationError) as excinfo:
                await client.workflows.tasks.release_many_async(task_ids=ids, administrator=True)
        return excinfo.value

    error = asyncio.run(scenario())
    assert sizes == [100, 1]
    assert type(error) is WorkflowNotFoundError
    assert "chunk 2 of 2 failed" in str(error)
    assert "100 of 101 ids" in str(error)


def test_first_chunk_failure_reports_nothing_applied() -> None:
    handler = _always(403)
    with SVIClient(config=_config(handler), auth=StaticTokenProvider("t")) as client:
        with pytest.raises(WorkflowOperationError, match="0 of 1 ids in 0 earlier"):
            client.workflows.tasks.claim_many(task_ids=["t-1"], assignee="u")


# ---------------------------------------------------------------------------
# Admin-reached definitions carry the documents collection
# ---------------------------------------------------------------------------


def test_admin_workflow_definitions_receive_the_documents_collection() -> None:
    sentinel: Any = object()
    domain = ConfigDomain(
        datahub_api=None, sand_api=None, alerts_api=None, workflows_api=None, documents=sentinel
    )
    assert domain.workflows._documents is sentinel
    bare = ConfigDomain(datahub_api=None, sand_api=None, alerts_api=None, workflows_api=None)
    assert bare.workflows._documents is None


def test_client_admin_workflows_share_client_documents() -> None:
    handler = _always(200, {})
    with SVIClient(config=_config(handler), auth=StaticTokenProvider("t")) as client:
        # Without this, processes started via client.admin.workflows had
        # tasks that could not write document fields.
        assert client.admin.workflows._documents is client.documents
        assert client.workflows.definitions._documents is client.documents

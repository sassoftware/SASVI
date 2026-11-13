# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.workflow_task_rep_resource_collection import WorkflowTaskRepResourceCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    sort_by: str | Unset = "id:ascending",
    include_only_workable_tasks: bool | Unset = UNSET,
    vi_client_application: str | Unset = "desktop",
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(vi_client_application, Unset):
        headers["VI-Client-Application"] = vi_client_application

    params: dict[str, Any] = {}

    params["fields"] = fields

    params["filter"] = filter_

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["includeOnlyWorkableTasks"] = include_only_workable_tasks

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/processes/tasks",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> WorkflowTaskRepResourceCollection | None:
    if response.status_code == 200:
        response_200 = WorkflowTaskRepResourceCollection.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[WorkflowTaskRepResourceCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    sort_by: str | Unset = "id:ascending",
    include_only_workable_tasks: bool | Unset = UNSET,
    vi_client_application: str | Unset = "desktop",
) -> Response[WorkflowTaskRepResourceCollection]:
    """Get a list of workflow tasks

     Retrieves a list of workflow tasks. The returned items are of type
    application/vnd.sas.investigation.workflow.task+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        sort_by (str | Unset):  Default: 'id:ascending'.
        include_only_workable_tasks (bool | Unset):
        vi_client_application (str | Unset):  Default: 'desktop'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[WorkflowTaskRepResourceCollection]
    """

    kwargs = _get_kwargs(
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        include_only_workable_tasks=include_only_workable_tasks,
        vi_client_application=vi_client_application,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    sort_by: str | Unset = "id:ascending",
    include_only_workable_tasks: bool | Unset = UNSET,
    vi_client_application: str | Unset = "desktop",
) -> WorkflowTaskRepResourceCollection | None:
    """Get a list of workflow tasks

     Retrieves a list of workflow tasks. The returned items are of type
    application/vnd.sas.investigation.workflow.task+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        sort_by (str | Unset):  Default: 'id:ascending'.
        include_only_workable_tasks (bool | Unset):
        vi_client_application (str | Unset):  Default: 'desktop'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        WorkflowTaskRepResourceCollection
    """

    return sync_detailed(
        client=client,
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        include_only_workable_tasks=include_only_workable_tasks,
        vi_client_application=vi_client_application,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    sort_by: str | Unset = "id:ascending",
    include_only_workable_tasks: bool | Unset = UNSET,
    vi_client_application: str | Unset = "desktop",
) -> Response[WorkflowTaskRepResourceCollection]:
    """Get a list of workflow tasks

     Retrieves a list of workflow tasks. The returned items are of type
    application/vnd.sas.investigation.workflow.task+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        sort_by (str | Unset):  Default: 'id:ascending'.
        include_only_workable_tasks (bool | Unset):
        vi_client_application (str | Unset):  Default: 'desktop'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[WorkflowTaskRepResourceCollection]
    """

    kwargs = _get_kwargs(
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        include_only_workable_tasks=include_only_workable_tasks,
        vi_client_application=vi_client_application,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    sort_by: str | Unset = "id:ascending",
    include_only_workable_tasks: bool | Unset = UNSET,
    vi_client_application: str | Unset = "desktop",
) -> WorkflowTaskRepResourceCollection | None:
    """Get a list of workflow tasks

     Retrieves a list of workflow tasks. The returned items are of type
    application/vnd.sas.investigation.workflow.task+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        sort_by (str | Unset):  Default: 'id:ascending'.
        include_only_workable_tasks (bool | Unset):
        vi_client_application (str | Unset):  Default: 'desktop'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        WorkflowTaskRepResourceCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            fields=fields,
            filter_=filter_,
            start=start,
            limit=limit,
            sort_by=sort_by,
            include_only_workable_tasks=include_only_workable_tasks,
            vi_client_application=vi_client_application,
        )
    ).parsed

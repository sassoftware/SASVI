# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    group_id: str,
    *,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    entity_name: str | Unset = UNSET,
    workflow_name: str | Unset = UNSET,
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    contains_workflow_name: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["fields"] = fields

    params["filter"] = filter_

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["entityName"] = entity_name

    params["workflowName"] = workflow_name

    params["taskName"] = task_name

    params["taskDefinitionId"] = task_definition_id

    params["containsWorkflowName"] = contains_workflow_name

    params["containsTaskName"] = contains_task_name

    params["startAt"] = start_at

    params["endAt"] = end_at

    params["includeUnclaimedTasks"] = include_unclaimed_tasks

    params["includeCancelledTasks"] = include_cancelled_tasks

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/processes/history/metrics/groups/groups/{group_id}/users".format(
            group_id=quote(str(group_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | None:
    if response.status_code == 200:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    group_id: str,
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    entity_name: str | Unset = UNSET,
    workflow_name: str | Unset = UNSET,
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    contains_workflow_name: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> Response[Any]:
    """Get the headers for the history metrics summary for all users

     Returns the headers for the history metrics summary for all users.

    Args:
        group_id (str):
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        entity_name (str | Unset):
        workflow_name (str | Unset):
        task_name (str | Unset):
        task_definition_id (str | Unset):
        contains_workflow_name (str | Unset):
        contains_task_name (str | Unset):
        start_at (int | Unset):
        end_at (int | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        group_id=group_id,
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        entity_name=entity_name,
        workflow_name=workflow_name,
        task_name=task_name,
        task_definition_id=task_definition_id,
        contains_workflow_name=contains_workflow_name,
        contains_task_name=contains_task_name,
        start_at=start_at,
        end_at=end_at,
        include_unclaimed_tasks=include_unclaimed_tasks,
        include_cancelled_tasks=include_cancelled_tasks,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    group_id: str,
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    entity_name: str | Unset = UNSET,
    workflow_name: str | Unset = UNSET,
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    contains_workflow_name: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> Response[Any]:
    """Get the headers for the history metrics summary for all users

     Returns the headers for the history metrics summary for all users.

    Args:
        group_id (str):
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        entity_name (str | Unset):
        workflow_name (str | Unset):
        task_name (str | Unset):
        task_definition_id (str | Unset):
        contains_workflow_name (str | Unset):
        contains_task_name (str | Unset):
        start_at (int | Unset):
        end_at (int | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        group_id=group_id,
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        entity_name=entity_name,
        workflow_name=workflow_name,
        task_name=task_name,
        task_definition_id=task_definition_id,
        contains_workflow_name=contains_workflow_name,
        contains_task_name=contains_task_name,
        start_at=start_at,
        end_at=end_at,
        include_unclaimed_tasks=include_unclaimed_tasks,
        include_cancelled_tasks=include_cancelled_tasks,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)

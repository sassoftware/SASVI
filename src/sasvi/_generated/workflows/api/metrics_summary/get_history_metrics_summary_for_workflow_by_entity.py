# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.historical_metrics_summary_rep_resource_collection import (
    HistoricalMetricsSummaryRepResourceCollection,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    workflow_name: str | Unset = UNSET,
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    assignee: str | Unset = UNSET,
    contains_workflow_name: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    started_at: datetime.datetime | Unset = UNSET,
    ended_at: datetime.datetime | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["fields"] = fields

    params["filter"] = filter_

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["workflowName"] = workflow_name

    params["taskName"] = task_name

    params["taskDefinitionId"] = task_definition_id

    params["assignee"] = assignee

    params["containsWorkflowName"] = contains_workflow_name

    params["containsTaskName"] = contains_task_name

    json_started_at: str | Unset = UNSET
    if not isinstance(started_at, Unset):
        json_started_at = started_at.isoformat()
    params["startedAt"] = json_started_at

    json_ended_at: str | Unset = UNSET
    if not isinstance(ended_at, Unset):
        json_ended_at = ended_at.isoformat()
    params["endedAt"] = json_ended_at

    params["includeUnclaimedTasks"] = include_unclaimed_tasks

    params["includeCancelledTasks"] = include_cancelled_tasks

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/entity/processes/history/metrics",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> HistoricalMetricsSummaryRepResourceCollection | None:
    if response.status_code == 200:
        response_200 = HistoricalMetricsSummaryRepResourceCollection.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[HistoricalMetricsSummaryRepResourceCollection]:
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
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    workflow_name: str | Unset = UNSET,
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    assignee: str | Unset = UNSET,
    contains_workflow_name: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    started_at: datetime.datetime | Unset = UNSET,
    ended_at: datetime.datetime | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> Response[HistoricalMetricsSummaryRepResourceCollection]:
    """Get the history metrics summary for all workflows by entity

     Retrieves the history metrics summary for all workflows by entity. The returned items are of type
    application/vnd.sas.investigation.workflow.historical.metrics.summary+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        workflow_name (str | Unset):
        task_name (str | Unset):
        task_definition_id (str | Unset):
        assignee (str | Unset):
        contains_workflow_name (str | Unset):
        contains_task_name (str | Unset):
        started_at (datetime.datetime | Unset):
        ended_at (datetime.datetime | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HistoricalMetricsSummaryRepResourceCollection]
    """

    kwargs = _get_kwargs(
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        workflow_name=workflow_name,
        task_name=task_name,
        task_definition_id=task_definition_id,
        assignee=assignee,
        contains_workflow_name=contains_workflow_name,
        contains_task_name=contains_task_name,
        started_at=started_at,
        ended_at=ended_at,
        include_unclaimed_tasks=include_unclaimed_tasks,
        include_cancelled_tasks=include_cancelled_tasks,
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
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    workflow_name: str | Unset = UNSET,
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    assignee: str | Unset = UNSET,
    contains_workflow_name: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    started_at: datetime.datetime | Unset = UNSET,
    ended_at: datetime.datetime | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> HistoricalMetricsSummaryRepResourceCollection | None:
    """Get the history metrics summary for all workflows by entity

     Retrieves the history metrics summary for all workflows by entity. The returned items are of type
    application/vnd.sas.investigation.workflow.historical.metrics.summary+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        workflow_name (str | Unset):
        task_name (str | Unset):
        task_definition_id (str | Unset):
        assignee (str | Unset):
        contains_workflow_name (str | Unset):
        contains_task_name (str | Unset):
        started_at (datetime.datetime | Unset):
        ended_at (datetime.datetime | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HistoricalMetricsSummaryRepResourceCollection
    """

    return sync_detailed(
        client=client,
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        workflow_name=workflow_name,
        task_name=task_name,
        task_definition_id=task_definition_id,
        assignee=assignee,
        contains_workflow_name=contains_workflow_name,
        contains_task_name=contains_task_name,
        started_at=started_at,
        ended_at=ended_at,
        include_unclaimed_tasks=include_unclaimed_tasks,
        include_cancelled_tasks=include_cancelled_tasks,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    workflow_name: str | Unset = UNSET,
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    assignee: str | Unset = UNSET,
    contains_workflow_name: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    started_at: datetime.datetime | Unset = UNSET,
    ended_at: datetime.datetime | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> Response[HistoricalMetricsSummaryRepResourceCollection]:
    """Get the history metrics summary for all workflows by entity

     Retrieves the history metrics summary for all workflows by entity. The returned items are of type
    application/vnd.sas.investigation.workflow.historical.metrics.summary+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        workflow_name (str | Unset):
        task_name (str | Unset):
        task_definition_id (str | Unset):
        assignee (str | Unset):
        contains_workflow_name (str | Unset):
        contains_task_name (str | Unset):
        started_at (datetime.datetime | Unset):
        ended_at (datetime.datetime | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HistoricalMetricsSummaryRepResourceCollection]
    """

    kwargs = _get_kwargs(
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        workflow_name=workflow_name,
        task_name=task_name,
        task_definition_id=task_definition_id,
        assignee=assignee,
        contains_workflow_name=contains_workflow_name,
        contains_task_name=contains_task_name,
        started_at=started_at,
        ended_at=ended_at,
        include_unclaimed_tasks=include_unclaimed_tasks,
        include_cancelled_tasks=include_cancelled_tasks,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    workflow_name: str | Unset = UNSET,
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    assignee: str | Unset = UNSET,
    contains_workflow_name: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    started_at: datetime.datetime | Unset = UNSET,
    ended_at: datetime.datetime | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> HistoricalMetricsSummaryRepResourceCollection | None:
    """Get the history metrics summary for all workflows by entity

     Retrieves the history metrics summary for all workflows by entity. The returned items are of type
    application/vnd.sas.investigation.workflow.historical.metrics.summary+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        workflow_name (str | Unset):
        task_name (str | Unset):
        task_definition_id (str | Unset):
        assignee (str | Unset):
        contains_workflow_name (str | Unset):
        contains_task_name (str | Unset):
        started_at (datetime.datetime | Unset):
        ended_at (datetime.datetime | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HistoricalMetricsSummaryRepResourceCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            fields=fields,
            filter_=filter_,
            start=start,
            limit=limit,
            sort_by=sort_by,
            workflow_name=workflow_name,
            task_name=task_name,
            task_definition_id=task_definition_id,
            assignee=assignee,
            contains_workflow_name=contains_workflow_name,
            contains_task_name=contains_task_name,
            started_at=started_at,
            ended_at=ended_at,
            include_unclaimed_tasks=include_unclaimed_tasks,
            include_cancelled_tasks=include_cancelled_tasks,
        )
    ).parsed

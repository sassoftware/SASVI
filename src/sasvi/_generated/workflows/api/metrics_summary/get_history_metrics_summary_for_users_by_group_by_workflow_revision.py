# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.historical_metrics_summary_rep_resource_collection import (
    HistoricalMetricsSummaryRepResourceCollection,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    workflow_id: str,
    group_id: str,
    *,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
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

    params["taskName"] = task_name

    params["taskDefinitionId"] = task_definition_id

    params["containsTaskName"] = contains_task_name

    params["startAt"] = start_at

    params["endAt"] = end_at

    params["includeUnclaimedTasks"] = include_unclaimed_tasks

    params["includeCancelledTasks"] = include_cancelled_tasks

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/workflows/{workflow_id}/processes/history/metrics/groups/groups/{group_id}/users".format(
            workflow_id=quote(str(workflow_id), safe=""),
            group_id=quote(str(group_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | HistoricalMetricsSummaryRepResourceCollection | None:
    if response.status_code == 200:
        response_200 = HistoricalMetricsSummaryRepResourceCollection.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | HistoricalMetricsSummaryRepResourceCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    workflow_id: str,
    group_id: str,
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> Response[Error2 | HistoricalMetricsSummaryRepResourceCollection]:
    """Retrieve the history metrics summary for all of the users of a selected workflow version and group

     Retrieves the history metrics summary for all of the users of a selected workflow version and group.
    The returned items are of type
    application/vnd.sas.investigation.workflow.historical.metrics.summary+json.

    Args:
        workflow_id (str):
        group_id (str):
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        task_name (str | Unset):
        task_definition_id (str | Unset):
        contains_task_name (str | Unset):
        start_at (int | Unset):
        end_at (int | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | HistoricalMetricsSummaryRepResourceCollection]
    """

    kwargs = _get_kwargs(
        workflow_id=workflow_id,
        group_id=group_id,
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        task_name=task_name,
        task_definition_id=task_definition_id,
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


def sync(
    workflow_id: str,
    group_id: str,
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> Error2 | HistoricalMetricsSummaryRepResourceCollection | None:
    """Retrieve the history metrics summary for all of the users of a selected workflow version and group

     Retrieves the history metrics summary for all of the users of a selected workflow version and group.
    The returned items are of type
    application/vnd.sas.investigation.workflow.historical.metrics.summary+json.

    Args:
        workflow_id (str):
        group_id (str):
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        task_name (str | Unset):
        task_definition_id (str | Unset):
        contains_task_name (str | Unset):
        start_at (int | Unset):
        end_at (int | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | HistoricalMetricsSummaryRepResourceCollection
    """

    return sync_detailed(
        workflow_id=workflow_id,
        group_id=group_id,
        client=client,
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        task_name=task_name,
        task_definition_id=task_definition_id,
        contains_task_name=contains_task_name,
        start_at=start_at,
        end_at=end_at,
        include_unclaimed_tasks=include_unclaimed_tasks,
        include_cancelled_tasks=include_cancelled_tasks,
    ).parsed


async def asyncio_detailed(
    workflow_id: str,
    group_id: str,
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> Response[Error2 | HistoricalMetricsSummaryRepResourceCollection]:
    """Retrieve the history metrics summary for all of the users of a selected workflow version and group

     Retrieves the history metrics summary for all of the users of a selected workflow version and group.
    The returned items are of type
    application/vnd.sas.investigation.workflow.historical.metrics.summary+json.

    Args:
        workflow_id (str):
        group_id (str):
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        task_name (str | Unset):
        task_definition_id (str | Unset):
        contains_task_name (str | Unset):
        start_at (int | Unset):
        end_at (int | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | HistoricalMetricsSummaryRepResourceCollection]
    """

    kwargs = _get_kwargs(
        workflow_id=workflow_id,
        group_id=group_id,
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        task_name=task_name,
        task_definition_id=task_definition_id,
        contains_task_name=contains_task_name,
        start_at=start_at,
        end_at=end_at,
        include_unclaimed_tasks=include_unclaimed_tasks,
        include_cancelled_tasks=include_cancelled_tasks,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workflow_id: str,
    group_id: str,
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    task_name: str | Unset = UNSET,
    task_definition_id: str | Unset = UNSET,
    contains_task_name: str | Unset = UNSET,
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    include_unclaimed_tasks: bool | Unset = False,
    include_cancelled_tasks: bool | Unset = False,
) -> Error2 | HistoricalMetricsSummaryRepResourceCollection | None:
    """Retrieve the history metrics summary for all of the users of a selected workflow version and group

     Retrieves the history metrics summary for all of the users of a selected workflow version and group.
    The returned items are of type
    application/vnd.sas.investigation.workflow.historical.metrics.summary+json.

    Args:
        workflow_id (str):
        group_id (str):
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        task_name (str | Unset):
        task_definition_id (str | Unset):
        contains_task_name (str | Unset):
        start_at (int | Unset):
        end_at (int | Unset):
        include_unclaimed_tasks (bool | Unset):  Default: False.
        include_cancelled_tasks (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | HistoricalMetricsSummaryRepResourceCollection
    """

    return (
        await asyncio_detailed(
            workflow_id=workflow_id,
            group_id=group_id,
            client=client,
            fields=fields,
            filter_=filter_,
            start=start,
            limit=limit,
            sort_by=sort_by,
            task_name=task_name,
            task_definition_id=task_definition_id,
            contains_task_name=contains_task_name,
            start_at=start_at,
            end_at=end_at,
            include_unclaimed_tasks=include_unclaimed_tasks,
            include_cancelled_tasks=include_cancelled_tasks,
        )
    ).parsed

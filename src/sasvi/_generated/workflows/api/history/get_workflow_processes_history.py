# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.historical_workflow_task_rep_resource_collection import (
    HistoricalWorkflowTaskRepResourceCollection,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    remove_cancelled_processes: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["fields"] = fields

    params["filter"] = filter_

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["startAt"] = start_at

    params["endAt"] = end_at

    params["removeCancelledProcesses"] = remove_cancelled_processes

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/processes/history",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> HistoricalWorkflowTaskRepResourceCollection | None:
    if response.status_code == 200:
        response_200 = HistoricalWorkflowTaskRepResourceCollection.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[HistoricalWorkflowTaskRepResourceCollection]:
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
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    remove_cancelled_processes: bool | Unset = False,
) -> Response[HistoricalWorkflowTaskRepResourceCollection]:
    """Get the history for any number of process instances

     Retrieves the history for any number of process instances. The returned items are of type
    application/vnd.sas.investigation.workflow.historical.workflow.task+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        start_at (int | Unset):
        end_at (int | Unset):
        remove_cancelled_processes (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HistoricalWorkflowTaskRepResourceCollection]
    """

    kwargs = _get_kwargs(
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        start_at=start_at,
        end_at=end_at,
        remove_cancelled_processes=remove_cancelled_processes,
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
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    remove_cancelled_processes: bool | Unset = False,
) -> HistoricalWorkflowTaskRepResourceCollection | None:
    """Get the history for any number of process instances

     Retrieves the history for any number of process instances. The returned items are of type
    application/vnd.sas.investigation.workflow.historical.workflow.task+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        start_at (int | Unset):
        end_at (int | Unset):
        remove_cancelled_processes (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HistoricalWorkflowTaskRepResourceCollection
    """

    return sync_detailed(
        client=client,
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        start_at=start_at,
        end_at=end_at,
        remove_cancelled_processes=remove_cancelled_processes,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    remove_cancelled_processes: bool | Unset = False,
) -> Response[HistoricalWorkflowTaskRepResourceCollection]:
    """Get the history for any number of process instances

     Retrieves the history for any number of process instances. The returned items are of type
    application/vnd.sas.investigation.workflow.historical.workflow.task+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        start_at (int | Unset):
        end_at (int | Unset):
        remove_cancelled_processes (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HistoricalWorkflowTaskRepResourceCollection]
    """

    kwargs = _get_kwargs(
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
        start_at=start_at,
        end_at=end_at,
        remove_cancelled_processes=remove_cancelled_processes,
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
    start_at: int | Unset = UNSET,
    end_at: int | Unset = UNSET,
    remove_cancelled_processes: bool | Unset = False,
) -> HistoricalWorkflowTaskRepResourceCollection | None:
    """Get the history for any number of process instances

     Retrieves the history for any number of process instances. The returned items are of type
    application/vnd.sas.investigation.workflow.historical.workflow.task+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.
        start_at (int | Unset):
        end_at (int | Unset):
        remove_cancelled_processes (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HistoricalWorkflowTaskRepResourceCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            fields=fields,
            filter_=filter_,
            start=start,
            limit=limit,
            sort_by=sort_by,
            start_at=start_at,
            end_at=end_at,
            remove_cancelled_processes=remove_cancelled_processes,
        )
    ).parsed

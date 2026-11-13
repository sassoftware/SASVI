# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.workflow_rep_resource_collection import WorkflowRepResourceCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["fields"] = fields

    params["filter"] = filter_

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/revisions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | WorkflowRepResourceCollection | None:
    if response.status_code == 200:
        response_200 = WorkflowRepResourceCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | WorkflowRepResourceCollection]:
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
) -> Response[Error2 | WorkflowRepResourceCollection]:
    """Get a list of all versions of the workflow definitions

     Retrieves a list of all versions of the workflow definitions. The returned items are of type
    application/vnd.sas.investigation.workflow.workflow+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | WorkflowRepResourceCollection]
    """

    kwargs = _get_kwargs(
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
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
) -> Error2 | WorkflowRepResourceCollection | None:
    """Get a list of all versions of the workflow definitions

     Retrieves a list of all versions of the workflow definitions. The returned items are of type
    application/vnd.sas.investigation.workflow.workflow+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | WorkflowRepResourceCollection
    """

    return sync_detailed(
        client=client,
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    fields: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "id:ascending",
) -> Response[Error2 | WorkflowRepResourceCollection]:
    """Get a list of all versions of the workflow definitions

     Retrieves a list of all versions of the workflow definitions. The returned items are of type
    application/vnd.sas.investigation.workflow.workflow+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | WorkflowRepResourceCollection]
    """

    kwargs = _get_kwargs(
        fields=fields,
        filter_=filter_,
        start=start,
        limit=limit,
        sort_by=sort_by,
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
) -> Error2 | WorkflowRepResourceCollection | None:
    """Get a list of all versions of the workflow definitions

     Retrieves a list of all versions of the workflow definitions. The returned items are of type
    application/vnd.sas.investigation.workflow.workflow+json.

    Args:
        fields (str | Unset):
        filter_ (str | Unset):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'id:ascending'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | WorkflowRepResourceCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            fields=fields,
            filter_=filter_,
            start=start,
            limit=limit,
            sort_by=sort_by,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.edge_collection import EdgeCollection
from ...models.error_2 import Error2
from ...models.query_request import QueryRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: QueryRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 100,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/graphs/edges",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.query.request+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> EdgeCollection | Error2 | None:
    if response.status_code == 200:
        response_200 = EdgeCollection.from_dict(response.json())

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
) -> Response[EdgeCollection | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: QueryRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 100,
) -> Response[EdgeCollection | Error2]:
    """Find edges with additional summary information

     Performs a new search and returns edges with additional summary information. The response item media
    type is application/vnd.sas.sand.edge.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 100.
        body (QueryRequest | Unset): The request to perform an action on data specified by a
            query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EdgeCollection | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
        start=start,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: QueryRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 100,
) -> EdgeCollection | Error2 | None:
    """Find edges with additional summary information

     Performs a new search and returns edges with additional summary information. The response item media
    type is application/vnd.sas.sand.edge.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 100.
        body (QueryRequest | Unset): The request to perform an action on data specified by a
            query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EdgeCollection | Error2
    """

    return sync_detailed(
        client=client,
        body=body,
        start=start,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: QueryRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 100,
) -> Response[EdgeCollection | Error2]:
    """Find edges with additional summary information

     Performs a new search and returns edges with additional summary information. The response item media
    type is application/vnd.sas.sand.edge.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 100.
        body (QueryRequest | Unset): The request to perform an action on data specified by a
            query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EdgeCollection | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
        start=start,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: QueryRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 100,
) -> EdgeCollection | Error2 | None:
    """Find edges with additional summary information

     Performs a new search and returns edges with additional summary information. The response item media
    type is application/vnd.sas.sand.edge.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 100.
        body (QueryRequest | Unset): The request to perform an action on data specified by a
            query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EdgeCollection | Error2
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            start=start,
            limit=limit,
        )
    ).parsed

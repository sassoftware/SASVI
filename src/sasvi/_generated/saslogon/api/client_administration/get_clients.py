# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_collection import ClientCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    sort_order: str | Unset = UNSET,
    start_index: int | Unset = UNSET,
    count: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["filter"] = filter_

    params["sortBy"] = sort_by

    params["sortOrder"] = sort_order

    params["startIndex"] = start_index

    params["count"] = count

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/oauth/clients",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | ClientCollection | None:
    if response.status_code == 200:
        response_200 = ClientCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | ClientCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    sort_order: str | Unset = UNSET,
    start_index: int | Unset = UNSET,
    count: int | Unset = UNSET,
) -> Response[Any | ClientCollection]:
    """Return collection of clients

     Returns the collection of clients registered. <p> <b>Authorization:</b> Bearer token with
    clients.read, clients.admin, zones.{zoneId}.admin, or equivalent (SASAdministrators) scope. </p>

    Args:
        filter_ (str | Unset):
        sort_by (str | Unset):
        sort_order (str | Unset):
        start_index (int | Unset):
        count (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ClientCollection]
    """

    kwargs = _get_kwargs(
        filter_=filter_,
        sort_by=sort_by,
        sort_order=sort_order,
        start_index=start_index,
        count=count,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    sort_order: str | Unset = UNSET,
    start_index: int | Unset = UNSET,
    count: int | Unset = UNSET,
) -> Any | ClientCollection | None:
    """Return collection of clients

     Returns the collection of clients registered. <p> <b>Authorization:</b> Bearer token with
    clients.read, clients.admin, zones.{zoneId}.admin, or equivalent (SASAdministrators) scope. </p>

    Args:
        filter_ (str | Unset):
        sort_by (str | Unset):
        sort_order (str | Unset):
        start_index (int | Unset):
        count (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ClientCollection
    """

    return sync_detailed(
        client=client,
        filter_=filter_,
        sort_by=sort_by,
        sort_order=sort_order,
        start_index=start_index,
        count=count,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    sort_order: str | Unset = UNSET,
    start_index: int | Unset = UNSET,
    count: int | Unset = UNSET,
) -> Response[Any | ClientCollection]:
    """Return collection of clients

     Returns the collection of clients registered. <p> <b>Authorization:</b> Bearer token with
    clients.read, clients.admin, zones.{zoneId}.admin, or equivalent (SASAdministrators) scope. </p>

    Args:
        filter_ (str | Unset):
        sort_by (str | Unset):
        sort_order (str | Unset):
        start_index (int | Unset):
        count (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ClientCollection]
    """

    kwargs = _get_kwargs(
        filter_=filter_,
        sort_by=sort_by,
        sort_order=sort_order,
        start_index=start_index,
        count=count,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    sort_order: str | Unset = UNSET,
    start_index: int | Unset = UNSET,
    count: int | Unset = UNSET,
) -> Any | ClientCollection | None:
    """Return collection of clients

     Returns the collection of clients registered. <p> <b>Authorization:</b> Bearer token with
    clients.read, clients.admin, zones.{zoneId}.admin, or equivalent (SASAdministrators) scope. </p>

    Args:
        filter_ (str | Unset):
        sort_by (str | Unset):
        sort_order (str | Unset):
        start_index (int | Unset):
        count (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ClientCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            filter_=filter_,
            sort_by=sort_by,
            sort_order=sort_order,
            start_index=start_index,
            count=count,
        )
    ).parsed

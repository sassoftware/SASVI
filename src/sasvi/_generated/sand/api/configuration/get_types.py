# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.type_collection import TypeCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    names_only: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["namesOnly"] = names_only

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/config/types",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> TypeCollection | None:
    if response.status_code == 200:
        response_200 = TypeCollection.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[TypeCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    names_only: bool | Unset = False,
) -> Response[TypeCollection]:
    """Get the configuration for all object and relationship types

     Returns the configuration for all of the object and relationship types.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        names_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[TypeCollection]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        names_only=names_only,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    names_only: bool | Unset = False,
) -> TypeCollection | None:
    """Get the configuration for all object and relationship types

     Returns the configuration for all of the object and relationship types.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        names_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        TypeCollection
    """

    return sync_detailed(
        client=client,
        start=start,
        limit=limit,
        names_only=names_only,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    names_only: bool | Unset = False,
) -> Response[TypeCollection]:
    """Get the configuration for all object and relationship types

     Returns the configuration for all of the object and relationship types.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        names_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[TypeCollection]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        names_only=names_only,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    names_only: bool | Unset = False,
) -> TypeCollection | None:
    """Get the configuration for all object and relationship types

     Returns the configuration for all of the object and relationship types.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        names_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        TypeCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            start=start,
            limit=limit,
            names_only=names_only,
        )
    ).parsed

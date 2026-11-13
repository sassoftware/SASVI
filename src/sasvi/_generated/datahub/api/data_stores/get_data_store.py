# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.data_store import DataStore
from ...types import Response


def _get_kwargs(
    data_store_id: int,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/dataStores/{data_store_id}".format(
            data_store_id=quote(str(data_store_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> DataStore | None:
    if response.status_code == 200:
        response_200 = DataStore.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[DataStore]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    data_store_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DataStore]:
    """Get a data store by ID

     Retrieves a data store that matches the specified data store ID.  The user name and password for the
    data store (required for the Create operation) are not returned in the response.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DataStore]
    """

    kwargs = _get_kwargs(
        data_store_id=data_store_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    data_store_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> DataStore | None:
    """Get a data store by ID

     Retrieves a data store that matches the specified data store ID.  The user name and password for the
    data store (required for the Create operation) are not returned in the response.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DataStore
    """

    return sync_detailed(
        data_store_id=data_store_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    data_store_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DataStore]:
    """Get a data store by ID

     Retrieves a data store that matches the specified data store ID.  The user name and password for the
    data store (required for the Create operation) are not returned in the response.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DataStore]
    """

    kwargs = _get_kwargs(
        data_store_id=data_store_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    data_store_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> DataStore | None:
    """Get a data store by ID

     Retrieves a data store that matches the specified data store ID.  The user name and password for the
    data store (required for the Create operation) are not returned in the response.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DataStore
    """

    return (
        await asyncio_detailed(
            data_store_id=data_store_id,
            client=client,
        )
    ).parsed

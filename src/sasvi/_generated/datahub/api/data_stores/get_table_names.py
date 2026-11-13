# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.sas_error import SasError
from ...types import Response


def _get_kwargs(
    data_store_id: int,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/dataStores/{data_store_id}/tables".format(
            data_store_id=quote(str(data_store_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> SasError | list[str] | None:
    if response.status_code == 200:
        response_200 = cast(list[str], response.json())

        return response_200

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[SasError | list[str]]:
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
) -> Response[SasError | list[str]]:
    """Get all table names from a data store

     Returns a list of all table names from the data store with the specified ID.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | list[str]]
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
) -> SasError | list[str] | None:
    """Get all table names from a data store

     Returns a list of all table names from the data store with the specified ID.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | list[str]
    """

    return sync_detailed(
        data_store_id=data_store_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    data_store_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[SasError | list[str]]:
    """Get all table names from a data store

     Returns a list of all table names from the data store with the specified ID.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | list[str]]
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
) -> SasError | list[str] | None:
    """Get all table names from a data store

     Returns a list of all table names from the data store with the specified ID.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | list[str]
    """

    return (
        await asyncio_detailed(
            data_store_id=data_store_id,
            client=client,
        )
    ).parsed

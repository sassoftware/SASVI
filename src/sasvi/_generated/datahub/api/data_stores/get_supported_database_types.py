# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.data_store_supported_type import DataStoreSupportedType
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    include_all: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["includeAll"] = include_all

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/dataStores/supportedDatabaseTypes",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> list[DataStoreSupportedType] | None:
    if response.status_code == 200:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = DataStoreSupportedType.from_dict(response_200_item_data)

            response_200.append(response_200_item)

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[list[DataStoreSupportedType]]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_all: bool | Unset = False,
) -> Response[list[DataStoreSupportedType]]:
    """Get a list of supported database types

     Retrieves a list of supported database types.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        include_all (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[list[DataStoreSupportedType]]
    """

    kwargs = _get_kwargs(
        include_all=include_all,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    include_all: bool | Unset = False,
) -> list[DataStoreSupportedType] | None:
    """Get a list of supported database types

     Retrieves a list of supported database types.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        include_all (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        list[DataStoreSupportedType]
    """

    return sync_detailed(
        client=client,
        include_all=include_all,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    include_all: bool | Unset = False,
) -> Response[list[DataStoreSupportedType]]:
    """Get a list of supported database types

     Retrieves a list of supported database types.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        include_all (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[list[DataStoreSupportedType]]
    """

    kwargs = _get_kwargs(
        include_all=include_all,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    include_all: bool | Unset = False,
) -> list[DataStoreSupportedType] | None:
    """Get a list of supported database types

     Retrieves a list of supported database types.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        include_all (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        list[DataStoreSupportedType]
    """

    return (
        await asyncio_detailed(
            client=client,
            include_all=include_all,
        )
    ).parsed

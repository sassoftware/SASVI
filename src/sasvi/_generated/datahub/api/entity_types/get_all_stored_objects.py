# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.entity_type import EntityType
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    exclude_unauthorized: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["excludeUnauthorized"] = exclude_unauthorized

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/storedObjects/all",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> list[EntityType] | None:
    if response.status_code == 200:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = EntityType.from_dict(response_200_item_data)

            response_200.append(response_200_item)

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[list[EntityType]]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    exclude_unauthorized: bool | Unset = False,
) -> Response[list[EntityType]]:
    """Get all entity types

     Retrieves all entity types in the full representation.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[list[EntityType]]
    """

    kwargs = _get_kwargs(
        exclude_unauthorized=exclude_unauthorized,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    exclude_unauthorized: bool | Unset = False,
) -> list[EntityType] | None:
    """Get all entity types

     Retrieves all entity types in the full representation.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        list[EntityType]
    """

    return sync_detailed(
        client=client,
        exclude_unauthorized=exclude_unauthorized,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    exclude_unauthorized: bool | Unset = False,
) -> Response[list[EntityType]]:
    """Get all entity types

     Retrieves all entity types in the full representation.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[list[EntityType]]
    """

    kwargs = _get_kwargs(
        exclude_unauthorized=exclude_unauthorized,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    exclude_unauthorized: bool | Unset = False,
) -> list[EntityType] | None:
    """Get all entity types

     Retrieves all entity types in the full representation.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        list[EntityType]
    """

    return (
        await asyncio_detailed(
            client=client,
            exclude_unauthorized=exclude_unauthorized,
        )
    ).parsed

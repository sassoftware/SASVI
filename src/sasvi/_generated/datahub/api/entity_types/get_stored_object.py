# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.entity_type import EntityType
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entity_type_id: str,
    *,
    exclude_unauthorized: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["excludeUnauthorized"] = exclude_unauthorized

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/storedObjects/{entity_type_id}".format(
            entity_type_id=quote(str(entity_type_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> EntityType | SasError | None:
    if response.status_code == 200:
        response_200 = EntityType.from_dict(response.json())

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
) -> Response[EntityType | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    entity_type_id: str,
    *,
    client: AuthenticatedClient | Client,
    exclude_unauthorized: bool | Unset = False,
) -> Response[EntityType | SasError]:
    """Get an entity type object by ID

     Retrieves an entity type by ID. An entity type is the metadata that is associated with documents.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        entity_type_id (str):
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntityType | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_id=entity_type_id,
        exclude_unauthorized=exclude_unauthorized,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entity_type_id: str,
    *,
    client: AuthenticatedClient | Client,
    exclude_unauthorized: bool | Unset = False,
) -> EntityType | SasError | None:
    """Get an entity type object by ID

     Retrieves an entity type by ID. An entity type is the metadata that is associated with documents.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        entity_type_id (str):
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EntityType | SasError
    """

    return sync_detailed(
        entity_type_id=entity_type_id,
        client=client,
        exclude_unauthorized=exclude_unauthorized,
    ).parsed


async def asyncio_detailed(
    entity_type_id: str,
    *,
    client: AuthenticatedClient | Client,
    exclude_unauthorized: bool | Unset = False,
) -> Response[EntityType | SasError]:
    """Get an entity type object by ID

     Retrieves an entity type by ID. An entity type is the metadata that is associated with documents.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        entity_type_id (str):
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntityType | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_id=entity_type_id,
        exclude_unauthorized=exclude_unauthorized,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_id: str,
    *,
    client: AuthenticatedClient | Client,
    exclude_unauthorized: bool | Unset = False,
) -> EntityType | SasError | None:
    """Get an entity type object by ID

     Retrieves an entity type by ID. An entity type is the metadata that is associated with documents.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        entity_type_id (str):
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EntityType | SasError
    """

    return (
        await asyncio_detailed(
            entity_type_id=entity_type_id,
            client=client,
            exclude_unauthorized=exclude_unauthorized,
        )
    ).parsed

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
    body: Any | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/admin/storedObjects/{entity_type_id}/reconstruct".format(
            entity_type_id=quote(str(entity_type_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> EntityType | SasError | None:
    if response.status_code == 200:
        response_200 = EntityType.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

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
    body: Any | Unset = UNSET,
) -> Response[EntityType | SasError]:
    """Trigger entity type metadata reconstruction

     Synchronizes an entity type's field metadata with the schema for the database table that contains
    the entity type's records. This can be used to repair the entity type's metadata if the table that
    backs the entity type changes. Care should be taken when using this operation as it does not
    automatically update other services in SAS Visual Investigator to reflect the metadata changes.
    Users who do not understand how their metadata is used in SAS Visual Investigator or are not
    prepared to repair inconsistencies downstream from Data Hub are not advised to use this endpoint.
    The request body should be empty.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        entity_type_id (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntityType | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_id=entity_type_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entity_type_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
) -> EntityType | SasError | None:
    """Trigger entity type metadata reconstruction

     Synchronizes an entity type's field metadata with the schema for the database table that contains
    the entity type's records. This can be used to repair the entity type's metadata if the table that
    backs the entity type changes. Care should be taken when using this operation as it does not
    automatically update other services in SAS Visual Investigator to reflect the metadata changes.
    Users who do not understand how their metadata is used in SAS Visual Investigator or are not
    prepared to repair inconsistencies downstream from Data Hub are not advised to use this endpoint.
    The request body should be empty.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        entity_type_id (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EntityType | SasError
    """

    return sync_detailed(
        entity_type_id=entity_type_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    entity_type_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
) -> Response[EntityType | SasError]:
    """Trigger entity type metadata reconstruction

     Synchronizes an entity type's field metadata with the schema for the database table that contains
    the entity type's records. This can be used to repair the entity type's metadata if the table that
    backs the entity type changes. Care should be taken when using this operation as it does not
    automatically update other services in SAS Visual Investigator to reflect the metadata changes.
    Users who do not understand how their metadata is used in SAS Visual Investigator or are not
    prepared to repair inconsistencies downstream from Data Hub are not advised to use this endpoint.
    The request body should be empty.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        entity_type_id (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntityType | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_id=entity_type_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
) -> EntityType | SasError | None:
    """Trigger entity type metadata reconstruction

     Synchronizes an entity type's field metadata with the schema for the database table that contains
    the entity type's records. This can be used to repair the entity type's metadata if the table that
    backs the entity type changes. Care should be taken when using this operation as it does not
    automatically update other services in SAS Visual Investigator to reflect the metadata changes.
    Users who do not understand how their metadata is used in SAS Visual Investigator or are not
    prepared to repair inconsistencies downstream from Data Hub are not advised to use this endpoint.
    The request body should be empty.
    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    Args:
        entity_type_id (str):
        body (Any | Unset):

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
            body=body,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.count_links_result_collection import CountLinksResultCollection
from ...models.get_count_links_accept_item import (
    GetCountLinksAcceptItem,
)
from ...models.sas_error import SasError
from ...types import UNSET, Response


def _get_kwargs(
    *,
    entity_type_name: str,
    entity_id: str,
    accept_item: GetCountLinksAcceptItem,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["entityTypeName"] = entity_type_name

    params["entityId"] = entity_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/links/count",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> CountLinksResultCollection | SasError | None:
    if response.status_code == 200:
        response_200 = CountLinksResultCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[CountLinksResultCollection | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    entity_type_name: str,
    entity_id: str,
    accept_item: GetCountLinksAcceptItem,
) -> Response[CountLinksResultCollection | SasError]:
    """Get a count of the number of links between an entity and its related entities

     For a given entityTypeName and entityId, searches for all related entities and returns a summary of
    the total  number of links found for each related entity type. This method finds all links that are
    related to an entity  and from an entity.

    Args:
        entity_type_name (str):
        entity_id (str):
        accept_item (GetCountLinksAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CountLinksResultCollection | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        entity_id=entity_id,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    entity_type_name: str,
    entity_id: str,
    accept_item: GetCountLinksAcceptItem,
) -> CountLinksResultCollection | SasError | None:
    """Get a count of the number of links between an entity and its related entities

     For a given entityTypeName and entityId, searches for all related entities and returns a summary of
    the total  number of links found for each related entity type. This method finds all links that are
    related to an entity  and from an entity.

    Args:
        entity_type_name (str):
        entity_id (str):
        accept_item (GetCountLinksAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CountLinksResultCollection | SasError
    """

    return sync_detailed(
        client=client,
        entity_type_name=entity_type_name,
        entity_id=entity_id,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    entity_type_name: str,
    entity_id: str,
    accept_item: GetCountLinksAcceptItem,
) -> Response[CountLinksResultCollection | SasError]:
    """Get a count of the number of links between an entity and its related entities

     For a given entityTypeName and entityId, searches for all related entities and returns a summary of
    the total  number of links found for each related entity type. This method finds all links that are
    related to an entity  and from an entity.

    Args:
        entity_type_name (str):
        entity_id (str):
        accept_item (GetCountLinksAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CountLinksResultCollection | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        entity_id=entity_id,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    entity_type_name: str,
    entity_id: str,
    accept_item: GetCountLinksAcceptItem,
) -> CountLinksResultCollection | SasError | None:
    """Get a count of the number of links between an entity and its related entities

     For a given entityTypeName and entityId, searches for all related entities and returns a summary of
    the total  number of links found for each related entity type. This method finds all links that are
    related to an entity  and from an entity.

    Args:
        entity_type_name (str):
        entity_id (str):
        accept_item (GetCountLinksAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CountLinksResultCollection | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            entity_type_name=entity_type_name,
            entity_id=entity_id,
            accept_item=accept_item,
        )
    ).parsed

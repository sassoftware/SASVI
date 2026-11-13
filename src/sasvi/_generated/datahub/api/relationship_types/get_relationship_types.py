# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_relationship_types_type import (
    GetRelationshipTypesType,
)
from ...models.relationship_type import RelationshipType
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    type_: GetRelationshipTypesType | Unset = UNSET,
    qualified_name: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_type_: str | Unset = UNSET
    if not isinstance(type_, Unset):
        json_type_ = type_

    params["type"] = json_type_

    params["qualifiedName"] = qualified_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/relationships",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> RelationshipType | SasError | None:
    if response.status_code == 200:
        response_200 = RelationshipType.from_dict(response.json())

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
) -> Response[RelationshipType | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    type_: GetRelationshipTypesType | Unset = UNSET,
    qualified_name: str | Unset = UNSET,
) -> Response[RelationshipType | SasError]:
    """Get a single relationship type or an array of relationship types

     Depending on the query parameter used, returns either a single relationship by qualified name or all
    relationships of a given type.  Using both query parameters in a single request is not supported.
    Use the "qualifiedName" parameter when the looking up an individual relationship by its qualified
    name.  The qualified name can be determined from the "qualifiedName" property in the relationship
    type or by constructing one.
    Use the "type" parameter when looking up all relationships of a given type.

    Args:
        type_ (GetRelationshipTypesType | Unset):
        qualified_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[RelationshipType | SasError]
    """

    kwargs = _get_kwargs(
        type_=type_,
        qualified_name=qualified_name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    type_: GetRelationshipTypesType | Unset = UNSET,
    qualified_name: str | Unset = UNSET,
) -> RelationshipType | SasError | None:
    """Get a single relationship type or an array of relationship types

     Depending on the query parameter used, returns either a single relationship by qualified name or all
    relationships of a given type.  Using both query parameters in a single request is not supported.
    Use the "qualifiedName" parameter when the looking up an individual relationship by its qualified
    name.  The qualified name can be determined from the "qualifiedName" property in the relationship
    type or by constructing one.
    Use the "type" parameter when looking up all relationships of a given type.

    Args:
        type_ (GetRelationshipTypesType | Unset):
        qualified_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        RelationshipType | SasError
    """

    return sync_detailed(
        client=client,
        type_=type_,
        qualified_name=qualified_name,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    type_: GetRelationshipTypesType | Unset = UNSET,
    qualified_name: str | Unset = UNSET,
) -> Response[RelationshipType | SasError]:
    """Get a single relationship type or an array of relationship types

     Depending on the query parameter used, returns either a single relationship by qualified name or all
    relationships of a given type.  Using both query parameters in a single request is not supported.
    Use the "qualifiedName" parameter when the looking up an individual relationship by its qualified
    name.  The qualified name can be determined from the "qualifiedName" property in the relationship
    type or by constructing one.
    Use the "type" parameter when looking up all relationships of a given type.

    Args:
        type_ (GetRelationshipTypesType | Unset):
        qualified_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[RelationshipType | SasError]
    """

    kwargs = _get_kwargs(
        type_=type_,
        qualified_name=qualified_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    type_: GetRelationshipTypesType | Unset = UNSET,
    qualified_name: str | Unset = UNSET,
) -> RelationshipType | SasError | None:
    """Get a single relationship type or an array of relationship types

     Depending on the query parameter used, returns either a single relationship by qualified name or all
    relationships of a given type.  Using both query parameters in a single request is not supported.
    Use the "qualifiedName" parameter when the looking up an individual relationship by its qualified
    name.  The qualified name can be determined from the "qualifiedName" property in the relationship
    type or by constructing one.
    Use the "type" parameter when looking up all relationships of a given type.

    Args:
        type_ (GetRelationshipTypesType | Unset):
        qualified_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        RelationshipType | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            type_=type_,
            qualified_name=qualified_name,
        )
    ).parsed

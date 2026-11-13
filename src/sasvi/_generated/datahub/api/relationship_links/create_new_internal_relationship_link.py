# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.relationship_link import RelationshipLink
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: RelationshipLink | Unset = UNSET,
    include_entity_labels: bool = False,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["includeEntityLabels"] = include_entity_labels

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/links",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> RelationshipLink | SasError | None:
    if response.status_code == 201:
        response_201 = RelationshipLink.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[RelationshipLink | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RelationshipLink | Unset = UNSET,
    include_entity_labels: bool = False,
) -> Response[RelationshipLink | SasError]:
    """Create a new relationship link between two documents

     Creates a new relationship link between two documents. A link is an instance of a relationship type.
    A relationship type that describes the link must already exist. The relationship type must have an
    internal bridge table to create links.

    Args:
        include_entity_labels (bool):  Default: False.
        body (RelationshipLink | Unset): A link between two documents as defined by a relationship
            type. If a field is masked, its value will not appear in the `fieldValues` object.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[RelationshipLink | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        include_entity_labels=include_entity_labels,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: RelationshipLink | Unset = UNSET,
    include_entity_labels: bool = False,
) -> RelationshipLink | SasError | None:
    """Create a new relationship link between two documents

     Creates a new relationship link between two documents. A link is an instance of a relationship type.
    A relationship type that describes the link must already exist. The relationship type must have an
    internal bridge table to create links.

    Args:
        include_entity_labels (bool):  Default: False.
        body (RelationshipLink | Unset): A link between two documents as defined by a relationship
            type. If a field is masked, its value will not appear in the `fieldValues` object.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        RelationshipLink | SasError
    """

    return sync_detailed(
        client=client,
        body=body,
        include_entity_labels=include_entity_labels,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RelationshipLink | Unset = UNSET,
    include_entity_labels: bool = False,
) -> Response[RelationshipLink | SasError]:
    """Create a new relationship link between two documents

     Creates a new relationship link between two documents. A link is an instance of a relationship type.
    A relationship type that describes the link must already exist. The relationship type must have an
    internal bridge table to create links.

    Args:
        include_entity_labels (bool):  Default: False.
        body (RelationshipLink | Unset): A link between two documents as defined by a relationship
            type. If a field is masked, its value will not appear in the `fieldValues` object.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[RelationshipLink | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        include_entity_labels=include_entity_labels,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RelationshipLink | Unset = UNSET,
    include_entity_labels: bool = False,
) -> RelationshipLink | SasError | None:
    """Create a new relationship link between two documents

     Creates a new relationship link between two documents. A link is an instance of a relationship type.
    A relationship type that describes the link must already exist. The relationship type must have an
    internal bridge table to create links.

    Args:
        include_entity_labels (bool):  Default: False.
        body (RelationshipLink | Unset): A link between two documents as defined by a relationship
            type. If a field is masked, its value will not appear in the `fieldValues` object.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        RelationshipLink | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            include_entity_labels=include_entity_labels,
        )
    ).parsed

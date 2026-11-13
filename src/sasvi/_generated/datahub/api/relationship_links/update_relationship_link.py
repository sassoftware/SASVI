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
    relationship_name: str,
    from_entity_type_name: str,
    from_entity_id: str,
    to_entity_type_name: str,
    to_entity_id: str,
    include_entity_labels: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    params: dict[str, Any] = {}

    params["relationshipName"] = relationship_name

    params["fromEntityTypeName"] = from_entity_type_name

    params["fromEntityId"] = from_entity_id

    params["toEntityTypeName"] = to_entity_type_name

    params["toEntityId"] = to_entity_id

    params["includeEntityLabels"] = include_entity_labels

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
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
    if response.status_code == 200:
        response_200 = RelationshipLink.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if response.status_code == 412:
        response_412 = errors.parse_error_model(SasError, response)

        return response_412

    if response.status_code == 428:
        response_428 = errors.parse_error_model(SasError, response)

        return response_428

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
    relationship_name: str,
    from_entity_type_name: str,
    from_entity_id: str,
    to_entity_type_name: str,
    to_entity_id: str,
    include_entity_labels: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> Response[RelationshipLink | SasError]:
    """Update a relationship link

     Updates an existing relationship link where the relationship type has an internal bridge table.

    Args:
        relationship_name (str):
        from_entity_type_name (str):
        from_entity_id (str):
        to_entity_type_name (str):
        to_entity_id (str):
        include_entity_labels (bool | Unset):  Default: False.
        if_match (str | Unset):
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
        relationship_name=relationship_name,
        from_entity_type_name=from_entity_type_name,
        from_entity_id=from_entity_id,
        to_entity_type_name=to_entity_type_name,
        to_entity_id=to_entity_id,
        include_entity_labels=include_entity_labels,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: RelationshipLink | Unset = UNSET,
    relationship_name: str,
    from_entity_type_name: str,
    from_entity_id: str,
    to_entity_type_name: str,
    to_entity_id: str,
    include_entity_labels: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> RelationshipLink | SasError | None:
    """Update a relationship link

     Updates an existing relationship link where the relationship type has an internal bridge table.

    Args:
        relationship_name (str):
        from_entity_type_name (str):
        from_entity_id (str):
        to_entity_type_name (str):
        to_entity_id (str):
        include_entity_labels (bool | Unset):  Default: False.
        if_match (str | Unset):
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
        relationship_name=relationship_name,
        from_entity_type_name=from_entity_type_name,
        from_entity_id=from_entity_id,
        to_entity_type_name=to_entity_type_name,
        to_entity_id=to_entity_id,
        include_entity_labels=include_entity_labels,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RelationshipLink | Unset = UNSET,
    relationship_name: str,
    from_entity_type_name: str,
    from_entity_id: str,
    to_entity_type_name: str,
    to_entity_id: str,
    include_entity_labels: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> Response[RelationshipLink | SasError]:
    """Update a relationship link

     Updates an existing relationship link where the relationship type has an internal bridge table.

    Args:
        relationship_name (str):
        from_entity_type_name (str):
        from_entity_id (str):
        to_entity_type_name (str):
        to_entity_id (str):
        include_entity_labels (bool | Unset):  Default: False.
        if_match (str | Unset):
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
        relationship_name=relationship_name,
        from_entity_type_name=from_entity_type_name,
        from_entity_id=from_entity_id,
        to_entity_type_name=to_entity_type_name,
        to_entity_id=to_entity_id,
        include_entity_labels=include_entity_labels,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RelationshipLink | Unset = UNSET,
    relationship_name: str,
    from_entity_type_name: str,
    from_entity_id: str,
    to_entity_type_name: str,
    to_entity_id: str,
    include_entity_labels: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> RelationshipLink | SasError | None:
    """Update a relationship link

     Updates an existing relationship link where the relationship type has an internal bridge table.

    Args:
        relationship_name (str):
        from_entity_type_name (str):
        from_entity_id (str):
        to_entity_type_name (str):
        to_entity_id (str):
        include_entity_labels (bool | Unset):  Default: False.
        if_match (str | Unset):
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
            relationship_name=relationship_name,
            from_entity_type_name=from_entity_type_name,
            from_entity_id=from_entity_id,
            to_entity_type_name=to_entity_type_name,
            to_entity_id=to_entity_id,
            include_entity_labels=include_entity_labels,
            if_match=if_match,
        )
    ).parsed

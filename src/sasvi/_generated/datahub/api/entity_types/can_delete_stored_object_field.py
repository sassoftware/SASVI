# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.can_delete_stored_object_field_response_200_item import (
    CanDeleteStoredObjectFieldResponse200Item,
)
from ...models.field_deletion_error import FieldDeletionError
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    name: str,
    field: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["name"] = name

    params["field"] = field

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/storedObjects/dryRunDelete",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item] | None:
    if response.status_code == 200:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = CanDeleteStoredObjectFieldResponse200Item.from_dict(
                response_200_item_data
            )

            response_200.append(response_200_item)

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(FieldDeletionError, response)

        return response_400

    if response.status_code == 403:
        response_403 = errors.parse_error_model(SasError, response)

        return response_403

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item]]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    name: str,
    field: str | Unset = UNSET,
) -> Response[FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item]]:
    """Validate entity type or field deletion

     With field supplied, checks whether an entity or child-entity field can be deleted without
    changing metadata or data. Success returns HTTP 200 with no body. Blocking references return
    DH3353 using the same representation as DELETE. A successful preflight does not guarantee that
    a later deletion will succeed. DELETE repeats validation. Both field-deletion capabilities are
    required.
    Without field, returns the existing entity-type deletion warnings instead.

    Args:
        name (str):
        field (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item]]
    """

    kwargs = _get_kwargs(
        name=name,
        field=field,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    name: str,
    field: str | Unset = UNSET,
) -> FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item] | None:
    """Validate entity type or field deletion

     With field supplied, checks whether an entity or child-entity field can be deleted without
    changing metadata or data. Success returns HTTP 200 with no body. Blocking references return
    DH3353 using the same representation as DELETE. A successful preflight does not guarantee that
    a later deletion will succeed. DELETE repeats validation. Both field-deletion capabilities are
    required.
    Without field, returns the existing entity-type deletion warnings instead.

    Args:
        name (str):
        field (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item]
    """

    return sync_detailed(
        client=client,
        name=name,
        field=field,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    name: str,
    field: str | Unset = UNSET,
) -> Response[FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item]]:
    """Validate entity type or field deletion

     With field supplied, checks whether an entity or child-entity field can be deleted without
    changing metadata or data. Success returns HTTP 200 with no body. Blocking references return
    DH3353 using the same representation as DELETE. A successful preflight does not guarantee that
    a later deletion will succeed. DELETE repeats validation. Both field-deletion capabilities are
    required.
    Without field, returns the existing entity-type deletion warnings instead.

    Args:
        name (str):
        field (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item]]
    """

    kwargs = _get_kwargs(
        name=name,
        field=field,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    name: str,
    field: str | Unset = UNSET,
) -> FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item] | None:
    """Validate entity type or field deletion

     With field supplied, checks whether an entity or child-entity field can be deleted without
    changing metadata or data. Success returns HTTP 200 with no body. Blocking references return
    DH3353 using the same representation as DELETE. A successful preflight does not guarantee that
    a later deletion will succeed. DELETE repeats validation. Both field-deletion capabilities are
    required.
    Without field, returns the existing entity-type deletion warnings instead.

    Args:
        name (str):
        field (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FieldDeletionError | SasError | list[CanDeleteStoredObjectFieldResponse200Item]
    """

    return (
        await asyncio_detailed(
            client=client,
            name=name,
            field=field,
        )
    ).parsed

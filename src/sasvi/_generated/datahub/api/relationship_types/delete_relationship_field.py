# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.field_deletion_error import FieldDeletionError
from ...models.sas_error import SasError
from ...types import Response


def _get_kwargs(
    relationship_type_id: int,
    field_name: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/admin/relationships/{relationship_type_id}/{field_name}".format(
            relationship_type_id=quote(str(relationship_type_id), safe=""),
            field_name=quote(str(field_name), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | FieldDeletionError | SasError | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
) -> Response[Any | FieldDeletionError | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    relationship_type_id: int,
    field_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | FieldDeletionError | SasError]:
    """Delete a relationship field

     Deletes an unreferenced field on a link relationship. For internal relationships the managed
    column is also dropped. For external relationships the source column is unchanged.
    Both svi.administration.core_metadata and svi.administration.fields.delete are required.
    DELETE repeats dependency validation even if a preflight check previously succeeded.

    Args:
        relationship_type_id (int):
        field_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | FieldDeletionError | SasError]
    """

    kwargs = _get_kwargs(
        relationship_type_id=relationship_type_id,
        field_name=field_name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    relationship_type_id: int,
    field_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | FieldDeletionError | SasError | None:
    """Delete a relationship field

     Deletes an unreferenced field on a link relationship. For internal relationships the managed
    column is also dropped. For external relationships the source column is unchanged.
    Both svi.administration.core_metadata and svi.administration.fields.delete are required.
    DELETE repeats dependency validation even if a preflight check previously succeeded.

    Args:
        relationship_type_id (int):
        field_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | FieldDeletionError | SasError
    """

    return sync_detailed(
        relationship_type_id=relationship_type_id,
        field_name=field_name,
        client=client,
    ).parsed


async def asyncio_detailed(
    relationship_type_id: int,
    field_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | FieldDeletionError | SasError]:
    """Delete a relationship field

     Deletes an unreferenced field on a link relationship. For internal relationships the managed
    column is also dropped. For external relationships the source column is unchanged.
    Both svi.administration.core_metadata and svi.administration.fields.delete are required.
    DELETE repeats dependency validation even if a preflight check previously succeeded.

    Args:
        relationship_type_id (int):
        field_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | FieldDeletionError | SasError]
    """

    kwargs = _get_kwargs(
        relationship_type_id=relationship_type_id,
        field_name=field_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    relationship_type_id: int,
    field_name: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | FieldDeletionError | SasError | None:
    """Delete a relationship field

     Deletes an unreferenced field on a link relationship. For internal relationships the managed
    column is also dropped. For external relationships the source column is unchanged.
    Both svi.administration.core_metadata and svi.administration.fields.delete are required.
    DELETE repeats dependency validation even if a preflight check previously succeeded.

    Args:
        relationship_type_id (int):
        field_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | FieldDeletionError | SasError
    """

    return (
        await asyncio_detailed(
            relationship_type_id=relationship_type_id,
            field_name=field_name,
            client=client,
        )
    ).parsed

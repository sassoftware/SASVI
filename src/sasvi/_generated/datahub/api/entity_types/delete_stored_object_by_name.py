# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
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
        "method": "delete",
        "url": "/admin/storedObjects",
        "params": params,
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
    *,
    client: AuthenticatedClient | Client,
    name: str,
    field: str | Unset = UNSET,
) -> Response[Any | FieldDeletionError | SasError]:
    """Delete an entity type or field by name

     Deletes an entity type by name. An entity type is the metadata that is associated with documents.
    When a field is supplied, only that field is deleted. For internal entities this also drops its
    managed column. For external entities it removes metadata without altering the source column.
    Child entity fields are addressed using the child entity name. Blocking dependencies return
    HTTP 400 with error code DH3353 and structured references. Validation is authoritative at deletion.

    **Warning:** When field is omitted, the entire entity type is deleted. Clients that intend to
    delete a field must always supply it.

    Args:
        name (str):
        field (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | FieldDeletionError | SasError]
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
) -> Any | FieldDeletionError | SasError | None:
    """Delete an entity type or field by name

     Deletes an entity type by name. An entity type is the metadata that is associated with documents.
    When a field is supplied, only that field is deleted. For internal entities this also drops its
    managed column. For external entities it removes metadata without altering the source column.
    Child entity fields are addressed using the child entity name. Blocking dependencies return
    HTTP 400 with error code DH3353 and structured references. Validation is authoritative at deletion.

    **Warning:** When field is omitted, the entire entity type is deleted. Clients that intend to
    delete a field must always supply it.

    Args:
        name (str):
        field (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | FieldDeletionError | SasError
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
) -> Response[Any | FieldDeletionError | SasError]:
    """Delete an entity type or field by name

     Deletes an entity type by name. An entity type is the metadata that is associated with documents.
    When a field is supplied, only that field is deleted. For internal entities this also drops its
    managed column. For external entities it removes metadata without altering the source column.
    Child entity fields are addressed using the child entity name. Blocking dependencies return
    HTTP 400 with error code DH3353 and structured references. Validation is authoritative at deletion.

    **Warning:** When field is omitted, the entire entity type is deleted. Clients that intend to
    delete a field must always supply it.

    Args:
        name (str):
        field (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | FieldDeletionError | SasError]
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
) -> Any | FieldDeletionError | SasError | None:
    """Delete an entity type or field by name

     Deletes an entity type by name. An entity type is the metadata that is associated with documents.
    When a field is supplied, only that field is deleted. For internal entities this also drops its
    managed column. For external entities it removes metadata without altering the source column.
    Child entity fields are addressed using the child entity name. Blocking dependencies return
    HTTP 400 with error code DH3353 and structured references. Validation is authoritative at deletion.

    **Warning:** When field is omitted, the entire entity type is deleted. Clients that intend to
    delete a field must always supply it.

    Args:
        name (str):
        field (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | FieldDeletionError | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            name=name,
            field=field,
        )
    ).parsed

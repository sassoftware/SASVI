# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.field_value import FieldValue
from ...models.sas_error import SasError
from ...types import UNSET, Response


def _get_kwargs(
    field_name: str,
    *,
    field_id: str,
    version: int,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["_id"] = field_id

    params["version"] = version

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/links/history/@item/fields/{field_name}".format(
            field_name=quote(str(field_name), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> FieldValue | SasError | None:
    if response.status_code == 200:
        response_200 = FieldValue.from_dict(response.json())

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
) -> Response[FieldValue | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    field_name: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    version: int,
) -> Response[FieldValue | SasError]:
    """Get historical field value for a relationship link

     Retrieves a representation of a field value for a relationship link at a certain point in its
    history. If the field is currently configured for masking, and if the requesting user is authorized
    to reveal the value of the masked field, the raw unmasked value of the field is returned. If the
    field is currently configured for masking and the requesting user is not authorized to reveal the
    value of the masked field, the result is an error.

    Args:
        field_name (str):
        field_id (str):
        version (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FieldValue | SasError]
    """

    kwargs = _get_kwargs(
        field_name=field_name,
        field_id=field_id,
        version=version,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    field_name: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    version: int,
) -> FieldValue | SasError | None:
    """Get historical field value for a relationship link

     Retrieves a representation of a field value for a relationship link at a certain point in its
    history. If the field is currently configured for masking, and if the requesting user is authorized
    to reveal the value of the masked field, the raw unmasked value of the field is returned. If the
    field is currently configured for masking and the requesting user is not authorized to reveal the
    value of the masked field, the result is an error.

    Args:
        field_name (str):
        field_id (str):
        version (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FieldValue | SasError
    """

    return sync_detailed(
        field_name=field_name,
        client=client,
        field_id=field_id,
        version=version,
    ).parsed


async def asyncio_detailed(
    field_name: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    version: int,
) -> Response[FieldValue | SasError]:
    """Get historical field value for a relationship link

     Retrieves a representation of a field value for a relationship link at a certain point in its
    history. If the field is currently configured for masking, and if the requesting user is authorized
    to reveal the value of the masked field, the raw unmasked value of the field is returned. If the
    field is currently configured for masking and the requesting user is not authorized to reveal the
    value of the masked field, the result is an error.

    Args:
        field_name (str):
        field_id (str):
        version (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FieldValue | SasError]
    """

    kwargs = _get_kwargs(
        field_name=field_name,
        field_id=field_id,
        version=version,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    field_name: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    version: int,
) -> FieldValue | SasError | None:
    """Get historical field value for a relationship link

     Retrieves a representation of a field value for a relationship link at a certain point in its
    history. If the field is currently configured for masking, and if the requesting user is authorized
    to reveal the value of the masked field, the raw unmasked value of the field is returned. If the
    field is currently configured for masking and the requesting user is not authorized to reveal the
    value of the masked field, the result is an error.

    Args:
        field_name (str):
        field_id (str):
        version (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FieldValue | SasError
    """

    return (
        await asyncio_detailed(
            field_name=field_name,
            client=client,
            field_id=field_id,
            version=version,
        )
    ).parsed

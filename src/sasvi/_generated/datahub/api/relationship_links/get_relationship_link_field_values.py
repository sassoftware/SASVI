# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.field_value_collection import FieldValueCollection
from ...models.sas_error import SasError
from ...types import UNSET, Response


def _get_kwargs(
    *,
    field_id: str,
    field_name: list[str],
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["_id"] = field_id

    json_field_name = field_name

    params["fieldName"] = json_field_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/links/@item/fields",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> FieldValueCollection | SasError | None:
    if response.status_code == 200:
        response_200 = FieldValueCollection.from_dict(response.json())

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
) -> Response[FieldValueCollection | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    field_name: list[str],
) -> Response[FieldValueCollection | SasError]:
    """Get field values for a relationship link

     Retrieves a representation of multiple field values for a relationship link. If any of the fields is
    configured for masking, and if the requesting user is authorized to reveal the value of the masked
    field, the raw unmasked value of the field is returned. If any of the fields are configured for
    masking and the requesting user is not authorized to reveal the value of the masked field, the value
    will be omitted from the response.

    Args:
        field_id (str):
        field_name (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FieldValueCollection | SasError]
    """

    kwargs = _get_kwargs(
        field_id=field_id,
        field_name=field_name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    field_name: list[str],
) -> FieldValueCollection | SasError | None:
    """Get field values for a relationship link

     Retrieves a representation of multiple field values for a relationship link. If any of the fields is
    configured for masking, and if the requesting user is authorized to reveal the value of the masked
    field, the raw unmasked value of the field is returned. If any of the fields are configured for
    masking and the requesting user is not authorized to reveal the value of the masked field, the value
    will be omitted from the response.

    Args:
        field_id (str):
        field_name (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FieldValueCollection | SasError
    """

    return sync_detailed(
        client=client,
        field_id=field_id,
        field_name=field_name,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    field_name: list[str],
) -> Response[FieldValueCollection | SasError]:
    """Get field values for a relationship link

     Retrieves a representation of multiple field values for a relationship link. If any of the fields is
    configured for masking, and if the requesting user is authorized to reveal the value of the masked
    field, the raw unmasked value of the field is returned. If any of the fields are configured for
    masking and the requesting user is not authorized to reveal the value of the masked field, the value
    will be omitted from the response.

    Args:
        field_id (str):
        field_name (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FieldValueCollection | SasError]
    """

    kwargs = _get_kwargs(
        field_id=field_id,
        field_name=field_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    field_name: list[str],
) -> FieldValueCollection | SasError | None:
    """Get field values for a relationship link

     Retrieves a representation of multiple field values for a relationship link. If any of the fields is
    configured for masking, and if the requesting user is authorized to reveal the value of the masked
    field, the raw unmasked value of the field is returned. If any of the fields are configured for
    masking and the requesting user is not authorized to reveal the value of the masked field, the value
    will be omitted from the response.

    Args:
        field_id (str):
        field_name (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FieldValueCollection | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            field_id=field_id,
            field_name=field_name,
        )
    ).parsed

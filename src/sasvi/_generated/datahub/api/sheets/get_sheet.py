# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.sas_error import SasError
from ...models.sheet import Sheet
from ...types import Response


def _get_kwargs(
    object_type_name: str,
    object_id: str,
    sheet_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{object_type_name}/{object_id}/sheets/{sheet_id}".format(
            object_type_name=quote(str(object_type_name), safe=""),
            object_id=quote(str(object_id), safe=""),
            sheet_id=quote(str(sheet_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> SasError | Sheet | None:
    if response.status_code == 200:
        response_200 = Sheet.from_dict(response.json())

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
) -> Response[SasError | Sheet]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    object_type_name: str,
    object_id: str,
    sheet_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[SasError | Sheet]:
    """Get a sheet

     Retrieves a sheet with the given ID from the object that is specified in the path.
    To modify a sheet, update the sheets property on the object using a separate endpoint.

    Args:
        object_type_name (str):
        object_id (str):
        sheet_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | Sheet]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        sheet_id=sheet_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    object_type_name: str,
    object_id: str,
    sheet_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> SasError | Sheet | None:
    """Get a sheet

     Retrieves a sheet with the given ID from the object that is specified in the path.
    To modify a sheet, update the sheets property on the object using a separate endpoint.

    Args:
        object_type_name (str):
        object_id (str):
        sheet_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | Sheet
    """

    return sync_detailed(
        object_type_name=object_type_name,
        object_id=object_id,
        sheet_id=sheet_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    object_id: str,
    sheet_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[SasError | Sheet]:
    """Get a sheet

     Retrieves a sheet with the given ID from the object that is specified in the path.
    To modify a sheet, update the sheets property on the object using a separate endpoint.

    Args:
        object_type_name (str):
        object_id (str):
        sheet_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | Sheet]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        sheet_id=sheet_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    object_id: str,
    sheet_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> SasError | Sheet | None:
    """Get a sheet

     Retrieves a sheet with the given ID from the object that is specified in the path.
    To modify a sheet, update the sheets property on the object using a separate endpoint.

    Args:
        object_type_name (str):
        object_id (str):
        sheet_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | Sheet
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            object_id=object_id,
            sheet_id=sheet_id,
            client=client,
        )
    ).parsed

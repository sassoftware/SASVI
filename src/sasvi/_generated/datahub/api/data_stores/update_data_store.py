# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.data_store import DataStore
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    data_store_id: int,
    *,
    body: DataStore,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/admin/dataStores/{data_store_id}".format(
            data_store_id=quote(str(data_store_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> DataStore | SasError | None:
    if response.status_code == 200:
        response_200 = DataStore.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if response.status_code == 412:
        response_412 = errors.parse_error_model(SasError, response)

        return response_412

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[DataStore | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    data_store_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: DataStore,
    if_match: str | Unset = UNSET,
) -> Response[DataStore | SasError]:
    """Update a data store by ID

     Updates the data store with the specified ID to the data store definition that is contained in the
    request body.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):
        if_match (str | Unset):
        body (DataStore): Information that is used for connecting to a database such as Oracle or
            SQL Server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DataStore | SasError]
    """

    kwargs = _get_kwargs(
        data_store_id=data_store_id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    data_store_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: DataStore,
    if_match: str | Unset = UNSET,
) -> DataStore | SasError | None:
    """Update a data store by ID

     Updates the data store with the specified ID to the data store definition that is contained in the
    request body.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):
        if_match (str | Unset):
        body (DataStore): Information that is used for connecting to a database such as Oracle or
            SQL Server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DataStore | SasError
    """

    return sync_detailed(
        data_store_id=data_store_id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    data_store_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: DataStore,
    if_match: str | Unset = UNSET,
) -> Response[DataStore | SasError]:
    """Update a data store by ID

     Updates the data store with the specified ID to the data store definition that is contained in the
    request body.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):
        if_match (str | Unset):
        body (DataStore): Information that is used for connecting to a database such as Oracle or
            SQL Server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DataStore | SasError]
    """

    kwargs = _get_kwargs(
        data_store_id=data_store_id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    data_store_id: int,
    *,
    client: AuthenticatedClient | Client,
    body: DataStore,
    if_match: str | Unset = UNSET,
) -> DataStore | SasError | None:
    """Update a data store by ID

     Updates the data store with the specified ID to the data store definition that is contained in the
    request body.
    This endpoint requires the "svi.administration.core_metadata" capability.

    Args:
        data_store_id (int):
        if_match (str | Unset):
        body (DataStore): Information that is used for connecting to a database such as Oracle or
            SQL Server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DataStore | SasError
    """

    return (
        await asyncio_detailed(
            data_store_id=data_store_id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed

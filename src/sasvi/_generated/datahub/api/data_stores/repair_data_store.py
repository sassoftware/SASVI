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
from ...types import Response


def _get_kwargs(
    data_store_name: str,
    *,
    body: DataStore,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/admin/dataStores/repair/{data_store_name}".format(
            data_store_name=quote(str(data_store_name), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> SasError | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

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
) -> Response[SasError | str]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    data_store_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: DataStore,
) -> Response[SasError | str]:
    """Repair a data store

     Repairs a data store. At times, data store information can get into a bad state. For example, during
    a release migration when data store metadata is being moved and a failure occurs. In these
    situations, use this endpoint along with the full data store content with the user name and
    password. Data Hub attempts to repair the state of the data store.

    Args:
        data_store_name (str):
        body (DataStore): Information that is used for connecting to a database such as Oracle or
            SQL Server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | str]
    """

    kwargs = _get_kwargs(
        data_store_name=data_store_name,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    data_store_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: DataStore,
) -> SasError | str | None:
    """Repair a data store

     Repairs a data store. At times, data store information can get into a bad state. For example, during
    a release migration when data store metadata is being moved and a failure occurs. In these
    situations, use this endpoint along with the full data store content with the user name and
    password. Data Hub attempts to repair the state of the data store.

    Args:
        data_store_name (str):
        body (DataStore): Information that is used for connecting to a database such as Oracle or
            SQL Server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | str
    """

    return sync_detailed(
        data_store_name=data_store_name,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    data_store_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: DataStore,
) -> Response[SasError | str]:
    """Repair a data store

     Repairs a data store. At times, data store information can get into a bad state. For example, during
    a release migration when data store metadata is being moved and a failure occurs. In these
    situations, use this endpoint along with the full data store content with the user name and
    password. Data Hub attempts to repair the state of the data store.

    Args:
        data_store_name (str):
        body (DataStore): Information that is used for connecting to a database such as Oracle or
            SQL Server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | str]
    """

    kwargs = _get_kwargs(
        data_store_name=data_store_name,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    data_store_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: DataStore,
) -> SasError | str | None:
    """Repair a data store

     Repairs a data store. At times, data store information can get into a bad state. For example, during
    a release migration when data store metadata is being moved and a failure occurs. In these
    situations, use this endpoint along with the full data store content with the user name and
    password. Data Hub attempts to repair the state of the data store.

    Args:
        data_store_name (str):
        body (DataStore): Information that is used for connecting to a database such as Oracle or
            SQL Server.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | str
    """

    return (
        await asyncio_detailed(
            data_store_name=data_store_name,
            client=client,
            body=body,
        )
    ).parsed

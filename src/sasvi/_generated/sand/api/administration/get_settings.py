# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.setting_collection import SettingCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    filter_: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["filter"] = filter_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/settings",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> SettingCollection | None:
    if response.status_code == 200:
        response_200 = SettingCollection.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[SettingCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    filter_: str | Unset = UNSET,
) -> Response[SettingCollection]:
    """Get multiple application settings

     Returns the values of multiple application settings.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SettingCollection]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        filter_=filter_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    filter_: str | Unset = UNSET,
) -> SettingCollection | None:
    """Get multiple application settings

     Returns the values of multiple application settings.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SettingCollection
    """

    return sync_detailed(
        client=client,
        start=start,
        limit=limit,
        filter_=filter_,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    filter_: str | Unset = UNSET,
) -> Response[SettingCollection]:
    """Get multiple application settings

     Returns the values of multiple application settings.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SettingCollection]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        filter_=filter_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    filter_: str | Unset = UNSET,
) -> SettingCollection | None:
    """Get multiple application settings

     Returns the values of multiple application settings.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SettingCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            start=start,
            limit=limit,
            filter_=filter_,
        )
    ).parsed

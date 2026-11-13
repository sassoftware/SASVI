# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    limit: int | Unset = 10,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/replicationAnalyzer/repair",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> str | None:
    if response.status_code == 200:
        response_200 = cast(str, response.json())
        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[str]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10,
) -> Response[str]:
    """Get replication analyzer repair messages

     Sends replication messages for every SFE where replication is missing and then returns the count of
    SFEs where repair was initiated.
    1. To prevent too many SFEs from missing replication, there is a limit to how many SFE repairs can
    be initiated at one time. This parameter defaults to 10000.
    2. The repair does not take effect until all other outstanding messages on the replication queue in
    RabbitMQ are processed.

    Args:
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10,
) -> str | None:
    """Get replication analyzer repair messages

     Sends replication messages for every SFE where replication is missing and then returns the count of
    SFEs where repair was initiated.
    1. To prevent too many SFEs from missing replication, there is a limit to how many SFE repairs can
    be initiated at one time. This parameter defaults to 10000.
    2. The repair does not take effect until all other outstanding messages on the replication queue in
    RabbitMQ are processed.

    Args:
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return sync_detailed(
        client=client,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10,
) -> Response[str]:
    """Get replication analyzer repair messages

     Sends replication messages for every SFE where replication is missing and then returns the count of
    SFEs where repair was initiated.
    1. To prevent too many SFEs from missing replication, there is a limit to how many SFE repairs can
    be initiated at one time. This parameter defaults to 10000.
    2. The repair does not take effect until all other outstanding messages on the replication queue in
    RabbitMQ are processed.

    Args:
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10,
) -> str | None:
    """Get replication analyzer repair messages

     Sends replication messages for every SFE where replication is missing and then returns the count of
    SFEs where repair was initiated.
    1. To prevent too many SFEs from missing replication, there is a limit to how many SFE repairs can
    be initiated at one time. This parameter defaults to 10000.
    2. The repair does not take effect until all other outstanding messages on the replication queue in
    RabbitMQ are processed.

    Args:
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return (
        await asyncio_detailed(
            client=client,
            limit=limit,
        )
    ).parsed

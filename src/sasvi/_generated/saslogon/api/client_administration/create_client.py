# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client import Client
from ...models.client_in import ClientIn
from ...types import Response


def _get_kwargs(
    *,
    body: ClientIn,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/oauth/clients",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Client | None:
    if response.status_code == 201:
        response_201 = Client.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | Client]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClientIn,
) -> Response[Any | Client]:
    """Create client

     Creates a new client. <p> <b>Authorization:</b> Bearer token with clients.write, clients.admin,
    zones.{zoneId}.admin, or equivalent (SASAdministrators) scope. </p>

    Args:
        body (ClientIn): The OAuth client information that is passed as input to the POST/PUT
            calls.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Client]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ClientIn,
) -> Any | Client | None:
    """Create client

     Creates a new client. <p> <b>Authorization:</b> Bearer token with clients.write, clients.admin,
    zones.{zoneId}.admin, or equivalent (SASAdministrators) scope. </p>

    Args:
        body (ClientIn): The OAuth client information that is passed as input to the POST/PUT
            calls.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Client
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClientIn,
) -> Response[Any | Client]:
    """Create client

     Creates a new client. <p> <b>Authorization:</b> Bearer token with clients.write, clients.admin,
    zones.{zoneId}.admin, or equivalent (SASAdministrators) scope. </p>

    Args:
        body (ClientIn): The OAuth client information that is passed as input to the POST/PUT
            calls.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Client]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ClientIn,
) -> Any | Client | None:
    """Create client

     Creates a new client. <p> <b>Authorization:</b> Bearer token with clients.write, clients.admin,
    zones.{zoneId}.admin, or equivalent (SASAdministrators) scope. </p>

    Args:
        body (ClientIn): The OAuth client information that is passed as input to the POST/PUT
            calls.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Client
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

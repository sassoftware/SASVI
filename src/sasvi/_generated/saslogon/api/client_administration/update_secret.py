# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_secret_in import ClientSecretIn
from ...models.error_response import ErrorResponse
from ...types import Response


def _get_kwargs(
    client_id: str,
    *,
    body: ClientSecretIn,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/oauth/clients/{client_id}/secret".format(
            client_id=quote(str(client_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | ErrorResponse | None:
    if response.status_code == 200:
        response_200 = cast(Any, None)
        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ErrorResponse, response)

        return response_400

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | ErrorResponse]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    client_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ClientSecretIn,
) -> Response[Any | ErrorResponse]:
    """Change secret

     Changes the secret for the client that is specified in the request. <p> <b>Authorization:</b> Bearer
    token with clients.write, clients.admin, zones.{zoneId}.admin, or equivalent (SASAdministrators)
    scope. </p>

    Args:
        client_id (str):
        body (ClientSecretIn): The client secret information.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ErrorResponse]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    client_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ClientSecretIn,
) -> Any | ErrorResponse | None:
    """Change secret

     Changes the secret for the client that is specified in the request. <p> <b>Authorization:</b> Bearer
    token with clients.write, clients.admin, zones.{zoneId}.admin, or equivalent (SASAdministrators)
    scope. </p>

    Args:
        client_id (str):
        body (ClientSecretIn): The client secret information.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ErrorResponse
    """

    return sync_detailed(
        client_id=client_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    client_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ClientSecretIn,
) -> Response[Any | ErrorResponse]:
    """Change secret

     Changes the secret for the client that is specified in the request. <p> <b>Authorization:</b> Bearer
    token with clients.write, clients.admin, zones.{zoneId}.admin, or equivalent (SASAdministrators)
    scope. </p>

    Args:
        client_id (str):
        body (ClientSecretIn): The client secret information.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ErrorResponse]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    client_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ClientSecretIn,
) -> Any | ErrorResponse | None:
    """Change secret

     Changes the secret for the client that is specified in the request. <p> <b>Authorization:</b> Bearer
    token with clients.write, clients.admin, zones.{zoneId}.admin, or equivalent (SASAdministrators)
    scope. </p>

    Args:
        client_id (str):
        body (ClientSecretIn): The client secret information.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ErrorResponse
    """

    return (
        await asyncio_detailed(
            client_id=client_id,
            client=client,
            body=body,
        )
    ).parsed

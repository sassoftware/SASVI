# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.grant_client_credentials_body import GrantClientCredentialsBody
from ...models.grant_client_credentials_response_200 import GrantClientCredentialsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: GrantClientCredentialsBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(authorization, Unset):
        headers["Authorization"] = authorization

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/oauth/token#client_credentials",
    }

    if not isinstance(body, Unset):
        _kwargs["data"] = body.to_dict()
    headers["Content-Type"] = "application/x-www-form-urlencoded"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> GrantClientCredentialsResponse200 | None:
    if response.status_code == 200:
        response_200 = GrantClientCredentialsResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[GrantClientCredentialsResponse200]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GrantClientCredentialsBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> Response[GrantClientCredentialsResponse200]:
    """Grant access using client credentials

     Obtains an access token based on client credentials that have been granted to the registered client
    application. The SAS Logon service verifies the supplied client credentials. If they are valid, an
    access token is returned. Obtaining access tokens via client credentials grant works only with SAS
    Viya APIs that do not enforce authorization.

    Args:
        authorization (str | Unset):
        body (GrantClientCredentialsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GrantClientCredentialsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        authorization=authorization,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: GrantClientCredentialsBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> GrantClientCredentialsResponse200 | None:
    """Grant access using client credentials

     Obtains an access token based on client credentials that have been granted to the registered client
    application. The SAS Logon service verifies the supplied client credentials. If they are valid, an
    access token is returned. Obtaining access tokens via client credentials grant works only with SAS
    Viya APIs that do not enforce authorization.

    Args:
        authorization (str | Unset):
        body (GrantClientCredentialsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GrantClientCredentialsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        authorization=authorization,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GrantClientCredentialsBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> Response[GrantClientCredentialsResponse200]:
    """Grant access using client credentials

     Obtains an access token based on client credentials that have been granted to the registered client
    application. The SAS Logon service verifies the supplied client credentials. If they are valid, an
    access token is returned. Obtaining access tokens via client credentials grant works only with SAS
    Viya APIs that do not enforce authorization.

    Args:
        authorization (str | Unset):
        body (GrantClientCredentialsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GrantClientCredentialsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        authorization=authorization,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: GrantClientCredentialsBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> GrantClientCredentialsResponse200 | None:
    """Grant access using client credentials

     Obtains an access token based on client credentials that have been granted to the registered client
    application. The SAS Logon service verifies the supplied client credentials. If they are valid, an
    access token is returned. Obtaining access tokens via client credentials grant works only with SAS
    Viya APIs that do not enforce authorization.

    Args:
        authorization (str | Unset):
        body (GrantClientCredentialsBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GrantClientCredentialsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            authorization=authorization,
        )
    ).parsed

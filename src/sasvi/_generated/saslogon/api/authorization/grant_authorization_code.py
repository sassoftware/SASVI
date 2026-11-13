# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.grant_authorization_code_body import GrantAuthorizationCodeBody
from ...models.grant_authorization_code_response_200 import GrantAuthorizationCodeResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: GrantAuthorizationCodeBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(authorization, Unset):
        headers["Authorization"] = authorization

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/oauth/token#authorization_code",
    }

    if not isinstance(body, Unset):
        _kwargs["data"] = body.to_dict()
    headers["Content-Type"] = "application/x-www-form-urlencoded"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | GrantAuthorizationCodeResponse200 | None:
    if response.status_code == 200:
        response_200 = GrantAuthorizationCodeResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | GrantAuthorizationCodeResponse200]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GrantAuthorizationCodeBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> Response[Any | GrantAuthorizationCodeResponse200]:
    """Grant access using authorization code

     Obtains an access token on behalf of an end user, using an authorization code provided by the user
    along with the client identifier and the associated secret that have been registered with the SAS
    environment. The authorization code is validated and can be used only once. If it is valid, the SAS
    Logon API returns an access token. Obtaining access tokens on behalf of an end user is required for
    all SAS Viya APIs that support user and group authorization rules.

    Args:
        authorization (str | Unset):
        body (GrantAuthorizationCodeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GrantAuthorizationCodeResponse200]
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
    body: GrantAuthorizationCodeBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> Any | GrantAuthorizationCodeResponse200 | None:
    """Grant access using authorization code

     Obtains an access token on behalf of an end user, using an authorization code provided by the user
    along with the client identifier and the associated secret that have been registered with the SAS
    environment. The authorization code is validated and can be used only once. If it is valid, the SAS
    Logon API returns an access token. Obtaining access tokens on behalf of an end user is required for
    all SAS Viya APIs that support user and group authorization rules.

    Args:
        authorization (str | Unset):
        body (GrantAuthorizationCodeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GrantAuthorizationCodeResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        authorization=authorization,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GrantAuthorizationCodeBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> Response[Any | GrantAuthorizationCodeResponse200]:
    """Grant access using authorization code

     Obtains an access token on behalf of an end user, using an authorization code provided by the user
    along with the client identifier and the associated secret that have been registered with the SAS
    environment. The authorization code is validated and can be used only once. If it is valid, the SAS
    Logon API returns an access token. Obtaining access tokens on behalf of an end user is required for
    all SAS Viya APIs that support user and group authorization rules.

    Args:
        authorization (str | Unset):
        body (GrantAuthorizationCodeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GrantAuthorizationCodeResponse200]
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
    body: GrantAuthorizationCodeBody | Unset = UNSET,
    authorization: str | Unset = UNSET,
) -> Any | GrantAuthorizationCodeResponse200 | None:
    """Grant access using authorization code

     Obtains an access token on behalf of an end user, using an authorization code provided by the user
    along with the client identifier and the associated secret that have been registered with the SAS
    environment. The authorization code is validated and can be used only once. If it is valid, the SAS
    Logon API returns an access token. Obtaining access tokens on behalf of an end user is required for
    all SAS Viya APIs that support user and group authorization rules.

    Args:
        authorization (str | Unset):
        body (GrantAuthorizationCodeBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GrantAuthorizationCodeResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            authorization=authorization,
        )
    ).parsed

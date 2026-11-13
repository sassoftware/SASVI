# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.setting import Setting
from ...types import UNSET, Response, Unset


def _get_kwargs(
    setting: str,
    *,
    body: Setting | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/admin/settings/{setting}".format(
            setting=quote(str(setting), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.setting+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Setting | None:
    if response.status_code == 200:
        response_200 = Setting.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | Setting]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    setting: str,
    *,
    client: AuthenticatedClient | Client,
    body: Setting | Unset = UNSET,
) -> Response[Error2 | Setting]:
    """Update an application setting

     Updates the value of an application setting.

    Args:
        setting (str):
        body (Setting | Unset): An application setting.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Setting]
    """

    kwargs = _get_kwargs(
        setting=setting,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    setting: str,
    *,
    client: AuthenticatedClient | Client,
    body: Setting | Unset = UNSET,
) -> Error2 | Setting | None:
    """Update an application setting

     Updates the value of an application setting.

    Args:
        setting (str):
        body (Setting | Unset): An application setting.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Setting
    """

    return sync_detailed(
        setting=setting,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    setting: str,
    *,
    client: AuthenticatedClient | Client,
    body: Setting | Unset = UNSET,
) -> Response[Error2 | Setting]:
    """Update an application setting

     Updates the value of an application setting.

    Args:
        setting (str):
        body (Setting | Unset): An application setting.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Setting]
    """

    kwargs = _get_kwargs(
        setting=setting,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    setting: str,
    *,
    client: AuthenticatedClient | Client,
    body: Setting | Unset = UNSET,
) -> Error2 | Setting | None:
    """Update an application setting

     Updates the value of an application setting.

    Args:
        setting (str):
        body (Setting | Unset): An application setting.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Setting
    """

    return (
        await asyncio_detailed(
            setting=setting,
            client=client,
            body=body,
        )
    ).parsed

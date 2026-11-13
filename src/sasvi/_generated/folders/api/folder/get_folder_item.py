# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.folder import Folder
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    child_uri: str | Unset = UNSET,
    path: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["childUri"] = child_uri

    params["path"] = path

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/folders/@item",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | Folder | None:
    if response.status_code == 200:
        response_200 = Folder.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ErrorResponse, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(ErrorResponse, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ErrorResponse | Folder]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    child_uri: str | Unset = UNSET,
    path: str | Unset = UNSET,
) -> Response[ErrorResponse | Folder]:
    """Get a folder with a path or a child URI

     Get a folder with a resource wildcard. Either a path or a child URI is required. The result must be
    exactly one matching folder. If the childUri parameter is provided, the parent folder of the member
    with the matching URI is returned, if it exists. If the path is provided, it must be a slash-
    delimited path to the desired folder.

    Args:
        child_uri (str | Unset):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | Folder]
    """

    kwargs = _get_kwargs(
        child_uri=child_uri,
        path=path,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    child_uri: str | Unset = UNSET,
    path: str | Unset = UNSET,
) -> ErrorResponse | Folder | None:
    """Get a folder with a path or a child URI

     Get a folder with a resource wildcard. Either a path or a child URI is required. The result must be
    exactly one matching folder. If the childUri parameter is provided, the parent folder of the member
    with the matching URI is returned, if it exists. If the path is provided, it must be a slash-
    delimited path to the desired folder.

    Args:
        child_uri (str | Unset):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | Folder
    """

    return sync_detailed(
        client=client,
        child_uri=child_uri,
        path=path,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    child_uri: str | Unset = UNSET,
    path: str | Unset = UNSET,
) -> Response[ErrorResponse | Folder]:
    """Get a folder with a path or a child URI

     Get a folder with a resource wildcard. Either a path or a child URI is required. The result must be
    exactly one matching folder. If the childUri parameter is provided, the parent folder of the member
    with the matching URI is returned, if it exists. If the path is provided, it must be a slash-
    delimited path to the desired folder.

    Args:
        child_uri (str | Unset):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | Folder]
    """

    kwargs = _get_kwargs(
        child_uri=child_uri,
        path=path,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    child_uri: str | Unset = UNSET,
    path: str | Unset = UNSET,
) -> ErrorResponse | Folder | None:
    """Get a folder with a path or a child URI

     Get a folder with a resource wildcard. Either a path or a child URI is required. The result must be
    exactly one matching folder. If the childUri parameter is provided, the parent folder of the member
    with the matching URI is returned, if it exists. If the path is provided, it must be a slash-
    delimited path to the desired folder.

    Args:
        child_uri (str | Unset):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | Folder
    """

    return (
        await asyncio_detailed(
            client=client,
            child_uri=child_uri,
            path=path,
        )
    ).parsed

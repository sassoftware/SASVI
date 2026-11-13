# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import contextlib
from collections.abc import AsyncIterator, Iterator
from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.sas_error import SasError
from ...types import UNSET, Response


def _get_kwargs(
    *,
    object_type_name: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["objectTypeName"] = object_type_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/icons/image",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | SasError | None:
    if response.status_code == 200:
        response_200 = cast(Any, response.content)
        return response_200

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str,
) -> Response[Any | SasError]:
    """Get an icon image by filter

     Retrieves the bytes comprising an icon image.

    Args:
        object_type_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str,
) -> Any | SasError | None:
    """Get an icon image by filter

     Retrieves the bytes comprising an icon image.

    Args:
        object_type_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return sync_detailed(
        client=client,
        object_type_name=object_type_name,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str,
) -> Response[Any | SasError]:
    """Get an icon image by filter

     Retrieves the bytes comprising an icon image.

    Args:
        object_type_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str,
) -> Any | SasError | None:
    """Get an icon image by filter

     Retrieves the bytes comprising an icon image.

    Args:
        object_type_name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            object_type_name=object_type_name,
        )
    ).parsed


@contextlib.contextmanager
def stream(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str,
) -> Iterator[httpx2.Response]:
    """Send the request and yield its response with the body unread.

    Nothing here checks the status, parses the body or bounds its size: the
    caller reads it with ``iter_bytes`` and enforces its own limits.
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
    )

    with client.get_httpx_client().stream(**kwargs) as response:
        yield response


@contextlib.asynccontextmanager
async def stream_async(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str,
) -> AsyncIterator[httpx2.Response]:
    """Async variant of :func:`stream`."""

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
    )

    async with client.get_async_httpx_client().stream(**kwargs) as response:
        yield response

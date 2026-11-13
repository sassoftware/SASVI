# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import contextlib
from collections.abc import AsyncIterator, Iterator
from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    file_id: str,
    *,
    change_content_disposition: bool | Unset = False,
    range_: str | Unset = "Range",
    if_range: str | Unset = "If-Range",
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(range_, Unset):
        headers["range"] = range_

    if not isinstance(if_range, Unset):
        headers["ifRange"] = if_range

    params: dict[str, Any] = {}

    params["changeContentDisposition"] = change_content_disposition

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/files/{file_id}/content".format(
            file_id=quote(str(file_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | SasError | None:
    if response.status_code == 200:
        response_200 = cast(Any, response.content)
        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if response.status_code == 403:
        response_403 = errors.parse_error_model(SasError, response)

        return response_403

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
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = False,
    range_: str | Unset = "Range",
    if_range: str | Unset = "If-Range",
) -> Response[Any | SasError]:
    """Get the detached file with the specified file ID

     Downloads the file with the specified ID, for a file that is not attached to an object.
    Use the /documents/{objectTypeName}/{objectId}/files/{fileId}/content endpoint for a file that is
    attached to an object.

    Args:
        file_id (str):
        change_content_disposition (bool | Unset):  Default: False.
        range_ (str | Unset):  Default: 'Range'.
        if_range (str | Unset):  Default: 'If-Range'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        change_content_disposition=change_content_disposition,
        range_=range_,
        if_range=if_range,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = False,
    range_: str | Unset = "Range",
    if_range: str | Unset = "If-Range",
) -> Any | SasError | None:
    """Get the detached file with the specified file ID

     Downloads the file with the specified ID, for a file that is not attached to an object.
    Use the /documents/{objectTypeName}/{objectId}/files/{fileId}/content endpoint for a file that is
    attached to an object.

    Args:
        file_id (str):
        change_content_disposition (bool | Unset):  Default: False.
        range_ (str | Unset):  Default: 'Range'.
        if_range (str | Unset):  Default: 'If-Range'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return sync_detailed(
        file_id=file_id,
        client=client,
        change_content_disposition=change_content_disposition,
        range_=range_,
        if_range=if_range,
    ).parsed


async def asyncio_detailed(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = False,
    range_: str | Unset = "Range",
    if_range: str | Unset = "If-Range",
) -> Response[Any | SasError]:
    """Get the detached file with the specified file ID

     Downloads the file with the specified ID, for a file that is not attached to an object.
    Use the /documents/{objectTypeName}/{objectId}/files/{fileId}/content endpoint for a file that is
    attached to an object.

    Args:
        file_id (str):
        change_content_disposition (bool | Unset):  Default: False.
        range_ (str | Unset):  Default: 'Range'.
        if_range (str | Unset):  Default: 'If-Range'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        change_content_disposition=change_content_disposition,
        range_=range_,
        if_range=if_range,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = False,
    range_: str | Unset = "Range",
    if_range: str | Unset = "If-Range",
) -> Any | SasError | None:
    """Get the detached file with the specified file ID

     Downloads the file with the specified ID, for a file that is not attached to an object.
    Use the /documents/{objectTypeName}/{objectId}/files/{fileId}/content endpoint for a file that is
    attached to an object.

    Args:
        file_id (str):
        change_content_disposition (bool | Unset):  Default: False.
        range_ (str | Unset):  Default: 'Range'.
        if_range (str | Unset):  Default: 'If-Range'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return (
        await asyncio_detailed(
            file_id=file_id,
            client=client,
            change_content_disposition=change_content_disposition,
            range_=range_,
            if_range=if_range,
        )
    ).parsed


@contextlib.contextmanager
def stream(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = False,
    range_: str | Unset = "Range",
    if_range: str | Unset = "If-Range",
) -> Iterator[httpx2.Response]:
    """Send the request and yield its response with the body unread.

    Nothing here checks the status, parses the body or bounds its size: the
    caller reads it with ``iter_bytes`` and enforces its own limits.
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        change_content_disposition=change_content_disposition,
        range_=range_,
        if_range=if_range,
    )

    with client.get_httpx_client().stream(**kwargs) as response:
        yield response


@contextlib.asynccontextmanager
async def stream_async(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = False,
    range_: str | Unset = "Range",
    if_range: str | Unset = "If-Range",
) -> AsyncIterator[httpx2.Response]:
    """Async variant of :func:`stream`."""

    kwargs = _get_kwargs(
        file_id=file_id,
        change_content_disposition=change_content_disposition,
        range_=range_,
        if_range=if_range,
    )

    async with client.get_async_httpx_client().stream(**kwargs) as response:
        yield response

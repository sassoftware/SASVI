# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    file_id: str,
    file_version: str,
    *,
    change_content_disposition: bool | Unset = UNSET,
    if_range: str | Unset = UNSET,
    range_: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_range, Unset):
        headers["If-Range"] = if_range

    if not isinstance(range_, Unset):
        headers["Range"] = range_

    params: dict[str, Any] = {}

    params["changeContentDisposition"] = change_content_disposition

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/files/{file_id}/version/{file_version}/content".format(
            file_id=quote(str(file_id), safe=""),
            file_version=quote(str(file_version), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Error2 | None:
    if response.status_code == 200:
        response_200 = cast(Any, None)
        return response_200

    if response.status_code == 206:
        response_206 = cast(Any, None)
        return response_206

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if response.status_code == 416:
        response_416 = cast(Any, None)
        return response_416

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    file_id: str,
    file_version: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = UNSET,
    if_range: str | Unset = UNSET,
    range_: str | Unset = UNSET,
) -> Response[Any | Error2]:
    """Get the file resource content for a specified version

     Retrieves the content of the file resource for a specified version.

    Args:
        file_id (str):
        file_version (str):
        change_content_disposition (bool | Unset):
        if_range (str | Unset):
        range_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        file_version=file_version,
        change_content_disposition=change_content_disposition,
        if_range=if_range,
        range_=range_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    file_id: str,
    file_version: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = UNSET,
    if_range: str | Unset = UNSET,
    range_: str | Unset = UNSET,
) -> Any | Error2 | None:
    """Get the file resource content for a specified version

     Retrieves the content of the file resource for a specified version.

    Args:
        file_id (str):
        file_version (str):
        change_content_disposition (bool | Unset):
        if_range (str | Unset):
        range_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return sync_detailed(
        file_id=file_id,
        file_version=file_version,
        client=client,
        change_content_disposition=change_content_disposition,
        if_range=if_range,
        range_=range_,
    ).parsed


async def asyncio_detailed(
    file_id: str,
    file_version: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = UNSET,
    if_range: str | Unset = UNSET,
    range_: str | Unset = UNSET,
) -> Response[Any | Error2]:
    """Get the file resource content for a specified version

     Retrieves the content of the file resource for a specified version.

    Args:
        file_id (str):
        file_version (str):
        change_content_disposition (bool | Unset):
        if_range (str | Unset):
        range_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        file_version=file_version,
        change_content_disposition=change_content_disposition,
        if_range=if_range,
        range_=range_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    file_id: str,
    file_version: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = UNSET,
    if_range: str | Unset = UNSET,
    range_: str | Unset = UNSET,
) -> Any | Error2 | None:
    """Get the file resource content for a specified version

     Retrieves the content of the file resource for a specified version.

    Args:
        file_id (str):
        file_version (str):
        change_content_disposition (bool | Unset):
        if_range (str | Unset):
        range_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return (
        await asyncio_detailed(
            file_id=file_id,
            file_version=file_version,
            client=client,
            change_content_disposition=change_content_disposition,
            if_range=if_range,
            range_=range_,
        )
    ).parsed

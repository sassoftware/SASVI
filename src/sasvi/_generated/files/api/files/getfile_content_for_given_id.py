# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    file_id: str,
    *,
    change_content_disposition: bool | Unset = UNSET,
    if_range: str | Unset = UNSET,
    range_: str | Unset = UNSET,
    access_quarantine: bool | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_range, Unset):
        headers["If-Range"] = if_range

    if not isinstance(range_, Unset):
        headers["Range"] = range_

    if not isinstance(access_quarantine, Unset):
        headers["Access-Quarantine"] = "true" if access_quarantine else "false"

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
) -> Any | None:
    if response.status_code == 200:
        return None

    if response.status_code == 206:
        return None

    if response.status_code == 403:
        return None

    if response.status_code == 404:
        return None

    if response.status_code == 416:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any]:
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
    change_content_disposition: bool | Unset = UNSET,
    if_range: str | Unset = UNSET,
    range_: str | Unset = UNSET,
    access_quarantine: bool | Unset = UNSET,
) -> Response[Any]:
    """Get file resource content

     Retrieves the content of the file resource.

    Args:
        file_id (str):
        change_content_disposition (bool | Unset):
        if_range (str | Unset):
        range_ (str | Unset):
        access_quarantine (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        change_content_disposition=change_content_disposition,
        if_range=if_range,
        range_=range_,
        access_quarantine=access_quarantine,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    change_content_disposition: bool | Unset = UNSET,
    if_range: str | Unset = UNSET,
    range_: str | Unset = UNSET,
    access_quarantine: bool | Unset = UNSET,
) -> Response[Any]:
    """Get file resource content

     Retrieves the content of the file resource.

    Args:
        file_id (str):
        change_content_disposition (bool | Unset):
        if_range (str | Unset):
        range_ (str | Unset):
        access_quarantine (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        change_content_disposition=change_content_disposition,
        if_range=if_range,
        range_=range_,
        access_quarantine=access_quarantine,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)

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
    folder_id: str,
    *,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    recursive: bool | Unset = UNSET,
    follow_references: bool | Unset = UNSET,
    accept_item: str | Unset = UNSET,
    accept_language: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = accept_item

    if not isinstance(accept_language, Unset):
        headers["Accept-Language"] = accept_language

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["filter"] = filter_

    params["sortBy"] = sort_by

    params["recursive"] = recursive

    params["followReferences"] = follow_references

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/folders/{folder_id}/members".format(
            folder_id=quote(str(folder_id), safe=""),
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

    if response.status_code == 400:
        return None

    if response.status_code == 404:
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
    folder_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    recursive: bool | Unset = UNSET,
    follow_references: bool | Unset = UNSET,
    accept_item: str | Unset = UNSET,
    accept_language: str | Unset = UNSET,
) -> Response[Any]:
    """Get a list of folder members

     Returns a list of folder members. Standard paging, filtering, and sorting options are available. The
    media type of the returned collection items is application/vnd.sas.content.folder.member. Default
    sorting for this collection is name:ascending, unless the folder is of the history folder type.
    Default sorting for history folders is added:descending, which orders the elements starting with the
    most recently added.

    Args:
        folder_id (str):
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        recursive (bool | Unset):
        follow_references (bool | Unset):
        accept_item (str | Unset):
        accept_language (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        folder_id=folder_id,
        start=start,
        limit=limit,
        filter_=filter_,
        sort_by=sort_by,
        recursive=recursive,
        follow_references=follow_references,
        accept_item=accept_item,
        accept_language=accept_language,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    folder_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    recursive: bool | Unset = UNSET,
    follow_references: bool | Unset = UNSET,
    accept_item: str | Unset = UNSET,
    accept_language: str | Unset = UNSET,
) -> Response[Any]:
    """Get a list of folder members

     Returns a list of folder members. Standard paging, filtering, and sorting options are available. The
    media type of the returned collection items is application/vnd.sas.content.folder.member. Default
    sorting for this collection is name:ascending, unless the folder is of the history folder type.
    Default sorting for history folders is added:descending, which orders the elements starting with the
    most recently added.

    Args:
        folder_id (str):
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        recursive (bool | Unset):
        follow_references (bool | Unset):
        accept_item (str | Unset):
        accept_language (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        folder_id=folder_id,
        start=start,
        limit=limit,
        filter_=filter_,
        sort_by=sort_by,
        recursive=recursive,
        follow_references=follow_references,
        accept_item=accept_item,
        accept_language=accept_language,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)

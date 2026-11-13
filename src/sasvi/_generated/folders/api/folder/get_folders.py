# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.folder_collection import FolderCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    child_uri: str | Unset = UNSET,
    reference_uri: str | Unset = UNSET,
    member_uri: str | Unset = UNSET,
    accept_language: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_language, Unset):
        headers["Accept-Language"] = accept_language

    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = accept_item

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["filter"] = filter_

    params["sortBy"] = sort_by

    params["childUri"] = child_uri

    params["referenceUri"] = reference_uri

    params["memberUri"] = member_uri

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/folders",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | FolderCollection | None:
    if response.status_code == 200:
        response_200 = FolderCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ErrorResponse, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ErrorResponse | FolderCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    child_uri: str | Unset = UNSET,
    reference_uri: str | Unset = UNSET,
    member_uri: str | Unset = UNSET,
    accept_language: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> Response[ErrorResponse | FolderCollection]:
    """Get a list of folders

     Returns a list of folders. Standard paging, filtering, and sorting options are provided. Only
    folders that the caller has read permission for are returned; a folder's type does not filter the
    response.

    Args:
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        child_uri (str | Unset):
        reference_uri (str | Unset):
        member_uri (str | Unset):
        accept_language (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | FolderCollection]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        filter_=filter_,
        sort_by=sort_by,
        child_uri=child_uri,
        reference_uri=reference_uri,
        member_uri=member_uri,
        accept_language=accept_language,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    child_uri: str | Unset = UNSET,
    reference_uri: str | Unset = UNSET,
    member_uri: str | Unset = UNSET,
    accept_language: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> ErrorResponse | FolderCollection | None:
    """Get a list of folders

     Returns a list of folders. Standard paging, filtering, and sorting options are provided. Only
    folders that the caller has read permission for are returned; a folder's type does not filter the
    response.

    Args:
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        child_uri (str | Unset):
        reference_uri (str | Unset):
        member_uri (str | Unset):
        accept_language (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | FolderCollection
    """

    return sync_detailed(
        client=client,
        start=start,
        limit=limit,
        filter_=filter_,
        sort_by=sort_by,
        child_uri=child_uri,
        reference_uri=reference_uri,
        member_uri=member_uri,
        accept_language=accept_language,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    child_uri: str | Unset = UNSET,
    reference_uri: str | Unset = UNSET,
    member_uri: str | Unset = UNSET,
    accept_language: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> Response[ErrorResponse | FolderCollection]:
    """Get a list of folders

     Returns a list of folders. Standard paging, filtering, and sorting options are provided. Only
    folders that the caller has read permission for are returned; a folder's type does not filter the
    response.

    Args:
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        child_uri (str | Unset):
        reference_uri (str | Unset):
        member_uri (str | Unset):
        accept_language (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | FolderCollection]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        filter_=filter_,
        sort_by=sort_by,
        child_uri=child_uri,
        reference_uri=reference_uri,
        member_uri=member_uri,
        accept_language=accept_language,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    child_uri: str | Unset = UNSET,
    reference_uri: str | Unset = UNSET,
    member_uri: str | Unset = UNSET,
    accept_language: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> ErrorResponse | FolderCollection | None:
    """Get a list of folders

     Returns a list of folders. Standard paging, filtering, and sorting options are provided. Only
    folders that the caller has read permission for are returned; a folder's type does not filter the
    response.

    Args:
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        child_uri (str | Unset):
        reference_uri (str | Unset):
        member_uri (str | Unset):
        accept_language (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | FolderCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            start=start,
            limit=limit,
            filter_=filter_,
            sort_by=sort_by,
            child_uri=child_uri,
            reference_uri=reference_uri,
            member_uri=member_uri,
            accept_language=accept_language,
            accept_item=accept_item,
        )
    ).parsed

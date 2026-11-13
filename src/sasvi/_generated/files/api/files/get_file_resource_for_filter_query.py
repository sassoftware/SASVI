# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.file_resource_collection import FileResourceCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    parent_uri: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = accept_item

    params: dict[str, Any] = {}

    params["parentUri"] = parent_uri

    params["start"] = start

    params["limit"] = limit

    params["filter"] = filter_

    params["sortBy"] = sort_by

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/files",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | FileResourceCollection | None:
    if response.status_code == 200:
        response_200 = FileResourceCollection.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | FileResourceCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    parent_uri: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> Response[Any | FileResourceCollection]:
    """Get file resources

     Retrieves file resources for the specified criteria. Standard paging, filtering, and sorting options
    are available.

    Args:
        parent_uri (str | Unset):
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | FileResourceCollection]
    """

    kwargs = _get_kwargs(
        parent_uri=parent_uri,
        start=start,
        limit=limit,
        filter_=filter_,
        sort_by=sort_by,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    parent_uri: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> Any | FileResourceCollection | None:
    """Get file resources

     Retrieves file resources for the specified criteria. Standard paging, filtering, and sorting options
    are available.

    Args:
        parent_uri (str | Unset):
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | FileResourceCollection
    """

    return sync_detailed(
        client=client,
        parent_uri=parent_uri,
        start=start,
        limit=limit,
        filter_=filter_,
        sort_by=sort_by,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    parent_uri: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> Response[Any | FileResourceCollection]:
    """Get file resources

     Retrieves file resources for the specified criteria. Standard paging, filtering, and sorting options
    are available.

    Args:
        parent_uri (str | Unset):
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | FileResourceCollection]
    """

    kwargs = _get_kwargs(
        parent_uri=parent_uri,
        start=start,
        limit=limit,
        filter_=filter_,
        sort_by=sort_by,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    parent_uri: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
    filter_: str | Unset = UNSET,
    sort_by: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> Any | FileResourceCollection | None:
    """Get file resources

     Retrieves file resources for the specified criteria. Standard paging, filtering, and sorting options
    are available.

    Args:
        parent_uri (str | Unset):
        start (int | Unset):
        limit (int | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | FileResourceCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            parent_uri=parent_uri,
            start=start,
            limit=limit,
            filter_=filter_,
            sort_by=sort_by,
            accept_item=accept_item,
        )
    ).parsed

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
    object_type_name: str,
    object_id: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["filter"] = filter_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/documents/{object_type_name}/{object_id}/children/{child_doc_type}/{child_doc_id}/files".format(
            object_type_name=quote(str(object_type_name), safe=""),
            object_id=quote(str(object_id), safe=""),
            child_doc_type=quote(str(child_doc_type), safe=""),
            child_doc_id=quote(str(child_doc_id), safe=""),
        ),
        "params": params,
    }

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
    object_type_name: str,
    object_id: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
) -> Response[Any]:
    """Get headers for the files that are associated with a child object

     Retrieves headers for the files that are associated with a child object and returns them as a
    collection.

    Args:
        object_type_name (str):
        object_id (str):
        child_doc_type (str):
        child_doc_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        child_doc_type=child_doc_type,
        child_doc_id=child_doc_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    object_type_name: str,
    object_id: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
) -> Response[Any]:
    """Get headers for the files that are associated with a child object

     Retrieves headers for the files that are associated with a child object and returns them as a
    collection.

    Args:
        object_type_name (str):
        object_id (str):
        child_doc_type (str):
        child_doc_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        child_doc_type=child_doc_type,
        child_doc_id=child_doc_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)

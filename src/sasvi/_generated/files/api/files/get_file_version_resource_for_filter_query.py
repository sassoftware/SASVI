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
from ...models.file_resource_collection import FileResourceCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    file_id: str,
    *,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/files/{file_id}/versions".format(
            file_id=quote(str(file_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | FileResourceCollection | None:
    if response.status_code == 200:
        response_200 = FileResourceCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | FileResourceCollection]:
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
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[Error2 | FileResourceCollection]:
    """Get all the versions of a given file id

     Retrieves file resources of all the versions of a given fileId. Standard paging, option is
    available.

    Args:
        file_id (str):
        start (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResourceCollection]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        start=start,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Error2 | FileResourceCollection | None:
    """Get all the versions of a given file id

     Retrieves file resources of all the versions of a given fileId. Standard paging, option is
    available.

    Args:
        file_id (str):
        start (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResourceCollection
    """

    return sync_detailed(
        file_id=file_id,
        client=client,
        start=start,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[Error2 | FileResourceCollection]:
    """Get all the versions of a given file id

     Retrieves file resources of all the versions of a given fileId. Standard paging, option is
    available.

    Args:
        file_id (str):
        start (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResourceCollection]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        start=start,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Error2 | FileResourceCollection | None:
    """Get all the versions of a given file id

     Retrieves file resources of all the versions of a given fileId. Standard paging, option is
    available.

    Args:
        file_id (str):
        start (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResourceCollection
    """

    return (
        await asyncio_detailed(
            file_id=file_id,
            client=client,
            start=start,
            limit=limit,
        )
    ).parsed

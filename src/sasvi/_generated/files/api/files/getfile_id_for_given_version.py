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
from ...models.file_resource import FileResource
from ...types import Response


def _get_kwargs(
    file_id: str,
    file_version: int,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/files/{file_id}/version/{file_version}".format(
            file_id=quote(str(file_id), safe=""),
            file_version=quote(str(file_version), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | FileResource | None:
    if response.status_code == 200:
        response_200 = FileResource.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | FileResource]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    file_id: str,
    file_version: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error2 | FileResource]:
    """Get a file resource for specific version

     Retrieves a file resource by specifying fileVersion of a fileId.

    Args:
        file_id (str):
        file_version (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResource]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        file_version=file_version,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    file_id: str,
    file_version: int,
    *,
    client: AuthenticatedClient | Client,
) -> Error2 | FileResource | None:
    """Get a file resource for specific version

     Retrieves a file resource by specifying fileVersion of a fileId.

    Args:
        file_id (str):
        file_version (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResource
    """

    return sync_detailed(
        file_id=file_id,
        file_version=file_version,
        client=client,
    ).parsed


async def asyncio_detailed(
    file_id: str,
    file_version: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error2 | FileResource]:
    """Get a file resource for specific version

     Retrieves a file resource by specifying fileVersion of a fileId.

    Args:
        file_id (str):
        file_version (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResource]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        file_version=file_version,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    file_id: str,
    file_version: int,
    *,
    client: AuthenticatedClient | Client,
) -> Error2 | FileResource | None:
    """Get a file resource for specific version

     Retrieves a file resource by specifying fileVersion of a fileId.

    Args:
        file_id (str):
        file_version (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResource
    """

    return (
        await asyncio_detailed(
            file_id=file_id,
            file_version=file_version,
            client=client,
        )
    ).parsed

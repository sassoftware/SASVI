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
from ...types import UNSET, Response, Unset


def _get_kwargs(
    file_id: str,
    *,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(content_disposition, Unset):
        headers["Content-Disposition"] = content_disposition

    params: dict[str, Any] = {}

    params["expirationTimeStamp"] = expiration_time_stamp

    params["parentFolderUri"] = parent_folder_uri

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/files/{file_id}/copy".format(
            file_id=quote(str(file_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | FileResource | None:
    if response.status_code == 201:
        response_201 = FileResource.from_dict(response.json())

        return response_201

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if response.status_code == 409:
        response_409 = errors.parse_error_model(Error2, response)

        return response_409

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
    *,
    client: AuthenticatedClient | Client,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> Response[Error2 | FileResource]:
    """Copy an existing file

     Copies the file if the user has Read access to the specified file.

    Args:
        file_id (str):
        expiration_time_stamp (str | Unset):
        parent_folder_uri (str | Unset):
        content_disposition (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResource]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        expiration_time_stamp=expiration_time_stamp,
        parent_folder_uri=parent_folder_uri,
        content_disposition=content_disposition,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> Error2 | FileResource | None:
    """Copy an existing file

     Copies the file if the user has Read access to the specified file.

    Args:
        file_id (str):
        expiration_time_stamp (str | Unset):
        parent_folder_uri (str | Unset):
        content_disposition (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResource
    """

    return sync_detailed(
        file_id=file_id,
        client=client,
        expiration_time_stamp=expiration_time_stamp,
        parent_folder_uri=parent_folder_uri,
        content_disposition=content_disposition,
    ).parsed


async def asyncio_detailed(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> Response[Error2 | FileResource]:
    """Copy an existing file

     Copies the file if the user has Read access to the specified file.

    Args:
        file_id (str):
        expiration_time_stamp (str | Unset):
        parent_folder_uri (str | Unset):
        content_disposition (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResource]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        expiration_time_stamp=expiration_time_stamp,
        parent_folder_uri=parent_folder_uri,
        content_disposition=content_disposition,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> Error2 | FileResource | None:
    """Copy an existing file

     Copies the file if the user has Read access to the specified file.

    Args:
        file_id (str):
        expiration_time_stamp (str | Unset):
        parent_folder_uri (str | Unset):
        content_disposition (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResource
    """

    return (
        await asyncio_detailed(
            file_id=file_id,
            client=client,
            expiration_time_stamp=expiration_time_stamp,
            parent_folder_uri=parent_folder_uri,
            content_disposition=content_disposition,
        )
    ).parsed

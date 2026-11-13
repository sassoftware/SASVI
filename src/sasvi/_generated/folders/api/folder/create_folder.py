# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.folder import Folder
from ...models.folder_in import FolderIn
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: FolderIn | FolderIn | Unset = UNSET,
    parent_folder_uri: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["parentFolderUri"] = parent_folder_uri

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/folders",
        "params": params,
    }

    if isinstance(body, FolderIn):
        if not isinstance(body, Unset):
            _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.content.folder+json"
    if isinstance(body, FolderIn):
        if not isinstance(body, Unset):
            _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | Folder | None:
    if response.status_code == 201:
        response_201 = Folder.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ErrorResponse, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(ErrorResponse, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ErrorResponse | Folder]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: FolderIn | FolderIn | Unset = UNSET,
    parent_folder_uri: str,
) -> Response[ErrorResponse | Folder]:
    """Create a new folder

     Creates a new empty folder. Members can be added to the folder using the
    `/folders/{folderId}/members` endpoint. This service maintains name uniqueness at any given level in
    the folder structure. In other words, if you try to create a root folder named "newRootFolder", and
    a root folder with that name exists, the operation fails with a 409 status. If you try to create a
    subfolder using the `?parentFolderUri` parameter, and the parent already has a subfolder with the
    same name, the operation fails with a 409 status.

    Args:
        parent_folder_uri (str):
        body (FolderIn | Unset): The schema for creating a new folder.
        body (FolderIn | Unset): The schema for creating a new folder.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | Folder]
    """

    kwargs = _get_kwargs(
        body=body,
        parent_folder_uri=parent_folder_uri,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: FolderIn | FolderIn | Unset = UNSET,
    parent_folder_uri: str,
) -> ErrorResponse | Folder | None:
    """Create a new folder

     Creates a new empty folder. Members can be added to the folder using the
    `/folders/{folderId}/members` endpoint. This service maintains name uniqueness at any given level in
    the folder structure. In other words, if you try to create a root folder named "newRootFolder", and
    a root folder with that name exists, the operation fails with a 409 status. If you try to create a
    subfolder using the `?parentFolderUri` parameter, and the parent already has a subfolder with the
    same name, the operation fails with a 409 status.

    Args:
        parent_folder_uri (str):
        body (FolderIn | Unset): The schema for creating a new folder.
        body (FolderIn | Unset): The schema for creating a new folder.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | Folder
    """

    return sync_detailed(
        client=client,
        body=body,
        parent_folder_uri=parent_folder_uri,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: FolderIn | FolderIn | Unset = UNSET,
    parent_folder_uri: str,
) -> Response[ErrorResponse | Folder]:
    """Create a new folder

     Creates a new empty folder. Members can be added to the folder using the
    `/folders/{folderId}/members` endpoint. This service maintains name uniqueness at any given level in
    the folder structure. In other words, if you try to create a root folder named "newRootFolder", and
    a root folder with that name exists, the operation fails with a 409 status. If you try to create a
    subfolder using the `?parentFolderUri` parameter, and the parent already has a subfolder with the
    same name, the operation fails with a 409 status.

    Args:
        parent_folder_uri (str):
        body (FolderIn | Unset): The schema for creating a new folder.
        body (FolderIn | Unset): The schema for creating a new folder.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | Folder]
    """

    kwargs = _get_kwargs(
        body=body,
        parent_folder_uri=parent_folder_uri,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: FolderIn | FolderIn | Unset = UNSET,
    parent_folder_uri: str,
) -> ErrorResponse | Folder | None:
    """Create a new folder

     Creates a new empty folder. Members can be added to the folder using the
    `/folders/{folderId}/members` endpoint. This service maintains name uniqueness at any given level in
    the folder structure. In other words, if you try to create a root folder named "newRootFolder", and
    a root folder with that name exists, the operation fails with a 409 status. If you try to create a
    subfolder using the `?parentFolderUri` parameter, and the parent already has a subfolder with the
    same name, the operation fails with a 409 status.

    Args:
        parent_folder_uri (str):
        body (FolderIn | Unset): The schema for creating a new folder.
        body (FolderIn | Unset): The schema for creating a new folder.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | Folder
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            parent_folder_uri=parent_folder_uri,
        )
    ).parsed

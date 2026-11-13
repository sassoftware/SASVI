# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_new_file_multi_part_body import CreateNewFileMultiPartBody
from ...models.error_2 import Error2
from ...models.file_resource import FileResource
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateNewFileMultiPartBody | Unset = UNSET,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    searchable: bool | Unset = UNSET,
    type_def_name: str | Unset = UNSET,
    versioned: bool | Unset = UNSET,
    recoverable: bool | Unset = UNSET,
    content_type: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(content_type, Unset):
        headers["Content-Type"] = content_type

    if not isinstance(content_disposition, Unset):
        headers["Content-Disposition"] = content_disposition

    params: dict[str, Any] = {}

    params["expirationTimeStamp"] = expiration_time_stamp

    params["parentFolderUri"] = parent_folder_uri

    params["searchable"] = searchable

    params["typeDefName"] = type_def_name

    params["versioned"] = versioned

    params["recoverable"] = recoverable

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/files#multipartUpload",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error2 | FileResource | None:
    if response.status_code == 201:
        response_201 = FileResource.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if response.status_code == 409:
        response_409 = errors.parse_error_model(Error2, response)

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error2 | FileResource]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateNewFileMultiPartBody | Unset = UNSET,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    searchable: bool | Unset = UNSET,
    type_def_name: str | Unset = UNSET,
    versioned: bool | Unset = UNSET,
    recoverable: bool | Unset = UNSET,
    content_type: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> Response[Error2 | FileResource]:
    """Create a new file resource

     Creates a new file resource by passing a file in the form of a multipart request.

    Args:
        expiration_time_stamp (str | Unset):
        parent_folder_uri (str | Unset):
        searchable (bool | Unset):
        type_def_name (str | Unset):
        versioned (bool | Unset):
        recoverable (bool | Unset):
        content_type (str | Unset):
        content_disposition (str | Unset):
        body (CreateNewFileMultiPartBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResource]
    """

    kwargs = _get_kwargs(
        body=body,
        expiration_time_stamp=expiration_time_stamp,
        parent_folder_uri=parent_folder_uri,
        searchable=searchable,
        type_def_name=type_def_name,
        versioned=versioned,
        recoverable=recoverable,
        content_type=content_type,
        content_disposition=content_disposition,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CreateNewFileMultiPartBody | Unset = UNSET,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    searchable: bool | Unset = UNSET,
    type_def_name: str | Unset = UNSET,
    versioned: bool | Unset = UNSET,
    recoverable: bool | Unset = UNSET,
    content_type: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> Error2 | FileResource | None:
    """Create a new file resource

     Creates a new file resource by passing a file in the form of a multipart request.

    Args:
        expiration_time_stamp (str | Unset):
        parent_folder_uri (str | Unset):
        searchable (bool | Unset):
        type_def_name (str | Unset):
        versioned (bool | Unset):
        recoverable (bool | Unset):
        content_type (str | Unset):
        content_disposition (str | Unset):
        body (CreateNewFileMultiPartBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResource
    """

    return sync_detailed(
        client=client,
        body=body,
        expiration_time_stamp=expiration_time_stamp,
        parent_folder_uri=parent_folder_uri,
        searchable=searchable,
        type_def_name=type_def_name,
        versioned=versioned,
        recoverable=recoverable,
        content_type=content_type,
        content_disposition=content_disposition,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateNewFileMultiPartBody | Unset = UNSET,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    searchable: bool | Unset = UNSET,
    type_def_name: str | Unset = UNSET,
    versioned: bool | Unset = UNSET,
    recoverable: bool | Unset = UNSET,
    content_type: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> Response[Error2 | FileResource]:
    """Create a new file resource

     Creates a new file resource by passing a file in the form of a multipart request.

    Args:
        expiration_time_stamp (str | Unset):
        parent_folder_uri (str | Unset):
        searchable (bool | Unset):
        type_def_name (str | Unset):
        versioned (bool | Unset):
        recoverable (bool | Unset):
        content_type (str | Unset):
        content_disposition (str | Unset):
        body (CreateNewFileMultiPartBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResource]
    """

    kwargs = _get_kwargs(
        body=body,
        expiration_time_stamp=expiration_time_stamp,
        parent_folder_uri=parent_folder_uri,
        searchable=searchable,
        type_def_name=type_def_name,
        versioned=versioned,
        recoverable=recoverable,
        content_type=content_type,
        content_disposition=content_disposition,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateNewFileMultiPartBody | Unset = UNSET,
    expiration_time_stamp: str | Unset = UNSET,
    parent_folder_uri: str | Unset = UNSET,
    searchable: bool | Unset = UNSET,
    type_def_name: str | Unset = UNSET,
    versioned: bool | Unset = UNSET,
    recoverable: bool | Unset = UNSET,
    content_type: str | Unset = UNSET,
    content_disposition: str | Unset = UNSET,
) -> Error2 | FileResource | None:
    """Create a new file resource

     Creates a new file resource by passing a file in the form of a multipart request.

    Args:
        expiration_time_stamp (str | Unset):
        parent_folder_uri (str | Unset):
        searchable (bool | Unset):
        type_def_name (str | Unset):
        versioned (bool | Unset):
        recoverable (bool | Unset):
        content_type (str | Unset):
        content_disposition (str | Unset):
        body (CreateNewFileMultiPartBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResource
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            expiration_time_stamp=expiration_time_stamp,
            parent_folder_uri=parent_folder_uri,
            searchable=searchable,
            type_def_name=type_def_name,
            versioned=versioned,
            recoverable=recoverable,
            content_type=content_type,
            content_disposition=content_disposition,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.file import File
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    object_type_name: str,
    object_id: str,
    file_id: str,
    *,
    include_extracted_content: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    params: dict[str, Any] = {}

    params["includeExtractedContent"] = include_extracted_content

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/documents/{object_type_name}/{object_id}/files/{file_id}".format(
            object_type_name=quote(str(object_type_name), safe=""),
            object_id=quote(str(object_id), safe=""),
            file_id=quote(str(file_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> File | SasError | None:
    if response.status_code == 200:
        response_200 = File.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if response.status_code == 412:
        response_412 = errors.parse_error_model(SasError, response)

        return response_412

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[File | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    object_type_name: str,
    object_id: str,
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_extracted_content: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> Response[File | SasError]:
    """Update the file association object with the specified file ID

     Updates the file metadata for the file with the specified object type, object type ID, and file ID.
    You can update the following fields: name, description, displayOrder and properties. If the file
    association is a link to an external file, you can also update the extractedContent field. Updates
    to any other fields are ignored.

    Args:
        object_type_name (str):
        object_id (str):
        file_id (str):
        include_extracted_content (bool | Unset):  Default: False.
        if_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        file_id=file_id,
        include_extracted_content=include_extracted_content,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    object_type_name: str,
    object_id: str,
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_extracted_content: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> File | SasError | None:
    """Update the file association object with the specified file ID

     Updates the file metadata for the file with the specified object type, object type ID, and file ID.
    You can update the following fields: name, description, displayOrder and properties. If the file
    association is a link to an external file, you can also update the extractedContent field. Updates
    to any other fields are ignored.

    Args:
        object_type_name (str):
        object_id (str):
        file_id (str):
        include_extracted_content (bool | Unset):  Default: False.
        if_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        File | SasError
    """

    return sync_detailed(
        object_type_name=object_type_name,
        object_id=object_id,
        file_id=file_id,
        client=client,
        include_extracted_content=include_extracted_content,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    object_id: str,
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_extracted_content: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> Response[File | SasError]:
    """Update the file association object with the specified file ID

     Updates the file metadata for the file with the specified object type, object type ID, and file ID.
    You can update the following fields: name, description, displayOrder and properties. If the file
    association is a link to an external file, you can also update the extractedContent field. Updates
    to any other fields are ignored.

    Args:
        object_type_name (str):
        object_id (str):
        file_id (str):
        include_extracted_content (bool | Unset):  Default: False.
        if_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        file_id=file_id,
        include_extracted_content=include_extracted_content,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    object_id: str,
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_extracted_content: bool | Unset = False,
    if_match: str | Unset = UNSET,
) -> File | SasError | None:
    """Update the file association object with the specified file ID

     Updates the file metadata for the file with the specified object type, object type ID, and file ID.
    You can update the following fields: name, description, displayOrder and properties. If the file
    association is a link to an external file, you can also update the extractedContent field. Updates
    to any other fields are ignored.

    Args:
        object_type_name (str):
        object_id (str):
        file_id (str):
        include_extracted_content (bool | Unset):  Default: False.
        if_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        File | SasError
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            object_id=object_id,
            file_id=file_id,
            client=client,
            include_extracted_content=include_extracted_content,
            if_match=if_match,
        )
    ).parsed

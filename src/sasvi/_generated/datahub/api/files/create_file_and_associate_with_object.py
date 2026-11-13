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
    *,
    body: File,
    copy_file_from: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["copyFileFrom"] = copy_file_from

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/documents/{object_type_name}/{object_id}/files".format(
            object_type_name=quote(str(object_type_name), safe=""),
            object_id=quote(str(object_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> File | SasError | None:
    if response.status_code == 201:
        response_201 = File.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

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
    *,
    client: AuthenticatedClient | Client,
    body: File,
    copy_file_from: str | Unset = UNSET,
) -> Response[File | SasError]:
    """Create a file association object and associate it with an object

     Creates a file association. You can create a file association by using the representation that is
    contained in the request body or by reusing a file that is already associated with an object.
    To create a file association using the representation that is contained in the request body, the
    file to which the file association points (via its Location property) must exist in the Files
    service and must not be associated with another object.
    To create a file association by using a file that is already associated with an object, call this
    endpoint without a request body and use the copyFileFrom parameter to identify the file. The Data
    Hub service copies the file enabling it to be associated with a different object. The object that is
    identified by the objectTypeName and objectId in the path is associated with the copied file.

    Args:
        object_type_name (str):
        object_id (str):
        copy_file_from (str | Unset):
        body (File): The metadata for a file associated that is with a document. The actual file
            content is stored by the Files service.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        body=body,
        copy_file_from=copy_file_from,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    object_type_name: str,
    object_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: File,
    copy_file_from: str | Unset = UNSET,
) -> File | SasError | None:
    """Create a file association object and associate it with an object

     Creates a file association. You can create a file association by using the representation that is
    contained in the request body or by reusing a file that is already associated with an object.
    To create a file association using the representation that is contained in the request body, the
    file to which the file association points (via its Location property) must exist in the Files
    service and must not be associated with another object.
    To create a file association by using a file that is already associated with an object, call this
    endpoint without a request body and use the copyFileFrom parameter to identify the file. The Data
    Hub service copies the file enabling it to be associated with a different object. The object that is
    identified by the objectTypeName and objectId in the path is associated with the copied file.

    Args:
        object_type_name (str):
        object_id (str):
        copy_file_from (str | Unset):
        body (File): The metadata for a file associated that is with a document. The actual file
            content is stored by the Files service.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        File | SasError
    """

    return sync_detailed(
        object_type_name=object_type_name,
        object_id=object_id,
        client=client,
        body=body,
        copy_file_from=copy_file_from,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    object_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: File,
    copy_file_from: str | Unset = UNSET,
) -> Response[File | SasError]:
    """Create a file association object and associate it with an object

     Creates a file association. You can create a file association by using the representation that is
    contained in the request body or by reusing a file that is already associated with an object.
    To create a file association using the representation that is contained in the request body, the
    file to which the file association points (via its Location property) must exist in the Files
    service and must not be associated with another object.
    To create a file association by using a file that is already associated with an object, call this
    endpoint without a request body and use the copyFileFrom parameter to identify the file. The Data
    Hub service copies the file enabling it to be associated with a different object. The object that is
    identified by the objectTypeName and objectId in the path is associated with the copied file.

    Args:
        object_type_name (str):
        object_id (str):
        copy_file_from (str | Unset):
        body (File): The metadata for a file associated that is with a document. The actual file
            content is stored by the Files service.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        body=body,
        copy_file_from=copy_file_from,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    object_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: File,
    copy_file_from: str | Unset = UNSET,
) -> File | SasError | None:
    """Create a file association object and associate it with an object

     Creates a file association. You can create a file association by using the representation that is
    contained in the request body or by reusing a file that is already associated with an object.
    To create a file association using the representation that is contained in the request body, the
    file to which the file association points (via its Location property) must exist in the Files
    service and must not be associated with another object.
    To create a file association by using a file that is already associated with an object, call this
    endpoint without a request body and use the copyFileFrom parameter to identify the file. The Data
    Hub service copies the file enabling it to be associated with a different object. The object that is
    identified by the objectTypeName and objectId in the path is associated with the copied file.

    Args:
        object_type_name (str):
        object_id (str):
        copy_file_from (str | Unset):
        body (File): The metadata for a file associated that is with a document. The actual file
            content is stored by the Files service.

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
            client=client,
            body=body,
            copy_file_from=copy_file_from,
        )
    ).parsed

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
from ...types import Response


def _get_kwargs(
    entity_type_name: str,
    document_id: str,
    *,
    body: File,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/documents/{entity_type_name}/{document_id}/attachments".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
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
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: File,
) -> Response[File | SasError]:
    """Create file attachment metadata

     Creates file attachment metadata on a document. To create an attachment, upload the file to the SAS
    Viya Files service, and then use the Files service response to construct a request to the Data Hub
    createDocumentAttachment endpoint. </br></br>
    Here is an example of how to upload a file to the Files service (as of version 1.1 of the Files
    service):

    ``` POST /files/files?parentFolderUri=/folders/folders/${clientGeneratedUuid} ```
    </br></br> The payload of the request is the file. Refer to the Files API documentation for complete
    information about how to upload a file. </br></br>
    The client generates the UUID, which
     acts as the file name. That UUID is used in the Data Hub attachments request
    in the "id" and "location" properties. The "location" property is the relative URI path to download
    the document from the Files service. Obtain additional property values, such as "type" and "size",
    from the response of the POST request to the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        body (File): The metadata for a file associated that is with a document. The actual file
            content is stored by the Files service.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: File,
) -> File | SasError | None:
    """Create file attachment metadata

     Creates file attachment metadata on a document. To create an attachment, upload the file to the SAS
    Viya Files service, and then use the Files service response to construct a request to the Data Hub
    createDocumentAttachment endpoint. </br></br>
    Here is an example of how to upload a file to the Files service (as of version 1.1 of the Files
    service):

    ``` POST /files/files?parentFolderUri=/folders/folders/${clientGeneratedUuid} ```
    </br></br> The payload of the request is the file. Refer to the Files API documentation for complete
    information about how to upload a file. </br></br>
    The client generates the UUID, which
     acts as the file name. That UUID is used in the Data Hub attachments request
    in the "id" and "location" properties. The "location" property is the relative URI path to download
    the document from the Files service. Obtain additional property values, such as "type" and "size",
    from the response of the POST request to the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        body (File): The metadata for a file associated that is with a document. The actual file
            content is stored by the Files service.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        File | SasError
    """

    return sync_detailed(
        entity_type_name=entity_type_name,
        document_id=document_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: File,
) -> Response[File | SasError]:
    """Create file attachment metadata

     Creates file attachment metadata on a document. To create an attachment, upload the file to the SAS
    Viya Files service, and then use the Files service response to construct a request to the Data Hub
    createDocumentAttachment endpoint. </br></br>
    Here is an example of how to upload a file to the Files service (as of version 1.1 of the Files
    service):

    ``` POST /files/files?parentFolderUri=/folders/folders/${clientGeneratedUuid} ```
    </br></br> The payload of the request is the file. Refer to the Files API documentation for complete
    information about how to upload a file. </br></br>
    The client generates the UUID, which
     acts as the file name. That UUID is used in the Data Hub attachments request
    in the "id" and "location" properties. The "location" property is the relative URI path to download
    the document from the Files service. Obtain additional property values, such as "type" and "size",
    from the response of the POST request to the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        body (File): The metadata for a file associated that is with a document. The actual file
            content is stored by the Files service.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: File,
) -> File | SasError | None:
    """Create file attachment metadata

     Creates file attachment metadata on a document. To create an attachment, upload the file to the SAS
    Viya Files service, and then use the Files service response to construct a request to the Data Hub
    createDocumentAttachment endpoint. </br></br>
    Here is an example of how to upload a file to the Files service (as of version 1.1 of the Files
    service):

    ``` POST /files/files?parentFolderUri=/folders/folders/${clientGeneratedUuid} ```
    </br></br> The payload of the request is the file. Refer to the Files API documentation for complete
    information about how to upload a file. </br></br>
    The client generates the UUID, which
     acts as the file name. That UUID is used in the Data Hub attachments request
    in the "id" and "location" properties. The "location" property is the relative URI path to download
    the document from the Files service. Obtain additional property values, such as "type" and "size",
    from the response of the POST request to the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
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
            entity_type_name=entity_type_name,
            document_id=document_id,
            client=client,
            body=body,
        )
    ).parsed

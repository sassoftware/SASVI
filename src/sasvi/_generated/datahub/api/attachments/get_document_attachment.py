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
    attachment_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{entity_type_name}/{document_id}/attachments/{attachment_id}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
            attachment_id=quote(str(attachment_id), safe=""),
        ),
    }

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
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[File | SasError]:
    """Get file attachment metadata associated with a document

     Retrieves the file attachment metadata that is associated with a document. The "location" property
    is the relative URI path to download the document from the Files service. To retrieve the contents
    of an attachment, use the URI that is provided in the "location" field:
    ``` GET ${hostAndPort}${valueOfLocationProperty} ``` . <br></br>
    Note that `hostAndPort` is the host and port of the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        attachment_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        attachment_id=attachment_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entity_type_name: str,
    document_id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> File | SasError | None:
    """Get file attachment metadata associated with a document

     Retrieves the file attachment metadata that is associated with a document. The "location" property
    is the relative URI path to download the document from the Files service. To retrieve the contents
    of an attachment, use the URI that is provided in the "location" field:
    ``` GET ${hostAndPort}${valueOfLocationProperty} ``` . <br></br>
    Note that `hostAndPort` is the host and port of the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        attachment_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        File | SasError
    """

    return sync_detailed(
        entity_type_name=entity_type_name,
        document_id=document_id,
        attachment_id=attachment_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[File | SasError]:
    """Get file attachment metadata associated with a document

     Retrieves the file attachment metadata that is associated with a document. The "location" property
    is the relative URI path to download the document from the Files service. To retrieve the contents
    of an attachment, use the URI that is provided in the "location" field:
    ``` GET ${hostAndPort}${valueOfLocationProperty} ``` . <br></br>
    Note that `hostAndPort` is the host and port of the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        attachment_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        attachment_id=attachment_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_name: str,
    document_id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> File | SasError | None:
    """Get file attachment metadata associated with a document

     Retrieves the file attachment metadata that is associated with a document. The "location" property
    is the relative URI path to download the document from the Files service. To retrieve the contents
    of an attachment, use the URI that is provided in the "location" field:
    ``` GET ${hostAndPort}${valueOfLocationProperty} ``` . <br></br>
    Note that `hostAndPort` is the host and port of the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        attachment_id (str):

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
            attachment_id=attachment_id,
            client=client,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import Response


def _get_kwargs(
    entity_type_name: str,
    document_id: str,
    attachment_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/documents/{entity_type_name}/{document_id}/attachments/{attachment_id}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
            attachment_id=quote(str(attachment_id), safe=""),
        ),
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
    entity_type_name: str,
    document_id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any]:
    """Get headers for file attachment metadata

     Retrieves headers for the file attachment metadata that is associated with a document. The
    "location" property is the relative URI path to download the document from the Files service. To
    retrieve the contents of an attachment, use the URI that is provided in the "location" field:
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
        Response[Any]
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


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any]:
    """Get headers for file attachment metadata

     Retrieves headers for the file attachment metadata that is associated with a document. The
    "location" property is the relative URI path to download the document from the Files service. To
    retrieve the contents of an attachment, use the URI that is provided in the "location" field:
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
        Response[Any]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        attachment_id=attachment_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)

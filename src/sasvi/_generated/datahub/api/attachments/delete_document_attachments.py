# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entity_type_name: str,
    document_id: str,
    attachment_id: str,
    *,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/documents/{entity_type_name}/{document_id}/attachments/{attachment_id}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
            attachment_id=quote(str(attachment_id), safe=""),
        ),
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | SasError | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | SasError]:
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
    if_match: str | Unset = UNSET,
) -> Response[Any | SasError]:
    """Delete an attachment from a document

     Deletes an attachment that is associated with a document. The metadata and the file that are stored
    by the Files service are deleted.

    Args:
        entity_type_name (str):
        document_id (str):
        attachment_id (str):
        if_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        attachment_id=attachment_id,
        if_match=if_match,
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
    if_match: str | Unset = UNSET,
) -> Any | SasError | None:
    """Delete an attachment from a document

     Deletes an attachment that is associated with a document. The metadata and the file that are stored
    by the Files service are deleted.

    Args:
        entity_type_name (str):
        document_id (str):
        attachment_id (str):
        if_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return sync_detailed(
        entity_type_name=entity_type_name,
        document_id=document_id,
        attachment_id=attachment_id,
        client=client,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
    if_match: str | Unset = UNSET,
) -> Response[Any | SasError]:
    """Delete an attachment from a document

     Deletes an attachment that is associated with a document. The metadata and the file that are stored
    by the Files service are deleted.

    Args:
        entity_type_name (str):
        document_id (str):
        attachment_id (str):
        if_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        attachment_id=attachment_id,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_name: str,
    document_id: str,
    attachment_id: str,
    *,
    client: AuthenticatedClient | Client,
    if_match: str | Unset = UNSET,
) -> Any | SasError | None:
    """Delete an attachment from a document

     Deletes an attachment that is associated with a document. The metadata and the file that are stored
    by the Files service are deleted.

    Args:
        entity_type_name (str):
        document_id (str):
        attachment_id (str):
        if_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return (
        await asyncio_detailed(
            entity_type_name=entity_type_name,
            document_id=document_id,
            attachment_id=attachment_id,
            client=client,
            if_match=if_match,
        )
    ).parsed

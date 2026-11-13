# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.enriched_document import EnrichedDocument
from ...models.sas_error import SasError
from ...models.update_internal_document_accept import (
    UpdateInternalDocumentAccept,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entity_type_name: str,
    document_id: str,
    *,
    body: EnrichedDocument | Unset = UNSET,
    accept: UpdateInternalDocumentAccept | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept, Unset):
        headers["Accept"] = str(accept)

    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/documents/{entity_type_name}/{document_id}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> EnrichedDocument | SasError | None:
    if response.status_code == 200:
        response_200 = EnrichedDocument.from_dict(response.json())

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

    if response.status_code == 428:
        response_428 = errors.parse_error_model(SasError, response)

        return response_428

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[EnrichedDocument | SasError]:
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
    body: EnrichedDocument | Unset = UNSET,
    accept: UpdateInternalDocumentAccept | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[EnrichedDocument | SasError]:
    """Update an internal document

     Updates an internal document. This is an appropriate way to add child documents or worksheets to the
    document. The content
     of the request is the existing document. Updating external documents is not allowed.

    Args:
        entity_type_name (str):
        document_id (str):
        accept (UpdateInternalDocumentAccept | Unset):
        if_match (str | Unset):
        body (EnrichedDocument | Unset): The actual data that is associated with a particular
            Entity Type. Entity Types are the metadata and Documents are the data. The document is
            "enriched" with additional data such as comments, insights, and workspaces.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocument | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        body=body,
        accept=accept,
        if_match=if_match,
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
    body: EnrichedDocument | Unset = UNSET,
    accept: UpdateInternalDocumentAccept | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> EnrichedDocument | SasError | None:
    """Update an internal document

     Updates an internal document. This is an appropriate way to add child documents or worksheets to the
    document. The content
     of the request is the existing document. Updating external documents is not allowed.

    Args:
        entity_type_name (str):
        document_id (str):
        accept (UpdateInternalDocumentAccept | Unset):
        if_match (str | Unset):
        body (EnrichedDocument | Unset): The actual data that is associated with a particular
            Entity Type. Entity Types are the metadata and Documents are the data. The document is
            "enriched" with additional data such as comments, insights, and workspaces.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichedDocument | SasError
    """

    return sync_detailed(
        entity_type_name=entity_type_name,
        document_id=document_id,
        client=client,
        body=body,
        accept=accept,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EnrichedDocument | Unset = UNSET,
    accept: UpdateInternalDocumentAccept | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[EnrichedDocument | SasError]:
    """Update an internal document

     Updates an internal document. This is an appropriate way to add child documents or worksheets to the
    document. The content
     of the request is the existing document. Updating external documents is not allowed.

    Args:
        entity_type_name (str):
        document_id (str):
        accept (UpdateInternalDocumentAccept | Unset):
        if_match (str | Unset):
        body (EnrichedDocument | Unset): The actual data that is associated with a particular
            Entity Type. Entity Types are the metadata and Documents are the data. The document is
            "enriched" with additional data such as comments, insights, and workspaces.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocument | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        body=body,
        accept=accept,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EnrichedDocument | Unset = UNSET,
    accept: UpdateInternalDocumentAccept | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> EnrichedDocument | SasError | None:
    """Update an internal document

     Updates an internal document. This is an appropriate way to add child documents or worksheets to the
    document. The content
     of the request is the existing document. Updating external documents is not allowed.

    Args:
        entity_type_name (str):
        document_id (str):
        accept (UpdateInternalDocumentAccept | Unset):
        if_match (str | Unset):
        body (EnrichedDocument | Unset): The actual data that is associated with a particular
            Entity Type. Entity Types are the metadata and Documents are the data. The document is
            "enriched" with additional data such as comments, insights, and workspaces.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichedDocument | SasError
    """

    return (
        await asyncio_detailed(
            entity_type_name=entity_type_name,
            document_id=document_id,
            client=client,
            body=body,
            accept=accept,
            if_match=if_match,
        )
    ).parsed

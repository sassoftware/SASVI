# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_new_internal_document_operation import (
    CreateNewInternalDocumentOperation,
)
from ...models.document_and_link import DocumentAndLink
from ...models.enriched_document import EnrichedDocument
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EnrichedDocument | Unset = UNSET,
    field_operation: CreateNewInternalDocumentOperation | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_field_operation: str | Unset = UNSET
    if not isinstance(field_operation, Unset):
        json_field_operation = field_operation

    params["_operation"] = json_field_operation

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/documents",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> DocumentAndLink | EnrichedDocument | SasError | None:
    if response.status_code == 201:

        def _parse_response_201(data: object) -> DocumentAndLink | EnrichedDocument:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_201_type_0 = EnrichedDocument.from_dict(data)

                return response_201_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_201_type_1 = DocumentAndLink.from_dict(data)

            return response_201_type_1

        response_201 = _parse_response_201(response.json())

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
) -> Response[DocumentAndLink | EnrichedDocument | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EnrichedDocument | Unset = UNSET,
    field_operation: CreateNewInternalDocumentOperation | Unset = UNSET,
) -> Response[DocumentAndLink | EnrichedDocument | SasError]:
    """Create a new internal document

     Creates a new internal document. If child documents are included in the request body, new child
    documents are also created.

    Args:
        field_operation (CreateNewInternalDocumentOperation | Unset):
        body (EnrichedDocument | Unset): The actual data that is associated with a particular
            Entity Type. Entity Types are the metadata and Documents are the data. The document is
            "enriched" with additional data such as comments, insights, and workspaces.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DocumentAndLink | EnrichedDocument | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        field_operation=field_operation,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: EnrichedDocument | Unset = UNSET,
    field_operation: CreateNewInternalDocumentOperation | Unset = UNSET,
) -> DocumentAndLink | EnrichedDocument | SasError | None:
    """Create a new internal document

     Creates a new internal document. If child documents are included in the request body, new child
    documents are also created.

    Args:
        field_operation (CreateNewInternalDocumentOperation | Unset):
        body (EnrichedDocument | Unset): The actual data that is associated with a particular
            Entity Type. Entity Types are the metadata and Documents are the data. The document is
            "enriched" with additional data such as comments, insights, and workspaces.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DocumentAndLink | EnrichedDocument | SasError
    """

    return sync_detailed(
        client=client,
        body=body,
        field_operation=field_operation,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EnrichedDocument | Unset = UNSET,
    field_operation: CreateNewInternalDocumentOperation | Unset = UNSET,
) -> Response[DocumentAndLink | EnrichedDocument | SasError]:
    """Create a new internal document

     Creates a new internal document. If child documents are included in the request body, new child
    documents are also created.

    Args:
        field_operation (CreateNewInternalDocumentOperation | Unset):
        body (EnrichedDocument | Unset): The actual data that is associated with a particular
            Entity Type. Entity Types are the metadata and Documents are the data. The document is
            "enriched" with additional data such as comments, insights, and workspaces.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DocumentAndLink | EnrichedDocument | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        field_operation=field_operation,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EnrichedDocument | Unset = UNSET,
    field_operation: CreateNewInternalDocumentOperation | Unset = UNSET,
) -> DocumentAndLink | EnrichedDocument | SasError | None:
    """Create a new internal document

     Creates a new internal document. If child documents are included in the request body, new child
    documents are also created.

    Args:
        field_operation (CreateNewInternalDocumentOperation | Unset):
        body (EnrichedDocument | Unset): The actual data that is associated with a particular
            Entity Type. Entity Types are the metadata and Documents are the data. The document is
            "enriched" with additional data such as comments, insights, and workspaces.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DocumentAndLink | EnrichedDocument | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            field_operation=field_operation,
        )
    ).parsed

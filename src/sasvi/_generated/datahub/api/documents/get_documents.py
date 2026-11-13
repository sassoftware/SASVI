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
from ...models.get_documents_accept_item import (
    GetDocumentsAcceptItem,
)
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entity_type_name: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
    accept_item: GetDocumentsAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["depth"] = depth

    params["includeDisplayLabel"] = include_display_label

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{entity_type_name}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> SasError | list[EnrichedDocument] | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> list[EnrichedDocument]:
            if not isinstance(data, list):
                raise TypeError()
            response_200_type_0 = []
            _response_200_type_0 = data
            for response_200_type_0_item_data in _response_200_type_0:
                response_200_type_0_item = EnrichedDocument.from_dict(response_200_type_0_item_data)

                response_200_type_0.append(response_200_type_0_item)

            return response_200_type_0

        response_200 = _parse_response_200(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if response.status_code == 415:
        response_415 = errors.parse_error_model(SasError, response)

        return response_415

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[SasError | list[EnrichedDocument]]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    entity_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
    accept_item: GetDocumentsAcceptItem | Unset = UNSET,
) -> Response[SasError | list[EnrichedDocument]]:
    """Get a collection of documents by entity type

     Retrieves a collection of documents for the specified entity type. To filter the collection of
    documents, submit a GET via POST request.
    Requesting a collection of child documents is not supported.

    Args:
        entity_type_name (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.
        accept_item (GetDocumentsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | list[EnrichedDocument]]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        start=start,
        limit=limit,
        depth=depth,
        include_display_label=include_display_label,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entity_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
    accept_item: GetDocumentsAcceptItem | Unset = UNSET,
) -> SasError | list[EnrichedDocument] | None:
    """Get a collection of documents by entity type

     Retrieves a collection of documents for the specified entity type. To filter the collection of
    documents, submit a GET via POST request.
    Requesting a collection of child documents is not supported.

    Args:
        entity_type_name (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.
        accept_item (GetDocumentsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | list[EnrichedDocument]
    """

    return sync_detailed(
        entity_type_name=entity_type_name,
        client=client,
        start=start,
        limit=limit,
        depth=depth,
        include_display_label=include_display_label,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    entity_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
    accept_item: GetDocumentsAcceptItem | Unset = UNSET,
) -> Response[SasError | list[EnrichedDocument]]:
    """Get a collection of documents by entity type

     Retrieves a collection of documents for the specified entity type. To filter the collection of
    documents, submit a GET via POST request.
    Requesting a collection of child documents is not supported.

    Args:
        entity_type_name (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.
        accept_item (GetDocumentsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | list[EnrichedDocument]]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        start=start,
        limit=limit,
        depth=depth,
        include_display_label=include_display_label,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
    accept_item: GetDocumentsAcceptItem | Unset = UNSET,
) -> SasError | list[EnrichedDocument] | None:
    """Get a collection of documents by entity type

     Retrieves a collection of documents for the specified entity type. To filter the collection of
    documents, submit a GET via POST request.
    Requesting a collection of child documents is not supported.

    Args:
        entity_type_name (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.
        accept_item (GetDocumentsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | list[EnrichedDocument]
    """

    return (
        await asyncio_detailed(
            entity_type_name=entity_type_name,
            client=client,
            start=start,
            limit=limit,
            depth=depth,
            include_display_label=include_display_label,
            accept_item=accept_item,
        )
    ).parsed

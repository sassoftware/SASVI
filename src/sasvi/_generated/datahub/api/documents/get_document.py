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
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entity_type_name: str,
    document_id: str,
    *,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["depth"] = depth

    params["includeDisplayLabel"] = include_display_label

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{entity_type_name}/{document_id}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
        "params": params,
    }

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
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
) -> Response[EnrichedDocument | SasError]:
    """Get a document by ID

     Retrieves a document by ID. You can use a parameter to specify whether child documents are returned.
    Both internal and external documents can be read.

    Args:
        entity_type_name (str):
        document_id (str):
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocument | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        depth=depth,
        include_display_label=include_display_label,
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
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
) -> EnrichedDocument | SasError | None:
    """Get a document by ID

     Retrieves a document by ID. You can use a parameter to specify whether child documents are returned.
    Both internal and external documents can be read.

    Args:
        entity_type_name (str):
        document_id (str):
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.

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
        depth=depth,
        include_display_label=include_display_label,
    ).parsed


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
) -> Response[EnrichedDocument | SasError]:
    """Get a document by ID

     Retrieves a document by ID. You can use a parameter to specify whether child documents are returned.
    Both internal and external documents can be read.

    Args:
        entity_type_name (str):
        document_id (str):
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocument | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        depth=depth,
        include_display_label=include_display_label,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
) -> EnrichedDocument | SasError | None:
    """Get a document by ID

     Retrieves a document by ID. You can use a parameter to specify whether child documents are returned.
    Both internal and external documents can be read.

    Args:
        entity_type_name (str):
        document_id (str):
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.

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
            depth=depth,
            include_display_label=include_display_label,
        )
    ).parsed

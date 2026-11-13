# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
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
        "method": "head",
        "url": "/documents/{entity_type_name}/{document_id}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
        "params": params,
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
    *,
    client: AuthenticatedClient | Client,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
) -> Response[Any]:
    """Get headers for a document by ID

     Retrieves headers for a document by ID. Both internal and external documents can be read.

    Args:
        entity_type_name (str):
        document_id (str):
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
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


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    depth: str | Unset = "0",
    include_display_label: bool | Unset = False,
) -> Response[Any]:
    """Get headers for a document by ID

     Retrieves headers for a document by ID. Both internal and external documents can be read.

    Args:
        entity_type_name (str):
        document_id (str):
        depth (str | Unset):  Default: '0'.
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        depth=depth,
        include_display_label=include_display_label,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)

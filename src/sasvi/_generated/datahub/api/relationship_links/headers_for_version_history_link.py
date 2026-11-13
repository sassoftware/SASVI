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
    version: str,
    *,
    field_id: str,
    include_display_label: bool | Unset = False,
    changed_only: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["_id"] = field_id

    params["includeDisplayLabel"] = include_display_label

    params["changedOnly"] = changed_only

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/links/@item/versions/{version}".format(
            version=quote(str(version), safe=""),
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
    version: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    include_display_label: bool | Unset = False,
    changed_only: bool | Unset = False,
) -> Response[Any]:
    """Get headers for a version from the version history of a link

     Retrieves headers for the full representation of a version from a link's version history. The link
    to fetch the full representation is returned with version summaries.

    Args:
        version (str):
        field_id (str):
        include_display_label (bool | Unset):  Default: False.
        changed_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        version=version,
        field_id=field_id,
        include_display_label=include_display_label,
        changed_only=changed_only,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    version: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    include_display_label: bool | Unset = False,
    changed_only: bool | Unset = False,
) -> Response[Any]:
    """Get headers for a version from the version history of a link

     Retrieves headers for the full representation of a version from a link's version history. The link
    to fetch the full representation is returned with version summaries.

    Args:
        version (str):
        field_id (str):
        include_display_label (bool | Unset):  Default: False.
        changed_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        version=version,
        field_id=field_id,
        include_display_label=include_display_label,
        changed_only=changed_only,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    preserve_newest_index_name: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["preserveNewestIndexName"] = preserve_newest_index_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/admin/indices",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | None:
    if response.status_code == 204:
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
    *,
    client: AuthenticatedClient | Client,
    preserve_newest_index_name: bool | Unset = False,
) -> Response[Any]:
    """Delete the indices for all types

     Deletes the indexes (and therefore indexed data) for all of the configured types. This operation
    cannot be undone without first making a backup of the indexed data directly from the underlying
    search engine. No errors are reported when indexes have already been deleted. If the intention is to
    reload the data after deleting all the indexes, one will need to make a POST request to
    /admin/indices to create empty indexes for all of the configured types prior to reloading the data.

    Args:
        preserve_newest_index_name (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        preserve_newest_index_name=preserve_newest_index_name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    preserve_newest_index_name: bool | Unset = False,
) -> Response[Any]:
    """Delete the indices for all types

     Deletes the indexes (and therefore indexed data) for all of the configured types. This operation
    cannot be undone without first making a backup of the indexed data directly from the underlying
    search engine. No errors are reported when indexes have already been deleted. If the intention is to
    reload the data after deleting all the indexes, one will need to make a POST request to
    /admin/indices to create empty indexes for all of the configured types prior to reloading the data.

    Args:
        preserve_newest_index_name (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        preserve_newest_index_name=preserve_newest_index_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)

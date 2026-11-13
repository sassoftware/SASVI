# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.index_collection import IndexCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    searchable: bool | Unset = True,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["searchable"] = searchable

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/admin/indices",
        "params": params,
    }

    _kwargs["headers"] = {"Accept": "application/json"}
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> IndexCollection | None:
    if response.status_code == 200:
        response_200 = IndexCollection.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[IndexCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    searchable: bool | Unset = True,
) -> Response[IndexCollection]:
    """Create indices for all types

     Ensures that an index exists for each configured type when the searchable query parameter is set to
    true, otherwise creates new unsearchable indices for each configured type. This is especially
    required when re-indexing data from a source database (see example [Use Case Five](#Use-Case-Five)).
    No errors are reported if the indices already exist. Returns the name of the newest index for each
    type.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        searchable (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IndexCollection]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        searchable=searchable,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    searchable: bool | Unset = True,
) -> IndexCollection | None:
    """Create indices for all types

     Ensures that an index exists for each configured type when the searchable query parameter is set to
    true, otherwise creates new unsearchable indices for each configured type. This is especially
    required when re-indexing data from a source database (see example [Use Case Five](#Use-Case-Five)).
    No errors are reported if the indices already exist. Returns the name of the newest index for each
    type.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        searchable (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        IndexCollection
    """

    return sync_detailed(
        client=client,
        start=start,
        limit=limit,
        searchable=searchable,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    searchable: bool | Unset = True,
) -> Response[IndexCollection]:
    """Create indices for all types

     Ensures that an index exists for each configured type when the searchable query parameter is set to
    true, otherwise creates new unsearchable indices for each configured type. This is especially
    required when re-indexing data from a source database (see example [Use Case Five](#Use-Case-Five)).
    No errors are reported if the indices already exist. Returns the name of the newest index for each
    type.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        searchable (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IndexCollection]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        searchable=searchable,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    searchable: bool | Unset = True,
) -> IndexCollection | None:
    """Create indices for all types

     Ensures that an index exists for each configured type when the searchable query parameter is set to
    true, otherwise creates new unsearchable indices for each configured type. This is especially
    required when re-indexing data from a source database (see example [Use Case Five](#Use-Case-Five)).
    No errors are reported if the indices already exist. Returns the name of the newest index for each
    type.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        searchable (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        IndexCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            start=start,
            limit=limit,
            searchable=searchable,
        )
    ).parsed

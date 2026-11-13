# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.index import Index
from ...types import UNSET, Response, Unset


def _get_kwargs(
    type_: str,
    *,
    searchable: bool | Unset = True,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["searchable"] = searchable

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/admin/indices/{type_}".format(
            type_=quote(str(type_), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = {"Accept": "application/json"}
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Index | None:
    if response.status_code == 200:
        response_200 = Index.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | Index]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    searchable: bool | Unset = True,
) -> Response[Error2 | Index]:
    """Create an index for a single type

     Ensures that an index exists for the specified type when the searchable query parameter is set to
    true, otherwise creates a new unsearchable index. This is especially required when re-indexing data
    from a source database (see example [Use Case Five](#Use-Case-Five)). No errors are reported if the
    index already exists. Returns the name of the newest index for the specified type.

    Args:
        type_ (str):
        searchable (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Index]
    """

    kwargs = _get_kwargs(
        type_=type_,
        searchable=searchable,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    searchable: bool | Unset = True,
) -> Error2 | Index | None:
    """Create an index for a single type

     Ensures that an index exists for the specified type when the searchable query parameter is set to
    true, otherwise creates a new unsearchable index. This is especially required when re-indexing data
    from a source database (see example [Use Case Five](#Use-Case-Five)). No errors are reported if the
    index already exists. Returns the name of the newest index for the specified type.

    Args:
        type_ (str):
        searchable (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Index
    """

    return sync_detailed(
        type_=type_,
        client=client,
        searchable=searchable,
    ).parsed


async def asyncio_detailed(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    searchable: bool | Unset = True,
) -> Response[Error2 | Index]:
    """Create an index for a single type

     Ensures that an index exists for the specified type when the searchable query parameter is set to
    true, otherwise creates a new unsearchable index. This is especially required when re-indexing data
    from a source database (see example [Use Case Five](#Use-Case-Five)). No errors are reported if the
    index already exists. Returns the name of the newest index for the specified type.

    Args:
        type_ (str):
        searchable (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Index]
    """

    kwargs = _get_kwargs(
        type_=type_,
        searchable=searchable,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    searchable: bool | Unset = True,
) -> Error2 | Index | None:
    """Create an index for a single type

     Ensures that an index exists for the specified type when the searchable query parameter is set to
    true, otherwise creates a new unsearchable index. This is especially required when re-indexing data
    from a source database (see example [Use Case Five](#Use-Case-Five)). No errors are reported if the
    index already exists. Returns the name of the newest index for the specified type.

    Args:
        type_ (str):
        searchable (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Index
    """

    return (
        await asyncio_detailed(
            type_=type_,
            client=client,
            searchable=searchable,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    type_: str,
    *,
    wait_for_refresh: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["waitForRefresh"] = wait_for_refresh

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/admin/data/{type_}/relationships".format(
            type_=quote(str(type_), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Error2 | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | Error2]:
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
    wait_for_refresh: bool | Unset = False,
) -> Response[Any | Error2]:
    """Delete relationships for an object or transaction type

     Deletes all relationships relating to the object or transaction type. This does not apply to
    relationships involving resolved entities. This operation cannot be undone without first making a
    backup of the indexed data directly from the underlying search engine.

    Args:
        type_ (str):
        wait_for_refresh (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        type_=type_,
        wait_for_refresh=wait_for_refresh,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    wait_for_refresh: bool | Unset = False,
) -> Any | Error2 | None:
    """Delete relationships for an object or transaction type

     Deletes all relationships relating to the object or transaction type. This does not apply to
    relationships involving resolved entities. This operation cannot be undone without first making a
    backup of the indexed data directly from the underlying search engine.

    Args:
        type_ (str):
        wait_for_refresh (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return sync_detailed(
        type_=type_,
        client=client,
        wait_for_refresh=wait_for_refresh,
    ).parsed


async def asyncio_detailed(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    wait_for_refresh: bool | Unset = False,
) -> Response[Any | Error2]:
    """Delete relationships for an object or transaction type

     Deletes all relationships relating to the object or transaction type. This does not apply to
    relationships involving resolved entities. This operation cannot be undone without first making a
    backup of the indexed data directly from the underlying search engine.

    Args:
        type_ (str):
        wait_for_refresh (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        type_=type_,
        wait_for_refresh=wait_for_refresh,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    wait_for_refresh: bool | Unset = False,
) -> Any | Error2 | None:
    """Delete relationships for an object or transaction type

     Deletes all relationships relating to the object or transaction type. This does not apply to
    relationships involving resolved entities. This operation cannot be undone without first making a
    backup of the indexed data directly from the underlying search engine.

    Args:
        type_ (str):
        wait_for_refresh (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return (
        await asyncio_detailed(
            type_=type_,
            client=client,
            wait_for_refresh=wait_for_refresh,
        )
    ).parsed

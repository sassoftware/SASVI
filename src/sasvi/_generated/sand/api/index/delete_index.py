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
    preserve_newest_index_name: bool | Unset = False,
    unsearchable_only: bool | Unset = False,
    recreate: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["preserveNewestIndexName"] = preserve_newest_index_name

    params["unsearchableOnly"] = unsearchable_only

    params["recreate"] = recreate

    params["waitForRefresh"] = wait_for_refresh

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/admin/indices/{type_}".format(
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

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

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
    preserve_newest_index_name: bool | Unset = False,
    unsearchable_only: bool | Unset = False,
    recreate: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Response[Any | Error2]:
    """Delete the indices for a single type

     Deletes the index (and therefore indexed data) for a specified type. This operation cannot be undone
    without first making a backup of the indexed data directly from the underlying search engine. No
    error is reported when the index has already been deleted. If the intention is to reload the data
    after deleting the index, the `recreate` parameter should be set to true otherwise a POST request to
    /admin/indices/{type} will be required to create an empty index prior to reloading the data.

    Args:
        type_ (str):
        preserve_newest_index_name (bool | Unset):  Default: False.
        unsearchable_only (bool | Unset):  Default: False.
        recreate (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        type_=type_,
        preserve_newest_index_name=preserve_newest_index_name,
        unsearchable_only=unsearchable_only,
        recreate=recreate,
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
    preserve_newest_index_name: bool | Unset = False,
    unsearchable_only: bool | Unset = False,
    recreate: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Any | Error2 | None:
    """Delete the indices for a single type

     Deletes the index (and therefore indexed data) for a specified type. This operation cannot be undone
    without first making a backup of the indexed data directly from the underlying search engine. No
    error is reported when the index has already been deleted. If the intention is to reload the data
    after deleting the index, the `recreate` parameter should be set to true otherwise a POST request to
    /admin/indices/{type} will be required to create an empty index prior to reloading the data.

    Args:
        type_ (str):
        preserve_newest_index_name (bool | Unset):  Default: False.
        unsearchable_only (bool | Unset):  Default: False.
        recreate (bool | Unset):  Default: False.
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
        preserve_newest_index_name=preserve_newest_index_name,
        unsearchable_only=unsearchable_only,
        recreate=recreate,
        wait_for_refresh=wait_for_refresh,
    ).parsed


async def asyncio_detailed(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    preserve_newest_index_name: bool | Unset = False,
    unsearchable_only: bool | Unset = False,
    recreate: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Response[Any | Error2]:
    """Delete the indices for a single type

     Deletes the index (and therefore indexed data) for a specified type. This operation cannot be undone
    without first making a backup of the indexed data directly from the underlying search engine. No
    error is reported when the index has already been deleted. If the intention is to reload the data
    after deleting the index, the `recreate` parameter should be set to true otherwise a POST request to
    /admin/indices/{type} will be required to create an empty index prior to reloading the data.

    Args:
        type_ (str):
        preserve_newest_index_name (bool | Unset):  Default: False.
        unsearchable_only (bool | Unset):  Default: False.
        recreate (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        type_=type_,
        preserve_newest_index_name=preserve_newest_index_name,
        unsearchable_only=unsearchable_only,
        recreate=recreate,
        wait_for_refresh=wait_for_refresh,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    preserve_newest_index_name: bool | Unset = False,
    unsearchable_only: bool | Unset = False,
    recreate: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Any | Error2 | None:
    """Delete the indices for a single type

     Deletes the index (and therefore indexed data) for a specified type. This operation cannot be undone
    without first making a backup of the indexed data directly from the underlying search engine. No
    error is reported when the index has already been deleted. If the intention is to reload the data
    after deleting the index, the `recreate` parameter should be set to true otherwise a POST request to
    /admin/indices/{type} will be required to create an empty index prior to reloading the data.

    Args:
        type_ (str):
        preserve_newest_index_name (bool | Unset):  Default: False.
        unsearchable_only (bool | Unset):  Default: False.
        recreate (bool | Unset):  Default: False.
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
            preserve_newest_index_name=preserve_newest_index_name,
            unsearchable_only=unsearchable_only,
            recreate=recreate,
            wait_for_refresh=wait_for_refresh,
        )
    ).parsed

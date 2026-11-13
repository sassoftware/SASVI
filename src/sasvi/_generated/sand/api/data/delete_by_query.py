# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.query_request import QueryRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: QueryRequest | Unset = UNSET,
    preserve_newest_index_name: bool | Unset = False,
    exclude_category_aliases: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["preserveNewestIndexName"] = preserve_newest_index_name

    params["excludeCategoryAliases"] = exclude_category_aliases

    params["waitForRefresh"] = wait_for_refresh

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/admin/data",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.query.request+json"

    _kwargs["headers"] = headers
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
    *,
    client: AuthenticatedClient | Client,
    body: QueryRequest | Unset = UNSET,
    preserve_newest_index_name: bool | Unset = False,
    exclude_category_aliases: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Response[Any | Error2]:
    """Delete by query

     Deletes all of the indexed objects and relationships matching the given query. If no request body is
    provided, then all of the indexed objects and relationships are deleted. This operation cannot be
    undone without first making a backup of the indexed data directly from the underlying search engine.

    Args:
        preserve_newest_index_name (bool | Unset):  Default: False.
        exclude_category_aliases (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        body (QueryRequest | Unset): The request to perform an action on data specified by a
            query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
        preserve_newest_index_name=preserve_newest_index_name,
        exclude_category_aliases=exclude_category_aliases,
        wait_for_refresh=wait_for_refresh,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: QueryRequest | Unset = UNSET,
    preserve_newest_index_name: bool | Unset = False,
    exclude_category_aliases: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Any | Error2 | None:
    """Delete by query

     Deletes all of the indexed objects and relationships matching the given query. If no request body is
    provided, then all of the indexed objects and relationships are deleted. This operation cannot be
    undone without first making a backup of the indexed data directly from the underlying search engine.

    Args:
        preserve_newest_index_name (bool | Unset):  Default: False.
        exclude_category_aliases (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        body (QueryRequest | Unset): The request to perform an action on data specified by a
            query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return sync_detailed(
        client=client,
        body=body,
        preserve_newest_index_name=preserve_newest_index_name,
        exclude_category_aliases=exclude_category_aliases,
        wait_for_refresh=wait_for_refresh,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: QueryRequest | Unset = UNSET,
    preserve_newest_index_name: bool | Unset = False,
    exclude_category_aliases: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Response[Any | Error2]:
    """Delete by query

     Deletes all of the indexed objects and relationships matching the given query. If no request body is
    provided, then all of the indexed objects and relationships are deleted. This operation cannot be
    undone without first making a backup of the indexed data directly from the underlying search engine.

    Args:
        preserve_newest_index_name (bool | Unset):  Default: False.
        exclude_category_aliases (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        body (QueryRequest | Unset): The request to perform an action on data specified by a
            query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
        preserve_newest_index_name=preserve_newest_index_name,
        exclude_category_aliases=exclude_category_aliases,
        wait_for_refresh=wait_for_refresh,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: QueryRequest | Unset = UNSET,
    preserve_newest_index_name: bool | Unset = False,
    exclude_category_aliases: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Any | Error2 | None:
    """Delete by query

     Deletes all of the indexed objects and relationships matching the given query. If no request body is
    provided, then all of the indexed objects and relationships are deleted. This operation cannot be
    undone without first making a backup of the indexed data directly from the underlying search engine.

    Args:
        preserve_newest_index_name (bool | Unset):  Default: False.
        exclude_category_aliases (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        body (QueryRequest | Unset): The request to perform an action on data specified by a
            query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            preserve_newest_index_name=preserve_newest_index_name,
            exclude_category_aliases=exclude_category_aliases,
            wait_for_refresh=wait_for_refresh,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.assisted_search_request import AssistedSearchRequest
from ...models.assisted_search_response import AssistedSearchResponse
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AssistedSearchRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/assistedSearches",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.assisted.search.request+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AssistedSearchResponse | Error2 | None:
    if response.status_code == 200:
        response_200 = AssistedSearchResponse.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[AssistedSearchResponse | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AssistedSearchRequest | Unset = UNSET,
) -> Response[AssistedSearchResponse | Error2]:
    """Generate a search request based on a natural language query

     Generates a new request body for /searches or /paths from the given natural language query. Call
    /searches or /paths with the generated request to perform the search.

    Args:
        body (AssistedSearchRequest | Unset): The request to /assistedSearches when generating a
            search request based on a natural language query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistedSearchResponse | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AssistedSearchRequest | Unset = UNSET,
) -> AssistedSearchResponse | Error2 | None:
    """Generate a search request based on a natural language query

     Generates a new request body for /searches or /paths from the given natural language query. Call
    /searches or /paths with the generated request to perform the search.

    Args:
        body (AssistedSearchRequest | Unset): The request to /assistedSearches when generating a
            search request based on a natural language query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistedSearchResponse | Error2
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AssistedSearchRequest | Unset = UNSET,
) -> Response[AssistedSearchResponse | Error2]:
    """Generate a search request based on a natural language query

     Generates a new request body for /searches or /paths from the given natural language query. Call
    /searches or /paths with the generated request to perform the search.

    Args:
        body (AssistedSearchRequest | Unset): The request to /assistedSearches when generating a
            search request based on a natural language query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistedSearchResponse | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AssistedSearchRequest | Unset = UNSET,
) -> AssistedSearchResponse | Error2 | None:
    """Generate a search request based on a natural language query

     Generates a new request body for /searches or /paths from the given natural language query. Call
    /searches or /paths with the generated request to perform the search.

    Args:
        body (AssistedSearchRequest | Unset): The request to /assistedSearches when generating a
            search request based on a natural language query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistedSearchResponse | Error2
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.assisted_search_visualization_type_request import (
    AssistedSearchVisualizationTypeRequest,
)
from ...models.assisted_search_visualization_type_response import (
    AssistedSearchVisualizationTypeResponse,
)
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AssistedSearchVisualizationTypeRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/assistedSearches/visualizationType",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = (
        "application/vnd.sas.sand.assisted.search.visualization.type.request+json"
    )

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AssistedSearchVisualizationTypeResponse | Error2 | None:
    if response.status_code == 200:
        response_200 = AssistedSearchVisualizationTypeResponse.from_dict(response.json())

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
) -> Response[AssistedSearchVisualizationTypeResponse | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AssistedSearchVisualizationTypeRequest | Unset = UNSET,
) -> Response[AssistedSearchVisualizationTypeResponse | Error2]:
    """Determine the appropriate type of visualization for a natural language query

     Determines the most appropriate way to visualize the results for a given natural language query. The
    response can be included in the request to /assistedSearches.

    Args:
        body (AssistedSearchVisualizationTypeRequest | Unset): The request to
            /assistedSearches/VisualizationType when determining the appropriate type of visualization
            for a natural language query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistedSearchVisualizationTypeResponse | Error2]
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
    body: AssistedSearchVisualizationTypeRequest | Unset = UNSET,
) -> AssistedSearchVisualizationTypeResponse | Error2 | None:
    """Determine the appropriate type of visualization for a natural language query

     Determines the most appropriate way to visualize the results for a given natural language query. The
    response can be included in the request to /assistedSearches.

    Args:
        body (AssistedSearchVisualizationTypeRequest | Unset): The request to
            /assistedSearches/VisualizationType when determining the appropriate type of visualization
            for a natural language query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistedSearchVisualizationTypeResponse | Error2
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AssistedSearchVisualizationTypeRequest | Unset = UNSET,
) -> Response[AssistedSearchVisualizationTypeResponse | Error2]:
    """Determine the appropriate type of visualization for a natural language query

     Determines the most appropriate way to visualize the results for a given natural language query. The
    response can be included in the request to /assistedSearches.

    Args:
        body (AssistedSearchVisualizationTypeRequest | Unset): The request to
            /assistedSearches/VisualizationType when determining the appropriate type of visualization
            for a natural language query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistedSearchVisualizationTypeResponse | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AssistedSearchVisualizationTypeRequest | Unset = UNSET,
) -> AssistedSearchVisualizationTypeResponse | Error2 | None:
    """Determine the appropriate type of visualization for a natural language query

     Determines the most appropriate way to visualize the results for a given natural language query. The
    response can be included in the request to /assistedSearches.

    Args:
        body (AssistedSearchVisualizationTypeRequest | Unset): The request to
            /assistedSearches/VisualizationType when determining the appropriate type of visualization
            for a natural language query.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistedSearchVisualizationTypeResponse | Error2
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.graph import Graph
from ...models.graph_request import GraphRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: GraphRequest | Unset = UNSET,
    calculate_metrics: bool | Unset = True,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept"] = "application/vnd.sas.sand.graph+json"

    params: dict[str, Any] = {}

    params["calculateMetrics"] = calculate_metrics

    params["expansionLimit"] = expansion_limit

    params["metricsLimit"] = metrics_limit

    params["metricsAggregationLimit"] = metrics_aggregation_limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/graphs",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.graph.request+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Graph | None:
    if response.status_code == 200:
        response_200 = Graph.from_dict(response.json())

        return response_200

    if response.status_code == 206:
        response_206 = Graph.from_dict(response.json())

        return response_206

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | Graph]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GraphRequest | Unset = UNSET,
    calculate_metrics: bool | Unset = True,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> Response[Error2 | Graph]:
    """Generate a network

     Provides access to the Network visualization. Returns a graph showing the objects that matched the
    search request as vertices and the relationships between them as edges.

    Args:
        calculate_metrics (bool | Unset):  Default: True.
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.
        body (GraphRequest | Unset): The request to /graphs for obtaining the Network
            visualization. In the network, objects are represented by vertices and the relationships
            between them are represented by edges.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Graph]
    """

    kwargs = _get_kwargs(
        body=body,
        calculate_metrics=calculate_metrics,
        expansion_limit=expansion_limit,
        metrics_limit=metrics_limit,
        metrics_aggregation_limit=metrics_aggregation_limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: GraphRequest | Unset = UNSET,
    calculate_metrics: bool | Unset = True,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> Error2 | Graph | None:
    """Generate a network

     Provides access to the Network visualization. Returns a graph showing the objects that matched the
    search request as vertices and the relationships between them as edges.

    Args:
        calculate_metrics (bool | Unset):  Default: True.
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.
        body (GraphRequest | Unset): The request to /graphs for obtaining the Network
            visualization. In the network, objects are represented by vertices and the relationships
            between them are represented by edges.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Graph
    """

    return sync_detailed(
        client=client,
        body=body,
        calculate_metrics=calculate_metrics,
        expansion_limit=expansion_limit,
        metrics_limit=metrics_limit,
        metrics_aggregation_limit=metrics_aggregation_limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GraphRequest | Unset = UNSET,
    calculate_metrics: bool | Unset = True,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> Response[Error2 | Graph]:
    """Generate a network

     Provides access to the Network visualization. Returns a graph showing the objects that matched the
    search request as vertices and the relationships between them as edges.

    Args:
        calculate_metrics (bool | Unset):  Default: True.
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.
        body (GraphRequest | Unset): The request to /graphs for obtaining the Network
            visualization. In the network, objects are represented by vertices and the relationships
            between them are represented by edges.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Graph]
    """

    kwargs = _get_kwargs(
        body=body,
        calculate_metrics=calculate_metrics,
        expansion_limit=expansion_limit,
        metrics_limit=metrics_limit,
        metrics_aggregation_limit=metrics_aggregation_limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: GraphRequest | Unset = UNSET,
    calculate_metrics: bool | Unset = True,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> Error2 | Graph | None:
    """Generate a network

     Provides access to the Network visualization. Returns a graph showing the objects that matched the
    search request as vertices and the relationships between them as edges.

    Args:
        calculate_metrics (bool | Unset):  Default: True.
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.
        body (GraphRequest | Unset): The request to /graphs for obtaining the Network
            visualization. In the network, objects are represented by vertices and the relationships
            between them are represented by edges.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Graph
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            calculate_metrics=calculate_metrics,
            expansion_limit=expansion_limit,
            metrics_limit=metrics_limit,
            metrics_aggregation_limit=metrics_aggregation_limit,
        )
    ).parsed

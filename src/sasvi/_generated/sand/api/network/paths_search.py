# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.path_collection import PathCollection
from ...models.paths_request import PathsRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: PathsRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    calculate_metrics: bool | Unset = False,
    edge_expansion_limit: int | Unset = 10000,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
    branch_limit: int | Unset = 3,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept"] = "application/vnd.sas.collection+json"

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["calculateMetrics"] = calculate_metrics

    params["edgeExpansionLimit"] = edge_expansion_limit

    params["expansionLimit"] = expansion_limit

    params["metricsLimit"] = metrics_limit

    params["metricsAggregationLimit"] = metrics_aggregation_limit

    params["branchLimit"] = branch_limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/paths",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.paths.request+json;version=3"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | PathCollection | None:
    if response.status_code == 200:
        response_200 = PathCollection.from_dict(response.json())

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
) -> Response[Error2 | PathCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PathsRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    calculate_metrics: bool | Unset = False,
    edge_expansion_limit: int | Unset = 10000,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
    branch_limit: int | Unset = 3,
) -> Response[Error2 | PathCollection]:
    """Find matching paths from one or more start objects

     Performs a path search from one or more start objects. The desired path is described by a sequence
    of vertex and edge filters. Matching paths are returned as a list of endpoints ordered from leaf
    vertex to root vertex. The leaf vertex typically represents the primary object of interest, while
    the remaining vertices provide contextual information. The response item media type is
    application/vnd.sas.sand.path.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        calculate_metrics (bool | Unset):  Default: False.
        edge_expansion_limit (int | Unset):  Default: 10000.
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.
        branch_limit (int | Unset):  Default: 3.
        body (PathsRequest | Unset): The request to /paths when searching for matching paths from
            one or more start objects. Use the type and id properties to identify a single start
            object, or use the types and query properties to identify one or more start objects.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | PathCollection]
    """

    kwargs = _get_kwargs(
        body=body,
        start=start,
        limit=limit,
        calculate_metrics=calculate_metrics,
        edge_expansion_limit=edge_expansion_limit,
        expansion_limit=expansion_limit,
        metrics_limit=metrics_limit,
        metrics_aggregation_limit=metrics_aggregation_limit,
        branch_limit=branch_limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PathsRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    calculate_metrics: bool | Unset = False,
    edge_expansion_limit: int | Unset = 10000,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
    branch_limit: int | Unset = 3,
) -> Error2 | PathCollection | None:
    """Find matching paths from one or more start objects

     Performs a path search from one or more start objects. The desired path is described by a sequence
    of vertex and edge filters. Matching paths are returned as a list of endpoints ordered from leaf
    vertex to root vertex. The leaf vertex typically represents the primary object of interest, while
    the remaining vertices provide contextual information. The response item media type is
    application/vnd.sas.sand.path.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        calculate_metrics (bool | Unset):  Default: False.
        edge_expansion_limit (int | Unset):  Default: 10000.
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.
        branch_limit (int | Unset):  Default: 3.
        body (PathsRequest | Unset): The request to /paths when searching for matching paths from
            one or more start objects. Use the type and id properties to identify a single start
            object, or use the types and query properties to identify one or more start objects.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | PathCollection
    """

    return sync_detailed(
        client=client,
        body=body,
        start=start,
        limit=limit,
        calculate_metrics=calculate_metrics,
        edge_expansion_limit=edge_expansion_limit,
        expansion_limit=expansion_limit,
        metrics_limit=metrics_limit,
        metrics_aggregation_limit=metrics_aggregation_limit,
        branch_limit=branch_limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PathsRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    calculate_metrics: bool | Unset = False,
    edge_expansion_limit: int | Unset = 10000,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
    branch_limit: int | Unset = 3,
) -> Response[Error2 | PathCollection]:
    """Find matching paths from one or more start objects

     Performs a path search from one or more start objects. The desired path is described by a sequence
    of vertex and edge filters. Matching paths are returned as a list of endpoints ordered from leaf
    vertex to root vertex. The leaf vertex typically represents the primary object of interest, while
    the remaining vertices provide contextual information. The response item media type is
    application/vnd.sas.sand.path.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        calculate_metrics (bool | Unset):  Default: False.
        edge_expansion_limit (int | Unset):  Default: 10000.
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.
        branch_limit (int | Unset):  Default: 3.
        body (PathsRequest | Unset): The request to /paths when searching for matching paths from
            one or more start objects. Use the type and id properties to identify a single start
            object, or use the types and query properties to identify one or more start objects.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | PathCollection]
    """

    kwargs = _get_kwargs(
        body=body,
        start=start,
        limit=limit,
        calculate_metrics=calculate_metrics,
        edge_expansion_limit=edge_expansion_limit,
        expansion_limit=expansion_limit,
        metrics_limit=metrics_limit,
        metrics_aggregation_limit=metrics_aggregation_limit,
        branch_limit=branch_limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PathsRequest | Unset = UNSET,
    start: int | Unset = 0,
    limit: int | Unset = 20,
    calculate_metrics: bool | Unset = False,
    edge_expansion_limit: int | Unset = 10000,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
    branch_limit: int | Unset = 3,
) -> Error2 | PathCollection | None:
    """Find matching paths from one or more start objects

     Performs a path search from one or more start objects. The desired path is described by a sequence
    of vertex and edge filters. Matching paths are returned as a list of endpoints ordered from leaf
    vertex to root vertex. The leaf vertex typically represents the primary object of interest, while
    the remaining vertices provide contextual information. The response item media type is
    application/vnd.sas.sand.path.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 20.
        calculate_metrics (bool | Unset):  Default: False.
        edge_expansion_limit (int | Unset):  Default: 10000.
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.
        branch_limit (int | Unset):  Default: 3.
        body (PathsRequest | Unset): The request to /paths when searching for matching paths from
            one or more start objects. Use the type and id properties to identify a single start
            object, or use the types and query properties to identify one or more start objects.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | PathCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            start=start,
            limit=limit,
            calculate_metrics=calculate_metrics,
            edge_expansion_limit=edge_expansion_limit,
            expansion_limit=expansion_limit,
            metrics_limit=metrics_limit,
            metrics_aggregation_limit=metrics_aggregation_limit,
            branch_limit=branch_limit,
        )
    ).parsed

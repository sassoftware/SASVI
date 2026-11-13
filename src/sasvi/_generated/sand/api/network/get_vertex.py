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
from ...models.vertex import Vertex
from ...types import UNSET, Response, Unset


def _get_kwargs(
    type_: str,
    identifier: str,
    *,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["expansionLimit"] = expansion_limit

    params["metricsLimit"] = metrics_limit

    params["metricsAggregationLimit"] = metrics_aggregation_limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/vertices/{type_}/{identifier}".format(
            type_=quote(str(type_), safe=""),
            identifier=quote(str(identifier), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Vertex | None:
    if response.status_code == 200:
        response_200 = Vertex.from_dict(response.json())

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
) -> Response[Error2 | Vertex]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    type_: str,
    identifier: str,
    *,
    client: AuthenticatedClient | Client,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> Response[Error2 | Vertex]:
    """Get the details for a vertex

     Returns additional information about a single vertex on the Network visualization. This is intended
    to be used to enhance the Network visualization after retrieving it from /graphs or /traversals; the
    response from which includes the values for this resource's parameters. The additional information
    includes the label, adjacent (number of vertices one edge away from this vertex), degree (number of
    edges entering and leaving the vertex), the adjacent count broken down by object type, and the
    degree broken down by relationship type.

    Args:
        type_ (str):
        identifier (str):
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Vertex]
    """

    kwargs = _get_kwargs(
        type_=type_,
        identifier=identifier,
        expansion_limit=expansion_limit,
        metrics_limit=metrics_limit,
        metrics_aggregation_limit=metrics_aggregation_limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    type_: str,
    identifier: str,
    *,
    client: AuthenticatedClient | Client,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> Error2 | Vertex | None:
    """Get the details for a vertex

     Returns additional information about a single vertex on the Network visualization. This is intended
    to be used to enhance the Network visualization after retrieving it from /graphs or /traversals; the
    response from which includes the values for this resource's parameters. The additional information
    includes the label, adjacent (number of vertices one edge away from this vertex), degree (number of
    edges entering and leaving the vertex), the adjacent count broken down by object type, and the
    degree broken down by relationship type.

    Args:
        type_ (str):
        identifier (str):
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Vertex
    """

    return sync_detailed(
        type_=type_,
        identifier=identifier,
        client=client,
        expansion_limit=expansion_limit,
        metrics_limit=metrics_limit,
        metrics_aggregation_limit=metrics_aggregation_limit,
    ).parsed


async def asyncio_detailed(
    type_: str,
    identifier: str,
    *,
    client: AuthenticatedClient | Client,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> Response[Error2 | Vertex]:
    """Get the details for a vertex

     Returns additional information about a single vertex on the Network visualization. This is intended
    to be used to enhance the Network visualization after retrieving it from /graphs or /traversals; the
    response from which includes the values for this resource's parameters. The additional information
    includes the label, adjacent (number of vertices one edge away from this vertex), degree (number of
    edges entering and leaving the vertex), the adjacent count broken down by object type, and the
    degree broken down by relationship type.

    Args:
        type_ (str):
        identifier (str):
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Vertex]
    """

    kwargs = _get_kwargs(
        type_=type_,
        identifier=identifier,
        expansion_limit=expansion_limit,
        metrics_limit=metrics_limit,
        metrics_aggregation_limit=metrics_aggregation_limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    type_: str,
    identifier: str,
    *,
    client: AuthenticatedClient | Client,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> Error2 | Vertex | None:
    """Get the details for a vertex

     Returns additional information about a single vertex on the Network visualization. This is intended
    to be used to enhance the Network visualization after retrieving it from /graphs or /traversals; the
    response from which includes the values for this resource's parameters. The additional information
    includes the label, adjacent (number of vertices one edge away from this vertex), degree (number of
    edges entering and leaving the vertex), the adjacent count broken down by object type, and the
    degree broken down by relationship type.

    Args:
        type_ (str):
        identifier (str):
        expansion_limit (int | Unset):  Default: 2000.
        metrics_limit (int | Unset):  Default: 5000.
        metrics_aggregation_limit (int | Unset):  Default: -1.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Vertex
    """

    return (
        await asyncio_detailed(
            type_=type_,
            identifier=identifier,
            client=client,
            expansion_limit=expansion_limit,
            metrics_limit=metrics_limit,
            metrics_aggregation_limit=metrics_aggregation_limit,
        )
    ).parsed

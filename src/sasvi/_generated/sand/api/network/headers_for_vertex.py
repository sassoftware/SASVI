# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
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
        "method": "head",
        "url": "/vertices/{type_}/{identifier}".format(
            type_=quote(str(type_), safe=""),
            identifier=quote(str(identifier), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | None:
    if response.status_code == 200:
        return None

    if response.status_code == 404:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any]:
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
) -> Response[Any]:
    """Check the existence of a vertex

     Checks the existence of an object. 200 OK is returned if the vertex exists and 404 Not Found if it
    does not exist.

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
        Response[Any]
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


async def asyncio_detailed(
    type_: str,
    identifier: str,
    *,
    client: AuthenticatedClient | Client,
    expansion_limit: int | Unset = 2000,
    metrics_limit: int | Unset = 5000,
    metrics_aggregation_limit: int | Unset = -1,
) -> Response[Any]:
    """Check the existence of a vertex

     Checks the existence of an object. 200 OK is returned if the vertex exists and 404 Not Found if it
    does not exist.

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
        Response[Any]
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

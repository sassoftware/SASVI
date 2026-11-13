# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.geo_json_shape import GeoJsonShape
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: GeoJsonShape | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/admin/config/shapes",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.geo.shape+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | GeoJsonShape | None:
    if response.status_code == 201:
        response_201 = GeoJsonShape.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if response.status_code == 409:
        response_409 = errors.parse_error_model(Error2, response)

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | GeoJsonShape]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GeoJsonShape | Unset = UNSET,
) -> Response[Error2 | GeoJsonShape]:
    """Create a new GeoJSON shape

     Creates a new reusable GeoJSON shape. The request is rejected if a GeoJSON shape already exists with
    the same identifier.

    Args:
        body (GeoJsonShape | Unset): A GeoJSON shape for use in the shape filter.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | GeoJsonShape]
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
    body: GeoJsonShape | Unset = UNSET,
) -> Error2 | GeoJsonShape | None:
    """Create a new GeoJSON shape

     Creates a new reusable GeoJSON shape. The request is rejected if a GeoJSON shape already exists with
    the same identifier.

    Args:
        body (GeoJsonShape | Unset): A GeoJSON shape for use in the shape filter.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | GeoJsonShape
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GeoJsonShape | Unset = UNSET,
) -> Response[Error2 | GeoJsonShape]:
    """Create a new GeoJSON shape

     Creates a new reusable GeoJSON shape. The request is rejected if a GeoJSON shape already exists with
    the same identifier.

    Args:
        body (GeoJsonShape | Unset): A GeoJSON shape for use in the shape filter.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | GeoJsonShape]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: GeoJsonShape | Unset = UNSET,
) -> Error2 | GeoJsonShape | None:
    """Create a new GeoJSON shape

     Creates a new reusable GeoJSON shape. The request is rejected if a GeoJSON shape already exists with
    the same identifier.

    Args:
        body (GeoJsonShape | Unset): A GeoJSON shape for use in the shape filter.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | GeoJsonShape
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

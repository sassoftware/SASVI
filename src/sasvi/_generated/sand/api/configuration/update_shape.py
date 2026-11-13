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
from ...models.geo_json_shape import GeoJsonShape
from ...types import UNSET, Response, Unset


def _get_kwargs(
    shape_id: str,
    *,
    body: GeoJsonShape | Unset = UNSET,
    if_match: int,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["If-Match"] = str(if_match)

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/admin/config/shapes/{shape_id}".format(
            shape_id=quote(str(shape_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.geo.shape+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | GeoJsonShape | None:
    if response.status_code == 200:
        response_200 = GeoJsonShape.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if response.status_code == 412:
        response_412 = errors.parse_error_model(Error2, response)

        return response_412

    if response.status_code == 428:
        response_428 = errors.parse_error_model(Error2, response)

        return response_428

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
    shape_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: GeoJsonShape | Unset = UNSET,
    if_match: int,
) -> Response[Error2 | GeoJsonShape]:
    """Update the details of a GeoJSON shape

     Updates the details of a GeoJSON shape.

    Args:
        shape_id (str):
        if_match (int):
        body (GeoJsonShape | Unset): A GeoJSON shape for use in the shape filter.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | GeoJsonShape]
    """

    kwargs = _get_kwargs(
        shape_id=shape_id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    shape_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: GeoJsonShape | Unset = UNSET,
    if_match: int,
) -> Error2 | GeoJsonShape | None:
    """Update the details of a GeoJSON shape

     Updates the details of a GeoJSON shape.

    Args:
        shape_id (str):
        if_match (int):
        body (GeoJsonShape | Unset): A GeoJSON shape for use in the shape filter.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | GeoJsonShape
    """

    return sync_detailed(
        shape_id=shape_id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    shape_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: GeoJsonShape | Unset = UNSET,
    if_match: int,
) -> Response[Error2 | GeoJsonShape]:
    """Update the details of a GeoJSON shape

     Updates the details of a GeoJSON shape.

    Args:
        shape_id (str):
        if_match (int):
        body (GeoJsonShape | Unset): A GeoJSON shape for use in the shape filter.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | GeoJsonShape]
    """

    kwargs = _get_kwargs(
        shape_id=shape_id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    shape_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: GeoJsonShape | Unset = UNSET,
    if_match: int,
) -> Error2 | GeoJsonShape | None:
    """Update the details of a GeoJSON shape

     Updates the details of a GeoJSON shape.

    Args:
        shape_id (str):
        if_match (int):
        body (GeoJsonShape | Unset): A GeoJSON shape for use in the shape filter.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | GeoJsonShape
    """

    return (
        await asyncio_detailed(
            shape_id=shape_id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed

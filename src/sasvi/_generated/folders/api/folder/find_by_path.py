# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.path import Path
from ...models.summary import Summary
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: Path | Path | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/paths",
    }

    if isinstance(body, Path):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.content.folder.path+json"
    if isinstance(body, Path):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | Summary | None:
    if response.status_code == 200:
        response_200 = Summary.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ErrorResponse, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(ErrorResponse, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ErrorResponse | Summary]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Path | Path | Unset = UNSET,
) -> Response[ErrorResponse | Summary]:
    """Find an object by path

     Find an object, if it exists, by path. The client provides an ordered list of parent folder names,
    the object name, and the object content type and, if needed, the matching object type definition
    name (typeDefName). By default, returns a common summary representation of the object, but the
    client can request the full member representation of a subfolder or member object by using an
    appropriate Accept header.

    Args:
        body (Path): A representation of a path request.
        body (Path): A representation of a path request.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | Summary]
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
    body: Path | Path | Unset = UNSET,
) -> ErrorResponse | Summary | None:
    """Find an object by path

     Find an object, if it exists, by path. The client provides an ordered list of parent folder names,
    the object name, and the object content type and, if needed, the matching object type definition
    name (typeDefName). By default, returns a common summary representation of the object, but the
    client can request the full member representation of a subfolder or member object by using an
    appropriate Accept header.

    Args:
        body (Path): A representation of a path request.
        body (Path): A representation of a path request.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | Summary
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Path | Path | Unset = UNSET,
) -> Response[ErrorResponse | Summary]:
    """Find an object by path

     Find an object, if it exists, by path. The client provides an ordered list of parent folder names,
    the object name, and the object content type and, if needed, the matching object type definition
    name (typeDefName). By default, returns a common summary representation of the object, but the
    client can request the full member representation of a subfolder or member object by using an
    appropriate Accept header.

    Args:
        body (Path): A representation of a path request.
        body (Path): A representation of a path request.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | Summary]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: Path | Path | Unset = UNSET,
) -> ErrorResponse | Summary | None:
    """Find an object by path

     Find an object, if it exists, by path. The client provides an ordered list of parent folder names,
    the object name, and the object content type and, if needed, the matching object type definition
    name (typeDefName). By default, returns a common summary representation of the object, but the
    client can request the full member representation of a subfolder or member object by using an
    appropriate Accept header.

    Args:
        body (Path): A representation of a path request.
        body (Path): A representation of a path request.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | Summary
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

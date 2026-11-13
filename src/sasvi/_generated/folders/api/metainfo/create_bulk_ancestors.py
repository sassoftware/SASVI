# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ancestor_collection import AncestorCollection
from ...models.error_response import ErrorResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: list[str],
    allow_partial_path: bool | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["allowPartialPath"] = allow_partial_path

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/ancestors",
        "params": params,
    }

    _kwargs["json"] = body

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AncestorCollection | ErrorResponse | None:
    if response.status_code == 200:
        response_200 = AncestorCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ErrorResponse, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[AncestorCollection | ErrorResponse]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: list[str],
    allow_partial_path: bool | Unset = UNSET,
) -> Response[AncestorCollection | ErrorResponse]:
    """Get ancestors for a list of resource URIs

     Get the ancestors of a set of URIs. Each URI is represented in the result as an Ancestor object.

    Args:
        allow_partial_path (bool | Unset):
        body (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AncestorCollection | ErrorResponse]
    """

    kwargs = _get_kwargs(
        body=body,
        allow_partial_path=allow_partial_path,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: list[str],
    allow_partial_path: bool | Unset = UNSET,
) -> AncestorCollection | ErrorResponse | None:
    """Get ancestors for a list of resource URIs

     Get the ancestors of a set of URIs. Each URI is represented in the result as an Ancestor object.

    Args:
        allow_partial_path (bool | Unset):
        body (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AncestorCollection | ErrorResponse
    """

    return sync_detailed(
        client=client,
        body=body,
        allow_partial_path=allow_partial_path,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: list[str],
    allow_partial_path: bool | Unset = UNSET,
) -> Response[AncestorCollection | ErrorResponse]:
    """Get ancestors for a list of resource URIs

     Get the ancestors of a set of URIs. Each URI is represented in the result as an Ancestor object.

    Args:
        allow_partial_path (bool | Unset):
        body (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AncestorCollection | ErrorResponse]
    """

    kwargs = _get_kwargs(
        body=body,
        allow_partial_path=allow_partial_path,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: list[str],
    allow_partial_path: bool | Unset = UNSET,
) -> AncestorCollection | ErrorResponse | None:
    """Get ancestors for a list of resource URIs

     Get the ancestors of a set of URIs. Each URI is represented in the result as an Ancestor object.

    Args:
        allow_partial_path (bool | Unset):
        body (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AncestorCollection | ErrorResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            allow_partial_path=allow_partial_path,
        )
    ).parsed

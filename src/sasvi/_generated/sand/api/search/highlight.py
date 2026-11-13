# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.highlighting import Highlighting
from ...models.highlighting_request import HighlightingRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: HighlightingRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept"] = "application/vnd.sas.sand.highlighting+json"

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/highlighting",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.highlighting.request+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Highlighting | None:
    if response.status_code == 200:
        response_200 = Highlighting.from_dict(response.json())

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
) -> Response[Error2 | Highlighting]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: HighlightingRequest | Unset = UNSET,
) -> Response[Error2 | Highlighting]:
    """Create highlighting for a single object

     Produces highlighting snippets for a single object based on a given query.

    Args:
        body (HighlightingRequest | Unset): The request to /highlighting for generating
            highlighting snippets for a single object based on a given query

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Highlighting]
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
    body: HighlightingRequest | Unset = UNSET,
) -> Error2 | Highlighting | None:
    """Create highlighting for a single object

     Produces highlighting snippets for a single object based on a given query.

    Args:
        body (HighlightingRequest | Unset): The request to /highlighting for generating
            highlighting snippets for a single object based on a given query

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Highlighting
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: HighlightingRequest | Unset = UNSET,
) -> Response[Error2 | Highlighting]:
    """Create highlighting for a single object

     Produces highlighting snippets for a single object based on a given query.

    Args:
        body (HighlightingRequest | Unset): The request to /highlighting for generating
            highlighting snippets for a single object based on a given query

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Highlighting]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: HighlightingRequest | Unset = UNSET,
) -> Error2 | Highlighting | None:
    """Create highlighting for a single object

     Produces highlighting snippets for a single object based on a given query.

    Args:
        body (HighlightingRequest | Unset): The request to /highlighting for generating
            highlighting snippets for a single object based on a given query

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Highlighting
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

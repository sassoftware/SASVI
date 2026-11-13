# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.analyzer import Analyzer
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: Analyzer | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/admin/config/analyzers",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.analyzer+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Analyzer | Error2 | None:
    if response.status_code == 201:
        response_201 = Analyzer.from_dict(response.json())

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
) -> Response[Analyzer | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Analyzer | Unset = UNSET,
) -> Response[Analyzer | Error2]:
    """Register a new custom analyzer

     Registers the name and display name of a custom analyzer. The request is rejected if an analyzer
    already exists with the same name.

    Args:
        body (Analyzer | Unset): A supported analyzer for analyzing text at index or search time.
            Returned in a collection from /admin/config/analyzers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Analyzer | Error2]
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
    body: Analyzer | Unset = UNSET,
) -> Analyzer | Error2 | None:
    """Register a new custom analyzer

     Registers the name and display name of a custom analyzer. The request is rejected if an analyzer
    already exists with the same name.

    Args:
        body (Analyzer | Unset): A supported analyzer for analyzing text at index or search time.
            Returned in a collection from /admin/config/analyzers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Analyzer | Error2
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Analyzer | Unset = UNSET,
) -> Response[Analyzer | Error2]:
    """Register a new custom analyzer

     Registers the name and display name of a custom analyzer. The request is rejected if an analyzer
    already exists with the same name.

    Args:
        body (Analyzer | Unset): A supported analyzer for analyzing text at index or search time.
            Returned in a collection from /admin/config/analyzers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Analyzer | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: Analyzer | Unset = UNSET,
) -> Analyzer | Error2 | None:
    """Register a new custom analyzer

     Registers the name and display name of a custom analyzer. The request is rejected if an analyzer
    already exists with the same name.

    Args:
        body (Analyzer | Unset): A supported analyzer for analyzing text at index or search time.
            Returned in a collection from /admin/config/analyzers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Analyzer | Error2
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

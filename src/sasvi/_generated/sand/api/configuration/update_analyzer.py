# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.analyzer import Analyzer
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    analyzer: str,
    *,
    body: Analyzer | Unset = UNSET,
    if_match: int,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["If-Match"] = str(if_match)

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/admin/config/analyzers/{analyzer}".format(
            analyzer=quote(str(analyzer), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.analyzer+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Analyzer | Error2 | None:
    if response.status_code == 200:
        response_200 = Analyzer.from_dict(response.json())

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
) -> Response[Analyzer | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    analyzer: str,
    *,
    client: AuthenticatedClient | Client,
    body: Analyzer | Unset = UNSET,
    if_match: int,
) -> Response[Analyzer | Error2]:
    """Update the display name of a custom analyzer

     Updates the display name of a custom analyzer. System analyzers cannot be updated.

    Args:
        analyzer (str):
        if_match (int):
        body (Analyzer | Unset): A supported analyzer for analyzing text at index or search time.
            Returned in a collection from /admin/config/analyzers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Analyzer | Error2]
    """

    kwargs = _get_kwargs(
        analyzer=analyzer,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    analyzer: str,
    *,
    client: AuthenticatedClient | Client,
    body: Analyzer | Unset = UNSET,
    if_match: int,
) -> Analyzer | Error2 | None:
    """Update the display name of a custom analyzer

     Updates the display name of a custom analyzer. System analyzers cannot be updated.

    Args:
        analyzer (str):
        if_match (int):
        body (Analyzer | Unset): A supported analyzer for analyzing text at index or search time.
            Returned in a collection from /admin/config/analyzers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Analyzer | Error2
    """

    return sync_detailed(
        analyzer=analyzer,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    analyzer: str,
    *,
    client: AuthenticatedClient | Client,
    body: Analyzer | Unset = UNSET,
    if_match: int,
) -> Response[Analyzer | Error2]:
    """Update the display name of a custom analyzer

     Updates the display name of a custom analyzer. System analyzers cannot be updated.

    Args:
        analyzer (str):
        if_match (int):
        body (Analyzer | Unset): A supported analyzer for analyzing text at index or search time.
            Returned in a collection from /admin/config/analyzers.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Analyzer | Error2]
    """

    kwargs = _get_kwargs(
        analyzer=analyzer,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    analyzer: str,
    *,
    client: AuthenticatedClient | Client,
    body: Analyzer | Unset = UNSET,
    if_match: int,
) -> Analyzer | Error2 | None:
    """Update the display name of a custom analyzer

     Updates the display name of a custom analyzer. System analyzers cannot be updated.

    Args:
        analyzer (str):
        if_match (int):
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
            analyzer=analyzer,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed

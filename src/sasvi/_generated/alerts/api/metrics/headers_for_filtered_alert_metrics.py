# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.response_entity import ResponseEntity
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    id: str,
    *,
    today: str,
    include_queues: bool | Unset = True,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["today"] = today

    params["includeQueues"] = include_queues

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/users/{id}/alerts/filteredMetrics".format(
            id=quote(str(id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ResponseEntity | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = ResponseEntity.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ValidationFailure, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ResponseEntity | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
    include_queues: bool | Unset = True,
) -> Response[ResponseEntity | ValidationFailure]:
    """Get alert metrics based on alerts that pass the entity authorization rules

     Retrieves the headers for today's alert metrics.

    Args:
        id (str):
        today (str):
        include_queues (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        id=id,
        today=today,
        include_queues=include_queues,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
    include_queues: bool | Unset = True,
) -> ResponseEntity | ValidationFailure | None:
    """Get alert metrics based on alerts that pass the entity authorization rules

     Retrieves the headers for today's alert metrics.

    Args:
        id (str):
        today (str):
        include_queues (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ResponseEntity | ValidationFailure
    """

    return sync_detailed(
        id=id,
        client=client,
        today=today,
        include_queues=include_queues,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
    include_queues: bool | Unset = True,
) -> Response[ResponseEntity | ValidationFailure]:
    """Get alert metrics based on alerts that pass the entity authorization rules

     Retrieves the headers for today's alert metrics.

    Args:
        id (str):
        today (str):
        include_queues (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        id=id,
        today=today,
        include_queues=include_queues,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
    include_queues: bool | Unset = True,
) -> ResponseEntity | ValidationFailure | None:
    """Get alert metrics based on alerts that pass the entity authorization rules

     Retrieves the headers for today's alert metrics.

    Args:
        id (str):
        today (str):
        include_queues (bool | Unset):  Default: True.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ResponseEntity | ValidationFailure
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            today=today,
            include_queues=include_queues,
        )
    ).parsed

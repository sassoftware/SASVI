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
from ...models.response_entity import ResponseEntity
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    domain_id: str,
    *,
    today: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["today"] = today

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/users/{id}/domains/{domain_id}/strategies/metrics".format(
            id=quote(str(id), safe=""),
            domain_id=quote(str(domain_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | ResponseEntity | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = ResponseEntity.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ValidationFailure, response)

        return response_400

    if response.status_code == 500:
        response_500 = errors.parse_error_model(Error2, response)

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    id: str,
    domain_id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    """Retrieve strategy metrics

     Retrieves the headers for today's strategy metrics for the current user and domain.

    Args:
        id (str):
        domain_id (str):
        today (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        id=id,
        domain_id=domain_id,
        today=today,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    domain_id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
) -> Error2 | ResponseEntity | ValidationFailure | None:
    """Retrieve strategy metrics

     Retrieves the headers for today's strategy metrics for the current user and domain.

    Args:
        id (str):
        domain_id (str):
        today (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ResponseEntity | ValidationFailure
    """

    return sync_detailed(
        id=id,
        domain_id=domain_id,
        client=client,
        today=today,
    ).parsed


async def asyncio_detailed(
    id: str,
    domain_id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    """Retrieve strategy metrics

     Retrieves the headers for today's strategy metrics for the current user and domain.

    Args:
        id (str):
        domain_id (str):
        today (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        id=id,
        domain_id=domain_id,
        today=today,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    domain_id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
) -> Error2 | ResponseEntity | ValidationFailure | None:
    """Retrieve strategy metrics

     Retrieves the headers for today's strategy metrics for the current user and domain.

    Args:
        id (str):
        domain_id (str):
        today (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ResponseEntity | ValidationFailure
    """

    return (
        await asyncio_detailed(
            id=id,
            domain_id=domain_id,
            client=client,
            today=today,
        )
    ).parsed

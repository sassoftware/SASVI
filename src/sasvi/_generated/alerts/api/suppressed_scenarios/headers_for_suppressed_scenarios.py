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
from ...types import Response


def _get_kwargs(
    suppressed_scenario_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/suppressedScenarios/{suppressed_scenario_id}".format(
            suppressed_scenario_id=quote(str(suppressed_scenario_id), safe=""),
        ),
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
    suppressed_scenario_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ResponseEntity | ValidationFailure]:
    """Retrieve a suppressed scenario

     Retrieves the headers for a suppressed scenario.

    Args:
        suppressed_scenario_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        suppressed_scenario_id=suppressed_scenario_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    suppressed_scenario_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> ResponseEntity | ValidationFailure | None:
    """Retrieve a suppressed scenario

     Retrieves the headers for a suppressed scenario.

    Args:
        suppressed_scenario_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ResponseEntity | ValidationFailure
    """

    return sync_detailed(
        suppressed_scenario_id=suppressed_scenario_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    suppressed_scenario_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ResponseEntity | ValidationFailure]:
    """Retrieve a suppressed scenario

     Retrieves the headers for a suppressed scenario.

    Args:
        suppressed_scenario_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        suppressed_scenario_id=suppressed_scenario_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    suppressed_scenario_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> ResponseEntity | ValidationFailure | None:
    """Retrieve a suppressed scenario

     Retrieves the headers for a suppressed scenario.

    Args:
        suppressed_scenario_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ResponseEntity | ValidationFailure
    """

    return (
        await asyncio_detailed(
            suppressed_scenario_id=suppressed_scenario_id,
            client=client,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import Response


def _get_kwargs(
    scenario_tag_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/scenarioTags/{scenario_tag_id}".format(
            scenario_tag_id=quote(str(scenario_tag_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Error2 | ValidationFailure | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ValidationFailure, response)

        return response_400

    if response.status_code == 405:
        response_405 = errors.parse_error_model(Error2, response)

        return response_405

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    scenario_tag_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error2 | ValidationFailure]:
    """Delete a scenario tag

     This method is now deprecated and should no longer be used.

    Args:
        scenario_tag_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        scenario_tag_id=scenario_tag_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    scenario_tag_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error2 | ValidationFailure | None:
    """Delete a scenario tag

     This method is now deprecated and should no longer be used.

    Args:
        scenario_tag_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2 | ValidationFailure
    """

    return sync_detailed(
        scenario_tag_id=scenario_tag_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    scenario_tag_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error2 | ValidationFailure]:
    """Delete a scenario tag

     This method is now deprecated and should no longer be used.

    Args:
        scenario_tag_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        scenario_tag_id=scenario_tag_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    scenario_tag_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error2 | ValidationFailure | None:
    """Delete a scenario tag

     This method is now deprecated and should no longer be used.

    Args:
        scenario_tag_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            scenario_tag_id=scenario_tag_id,
            client=client,
        )
    ).parsed

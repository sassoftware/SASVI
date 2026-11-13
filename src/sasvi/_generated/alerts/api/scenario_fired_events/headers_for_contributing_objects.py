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
    sfe_id: str,
    *,
    limit: int | Unset = 10,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/scenarioFiredEvents/{sfe_id}/contributingObjects".format(
            sfe_id=quote(str(sfe_id), safe=""),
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
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10,
) -> Response[ResponseEntity | ValidationFailure]:
    """Retrieve contributing objects

     Retrieves the headers for enriched contributing objects for the scenario-fired event with the
    specified identifier.

    Args:
        sfe_id (str):
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        sfe_id=sfe_id,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10,
) -> ResponseEntity | ValidationFailure | None:
    """Retrieve contributing objects

     Retrieves the headers for enriched contributing objects for the scenario-fired event with the
    specified identifier.

    Args:
        sfe_id (str):
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ResponseEntity | ValidationFailure
    """

    return sync_detailed(
        sfe_id=sfe_id,
        client=client,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10,
) -> Response[ResponseEntity | ValidationFailure]:
    """Retrieve contributing objects

     Retrieves the headers for enriched contributing objects for the scenario-fired event with the
    specified identifier.

    Args:
        sfe_id (str):
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        sfe_id=sfe_id,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10,
) -> ResponseEntity | ValidationFailure | None:
    """Retrieve contributing objects

     Retrieves the headers for enriched contributing objects for the scenario-fired event with the
    specified identifier.

    Args:
        sfe_id (str):
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ResponseEntity | ValidationFailure
    """

    return (
        await asyncio_detailed(
            sfe_id=sfe_id,
            client=client,
            limit=limit,
        )
    ).parsed

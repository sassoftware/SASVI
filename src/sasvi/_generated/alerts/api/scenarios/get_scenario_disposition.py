# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.scenario_disposition_collection_rep import ScenarioDispositionCollectionRep
from ...models.validation_failure import ValidationFailure
from ...types import Response


def _get_kwargs(
    scenario_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/scenario/{scenario_id}/scenarioDispositions".format(
            scenario_id=quote(str(scenario_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ScenarioDispositionCollectionRep | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = ScenarioDispositionCollectionRep.from_dict(response.json())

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
) -> Response[ScenarioDispositionCollectionRep | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    scenario_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ScenarioDispositionCollectionRep | ValidationFailure]:
    """Get scenario dispositions

     Returns a collection of scenario dispositions by identifier.

    Args:
        scenario_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ScenarioDispositionCollectionRep | ValidationFailure]
    """

    kwargs = _get_kwargs(
        scenario_id=scenario_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    scenario_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> ScenarioDispositionCollectionRep | ValidationFailure | None:
    """Get scenario dispositions

     Returns a collection of scenario dispositions by identifier.

    Args:
        scenario_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ScenarioDispositionCollectionRep | ValidationFailure
    """

    return sync_detailed(
        scenario_id=scenario_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    scenario_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ScenarioDispositionCollectionRep | ValidationFailure]:
    """Get scenario dispositions

     Returns a collection of scenario dispositions by identifier.

    Args:
        scenario_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ScenarioDispositionCollectionRep | ValidationFailure]
    """

    kwargs = _get_kwargs(
        scenario_id=scenario_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    scenario_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> ScenarioDispositionCollectionRep | ValidationFailure | None:
    """Get scenario dispositions

     Returns a collection of scenario dispositions by identifier.

    Args:
        scenario_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ScenarioDispositionCollectionRep | ValidationFailure
    """

    return (
        await asyncio_detailed(
            scenario_id=scenario_id,
            client=client,
        )
    ).parsed

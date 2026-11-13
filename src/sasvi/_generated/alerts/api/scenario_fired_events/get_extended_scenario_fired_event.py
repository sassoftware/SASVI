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
from ...models.scenario_fired_event_flat_rep import ScenarioFiredEventFlatRep
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sfe_id: str,
    *,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["includeScenarioFiredEventLabels"] = include_scenario_fired_event_labels

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/scenarioFiredEvents/{sfe_id}".format(
            sfe_id=quote(str(sfe_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | ScenarioFiredEventFlatRep | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = ScenarioFiredEventFlatRep.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ValidationFailure, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | ScenarioFiredEventFlatRep | ValidationFailure]:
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
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Response[Error2 | ScenarioFiredEventFlatRep | ValidationFailure]:
    """Get a scenario-fired event

     Returns the scenario-fired event with the specified identifier.

    Args:
        sfe_id (str):
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ScenarioFiredEventFlatRep | ValidationFailure]
    """

    kwargs = _get_kwargs(
        sfe_id=sfe_id,
        include_scenario_fired_event_labels=include_scenario_fired_event_labels,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Error2 | ScenarioFiredEventFlatRep | ValidationFailure | None:
    """Get a scenario-fired event

     Returns the scenario-fired event with the specified identifier.

    Args:
        sfe_id (str):
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ScenarioFiredEventFlatRep | ValidationFailure
    """

    return sync_detailed(
        sfe_id=sfe_id,
        client=client,
        include_scenario_fired_event_labels=include_scenario_fired_event_labels,
    ).parsed


async def asyncio_detailed(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Response[Error2 | ScenarioFiredEventFlatRep | ValidationFailure]:
    """Get a scenario-fired event

     Returns the scenario-fired event with the specified identifier.

    Args:
        sfe_id (str):
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ScenarioFiredEventFlatRep | ValidationFailure]
    """

    kwargs = _get_kwargs(
        sfe_id=sfe_id,
        include_scenario_fired_event_labels=include_scenario_fired_event_labels,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Error2 | ScenarioFiredEventFlatRep | ValidationFailure | None:
    """Get a scenario-fired event

     Returns the scenario-fired event with the specified identifier.

    Args:
        sfe_id (str):
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ScenarioFiredEventFlatRep | ValidationFailure
    """

    return (
        await asyncio_detailed(
            sfe_id=sfe_id,
            client=client,
            include_scenario_fired_event_labels=include_scenario_fired_event_labels,
        )
    ).parsed

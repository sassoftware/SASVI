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
from ...types import UNSET, Response, Unset


def _get_kwargs(
    alerting_event_id: str,
    *,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["includeScenarioFiredEventLabels"] = include_scenario_fired_event_labels

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/alertingEvents/{alerting_event_id}/scorecard".format(
            alerting_event_id=quote(str(alerting_event_id), safe=""),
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

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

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
    alerting_event_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    """Retrieve the alerting event scorecard

     Retrieves the headers for the scorecard representation for the specified alerting event.

    Args:
        alerting_event_id (str):
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alerting_event_id=alerting_event_id,
        include_scenario_fired_event_labels=include_scenario_fired_event_labels,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    alerting_event_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Error2 | ResponseEntity | ValidationFailure | None:
    """Retrieve the alerting event scorecard

     Retrieves the headers for the scorecard representation for the specified alerting event.

    Args:
        alerting_event_id (str):
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ResponseEntity | ValidationFailure
    """

    return sync_detailed(
        alerting_event_id=alerting_event_id,
        client=client,
        include_scenario_fired_event_labels=include_scenario_fired_event_labels,
    ).parsed


async def asyncio_detailed(
    alerting_event_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    """Retrieve the alerting event scorecard

     Retrieves the headers for the scorecard representation for the specified alerting event.

    Args:
        alerting_event_id (str):
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alerting_event_id=alerting_event_id,
        include_scenario_fired_event_labels=include_scenario_fired_event_labels,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    alerting_event_id: str,
    *,
    client: AuthenticatedClient | Client,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Error2 | ResponseEntity | ValidationFailure | None:
    """Retrieve the alerting event scorecard

     Retrieves the headers for the scorecard representation for the specified alerting event.

    Args:
        alerting_event_id (str):
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ResponseEntity | ValidationFailure
    """

    return (
        await asyncio_detailed(
            alerting_event_id=alerting_event_id,
            client=client,
            include_scenario_fired_event_labels=include_scenario_fired_event_labels,
        )
    ).parsed

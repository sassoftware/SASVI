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
from ...models.extended_scenario_fired_event_collection_rep import (
    ExtendedScenarioFiredEventCollectionRep,
)
from ...models.get_extended_scenario_fired_events_accept_item import (
    GetExtendedScenarioFiredEventsAcceptItem,
)
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    alert_id: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetExtendedScenarioFiredEventsAcceptItem,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["filter"] = filter_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/alerts/{alert_id}/scenarioFiredEvents".format(
            alert_id=quote(str(alert_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = ExtendedScenarioFiredEventCollectionRep.from_dict(response.json())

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
) -> Response[Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    alert_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetExtendedScenarioFiredEventsAcceptItem,
) -> Response[Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure]:
    """Get scenario-fired events

     Returns the scenario-fired events for the specified alert.

    Args:
        alert_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        accept_item (GetExtendedScenarioFiredEventsAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    alert_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetExtendedScenarioFiredEventsAcceptItem,
) -> Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure | None:
    """Get scenario-fired events

     Returns the scenario-fired events for the specified alert.

    Args:
        alert_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        accept_item (GetExtendedScenarioFiredEventsAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure
    """

    return sync_detailed(
        alert_id=alert_id,
        client=client,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    alert_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetExtendedScenarioFiredEventsAcceptItem,
) -> Response[Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure]:
    """Get scenario-fired events

     Returns the scenario-fired events for the specified alert.

    Args:
        alert_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        accept_item (GetExtendedScenarioFiredEventsAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    alert_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetExtendedScenarioFiredEventsAcceptItem,
) -> Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure | None:
    """Get scenario-fired events

     Returns the scenario-fired events for the specified alert.

    Args:
        alert_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        accept_item (GetExtendedScenarioFiredEventsAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ExtendedScenarioFiredEventCollectionRep | ValidationFailure
    """

    return (
        await asyncio_detailed(
            alert_id=alert_id,
            client=client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
            accept_item=accept_item,
        )
    ).parsed

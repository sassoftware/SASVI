# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.active_scenario_fired_event_collection_rep import (
    ActiveScenarioFiredEventCollectionRep,
)
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    strategy_id: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["filter"] = filter_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/strategies/{strategy_id}/scenarioFiredEvents".format(
            strategy_id=quote(str(strategy_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = ActiveScenarioFiredEventCollectionRep.from_dict(response.json())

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
) -> Response[ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
) -> Response[ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure]:
    """Return a collection of active scenario fired events

     Returns a collection of scoring scenario fired events with a given strategy identifier.

    Args:
        strategy_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        strategy_id=strategy_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
) -> ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure | None:
    """Return a collection of active scenario fired events

     Returns a collection of scoring scenario fired events with a given strategy identifier.

    Args:
        strategy_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure
    """

    return sync_detailed(
        strategy_id=strategy_id,
        client=client,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
    ).parsed


async def asyncio_detailed(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
) -> Response[ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure]:
    """Return a collection of active scenario fired events

     Returns a collection of scoring scenario fired events with a given strategy identifier.

    Args:
        strategy_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        strategy_id=strategy_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
) -> ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure | None:
    """Return a collection of active scenario fired events

     Returns a collection of scoring scenario fired events with a given strategy identifier.

    Args:
        strategy_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActiveScenarioFiredEventCollectionRep | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            strategy_id=strategy_id,
            client=client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
        )
    ).parsed

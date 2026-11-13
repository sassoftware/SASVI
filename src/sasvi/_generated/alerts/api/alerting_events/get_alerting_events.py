# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.alerting_event_collection_rep import AlertingEventCollectionRep
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    deep: bool | Unset = False,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["filter"] = filter_

    params["deep"] = deep

    params["includeScenarioFiredEventLabels"] = include_scenario_fired_event_labels

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/alertingEvents",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AlertingEventCollectionRep | Error2 | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = AlertingEventCollectionRep.from_dict(response.json())

        return response_200

    if response.status_code == 400:

        def _parse_response_400(data: object) -> Error2 | ValidationFailure:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_400_type_0 = Error2.from_dict(data)

                return response_400_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_400_type_1 = ValidationFailure.from_dict(data)

            return response_400_type_1

        response_400 = errors.parse_error_model(Error2, response, parse=_parse_response_400)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[AlertingEventCollectionRep | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    deep: bool | Unset = False,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Response[AlertingEventCollectionRep | Error2 | ValidationFailure]:
    """Get a collection of alerting events

     Returns a collection of alerting events based on the specified pagination, filtering, and sorting
    options.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        deep (bool | Unset):  Default: False.
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertingEventCollectionRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        deep=deep,
        include_scenario_fired_event_labels=include_scenario_fired_event_labels,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    deep: bool | Unset = False,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> AlertingEventCollectionRep | Error2 | ValidationFailure | None:
    """Get a collection of alerting events

     Returns a collection of alerting events based on the specified pagination, filtering, and sorting
    options.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        deep (bool | Unset):  Default: False.
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertingEventCollectionRep | Error2 | ValidationFailure
    """

    return sync_detailed(
        client=client,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        deep=deep,
        include_scenario_fired_event_labels=include_scenario_fired_event_labels,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    deep: bool | Unset = False,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> Response[AlertingEventCollectionRep | Error2 | ValidationFailure]:
    """Get a collection of alerting events

     Returns a collection of alerting events based on the specified pagination, filtering, and sorting
    options.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        deep (bool | Unset):  Default: False.
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertingEventCollectionRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        deep=deep,
        include_scenario_fired_event_labels=include_scenario_fired_event_labels,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    deep: bool | Unset = False,
    include_scenario_fired_event_labels: bool | Unset = False,
) -> AlertingEventCollectionRep | Error2 | ValidationFailure | None:
    """Get a collection of alerting events

     Returns a collection of alerting events based on the specified pagination, filtering, and sorting
    options.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        deep (bool | Unset):  Default: False.
        include_scenario_fired_event_labels (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertingEventCollectionRep | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            client=client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
            deep=deep,
            include_scenario_fired_event_labels=include_scenario_fired_event_labels,
        )
    ).parsed

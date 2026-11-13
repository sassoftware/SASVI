# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.alerting_data_flat_rep import AlertingDataFlatRep
from ...models.alerting_data_nested_rep import AlertingDataNestedRep
from ...models.alerting_event_nested_collection_rep import AlertingEventNestedCollectionRep
from ...models.create_alerting_events_from_flat_and_nested_accept_item import (
    CreateAlertingEventsFromFlatAndNestedAcceptItem,
)
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AlertingDataNestedRep | AlertingDataFlatRep | AlertingDataFlatRep | Unset = UNSET,
    batch: bool | Unset = False,
    generate_ids: bool | Unset = False,
    accept_item: CreateAlertingEventsFromFlatAndNestedAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["batch"] = batch

    params["generateIds"] = generate_ids

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/alertingEvents",
        "params": params,
    }

    if isinstance(body, AlertingDataNestedRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = (
            "application/vnd.sas.investigation.triage.alerting.data.nested+json"
        )
    if isinstance(body, AlertingDataFlatRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.alerting.data.flat+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure | None:
    if response.status_code in {200, 201}:
        response_200 = AlertingEventNestedCollectionRep.from_dict(response.json())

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

    if response.status_code == 500:
        response_500 = errors.parse_error_model(Error2, response)

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AlertingDataNestedRep | AlertingDataFlatRep | AlertingDataFlatRep | Unset = UNSET,
    batch: bool | Unset = False,
    generate_ids: bool | Unset = False,
    accept_item: CreateAlertingEventsFromFlatAndNestedAcceptItem | Unset = UNSET,
) -> Response[AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure]:
    """Create alerting events

     Creates alerting events using a nested or flat representation. If 'batch' is set to TRUE, the alert
    event is put into a queue to be processed and the job id is returned, otherwise it is created in the
    request thread.

    Args:
        batch (bool | Unset):  Default: False.
        generate_ids (bool | Unset):  Default: False.
        accept_item (CreateAlertingEventsFromFlatAndNestedAcceptItem | Unset):
        body (AlertingDataNestedRep): An alerting data representation in the nested format.
        body (AlertingDataFlatRep): An alerting data representation in the flat format.
        body (AlertingDataFlatRep): An alerting data representation in the flat format.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        body=body,
        batch=batch,
        generate_ids=generate_ids,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AlertingDataNestedRep | AlertingDataFlatRep | AlertingDataFlatRep | Unset = UNSET,
    batch: bool | Unset = False,
    generate_ids: bool | Unset = False,
    accept_item: CreateAlertingEventsFromFlatAndNestedAcceptItem | Unset = UNSET,
) -> AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure | None:
    """Create alerting events

     Creates alerting events using a nested or flat representation. If 'batch' is set to TRUE, the alert
    event is put into a queue to be processed and the job id is returned, otherwise it is created in the
    request thread.

    Args:
        batch (bool | Unset):  Default: False.
        generate_ids (bool | Unset):  Default: False.
        accept_item (CreateAlertingEventsFromFlatAndNestedAcceptItem | Unset):
        body (AlertingDataNestedRep): An alerting data representation in the nested format.
        body (AlertingDataFlatRep): An alerting data representation in the flat format.
        body (AlertingDataFlatRep): An alerting data representation in the flat format.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure
    """

    return sync_detailed(
        client=client,
        body=body,
        batch=batch,
        generate_ids=generate_ids,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AlertingDataNestedRep | AlertingDataFlatRep | AlertingDataFlatRep | Unset = UNSET,
    batch: bool | Unset = False,
    generate_ids: bool | Unset = False,
    accept_item: CreateAlertingEventsFromFlatAndNestedAcceptItem | Unset = UNSET,
) -> Response[AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure]:
    """Create alerting events

     Creates alerting events using a nested or flat representation. If 'batch' is set to TRUE, the alert
    event is put into a queue to be processed and the job id is returned, otherwise it is created in the
    request thread.

    Args:
        batch (bool | Unset):  Default: False.
        generate_ids (bool | Unset):  Default: False.
        accept_item (CreateAlertingEventsFromFlatAndNestedAcceptItem | Unset):
        body (AlertingDataNestedRep): An alerting data representation in the nested format.
        body (AlertingDataFlatRep): An alerting data representation in the flat format.
        body (AlertingDataFlatRep): An alerting data representation in the flat format.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        body=body,
        batch=batch,
        generate_ids=generate_ids,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AlertingDataNestedRep | AlertingDataFlatRep | AlertingDataFlatRep | Unset = UNSET,
    batch: bool | Unset = False,
    generate_ids: bool | Unset = False,
    accept_item: CreateAlertingEventsFromFlatAndNestedAcceptItem | Unset = UNSET,
) -> AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure | None:
    """Create alerting events

     Creates alerting events using a nested or flat representation. If 'batch' is set to TRUE, the alert
    event is put into a queue to be processed and the job id is returned, otherwise it is created in the
    request thread.

    Args:
        batch (bool | Unset):  Default: False.
        generate_ids (bool | Unset):  Default: False.
        accept_item (CreateAlertingEventsFromFlatAndNestedAcceptItem | Unset):
        body (AlertingDataNestedRep): An alerting data representation in the nested format.
        body (AlertingDataFlatRep): An alerting data representation in the flat format.
        body (AlertingDataFlatRep): An alerting data representation in the flat format.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertingEventNestedCollectionRep | Error2 | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            batch=batch,
            generate_ids=generate_ids,
            accept_item=accept_item,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.alert_rescore_request_rep import AlertRescoreRequestRep
from ...models.alert_rescore_result_collection_rep import AlertRescoreResultCollectionRep
from ...models.create_rescore_alerts_accept import (
    CreateRescoreAlertsAccept,
)
from ...models.create_rescore_alerts_content_type import (
    CreateRescoreAlertsContentType,
)
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AlertRescoreRequestRep | AlertRescoreRequestRep | Unset = UNSET,
    persist_score: bool | Unset = True,
    accept: CreateRescoreAlertsAccept,
    content_type: CreateRescoreAlertsContentType,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept"] = str(accept)

    headers["Content-Type"] = str(content_type)

    params: dict[str, Any] = {}

    params["persistScore"] = persist_score

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/alerts/historicalRescore",
        "params": params,
    }

    if isinstance(body, AlertRescoreRequestRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"
    if isinstance(body, AlertRescoreRequestRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = (
            "application/vnd.sas.investigation.triage.historical.rescore.request+json"
        )

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure | None:
    if response.status_code == 201:
        response_201 = AlertRescoreResultCollectionRep.from_dict(response.json())

        return response_201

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

    if response.status_code == 403:
        response_403 = errors.parse_error_model(Error2, response)

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AlertRescoreRequestRep | AlertRescoreRequestRep | Unset = UNSET,
    persist_score: bool | Unset = True,
    accept: CreateRescoreAlertsAccept,
    content_type: CreateRescoreAlertsContentType,
) -> Response[AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure]:
    """Rescore historical alerts

     Rescores historical alerts based on the provided rescore request.

    Args:
        persist_score (bool | Unset):  Default: True.
        accept (CreateRescoreAlertsAccept):
        content_type (CreateRescoreAlertsContentType):
        body (AlertRescoreRequestRep): An alert rescore request representation.
        body (AlertRescoreRequestRep): An alert rescore request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        body=body,
        persist_score=persist_score,
        accept=accept,
        content_type=content_type,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AlertRescoreRequestRep | AlertRescoreRequestRep | Unset = UNSET,
    persist_score: bool | Unset = True,
    accept: CreateRescoreAlertsAccept,
    content_type: CreateRescoreAlertsContentType,
) -> AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure | None:
    """Rescore historical alerts

     Rescores historical alerts based on the provided rescore request.

    Args:
        persist_score (bool | Unset):  Default: True.
        accept (CreateRescoreAlertsAccept):
        content_type (CreateRescoreAlertsContentType):
        body (AlertRescoreRequestRep): An alert rescore request representation.
        body (AlertRescoreRequestRep): An alert rescore request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure
    """

    return sync_detailed(
        client=client,
        body=body,
        persist_score=persist_score,
        accept=accept,
        content_type=content_type,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AlertRescoreRequestRep | AlertRescoreRequestRep | Unset = UNSET,
    persist_score: bool | Unset = True,
    accept: CreateRescoreAlertsAccept,
    content_type: CreateRescoreAlertsContentType,
) -> Response[AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure]:
    """Rescore historical alerts

     Rescores historical alerts based on the provided rescore request.

    Args:
        persist_score (bool | Unset):  Default: True.
        accept (CreateRescoreAlertsAccept):
        content_type (CreateRescoreAlertsContentType):
        body (AlertRescoreRequestRep): An alert rescore request representation.
        body (AlertRescoreRequestRep): An alert rescore request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        body=body,
        persist_score=persist_score,
        accept=accept,
        content_type=content_type,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AlertRescoreRequestRep | AlertRescoreRequestRep | Unset = UNSET,
    persist_score: bool | Unset = True,
    accept: CreateRescoreAlertsAccept,
    content_type: CreateRescoreAlertsContentType,
) -> AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure | None:
    """Rescore historical alerts

     Rescores historical alerts based on the provided rescore request.

    Args:
        persist_score (bool | Unset):  Default: True.
        accept (CreateRescoreAlertsAccept):
        content_type (CreateRescoreAlertsContentType):
        body (AlertRescoreRequestRep): An alert rescore request representation.
        body (AlertRescoreRequestRep): An alert rescore request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertRescoreResultCollectionRep | Error2 | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            persist_score=persist_score,
            accept=accept,
            content_type=content_type,
        )
    ).parsed

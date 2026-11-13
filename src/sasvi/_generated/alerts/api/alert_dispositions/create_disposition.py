# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.alert_disposition_rep import AlertDispositionRep
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: AlertDispositionRep | AlertDispositionRep | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/alertDispositions",
    }

    if isinstance(body, AlertDispositionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.alert.disposition+json"
    if isinstance(body, AlertDispositionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AlertDispositionRep | Error2 | Error2 | ValidationFailure | None:
    if response.status_code == 201:
        response_201 = AlertDispositionRep.from_dict(response.json())

        return response_201

    if response.status_code == 200:
        response_200 = AlertDispositionRep.from_dict(response.json())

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
) -> Response[AlertDispositionRep | Error2 | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AlertDispositionRep | AlertDispositionRep | Unset = UNSET,
) -> Response[AlertDispositionRep | Error2 | Error2 | ValidationFailure]:
    """Create an alert disposition

     Creates an alert disposition.

    Args:
        body (AlertDispositionRep): An alert disposition representation.
        body (AlertDispositionRep): An alert disposition representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertDispositionRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AlertDispositionRep | AlertDispositionRep | Unset = UNSET,
) -> AlertDispositionRep | Error2 | Error2 | ValidationFailure | None:
    """Create an alert disposition

     Creates an alert disposition.

    Args:
        body (AlertDispositionRep): An alert disposition representation.
        body (AlertDispositionRep): An alert disposition representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertDispositionRep | Error2 | Error2 | ValidationFailure
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AlertDispositionRep | AlertDispositionRep | Unset = UNSET,
) -> Response[AlertDispositionRep | Error2 | Error2 | ValidationFailure]:
    """Create an alert disposition

     Creates an alert disposition.

    Args:
        body (AlertDispositionRep): An alert disposition representation.
        body (AlertDispositionRep): An alert disposition representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertDispositionRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AlertDispositionRep | AlertDispositionRep | Unset = UNSET,
) -> AlertDispositionRep | Error2 | Error2 | ValidationFailure | None:
    """Create an alert disposition

     Creates an alert disposition.

    Args:
        body (AlertDispositionRep): An alert disposition representation.
        body (AlertDispositionRep): An alert disposition representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertDispositionRep | Error2 | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

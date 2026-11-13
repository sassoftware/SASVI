# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.disposition_request import DispositionRequest
from ...models.disposition_response_rep import DispositionResponseRep
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    alert_id: str,
    disposition_id: str,
    *,
    body: DispositionRequest | DispositionRequest | Unset = UNSET,
    modified_time_stamp: str | Unset = UNSET,
    modified_override: str | Unset = "false",
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["modifiedTimeStamp"] = modified_time_stamp

    params["modifiedOverride"] = modified_override

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/alerts/{alert_id}/alertDecisions/{disposition_id}".format(
            alert_id=quote(str(alert_id), safe=""),
            disposition_id=quote(str(disposition_id), safe=""),
        ),
        "params": params,
    }

    if isinstance(body, DispositionRequest):
        if not isinstance(body, Unset):
            _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.action.request+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> DispositionResponseRep | Error2 | Error2 | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = DispositionResponseRep.from_dict(response.json())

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

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if response.status_code == 409:
        response_409 = errors.parse_error_model(Error2, response)

        return response_409

    if response.status_code == 412:
        response_412 = errors.parse_error_model(Error2, response)

        return response_412

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[DispositionResponseRep | Error2 | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    alert_id: str,
    disposition_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: DispositionRequest | DispositionRequest | Unset = UNSET,
    modified_time_stamp: str | Unset = UNSET,
    modified_override: str | Unset = "false",
) -> Response[DispositionResponseRep | Error2 | Error2 | ValidationFailure]:
    """Create an alert disposition

     Creates an action to perform a disposition on an alert.

    Args:
        alert_id (str):
        disposition_id (str):
        modified_time_stamp (str | Unset):
        modified_override (str | Unset):  Default: 'false'.
        body (DispositionRequest | Unset): A disposition request representation.
        body (DispositionRequest | Unset): A disposition request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DispositionResponseRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
        disposition_id=disposition_id,
        body=body,
        modified_time_stamp=modified_time_stamp,
        modified_override=modified_override,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    alert_id: str,
    disposition_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: DispositionRequest | DispositionRequest | Unset = UNSET,
    modified_time_stamp: str | Unset = UNSET,
    modified_override: str | Unset = "false",
) -> DispositionResponseRep | Error2 | Error2 | ValidationFailure | None:
    """Create an alert disposition

     Creates an action to perform a disposition on an alert.

    Args:
        alert_id (str):
        disposition_id (str):
        modified_time_stamp (str | Unset):
        modified_override (str | Unset):  Default: 'false'.
        body (DispositionRequest | Unset): A disposition request representation.
        body (DispositionRequest | Unset): A disposition request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DispositionResponseRep | Error2 | Error2 | ValidationFailure
    """

    return sync_detailed(
        alert_id=alert_id,
        disposition_id=disposition_id,
        client=client,
        body=body,
        modified_time_stamp=modified_time_stamp,
        modified_override=modified_override,
    ).parsed


async def asyncio_detailed(
    alert_id: str,
    disposition_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: DispositionRequest | DispositionRequest | Unset = UNSET,
    modified_time_stamp: str | Unset = UNSET,
    modified_override: str | Unset = "false",
) -> Response[DispositionResponseRep | Error2 | Error2 | ValidationFailure]:
    """Create an alert disposition

     Creates an action to perform a disposition on an alert.

    Args:
        alert_id (str):
        disposition_id (str):
        modified_time_stamp (str | Unset):
        modified_override (str | Unset):  Default: 'false'.
        body (DispositionRequest | Unset): A disposition request representation.
        body (DispositionRequest | Unset): A disposition request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DispositionResponseRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
        disposition_id=disposition_id,
        body=body,
        modified_time_stamp=modified_time_stamp,
        modified_override=modified_override,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    alert_id: str,
    disposition_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: DispositionRequest | DispositionRequest | Unset = UNSET,
    modified_time_stamp: str | Unset = UNSET,
    modified_override: str | Unset = "false",
) -> DispositionResponseRep | Error2 | Error2 | ValidationFailure | None:
    """Create an alert disposition

     Creates an action to perform a disposition on an alert.

    Args:
        alert_id (str):
        disposition_id (str):
        modified_time_stamp (str | Unset):
        modified_override (str | Unset):  Default: 'false'.
        body (DispositionRequest | Unset): A disposition request representation.
        body (DispositionRequest | Unset): A disposition request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DispositionResponseRep | Error2 | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            alert_id=alert_id,
            disposition_id=disposition_id,
            client=client,
            body=body,
            modified_time_stamp=modified_time_stamp,
            modified_override=modified_override,
        )
    ).parsed

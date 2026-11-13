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
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    disposition_id: str,
    *,
    alert_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    alert_id_multiple: list[str] | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["alertId"] = alert_id

    params["domainId"] = domain_id

    json_alert_id_multiple: list[str] | Unset = UNSET
    if not isinstance(alert_id_multiple, Unset):
        json_alert_id_multiple = alert_id_multiple

    params["alertIdMultiple"] = json_alert_id_multiple

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/alertDispositions/{disposition_id}/request".format(
            disposition_id=quote(str(disposition_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> DispositionRequest | Error2 | Error2 | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = DispositionRequest.from_dict(response.json())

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

    if response.status_code == 500:
        response_500 = errors.parse_error_model(Error2, response)

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[DispositionRequest | Error2 | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    disposition_id: str,
    *,
    client: AuthenticatedClient | Client,
    alert_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    alert_id_multiple: list[str] | Unset = UNSET,
) -> Response[DispositionRequest | Error2 | Error2 | ValidationFailure]:
    """Get an alert disposition request

     Returns an alert disposition request for a given disposition.

    Args:
        disposition_id (str):
        alert_id (str | Unset):
        domain_id (str | Unset):
        alert_id_multiple (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DispositionRequest | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        disposition_id=disposition_id,
        alert_id=alert_id,
        domain_id=domain_id,
        alert_id_multiple=alert_id_multiple,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    disposition_id: str,
    *,
    client: AuthenticatedClient | Client,
    alert_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    alert_id_multiple: list[str] | Unset = UNSET,
) -> DispositionRequest | Error2 | Error2 | ValidationFailure | None:
    """Get an alert disposition request

     Returns an alert disposition request for a given disposition.

    Args:
        disposition_id (str):
        alert_id (str | Unset):
        domain_id (str | Unset):
        alert_id_multiple (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DispositionRequest | Error2 | Error2 | ValidationFailure
    """

    return sync_detailed(
        disposition_id=disposition_id,
        client=client,
        alert_id=alert_id,
        domain_id=domain_id,
        alert_id_multiple=alert_id_multiple,
    ).parsed


async def asyncio_detailed(
    disposition_id: str,
    *,
    client: AuthenticatedClient | Client,
    alert_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    alert_id_multiple: list[str] | Unset = UNSET,
) -> Response[DispositionRequest | Error2 | Error2 | ValidationFailure]:
    """Get an alert disposition request

     Returns an alert disposition request for a given disposition.

    Args:
        disposition_id (str):
        alert_id (str | Unset):
        domain_id (str | Unset):
        alert_id_multiple (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DispositionRequest | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        disposition_id=disposition_id,
        alert_id=alert_id,
        domain_id=domain_id,
        alert_id_multiple=alert_id_multiple,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    disposition_id: str,
    *,
    client: AuthenticatedClient | Client,
    alert_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    alert_id_multiple: list[str] | Unset = UNSET,
) -> DispositionRequest | Error2 | Error2 | ValidationFailure | None:
    """Get an alert disposition request

     Returns an alert disposition request for a given disposition.

    Args:
        disposition_id (str):
        alert_id (str | Unset):
        domain_id (str | Unset):
        alert_id_multiple (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DispositionRequest | Error2 | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            disposition_id=disposition_id,
            client=client,
            alert_id=alert_id,
            domain_id=domain_id,
            alert_id_multiple=alert_id_multiple,
        )
    ).parsed

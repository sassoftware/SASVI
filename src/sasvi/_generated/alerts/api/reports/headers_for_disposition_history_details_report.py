# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.headers_for_disposition_history_details_report_accept_item import (
    HeadersForDispositionHistoryDetailsReportAcceptItem,
)
from ...models.response_entity import ResponseEntity
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    group_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryDetailsReportAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["groupId"] = group_id

    params["domainId"] = domain_id

    params["strategyId"] = strategy_id

    params["queueId"] = queue_id

    params["begin"] = begin

    params["end"] = end

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/reports/dispositionHistory/details",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Error2 | ValidationFailure | ResponseEntity | None:
    if response.status_code == 200:
        response_200 = ResponseEntity.from_dict(response.json())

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
) -> Response[Error2 | Error2 | ValidationFailure | ResponseEntity]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    group_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryDetailsReportAcceptItem | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | ResponseEntity]:
    """Retrieve the disposition history details report

     Retrieves the headers for a disposition history details report.

    Args:
        group_id (str | Unset):
        domain_id (str | Unset):
        strategy_id (str | Unset):
        queue_id (str | Unset):
        begin (str):
        end (str):
        accept_item (HeadersForDispositionHistoryDetailsReportAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | ResponseEntity]
    """

    kwargs = _get_kwargs(
        group_id=group_id,
        domain_id=domain_id,
        strategy_id=strategy_id,
        queue_id=queue_id,
        begin=begin,
        end=end,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    group_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryDetailsReportAcceptItem | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | ResponseEntity | None:
    """Retrieve the disposition history details report

     Retrieves the headers for a disposition history details report.

    Args:
        group_id (str | Unset):
        domain_id (str | Unset):
        strategy_id (str | Unset):
        queue_id (str | Unset):
        begin (str):
        end (str):
        accept_item (HeadersForDispositionHistoryDetailsReportAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | ResponseEntity
    """

    return sync_detailed(
        client=client,
        group_id=group_id,
        domain_id=domain_id,
        strategy_id=strategy_id,
        queue_id=queue_id,
        begin=begin,
        end=end,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    group_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryDetailsReportAcceptItem | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | ResponseEntity]:
    """Retrieve the disposition history details report

     Retrieves the headers for a disposition history details report.

    Args:
        group_id (str | Unset):
        domain_id (str | Unset):
        strategy_id (str | Unset):
        queue_id (str | Unset):
        begin (str):
        end (str):
        accept_item (HeadersForDispositionHistoryDetailsReportAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | ResponseEntity]
    """

    kwargs = _get_kwargs(
        group_id=group_id,
        domain_id=domain_id,
        strategy_id=strategy_id,
        queue_id=queue_id,
        begin=begin,
        end=end,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    group_id: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryDetailsReportAcceptItem | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | ResponseEntity | None:
    """Retrieve the disposition history details report

     Retrieves the headers for a disposition history details report.

    Args:
        group_id (str | Unset):
        domain_id (str | Unset):
        strategy_id (str | Unset):
        queue_id (str | Unset):
        begin (str):
        end (str):
        accept_item (HeadersForDispositionHistoryDetailsReportAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | ResponseEntity
    """

    return (
        await asyncio_detailed(
            client=client,
            group_id=group_id,
            domain_id=domain_id,
            strategy_id=strategy_id,
            queue_id=queue_id,
            begin=begin,
            end=end,
            accept_item=accept_item,
        )
    ).parsed

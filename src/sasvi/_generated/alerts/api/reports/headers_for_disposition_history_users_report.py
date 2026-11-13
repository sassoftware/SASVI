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
from ...models.headers_for_disposition_history_users_report_accept_item import (
    HeadersForDispositionHistoryUsersReportAcceptItem,
)
from ...models.response_entity import ResponseEntity
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    user_id: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryUsersReportAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["filter"] = filter_

    params["domainId"] = domain_id

    params["strategyId"] = strategy_id

    params["queueId"] = queue_id

    params["begin"] = begin

    params["end"] = end

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/reports/dispositionHistory/users/{user_id}".format(
            user_id=quote(str(user_id), safe=""),
        ),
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

    if response.status_code == 403:
        response_403 = errors.parse_error_model(Error2, response)

        return response_403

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
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryUsersReportAcceptItem | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | ResponseEntity]:
    """Retrieve the user disposition history report

     Retrieves the headers for the user disposition history detailed report for the given user.

    Args:
        user_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):
        filter_ (str | Unset):
        domain_id (str | Unset):
        strategy_id (str | Unset):
        queue_id (str | Unset):
        begin (str):
        end (str):
        accept_item (HeadersForDispositionHistoryUsersReportAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | ResponseEntity]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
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
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryUsersReportAcceptItem | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | ResponseEntity | None:
    """Retrieve the user disposition history report

     Retrieves the headers for the user disposition history detailed report for the given user.

    Args:
        user_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):
        filter_ (str | Unset):
        domain_id (str | Unset):
        strategy_id (str | Unset):
        queue_id (str | Unset):
        begin (str):
        end (str):
        accept_item (HeadersForDispositionHistoryUsersReportAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | ResponseEntity
    """

    return sync_detailed(
        user_id=user_id,
        client=client,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        domain_id=domain_id,
        strategy_id=strategy_id,
        queue_id=queue_id,
        begin=begin,
        end=end,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryUsersReportAcceptItem | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | ResponseEntity]:
    """Retrieve the user disposition history report

     Retrieves the headers for the user disposition history detailed report for the given user.

    Args:
        user_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):
        filter_ (str | Unset):
        domain_id (str | Unset):
        strategy_id (str | Unset):
        queue_id (str | Unset):
        begin (str):
        end (str):
        accept_item (HeadersForDispositionHistoryUsersReportAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | ResponseEntity]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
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
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = UNSET,
    filter_: str | Unset = UNSET,
    domain_id: str | Unset = UNSET,
    strategy_id: str | Unset = UNSET,
    queue_id: str | Unset = UNSET,
    begin: str,
    end: str,
    accept_item: HeadersForDispositionHistoryUsersReportAcceptItem | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | ResponseEntity | None:
    """Retrieve the user disposition history report

     Retrieves the headers for the user disposition history detailed report for the given user.

    Args:
        user_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):
        filter_ (str | Unset):
        domain_id (str | Unset):
        strategy_id (str | Unset):
        queue_id (str | Unset):
        begin (str):
        end (str):
        accept_item (HeadersForDispositionHistoryUsersReportAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | ResponseEntity
    """

    return (
        await asyncio_detailed(
            user_id=user_id,
            client=client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
            domain_id=domain_id,
            strategy_id=strategy_id,
            queue_id=queue_id,
            begin=begin,
            end=end,
            accept_item=accept_item,
        )
    ).parsed

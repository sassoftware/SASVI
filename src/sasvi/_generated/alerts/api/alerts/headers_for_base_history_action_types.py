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
from ...models.headers_for_base_history_action_types_accept_item import (
    HeadersForBaseHistoryActionTypesAcceptItem,
)
from ...models.response_entity import ResponseEntity
from ...models.validation_failure import ValidationFailure
from ...types import Response


def _get_kwargs(
    alert_id: str,
    *,
    accept_item: HeadersForBaseHistoryActionTypesAcceptItem,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept-Item"] = str(accept_item)

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/alerts/{alert_id}/history/actionTypes".format(
            alert_id=quote(str(alert_id), safe=""),
        ),
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | ResponseEntity | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = ResponseEntity.from_dict(response.json())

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
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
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
    accept_item: HeadersForBaseHistoryActionTypesAcceptItem,
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    """Retrieve alert history action types

     Retrieve the headers for the alert history action types for the given alert.

    Args:
        alert_id (str):
        accept_item (HeadersForBaseHistoryActionTypesAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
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
    accept_item: HeadersForBaseHistoryActionTypesAcceptItem,
) -> Error2 | ResponseEntity | ValidationFailure | None:
    """Retrieve alert history action types

     Retrieve the headers for the alert history action types for the given alert.

    Args:
        alert_id (str):
        accept_item (HeadersForBaseHistoryActionTypesAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ResponseEntity | ValidationFailure
    """

    return sync_detailed(
        alert_id=alert_id,
        client=client,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    alert_id: str,
    *,
    client: AuthenticatedClient | Client,
    accept_item: HeadersForBaseHistoryActionTypesAcceptItem,
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    """Retrieve alert history action types

     Retrieve the headers for the alert history action types for the given alert.

    Args:
        alert_id (str):
        accept_item (HeadersForBaseHistoryActionTypesAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    alert_id: str,
    *,
    client: AuthenticatedClient | Client,
    accept_item: HeadersForBaseHistoryActionTypesAcceptItem,
) -> Error2 | ResponseEntity | ValidationFailure | None:
    """Retrieve alert history action types

     Retrieve the headers for the alert history action types for the given alert.

    Args:
        alert_id (str):
        accept_item (HeadersForBaseHistoryActionTypesAcceptItem):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ResponseEntity | ValidationFailure
    """

    return (
        await asyncio_detailed(
            alert_id=alert_id,
            client=client,
            accept_item=accept_item,
        )
    ).parsed

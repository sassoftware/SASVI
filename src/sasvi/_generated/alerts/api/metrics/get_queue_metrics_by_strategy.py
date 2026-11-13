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
from ...models.queue_metrics_rep import QueueMetricsRep
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response


def _get_kwargs(
    strategy_id: str,
    *,
    today: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["today"] = today

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/strategies/{strategy_id}/queues/metrics".format(
            strategy_id=quote(str(strategy_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | ValidationFailure | list[QueueMetricsRep] | None:
    if response.status_code == 200:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = QueueMetricsRep.from_dict(response_200_item_data)

            response_200.append(response_200_item)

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
) -> Response[Error2 | ValidationFailure | list[QueueMetricsRep]]:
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
    today: str,
) -> Response[Error2 | ValidationFailure | list[QueueMetricsRep]]:
    """Get queue metrics

     Returns today's queue metrics for a given strategy.

    Args:
        strategy_id (str):
        today (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ValidationFailure | list[QueueMetricsRep]]
    """

    kwargs = _get_kwargs(
        strategy_id=strategy_id,
        today=today,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
) -> Error2 | ValidationFailure | list[QueueMetricsRep] | None:
    """Get queue metrics

     Returns today's queue metrics for a given strategy.

    Args:
        strategy_id (str):
        today (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ValidationFailure | list[QueueMetricsRep]
    """

    return sync_detailed(
        strategy_id=strategy_id,
        client=client,
        today=today,
    ).parsed


async def asyncio_detailed(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
) -> Response[Error2 | ValidationFailure | list[QueueMetricsRep]]:
    """Get queue metrics

     Returns today's queue metrics for a given strategy.

    Args:
        strategy_id (str):
        today (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ValidationFailure | list[QueueMetricsRep]]
    """

    kwargs = _get_kwargs(
        strategy_id=strategy_id,
        today=today,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    today: str,
) -> Error2 | ValidationFailure | list[QueueMetricsRep] | None:
    """Get queue metrics

     Returns today's queue metrics for a given strategy.

    Args:
        strategy_id (str):
        today (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ValidationFailure | list[QueueMetricsRep]
    """

    return (
        await asyncio_detailed(
            strategy_id=strategy_id,
            client=client,
            today=today,
        )
    ).parsed

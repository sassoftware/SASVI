# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.alert_collection_rep import AlertCollectionRep
from ...models.error_2 import Error2
from ...models.filtered_for_user_query_rep import FilteredForUserQueryRep
from ...models.validation_failure import ValidationFailure
from ...types import Response


def _get_kwargs(
    strategy_id: str,
    *,
    body: FilteredForUserQueryRep,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/strategies/{strategy_id}/alerts".format(
            strategy_id=quote(str(strategy_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AlertCollectionRep | Error2 | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = AlertCollectionRep.from_dict(response.json())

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
) -> Response[AlertCollectionRep | Error2 | ValidationFailure]:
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
    body: FilteredForUserQueryRep,
) -> Response[AlertCollectionRep | Error2 | ValidationFailure]:
    """Create a collection of alerts

     Creates a collection of alerts from a given strategy using a filter.

    Args:
        strategy_id (str):
        body (FilteredForUserQueryRep): A filtered for user query representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertCollectionRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        strategy_id=strategy_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: FilteredForUserQueryRep,
) -> AlertCollectionRep | Error2 | ValidationFailure | None:
    """Create a collection of alerts

     Creates a collection of alerts from a given strategy using a filter.

    Args:
        strategy_id (str):
        body (FilteredForUserQueryRep): A filtered for user query representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertCollectionRep | Error2 | ValidationFailure
    """

    return sync_detailed(
        strategy_id=strategy_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: FilteredForUserQueryRep,
) -> Response[AlertCollectionRep | Error2 | ValidationFailure]:
    """Create a collection of alerts

     Creates a collection of alerts from a given strategy using a filter.

    Args:
        strategy_id (str):
        body (FilteredForUserQueryRep): A filtered for user query representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertCollectionRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        strategy_id=strategy_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    strategy_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: FilteredForUserQueryRep,
) -> AlertCollectionRep | Error2 | ValidationFailure | None:
    """Create a collection of alerts

     Creates a collection of alerts from a given strategy using a filter.

    Args:
        strategy_id (str):
        body (FilteredForUserQueryRep): A filtered for user query representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertCollectionRep | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            strategy_id=strategy_id,
            client=client,
            body=body,
        )
    ).parsed

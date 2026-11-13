# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_logic_expression_accept_item import (
    CreateLogicExpressionAcceptItem,
)
from ...models.error_2 import Error2
from ...models.logic_expression_collection_rep import LogicExpressionCollectionRep
from ...models.logic_expression_rep import LogicExpressionRep
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: LogicExpressionRep | LogicExpressionCollectionRep | LogicExpressionRep | Unset = UNSET,
    accept_item: CreateLogicExpressionAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/logicExpressions",
    }

    if isinstance(body, LogicExpressionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.logic.expression+json"
    if isinstance(body, LogicExpressionCollectionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.collection+json"
    if isinstance(body, LogicExpressionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | LogicExpressionRep | None:
    if response.status_code == 201:
        response_201 = LogicExpressionRep.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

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
) -> Response[Error2 | LogicExpressionRep]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LogicExpressionRep | LogicExpressionCollectionRep | LogicExpressionRep | Unset = UNSET,
    accept_item: CreateLogicExpressionAcceptItem | Unset = UNSET,
) -> Response[Error2 | LogicExpressionRep]:
    """Create a logic expression

     Creates or updates a logic expression.

    Args:
        accept_item (CreateLogicExpressionAcceptItem | Unset):
        body (LogicExpressionRep): A logic expression representation.
        body (LogicExpressionCollectionRep): A collection of logic expression representations.
        body (LogicExpressionRep): A logic expression representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | LogicExpressionRep]
    """

    kwargs = _get_kwargs(
        body=body,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: LogicExpressionRep | LogicExpressionCollectionRep | LogicExpressionRep | Unset = UNSET,
    accept_item: CreateLogicExpressionAcceptItem | Unset = UNSET,
) -> Error2 | LogicExpressionRep | None:
    """Create a logic expression

     Creates or updates a logic expression.

    Args:
        accept_item (CreateLogicExpressionAcceptItem | Unset):
        body (LogicExpressionRep): A logic expression representation.
        body (LogicExpressionCollectionRep): A collection of logic expression representations.
        body (LogicExpressionRep): A logic expression representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | LogicExpressionRep
    """

    return sync_detailed(
        client=client,
        body=body,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LogicExpressionRep | LogicExpressionCollectionRep | LogicExpressionRep | Unset = UNSET,
    accept_item: CreateLogicExpressionAcceptItem | Unset = UNSET,
) -> Response[Error2 | LogicExpressionRep]:
    """Create a logic expression

     Creates or updates a logic expression.

    Args:
        accept_item (CreateLogicExpressionAcceptItem | Unset):
        body (LogicExpressionRep): A logic expression representation.
        body (LogicExpressionCollectionRep): A collection of logic expression representations.
        body (LogicExpressionRep): A logic expression representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | LogicExpressionRep]
    """

    kwargs = _get_kwargs(
        body=body,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: LogicExpressionRep | LogicExpressionCollectionRep | LogicExpressionRep | Unset = UNSET,
    accept_item: CreateLogicExpressionAcceptItem | Unset = UNSET,
) -> Error2 | LogicExpressionRep | None:
    """Create a logic expression

     Creates or updates a logic expression.

    Args:
        accept_item (CreateLogicExpressionAcceptItem | Unset):
        body (LogicExpressionRep): A logic expression representation.
        body (LogicExpressionCollectionRep): A collection of logic expression representations.
        body (LogicExpressionRep): A logic expression representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | LogicExpressionRep
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            accept_item=accept_item,
        )
    ).parsed

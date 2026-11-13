# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_routing_rules_accept_item import (
    CreateRoutingRulesAcceptItem,
)
from ...models.error_2 import Error2
from ...models.routing_rule_collection_rep import RoutingRuleCollectionRep
from ...models.routing_rule_rep import RoutingRuleRep
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: RoutingRuleRep | RoutingRuleCollectionRep | RoutingRuleRep | Unset = UNSET,
    accept_item: CreateRoutingRulesAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/routingRules",
    }

    if isinstance(body, RoutingRuleRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.routing.rule+json"
    if isinstance(body, RoutingRuleCollectionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.collection+json"
    if isinstance(body, RoutingRuleRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | RoutingRuleRep | None:
    if response.status_code == 200:
        response_200 = RoutingRuleRep.from_dict(response.json())

        return response_200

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
) -> Response[Error2 | RoutingRuleRep]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RoutingRuleRep | RoutingRuleCollectionRep | RoutingRuleRep | Unset = UNSET,
    accept_item: CreateRoutingRulesAcceptItem | Unset = UNSET,
) -> Response[Error2 | RoutingRuleRep]:
    """Create routing rules

     Create or update routing rules.

    Args:
        accept_item (CreateRoutingRulesAcceptItem | Unset):
        body (RoutingRuleRep): A routing rule representation.
        body (RoutingRuleCollectionRep): A collection of routing rule representations.
        body (RoutingRuleRep): A routing rule representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | RoutingRuleRep]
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
    body: RoutingRuleRep | RoutingRuleCollectionRep | RoutingRuleRep | Unset = UNSET,
    accept_item: CreateRoutingRulesAcceptItem | Unset = UNSET,
) -> Error2 | RoutingRuleRep | None:
    """Create routing rules

     Create or update routing rules.

    Args:
        accept_item (CreateRoutingRulesAcceptItem | Unset):
        body (RoutingRuleRep): A routing rule representation.
        body (RoutingRuleCollectionRep): A collection of routing rule representations.
        body (RoutingRuleRep): A routing rule representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | RoutingRuleRep
    """

    return sync_detailed(
        client=client,
        body=body,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RoutingRuleRep | RoutingRuleCollectionRep | RoutingRuleRep | Unset = UNSET,
    accept_item: CreateRoutingRulesAcceptItem | Unset = UNSET,
) -> Response[Error2 | RoutingRuleRep]:
    """Create routing rules

     Create or update routing rules.

    Args:
        accept_item (CreateRoutingRulesAcceptItem | Unset):
        body (RoutingRuleRep): A routing rule representation.
        body (RoutingRuleCollectionRep): A collection of routing rule representations.
        body (RoutingRuleRep): A routing rule representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | RoutingRuleRep]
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
    body: RoutingRuleRep | RoutingRuleCollectionRep | RoutingRuleRep | Unset = UNSET,
    accept_item: CreateRoutingRulesAcceptItem | Unset = UNSET,
) -> Error2 | RoutingRuleRep | None:
    """Create routing rules

     Create or update routing rules.

    Args:
        accept_item (CreateRoutingRulesAcceptItem | Unset):
        body (RoutingRuleRep): A routing rule representation.
        body (RoutingRuleCollectionRep): A collection of routing rule representations.
        body (RoutingRuleRep): A routing rule representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | RoutingRuleRep
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            accept_item=accept_item,
        )
    ).parsed

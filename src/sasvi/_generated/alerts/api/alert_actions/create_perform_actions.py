# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.action_request_collection_rep import ActionRequestCollectionRep
from ...models.action_response_rep import ActionResponseRep
from ...models.create_perform_actions_action_type import (
    CreatePerformActionsActionType,
)
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response


def _get_kwargs(
    action_type: CreatePerformActionsActionType,
    *,
    body: ActionRequestCollectionRep | ActionRequestCollectionRep | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/alertActions/{action_type}".format(
            action_type=quote(str(action_type), safe=""),
        ),
    }

    if isinstance(body, ActionRequestCollectionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.fcs.tdc.representations+json"
    if isinstance(body, ActionRequestCollectionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ActionResponseRep | Error2 | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = ActionResponseRep.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ActionResponseRep | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    action_type: CreatePerformActionsActionType,
    *,
    client: AuthenticatedClient | Client,
    body: ActionRequestCollectionRep | ActionRequestCollectionRep | Unset = UNSET,
) -> Response[ActionResponseRep | Error2 | ValidationFailure]:
    """Perform an action on a collection of alerts

     Performs the given action on the specified group of alerts.

    Args:
        action_type (CreatePerformActionsActionType):
        body (ActionRequestCollectionRep): A collection of action request representations.
        body (ActionRequestCollectionRep): A collection of action request representations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionResponseRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        action_type=action_type,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    action_type: CreatePerformActionsActionType,
    *,
    client: AuthenticatedClient | Client,
    body: ActionRequestCollectionRep | ActionRequestCollectionRep | Unset = UNSET,
) -> ActionResponseRep | Error2 | ValidationFailure | None:
    """Perform an action on a collection of alerts

     Performs the given action on the specified group of alerts.

    Args:
        action_type (CreatePerformActionsActionType):
        body (ActionRequestCollectionRep): A collection of action request representations.
        body (ActionRequestCollectionRep): A collection of action request representations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionResponseRep | Error2 | ValidationFailure
    """

    return sync_detailed(
        action_type=action_type,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    action_type: CreatePerformActionsActionType,
    *,
    client: AuthenticatedClient | Client,
    body: ActionRequestCollectionRep | ActionRequestCollectionRep | Unset = UNSET,
) -> Response[ActionResponseRep | Error2 | ValidationFailure]:
    """Perform an action on a collection of alerts

     Performs the given action on the specified group of alerts.

    Args:
        action_type (CreatePerformActionsActionType):
        body (ActionRequestCollectionRep): A collection of action request representations.
        body (ActionRequestCollectionRep): A collection of action request representations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionResponseRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        action_type=action_type,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    action_type: CreatePerformActionsActionType,
    *,
    client: AuthenticatedClient | Client,
    body: ActionRequestCollectionRep | ActionRequestCollectionRep | Unset = UNSET,
) -> ActionResponseRep | Error2 | ValidationFailure | None:
    """Perform an action on a collection of alerts

     Performs the given action on the specified group of alerts.

    Args:
        action_type (CreatePerformActionsActionType):
        body (ActionRequestCollectionRep): A collection of action request representations.
        body (ActionRequestCollectionRep): A collection of action request representations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionResponseRep | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            action_type=action_type,
            client=client,
            body=body,
        )
    ).parsed

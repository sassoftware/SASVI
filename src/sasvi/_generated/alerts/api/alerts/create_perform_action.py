# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.action_request import ActionRequest
from ...models.action_response_rep import ActionResponseRep
from ...models.create_perform_action_action_type import (
    CreatePerformActionActionType,
)
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    alert_id: str,
    action_type: CreatePerformActionActionType,
    *,
    body: ActionRequest | ActionRequest | Unset = UNSET,
    leave_checked_out_to_user_for_reactivate: bool | Unset = False,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["leaveCheckedOutToUserForReactivate"] = leave_checked_out_to_user_for_reactivate

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/alerts/{alert_id}/alertActions/{action_type}".format(
            alert_id=quote(str(alert_id), safe=""),
            action_type=quote(str(action_type), safe=""),
        ),
        "params": params,
    }

    if isinstance(body, ActionRequest):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.action.request+json"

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

    if response.status_code == 403:
        response_403 = errors.parse_error_model(Error2, response)

        return response_403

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
    alert_id: str,
    action_type: CreatePerformActionActionType,
    *,
    client: AuthenticatedClient | Client,
    body: ActionRequest | ActionRequest | Unset = UNSET,
    leave_checked_out_to_user_for_reactivate: bool | Unset = False,
) -> Response[ActionResponseRep | Error2 | ValidationFailure]:
    """Create alert action

     Creates an alert action to perform on an alert. The valid action types are CHECKOUT, CHECKIN,
    ASSIGNMENT and REACTIVATE. Any other action type results in a 'Bad Request' HTTP status.

    Args:
        alert_id (str):
        action_type (CreatePerformActionActionType):
        leave_checked_out_to_user_for_reactivate (bool | Unset):  Default: False.
        body (ActionRequest): An action request representation.
        body (ActionRequest): An action request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionResponseRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
        action_type=action_type,
        body=body,
        leave_checked_out_to_user_for_reactivate=leave_checked_out_to_user_for_reactivate,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    alert_id: str,
    action_type: CreatePerformActionActionType,
    *,
    client: AuthenticatedClient | Client,
    body: ActionRequest | ActionRequest | Unset = UNSET,
    leave_checked_out_to_user_for_reactivate: bool | Unset = False,
) -> ActionResponseRep | Error2 | ValidationFailure | None:
    """Create alert action

     Creates an alert action to perform on an alert. The valid action types are CHECKOUT, CHECKIN,
    ASSIGNMENT and REACTIVATE. Any other action type results in a 'Bad Request' HTTP status.

    Args:
        alert_id (str):
        action_type (CreatePerformActionActionType):
        leave_checked_out_to_user_for_reactivate (bool | Unset):  Default: False.
        body (ActionRequest): An action request representation.
        body (ActionRequest): An action request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionResponseRep | Error2 | ValidationFailure
    """

    return sync_detailed(
        alert_id=alert_id,
        action_type=action_type,
        client=client,
        body=body,
        leave_checked_out_to_user_for_reactivate=leave_checked_out_to_user_for_reactivate,
    ).parsed


async def asyncio_detailed(
    alert_id: str,
    action_type: CreatePerformActionActionType,
    *,
    client: AuthenticatedClient | Client,
    body: ActionRequest | ActionRequest | Unset = UNSET,
    leave_checked_out_to_user_for_reactivate: bool | Unset = False,
) -> Response[ActionResponseRep | Error2 | ValidationFailure]:
    """Create alert action

     Creates an alert action to perform on an alert. The valid action types are CHECKOUT, CHECKIN,
    ASSIGNMENT and REACTIVATE. Any other action type results in a 'Bad Request' HTTP status.

    Args:
        alert_id (str):
        action_type (CreatePerformActionActionType):
        leave_checked_out_to_user_for_reactivate (bool | Unset):  Default: False.
        body (ActionRequest): An action request representation.
        body (ActionRequest): An action request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionResponseRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
        action_type=action_type,
        body=body,
        leave_checked_out_to_user_for_reactivate=leave_checked_out_to_user_for_reactivate,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    alert_id: str,
    action_type: CreatePerformActionActionType,
    *,
    client: AuthenticatedClient | Client,
    body: ActionRequest | ActionRequest | Unset = UNSET,
    leave_checked_out_to_user_for_reactivate: bool | Unset = False,
) -> ActionResponseRep | Error2 | ValidationFailure | None:
    """Create alert action

     Creates an alert action to perform on an alert. The valid action types are CHECKOUT, CHECKIN,
    ASSIGNMENT and REACTIVATE. Any other action type results in a 'Bad Request' HTTP status.

    Args:
        alert_id (str):
        action_type (CreatePerformActionActionType):
        leave_checked_out_to_user_for_reactivate (bool | Unset):  Default: False.
        body (ActionRequest): An action request representation.
        body (ActionRequest): An action request representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionResponseRep | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            alert_id=alert_id,
            action_type=action_type,
            client=client,
            body=body,
            leave_checked_out_to_user_for_reactivate=leave_checked_out_to_user_for_reactivate,
        )
    ).parsed

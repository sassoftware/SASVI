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
from ...models.logic_expression_rep import LogicExpressionRep
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    logic_expression_id: str,
    *,
    body: LogicExpressionRep | LogicExpressionRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/logicExpressions/{logic_expression_id}".format(
            logic_expression_id=quote(str(logic_expression_id), safe=""),
        ),
    }

    if isinstance(body, LogicExpressionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.logic.expression+json"
    if isinstance(body, LogicExpressionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Error2 | ValidationFailure | LogicExpressionRep | None:
    if response.status_code == 200:
        response_200 = LogicExpressionRep.from_dict(response.json())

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

    if response.status_code == 412:
        response_412 = errors.parse_error_model(Error2, response)

        return response_412

    if response.status_code == 428:
        response_428 = errors.parse_error_model(Error2, response)

        return response_428

    if response.status_code == 500:
        response_500 = errors.parse_error_model(Error2, response)

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | Error2 | ValidationFailure | LogicExpressionRep]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    logic_expression_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: LogicExpressionRep | LogicExpressionRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | LogicExpressionRep]:
    """Update a logic expression

     Updates the logic expression with the given logic expression identifier.

    Args:
        logic_expression_id (str):
        if_match (str | Unset):
        body (LogicExpressionRep): A logic expression representation.
        body (LogicExpressionRep): A logic expression representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | LogicExpressionRep]
    """

    kwargs = _get_kwargs(
        logic_expression_id=logic_expression_id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    logic_expression_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: LogicExpressionRep | LogicExpressionRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | LogicExpressionRep | None:
    """Update a logic expression

     Updates the logic expression with the given logic expression identifier.

    Args:
        logic_expression_id (str):
        if_match (str | Unset):
        body (LogicExpressionRep): A logic expression representation.
        body (LogicExpressionRep): A logic expression representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | LogicExpressionRep
    """

    return sync_detailed(
        logic_expression_id=logic_expression_id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    logic_expression_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: LogicExpressionRep | LogicExpressionRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | LogicExpressionRep]:
    """Update a logic expression

     Updates the logic expression with the given logic expression identifier.

    Args:
        logic_expression_id (str):
        if_match (str | Unset):
        body (LogicExpressionRep): A logic expression representation.
        body (LogicExpressionRep): A logic expression representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | LogicExpressionRep]
    """

    kwargs = _get_kwargs(
        logic_expression_id=logic_expression_id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    logic_expression_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: LogicExpressionRep | LogicExpressionRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | LogicExpressionRep | None:
    """Update a logic expression

     Updates the logic expression with the given logic expression identifier.

    Args:
        logic_expression_id (str):
        if_match (str | Unset):
        body (LogicExpressionRep): A logic expression representation.
        body (LogicExpressionRep): A logic expression representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | LogicExpressionRep
    """

    return (
        await asyncio_detailed(
            logic_expression_id=logic_expression_id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed

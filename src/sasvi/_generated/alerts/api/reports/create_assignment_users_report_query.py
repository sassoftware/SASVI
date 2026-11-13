# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.report_user_details_query_rep import ReportUserDetailsQueryRep
from ...models.user_assignment_detail_report import UserAssignmentDetailReport
from ...models.validation_failure import ValidationFailure
from ...types import Response


def _get_kwargs(
    *,
    body: ReportUserDetailsQueryRep,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/reports/assignment/users",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport | None:
    if response.status_code == 200:
        response_200 = UserAssignmentDetailReport.from_dict(response.json())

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
) -> Response[Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportUserDetailsQueryRep,
) -> Response[Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport]:
    """Create a user assignment report

     Creates a user assignment report.

    Args:
        body (ReportUserDetailsQueryRep): A report user details query representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReportUserDetailsQueryRep,
) -> Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport | None:
    """Create a user assignment report

     Creates a user assignment report.

    Args:
        body (ReportUserDetailsQueryRep): A report user details query representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportUserDetailsQueryRep,
) -> Response[Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport]:
    """Create a user assignment report

     Creates a user assignment report.

    Args:
        body (ReportUserDetailsQueryRep): A report user details query representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReportUserDetailsQueryRep,
) -> Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport | None:
    """Create a user assignment report

     Creates a user assignment report.

    Args:
        body (ReportUserDetailsQueryRep): A report user details query representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | UserAssignmentDetailReport
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

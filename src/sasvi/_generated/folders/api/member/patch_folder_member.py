# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.member import Member
from ...models.member_in import MemberIn
from ...types import UNSET, Response, Unset


def _get_kwargs(
    folder_id: str,
    member_id: str,
    *,
    body: MemberIn | MemberIn | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    if not isinstance(if_unmodified_since, Unset):
        headers["If-Unmodified-Since"] = if_unmodified_since

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/folders/{folder_id}/members/{member_id}".format(
            folder_id=quote(str(folder_id), safe=""),
            member_id=quote(str(member_id), safe=""),
        ),
    }

    if isinstance(body, MemberIn):
        if not isinstance(body, Unset):
            _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.content.folder.member+json"
    if isinstance(body, MemberIn):
        if not isinstance(body, Unset):
            _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | Member | None:
    if response.status_code == 200:
        response_200 = Member.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ErrorResponse, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(ErrorResponse, response)

        return response_404

    if response.status_code == 409:
        response_409 = errors.parse_error_model(ErrorResponse, response)

        return response_409

    if response.status_code == 412:
        response_412 = errors.parse_error_model(ErrorResponse, response)

        return response_412

    if response.status_code == 422:
        response_422 = errors.parse_error_model(ErrorResponse, response)

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ErrorResponse | Member]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    folder_id: str,
    member_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
) -> Response[ErrorResponse | Member]:
    """Make a partial update to a folder member

     Updates the provided fields of a member. The client can provide a sparsely populated object, and
    only the non-null fields contribute to the updates. So, a body like { "name": "NewMemberName" }
    causes the member to have its name changed, but no other field is affected. The full resulting
    object is returned in the response.

    Args:
        folder_id (str):
        member_id (str):
        if_match (str | Unset):
        if_unmodified_since (str | Unset):
        body (MemberIn | Unset): The schema for creating a new folder member.
        body (MemberIn | Unset): The schema for creating a new folder member.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | Member]
    """

    kwargs = _get_kwargs(
        folder_id=folder_id,
        member_id=member_id,
        body=body,
        if_match=if_match,
        if_unmodified_since=if_unmodified_since,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    folder_id: str,
    member_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
) -> ErrorResponse | Member | None:
    """Make a partial update to a folder member

     Updates the provided fields of a member. The client can provide a sparsely populated object, and
    only the non-null fields contribute to the updates. So, a body like { "name": "NewMemberName" }
    causes the member to have its name changed, but no other field is affected. The full resulting
    object is returned in the response.

    Args:
        folder_id (str):
        member_id (str):
        if_match (str | Unset):
        if_unmodified_since (str | Unset):
        body (MemberIn | Unset): The schema for creating a new folder member.
        body (MemberIn | Unset): The schema for creating a new folder member.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | Member
    """

    return sync_detailed(
        folder_id=folder_id,
        member_id=member_id,
        client=client,
        body=body,
        if_match=if_match,
        if_unmodified_since=if_unmodified_since,
    ).parsed


async def asyncio_detailed(
    folder_id: str,
    member_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
) -> Response[ErrorResponse | Member]:
    """Make a partial update to a folder member

     Updates the provided fields of a member. The client can provide a sparsely populated object, and
    only the non-null fields contribute to the updates. So, a body like { "name": "NewMemberName" }
    causes the member to have its name changed, but no other field is affected. The full resulting
    object is returned in the response.

    Args:
        folder_id (str):
        member_id (str):
        if_match (str | Unset):
        if_unmodified_since (str | Unset):
        body (MemberIn | Unset): The schema for creating a new folder member.
        body (MemberIn | Unset): The schema for creating a new folder member.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | Member]
    """

    kwargs = _get_kwargs(
        folder_id=folder_id,
        member_id=member_id,
        body=body,
        if_match=if_match,
        if_unmodified_since=if_unmodified_since,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    folder_id: str,
    member_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
) -> ErrorResponse | Member | None:
    """Make a partial update to a folder member

     Updates the provided fields of a member. The client can provide a sparsely populated object, and
    only the non-null fields contribute to the updates. So, a body like { "name": "NewMemberName" }
    causes the member to have its name changed, but no other field is affected. The full resulting
    object is returned in the response.

    Args:
        folder_id (str):
        member_id (str):
        if_match (str | Unset):
        if_unmodified_since (str | Unset):
        body (MemberIn | Unset): The schema for creating a new folder member.
        body (MemberIn | Unset): The schema for creating a new folder member.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | Member
    """

    return (
        await asyncio_detailed(
            folder_id=folder_id,
            member_id=member_id,
            client=client,
            body=body,
            if_match=if_match,
            if_unmodified_since=if_unmodified_since,
        )
    ).parsed

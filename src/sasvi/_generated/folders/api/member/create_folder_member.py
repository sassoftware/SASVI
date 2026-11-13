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
    *,
    body: MemberIn | MemberIn | Unset = UNSET,
    abort_on_metadata_failure: bool | Unset = UNSET,
    force_move: bool | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["abortOnMetadataFailure"] = abort_on_metadata_failure

    params["forceMove"] = force_move

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/folders/{folder_id}/members".format(
            folder_id=quote(str(folder_id), safe=""),
        ),
        "params": params,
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

    if response.status_code == 201:
        response_201 = Member.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ErrorResponse, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(ErrorResponse, response)

        return response_404

    if response.status_code == 409:
        response_409 = errors.parse_error_model(ErrorResponse, response)

        return response_409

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
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    abort_on_metadata_failure: bool | Unset = UNSET,
    force_move: bool | Unset = UNSET,
) -> Response[ErrorResponse | Member]:
    """Add a member to a folder

     Adds a new member to the folder. If the member type is 'child' and the object referenced is already
    a member of any folder (including the specified parent), this operation fails with a 409 status
    (conflict). If the object being added is a folder, this method checks that the name is unique (among
    other members that are of the same type). If a name collision occurs, a 409 status is returned.
    For SAS managed objects, certain member attributes stored in the folder (such as name and
    description) are synchronized with the attributes of the object identified by the member's URI,
    provided that the URI is accessible. As a result, the name stored for the member will be the name of
    the object at the URI, regardless of the name value supplied in the request body. Name uniqueness
    checks are based on the synchronized name, not the name in the request. If the URI is not accessible
    or does not reference a SAS managed object, the name and other attributes from the request body are
    used as provided.

    Args:
        folder_id (str):
        abort_on_metadata_failure (bool | Unset):
        force_move (bool | Unset):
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
        body=body,
        abort_on_metadata_failure=abort_on_metadata_failure,
        force_move=force_move,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    folder_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    abort_on_metadata_failure: bool | Unset = UNSET,
    force_move: bool | Unset = UNSET,
) -> ErrorResponse | Member | None:
    """Add a member to a folder

     Adds a new member to the folder. If the member type is 'child' and the object referenced is already
    a member of any folder (including the specified parent), this operation fails with a 409 status
    (conflict). If the object being added is a folder, this method checks that the name is unique (among
    other members that are of the same type). If a name collision occurs, a 409 status is returned.
    For SAS managed objects, certain member attributes stored in the folder (such as name and
    description) are synchronized with the attributes of the object identified by the member's URI,
    provided that the URI is accessible. As a result, the name stored for the member will be the name of
    the object at the URI, regardless of the name value supplied in the request body. Name uniqueness
    checks are based on the synchronized name, not the name in the request. If the URI is not accessible
    or does not reference a SAS managed object, the name and other attributes from the request body are
    used as provided.

    Args:
        folder_id (str):
        abort_on_metadata_failure (bool | Unset):
        force_move (bool | Unset):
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
        client=client,
        body=body,
        abort_on_metadata_failure=abort_on_metadata_failure,
        force_move=force_move,
    ).parsed


async def asyncio_detailed(
    folder_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    abort_on_metadata_failure: bool | Unset = UNSET,
    force_move: bool | Unset = UNSET,
) -> Response[ErrorResponse | Member]:
    """Add a member to a folder

     Adds a new member to the folder. If the member type is 'child' and the object referenced is already
    a member of any folder (including the specified parent), this operation fails with a 409 status
    (conflict). If the object being added is a folder, this method checks that the name is unique (among
    other members that are of the same type). If a name collision occurs, a 409 status is returned.
    For SAS managed objects, certain member attributes stored in the folder (such as name and
    description) are synchronized with the attributes of the object identified by the member's URI,
    provided that the URI is accessible. As a result, the name stored for the member will be the name of
    the object at the URI, regardless of the name value supplied in the request body. Name uniqueness
    checks are based on the synchronized name, not the name in the request. If the URI is not accessible
    or does not reference a SAS managed object, the name and other attributes from the request body are
    used as provided.

    Args:
        folder_id (str):
        abort_on_metadata_failure (bool | Unset):
        force_move (bool | Unset):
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
        body=body,
        abort_on_metadata_failure=abort_on_metadata_failure,
        force_move=force_move,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    folder_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    abort_on_metadata_failure: bool | Unset = UNSET,
    force_move: bool | Unset = UNSET,
) -> ErrorResponse | Member | None:
    """Add a member to a folder

     Adds a new member to the folder. If the member type is 'child' and the object referenced is already
    a member of any folder (including the specified parent), this operation fails with a 409 status
    (conflict). If the object being added is a folder, this method checks that the name is unique (among
    other members that are of the same type). If a name collision occurs, a 409 status is returned.
    For SAS managed objects, certain member attributes stored in the folder (such as name and
    description) are synchronized with the attributes of the object identified by the member's URI,
    provided that the URI is accessible. As a result, the name stored for the member will be the name of
    the object at the URI, regardless of the name value supplied in the request body. Name uniqueness
    checks are based on the synchronized name, not the name in the request. If the URI is not accessible
    or does not reference a SAS managed object, the name and other attributes from the request body are
    used as provided.

    Args:
        folder_id (str):
        abort_on_metadata_failure (bool | Unset):
        force_move (bool | Unset):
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
            client=client,
            body=body,
            abort_on_metadata_failure=abort_on_metadata_failure,
            force_move=force_move,
        )
    ).parsed

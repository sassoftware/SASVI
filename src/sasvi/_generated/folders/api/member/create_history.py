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
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["abortOnMetadataFailure"] = abort_on_metadata_failure

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/folders/{folder_id}/histories".format(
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
) -> Response[ErrorResponse | Member]:
    """Update the modification date for a history member

     Updates the modification date for a history member. If the object URI exists as a reference in the
    history folder, the information including the added field is updated. If it does not exist, a new
    member is added, and an eviction is performed if the folder is already at the maximum members
    threshold.

    Args:
        folder_id (str):
        abort_on_metadata_failure (bool | Unset):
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
) -> ErrorResponse | Member | None:
    """Update the modification date for a history member

     Updates the modification date for a history member. If the object URI exists as a reference in the
    history folder, the information including the added field is updated. If it does not exist, a new
    member is added, and an eviction is performed if the folder is already at the maximum members
    threshold.

    Args:
        folder_id (str):
        abort_on_metadata_failure (bool | Unset):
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
    ).parsed


async def asyncio_detailed(
    folder_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    abort_on_metadata_failure: bool | Unset = UNSET,
) -> Response[ErrorResponse | Member]:
    """Update the modification date for a history member

     Updates the modification date for a history member. If the object URI exists as a reference in the
    history folder, the information including the added field is updated. If it does not exist, a new
    member is added, and an eviction is performed if the folder is already at the maximum members
    threshold.

    Args:
        folder_id (str):
        abort_on_metadata_failure (bool | Unset):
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
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    folder_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberIn | MemberIn | Unset = UNSET,
    abort_on_metadata_failure: bool | Unset = UNSET,
) -> ErrorResponse | Member | None:
    """Update the modification date for a history member

     Updates the modification date for a history member. If the object URI exists as a reference in the
    history folder, the information including the added field is updated. If it does not exist, a new
    member is added, and an eviction is performed if the folder is already at the maximum members
    threshold.

    Args:
        folder_id (str):
        abort_on_metadata_failure (bool | Unset):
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
        )
    ).parsed

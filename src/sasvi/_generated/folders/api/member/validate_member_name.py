# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.validation import Validation
from ...types import UNSET, Response, Unset


def _get_kwargs(
    folder_id: str,
    member_id: str,
    *,
    value: str,
    type_: str,
    type_def_name: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["value"] = value

    params["type"] = type_

    params["typeDefName"] = type_def_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/commons/validations/folders/{folder_id}/members/{member_id}/name".format(
            folder_id=quote(str(folder_id), safe=""),
            member_id=quote(str(member_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | ErrorResponse | Validation | None:
    if response.status_code == 200:
        response_200 = Validation.from_dict(response.json())

        return response_200

    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ErrorResponse, response)

        return response_400

    if response.status_code == 409:
        response_409 = errors.parse_error_model(ErrorResponse, response)

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | ErrorResponse | Validation]:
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
    value: str,
    type_: str,
    type_def_name: str | Unset = UNSET,
) -> Response[Any | ErrorResponse | Validation]:
    """Validate that a member can be named or renamed to the given value without creating a conflict

     This endpoint can be used by a client to test whether creating or renaming a member would create a
    naming conflict before actually attempting the operation. When creating a new member, a memberId of
    @new indicates that the attempted operation would create a new member, where a folderId of @root is
    a placeholder representing the root level of the folder hierarchy. For example,<br> PUT
    /commons/validations/folders/@root/members/@new/name?value=TestFolder1&type=folder<br> would check
    if one could successfully create a root folder named TestFolder1 and respond appropriately.<br> PUT
    /commons/validations/folders/@myFolder/members/@new/name?value=TestReport1&type=report<br> would
    check whether a new member named TestReport1 of type report could be added to the user's My Folder.

    Args:
        folder_id (str):
        member_id (str):
        value (str):
        type_ (str):
        type_def_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ErrorResponse | Validation]
    """

    kwargs = _get_kwargs(
        folder_id=folder_id,
        member_id=member_id,
        value=value,
        type_=type_,
        type_def_name=type_def_name,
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
    value: str,
    type_: str,
    type_def_name: str | Unset = UNSET,
) -> Any | ErrorResponse | Validation | None:
    """Validate that a member can be named or renamed to the given value without creating a conflict

     This endpoint can be used by a client to test whether creating or renaming a member would create a
    naming conflict before actually attempting the operation. When creating a new member, a memberId of
    @new indicates that the attempted operation would create a new member, where a folderId of @root is
    a placeholder representing the root level of the folder hierarchy. For example,<br> PUT
    /commons/validations/folders/@root/members/@new/name?value=TestFolder1&type=folder<br> would check
    if one could successfully create a root folder named TestFolder1 and respond appropriately.<br> PUT
    /commons/validations/folders/@myFolder/members/@new/name?value=TestReport1&type=report<br> would
    check whether a new member named TestReport1 of type report could be added to the user's My Folder.

    Args:
        folder_id (str):
        member_id (str):
        value (str):
        type_ (str):
        type_def_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ErrorResponse | Validation
    """

    return sync_detailed(
        folder_id=folder_id,
        member_id=member_id,
        client=client,
        value=value,
        type_=type_,
        type_def_name=type_def_name,
    ).parsed


async def asyncio_detailed(
    folder_id: str,
    member_id: str,
    *,
    client: AuthenticatedClient | Client,
    value: str,
    type_: str,
    type_def_name: str | Unset = UNSET,
) -> Response[Any | ErrorResponse | Validation]:
    """Validate that a member can be named or renamed to the given value without creating a conflict

     This endpoint can be used by a client to test whether creating or renaming a member would create a
    naming conflict before actually attempting the operation. When creating a new member, a memberId of
    @new indicates that the attempted operation would create a new member, where a folderId of @root is
    a placeholder representing the root level of the folder hierarchy. For example,<br> PUT
    /commons/validations/folders/@root/members/@new/name?value=TestFolder1&type=folder<br> would check
    if one could successfully create a root folder named TestFolder1 and respond appropriately.<br> PUT
    /commons/validations/folders/@myFolder/members/@new/name?value=TestReport1&type=report<br> would
    check whether a new member named TestReport1 of type report could be added to the user's My Folder.

    Args:
        folder_id (str):
        member_id (str):
        value (str):
        type_ (str):
        type_def_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ErrorResponse | Validation]
    """

    kwargs = _get_kwargs(
        folder_id=folder_id,
        member_id=member_id,
        value=value,
        type_=type_,
        type_def_name=type_def_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    folder_id: str,
    member_id: str,
    *,
    client: AuthenticatedClient | Client,
    value: str,
    type_: str,
    type_def_name: str | Unset = UNSET,
) -> Any | ErrorResponse | Validation | None:
    """Validate that a member can be named or renamed to the given value without creating a conflict

     This endpoint can be used by a client to test whether creating or renaming a member would create a
    naming conflict before actually attempting the operation. When creating a new member, a memberId of
    @new indicates that the attempted operation would create a new member, where a folderId of @root is
    a placeholder representing the root level of the folder hierarchy. For example,<br> PUT
    /commons/validations/folders/@root/members/@new/name?value=TestFolder1&type=folder<br> would check
    if one could successfully create a root folder named TestFolder1 and respond appropriately.<br> PUT
    /commons/validations/folders/@myFolder/members/@new/name?value=TestReport1&type=report<br> would
    check whether a new member named TestReport1 of type report could be added to the user's My Folder.

    Args:
        folder_id (str):
        member_id (str):
        value (str):
        type_ (str):
        type_def_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ErrorResponse | Validation
    """

    return (
        await asyncio_detailed(
            folder_id=folder_id,
            member_id=member_id,
            client=client,
            value=value,
            type_=type_,
            type_def_name=type_def_name,
        )
    ).parsed

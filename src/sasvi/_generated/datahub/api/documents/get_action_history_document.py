# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.action import Action
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    object_type_name: str,
    document_id: str,
    action_id: str,
    *,
    table_limit: int | Unset = 10,
    action_type: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["tableLimit"] = table_limit

    params["actionType"] = action_type

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{object_type_name}/{document_id}/actions/{action_id}".format(
            object_type_name=quote(str(object_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
            action_id=quote(str(action_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Action | SasError | None:
    if response.status_code == 200:
        response_200 = Action.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Action | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    object_type_name: str,
    document_id: str,
    action_id: str,
    *,
    client: AuthenticatedClient | Client,
    table_limit: int | Unset = 10,
    action_type: str | Unset = UNSET,
) -> Response[Action | SasError]:
    """Get an action for a document

     Retrieves the full representation of an action from a document's action history. A link to this
    representation is returned in the links property of an action summary.

    Args:
        object_type_name (str):
        document_id (str):
        action_id (str):
        table_limit (int | Unset):  Default: 10.
        action_type (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Action | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        action_id=action_id,
        table_limit=table_limit,
        action_type=action_type,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    object_type_name: str,
    document_id: str,
    action_id: str,
    *,
    client: AuthenticatedClient | Client,
    table_limit: int | Unset = 10,
    action_type: str | Unset = UNSET,
) -> Action | SasError | None:
    """Get an action for a document

     Retrieves the full representation of an action from a document's action history. A link to this
    representation is returned in the links property of an action summary.

    Args:
        object_type_name (str):
        document_id (str):
        action_id (str):
        table_limit (int | Unset):  Default: 10.
        action_type (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Action | SasError
    """

    return sync_detailed(
        object_type_name=object_type_name,
        document_id=document_id,
        action_id=action_id,
        client=client,
        table_limit=table_limit,
        action_type=action_type,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    document_id: str,
    action_id: str,
    *,
    client: AuthenticatedClient | Client,
    table_limit: int | Unset = 10,
    action_type: str | Unset = UNSET,
) -> Response[Action | SasError]:
    """Get an action for a document

     Retrieves the full representation of an action from a document's action history. A link to this
    representation is returned in the links property of an action summary.

    Args:
        object_type_name (str):
        document_id (str):
        action_id (str):
        table_limit (int | Unset):  Default: 10.
        action_type (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Action | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        action_id=action_id,
        table_limit=table_limit,
        action_type=action_type,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    document_id: str,
    action_id: str,
    *,
    client: AuthenticatedClient | Client,
    table_limit: int | Unset = 10,
    action_type: str | Unset = UNSET,
) -> Action | SasError | None:
    """Get an action for a document

     Retrieves the full representation of an action from a document's action history. A link to this
    representation is returned in the links property of an action summary.

    Args:
        object_type_name (str):
        document_id (str):
        action_id (str):
        table_limit (int | Unset):  Default: 10.
        action_type (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Action | SasError
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            document_id=document_id,
            action_id=action_id,
            client=client,
            table_limit=table_limit,
            action_type=action_type,
        )
    ).parsed

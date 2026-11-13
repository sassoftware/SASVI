# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.comment import Comment
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    object_type_name: str,
    object_id: str,
    *,
    body: Comment | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/documents/{object_type_name}/{object_id}/comments".format(
            object_type_name=quote(str(object_type_name), safe=""),
            object_id=quote(str(object_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | SasError | None:
    if response.status_code == 201:
        response_201 = cast(Any, None)
        return response_201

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
) -> Response[Any | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    object_type_name: str,
    object_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: Comment | Unset = UNSET,
) -> Response[Any | SasError]:
    """Create a new comment

     Creates a new comment for the specified object type and object ID.

    Args:
        object_type_name (str):
        object_id (str):
        body (Comment | Unset): Additional text on an internal document.
            During an Update operation, all properties of a comment are read-only except the category.
            This is for security and audit purposes to keep historical data accurate.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    object_type_name: str,
    object_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: Comment | Unset = UNSET,
) -> Any | SasError | None:
    """Create a new comment

     Creates a new comment for the specified object type and object ID.

    Args:
        object_type_name (str):
        object_id (str):
        body (Comment | Unset): Additional text on an internal document.
            During an Update operation, all properties of a comment are read-only except the category.
            This is for security and audit purposes to keep historical data accurate.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return sync_detailed(
        object_type_name=object_type_name,
        object_id=object_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    object_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: Comment | Unset = UNSET,
) -> Response[Any | SasError]:
    """Create a new comment

     Creates a new comment for the specified object type and object ID.

    Args:
        object_type_name (str):
        object_id (str):
        body (Comment | Unset): Additional text on an internal document.
            During an Update operation, all properties of a comment are read-only except the category.
            This is for security and audit purposes to keep historical data accurate.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    object_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: Comment | Unset = UNSET,
) -> Any | SasError | None:
    """Create a new comment

     Creates a new comment for the specified object type and object ID.

    Args:
        object_type_name (str):
        object_id (str):
        body (Comment | Unset): Additional text on an internal document.
            During an Update operation, all properties of a comment are read-only except the category.
            This is for security and audit purposes to keep historical data accurate.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            object_id=object_id,
            client=client,
            body=body,
        )
    ).parsed

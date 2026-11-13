# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.file_resource_collection import FileResourceCollection
from ...models.selection import Selection
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: Selection | Selection | Unset = UNSET,
    accept_item: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept-Item"] = accept_item

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/files#fetchIndexableRepresentationCollection",
    }

    if isinstance(body, Selection):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.selection+json"
    if isinstance(body, Selection):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | FileResourceCollection | None:
    if response.status_code == 200:
        response_200 = FileResourceCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | FileResourceCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Selection | Selection | Unset = UNSET,
    accept_item: str,
) -> Response[Any | FileResourceCollection]:
    """Get indexable representations for parentUris

     Retrieves indexable representations of files that are associated with multiple parentUri
    specifications. Request the parentUri values in the body. The returned collection is grouped by
    parentUri.

    Args:
        accept_item (str):
        body (Selection): Multiple parentUri values that are specified as an array of string
            values.
        body (Selection): Multiple parentUri values that are specified as an array of string
            values.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | FileResourceCollection]
    """

    kwargs = _get_kwargs(
        body=body,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: Selection | Selection | Unset = UNSET,
    accept_item: str,
) -> Any | FileResourceCollection | None:
    """Get indexable representations for parentUris

     Retrieves indexable representations of files that are associated with multiple parentUri
    specifications. Request the parentUri values in the body. The returned collection is grouped by
    parentUri.

    Args:
        accept_item (str):
        body (Selection): Multiple parentUri values that are specified as an array of string
            values.
        body (Selection): Multiple parentUri values that are specified as an array of string
            values.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | FileResourceCollection
    """

    return sync_detailed(
        client=client,
        body=body,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Selection | Selection | Unset = UNSET,
    accept_item: str,
) -> Response[Any | FileResourceCollection]:
    """Get indexable representations for parentUris

     Retrieves indexable representations of files that are associated with multiple parentUri
    specifications. Request the parentUri values in the body. The returned collection is grouped by
    parentUri.

    Args:
        accept_item (str):
        body (Selection): Multiple parentUri values that are specified as an array of string
            values.
        body (Selection): Multiple parentUri values that are specified as an array of string
            values.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | FileResourceCollection]
    """

    kwargs = _get_kwargs(
        body=body,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: Selection | Selection | Unset = UNSET,
    accept_item: str,
) -> Any | FileResourceCollection | None:
    """Get indexable representations for parentUris

     Retrieves indexable representations of files that are associated with multiple parentUri
    specifications. Request the parentUri values in the body. The returned collection is grouped by
    parentUri.

    Args:
        accept_item (str):
        body (Selection): Multiple parentUri values that are specified as an array of string
            values.
        body (Selection): Multiple parentUri values that are specified as an array of string
            values.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | FileResourceCollection
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            accept_item=accept_item,
        )
    ).parsed

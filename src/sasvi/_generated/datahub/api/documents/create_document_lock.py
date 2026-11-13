# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: Any | Unset = UNSET,
    type_: str,
    id: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["type"] = type_

    params["id"] = id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/locks/documents",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | SasError | None:
    if response.status_code == 201:
        if not response.content or not response.content.strip():
            return None
        response_201 = response.json()
        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if response.status_code == 409:
        response_409 = errors.parse_error_model(SasError, response)

        return response_409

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
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
    type_: str,
    id: str,
) -> Response[Any | SasError]:
    """Lock a document for editing and deletion

     Places a lock on a document prior to modifying or deleting the document. If another user has a lock
    on the object, the request fails. Be sure to delete the lock after editing the document.  A document
    lock times out after two hours or when the session ends; whichever occurs first.

    Args:
        type_ (str):
        id (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        type_=type_,
        id=id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
    type_: str,
    id: str,
) -> Any | SasError | None:
    """Lock a document for editing and deletion

     Places a lock on a document prior to modifying or deleting the document. If another user has a lock
    on the object, the request fails. Be sure to delete the lock after editing the document.  A document
    lock times out after two hours or when the session ends; whichever occurs first.

    Args:
        type_ (str):
        id (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return sync_detailed(
        client=client,
        body=body,
        type_=type_,
        id=id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
    type_: str,
    id: str,
) -> Response[Any | SasError]:
    """Lock a document for editing and deletion

     Places a lock on a document prior to modifying or deleting the document. If another user has a lock
    on the object, the request fails. Be sure to delete the lock after editing the document.  A document
    lock times out after two hours or when the session ends; whichever occurs first.

    Args:
        type_ (str):
        id (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        type_=type_,
        id=id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
    type_: str,
    id: str,
) -> Any | SasError | None:
    """Lock a document for editing and deletion

     Places a lock on a document prior to modifying or deleting the document. If another user has a lock
    on the object, the request fails. Be sure to delete the lock after editing the document.  A document
    lock times out after two hours or when the session ends; whichever occurs first.

    Args:
        type_ (str):
        id (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            type_=type_,
            id=id,
        )
    ).parsed

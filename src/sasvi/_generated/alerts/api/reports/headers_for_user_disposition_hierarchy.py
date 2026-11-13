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
from ...models.headers_for_user_disposition_hierarchy_accept_item import (
    HeadersForUserDispositionHierarchyAcceptItem,
)
from ...models.response_entity import ResponseEntity
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    user_id: str,
    *,
    begin: str,
    end: str,
    accept_item: HeadersForUserDispositionHierarchyAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["begin"] = begin

    params["end"] = end

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/reports/dispositionHierarchy/users/{user_id}".format(
            user_id=quote(str(user_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | ResponseEntity | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = ResponseEntity.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ValidationFailure, response)

        return response_400

    if response.status_code == 403:
        response_403 = errors.parse_error_model(Error2, response)

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    begin: str,
    end: str,
    accept_item: HeadersForUserDispositionHierarchyAcceptItem | Unset = UNSET,
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    """Retrieve the user disposition hierarchy

     Retrieves the headers for the user disposition hierarchy for the given user.

    Args:
        user_id (str):
        begin (str):
        end (str):
        accept_item (HeadersForUserDispositionHierarchyAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        begin=begin,
        end=end,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    begin: str,
    end: str,
    accept_item: HeadersForUserDispositionHierarchyAcceptItem | Unset = UNSET,
) -> Error2 | ResponseEntity | ValidationFailure | None:
    """Retrieve the user disposition hierarchy

     Retrieves the headers for the user disposition hierarchy for the given user.

    Args:
        user_id (str):
        begin (str):
        end (str):
        accept_item (HeadersForUserDispositionHierarchyAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ResponseEntity | ValidationFailure
    """

    return sync_detailed(
        user_id=user_id,
        client=client,
        begin=begin,
        end=end,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    begin: str,
    end: str,
    accept_item: HeadersForUserDispositionHierarchyAcceptItem | Unset = UNSET,
) -> Response[Error2 | ResponseEntity | ValidationFailure]:
    """Retrieve the user disposition hierarchy

     Retrieves the headers for the user disposition hierarchy for the given user.

    Args:
        user_id (str):
        begin (str):
        end (str):
        accept_item (HeadersForUserDispositionHierarchyAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | ResponseEntity | ValidationFailure]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        begin=begin,
        end=end,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    begin: str,
    end: str,
    accept_item: HeadersForUserDispositionHierarchyAcceptItem | Unset = UNSET,
) -> Error2 | ResponseEntity | ValidationFailure | None:
    """Retrieve the user disposition hierarchy

     Retrieves the headers for the user disposition hierarchy for the given user.

    Args:
        user_id (str):
        begin (str):
        end (str):
        accept_item (HeadersForUserDispositionHierarchyAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | ResponseEntity | ValidationFailure
    """

    return (
        await asyncio_detailed(
            user_id=user_id,
            client=client,
            begin=begin,
            end=end,
            accept_item=accept_item,
        )
    ).parsed

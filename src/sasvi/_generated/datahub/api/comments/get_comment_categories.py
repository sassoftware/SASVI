# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.comment_category_summary import CommentCategorySummary
from ...models.sas_error import SasError
from ...types import Response


def _get_kwargs(
    object_type_name: str,
    object_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{object_type_name}/{object_id}/comments/categories".format(
            object_type_name=quote(str(object_type_name), safe=""),
            object_id=quote(str(object_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> SasError | list[CommentCategorySummary] | None:
    if response.status_code == 200:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = CommentCategorySummary.from_dict(response_200_item_data)

            response_200.append(response_200_item)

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
) -> Response[SasError | list[CommentCategorySummary]]:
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
) -> Response[SasError | list[CommentCategorySummary]]:
    """Get a collection of comment category summaries

     Retrieves a collection of comment category summaries by object type and ID.

    Args:
        object_type_name (str):
        object_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | list[CommentCategorySummary]]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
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
) -> SasError | list[CommentCategorySummary] | None:
    """Get a collection of comment category summaries

     Retrieves a collection of comment category summaries by object type and ID.

    Args:
        object_type_name (str):
        object_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | list[CommentCategorySummary]
    """

    return sync_detailed(
        object_type_name=object_type_name,
        object_id=object_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    object_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[SasError | list[CommentCategorySummary]]:
    """Get a collection of comment category summaries

     Retrieves a collection of comment category summaries by object type and ID.

    Args:
        object_type_name (str):
        object_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | list[CommentCategorySummary]]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        object_id=object_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    object_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> SasError | list[CommentCategorySummary] | None:
    """Get a collection of comment category summaries

     Retrieves a collection of comment category summaries by object type and ID.

    Args:
        object_type_name (str):
        object_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | list[CommentCategorySummary]
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            object_id=object_id,
            client=client,
        )
    ).parsed

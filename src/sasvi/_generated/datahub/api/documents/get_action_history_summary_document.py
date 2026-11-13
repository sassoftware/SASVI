# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_action_history_summary_document_response_200 import (
    GetActionHistorySummaryDocumentResponse200,
)
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    object_type_name: str,
    document_id: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "createdAt:descending",
    action_type: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = accept_item

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["actionType"] = action_type

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{object_type_name}/{document_id}/actions".format(
            object_type_name=quote(str(object_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> GetActionHistorySummaryDocumentResponse200 | SasError | None:
    if response.status_code == 200:
        response_200 = GetActionHistorySummaryDocumentResponse200.from_dict(response.json())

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
) -> Response[GetActionHistorySummaryDocumentResponse200 | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    object_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "createdAt:descending",
    action_type: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> Response[GetActionHistorySummaryDocumentResponse200 | SasError]:
    """Get summary of action history for a document

     Retrieves a summary of action history for a document. Action history summaries contain a link to
    fetch the full representation.
    The 'Accept-Item' request header can be used to fetch the available action types for this document.
    If the 'Accept-Item' header is set to "application/vnd.sas.investigate.action.type", this endpoint
    returns a collection of action types. This collection represents all of the action types that exist
    historically for the specified document, providing an exhaustive list of all possible filter
    options.

    Args:
        object_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'createdAt:descending'.
        action_type (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetActionHistorySummaryDocumentResponse200 | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        action_type=action_type,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    object_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "createdAt:descending",
    action_type: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> GetActionHistorySummaryDocumentResponse200 | SasError | None:
    """Get summary of action history for a document

     Retrieves a summary of action history for a document. Action history summaries contain a link to
    fetch the full representation.
    The 'Accept-Item' request header can be used to fetch the available action types for this document.
    If the 'Accept-Item' header is set to "application/vnd.sas.investigate.action.type", this endpoint
    returns a collection of action types. This collection represents all of the action types that exist
    historically for the specified document, providing an exhaustive list of all possible filter
    options.

    Args:
        object_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'createdAt:descending'.
        action_type (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetActionHistorySummaryDocumentResponse200 | SasError
    """

    return sync_detailed(
        object_type_name=object_type_name,
        document_id=document_id,
        client=client,
        start=start,
        limit=limit,
        sort_by=sort_by,
        action_type=action_type,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "createdAt:descending",
    action_type: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> Response[GetActionHistorySummaryDocumentResponse200 | SasError]:
    """Get summary of action history for a document

     Retrieves a summary of action history for a document. Action history summaries contain a link to
    fetch the full representation.
    The 'Accept-Item' request header can be used to fetch the available action types for this document.
    If the 'Accept-Item' header is set to "application/vnd.sas.investigate.action.type", this endpoint
    returns a collection of action types. This collection represents all of the action types that exist
    historically for the specified document, providing an exhaustive list of all possible filter
    options.

    Args:
        object_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'createdAt:descending'.
        action_type (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetActionHistorySummaryDocumentResponse200 | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        action_type=action_type,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "createdAt:descending",
    action_type: str | Unset = UNSET,
    accept_item: str | Unset = UNSET,
) -> GetActionHistorySummaryDocumentResponse200 | SasError | None:
    """Get summary of action history for a document

     Retrieves a summary of action history for a document. Action history summaries contain a link to
    fetch the full representation.
    The 'Accept-Item' request header can be used to fetch the available action types for this document.
    If the 'Accept-Item' header is set to "application/vnd.sas.investigate.action.type", this endpoint
    returns a collection of action types. This collection represents all of the action types that exist
    historically for the specified document, providing an exhaustive list of all possible filter
    options.

    Args:
        object_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'createdAt:descending'.
        action_type (str | Unset):
        accept_item (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetActionHistorySummaryDocumentResponse200 | SasError
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            document_id=document_id,
            client=client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            action_type=action_type,
            accept_item=accept_item,
        )
    ).parsed

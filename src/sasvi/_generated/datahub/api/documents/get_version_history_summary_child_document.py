# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.child_version_summary_collection import ChildVersionSummaryCollection
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    object_type_name: str,
    document_id: str,
    version: str,
    child_doc_type: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    sort_by: str | Unset = "{child document's createdAt field name}:descending",
    include_display_label: bool | Unset = False,
    operation: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["includeDisplayLabel"] = include_display_label

    params["operation"] = operation

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{object_type_name}/{document_id}/versions/{version}/children/{child_doc_type}".format(
            object_type_name=quote(str(object_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
            version=quote(str(version), safe=""),
            child_doc_type=quote(str(child_doc_type), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ChildVersionSummaryCollection | SasError | None:
    if response.status_code == 200:
        response_200 = ChildVersionSummaryCollection.from_dict(response.json())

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
) -> Response[ChildVersionSummaryCollection | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    object_type_name: str,
    document_id: str,
    version: str,
    child_doc_type: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    sort_by: str | Unset = "{child document's createdAt field name}:descending",
    include_display_label: bool | Unset = False,
    operation: str | Unset = UNSET,
) -> Response[ChildVersionSummaryCollection | SasError]:
    """Get a summary of version history for a child document

     Retrieves a summary of version history for a child document. Child version summaries contain a link
    to fetch the full child version representation.

    Args:
        object_type_name (str):
        document_id (str):
        version (str):
        child_doc_type (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        sort_by (str | Unset):  Default: "{child document's createdAt field name}:descending".
        include_display_label (bool | Unset):  Default: False.
        operation (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChildVersionSummaryCollection | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        version=version,
        child_doc_type=child_doc_type,
        start=start,
        limit=limit,
        sort_by=sort_by,
        include_display_label=include_display_label,
        operation=operation,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    object_type_name: str,
    document_id: str,
    version: str,
    child_doc_type: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    sort_by: str | Unset = "{child document's createdAt field name}:descending",
    include_display_label: bool | Unset = False,
    operation: str | Unset = UNSET,
) -> ChildVersionSummaryCollection | SasError | None:
    """Get a summary of version history for a child document

     Retrieves a summary of version history for a child document. Child version summaries contain a link
    to fetch the full child version representation.

    Args:
        object_type_name (str):
        document_id (str):
        version (str):
        child_doc_type (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        sort_by (str | Unset):  Default: "{child document's createdAt field name}:descending".
        include_display_label (bool | Unset):  Default: False.
        operation (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChildVersionSummaryCollection | SasError
    """

    return sync_detailed(
        object_type_name=object_type_name,
        document_id=document_id,
        version=version,
        child_doc_type=child_doc_type,
        client=client,
        start=start,
        limit=limit,
        sort_by=sort_by,
        include_display_label=include_display_label,
        operation=operation,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    document_id: str,
    version: str,
    child_doc_type: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    sort_by: str | Unset = "{child document's createdAt field name}:descending",
    include_display_label: bool | Unset = False,
    operation: str | Unset = UNSET,
) -> Response[ChildVersionSummaryCollection | SasError]:
    """Get a summary of version history for a child document

     Retrieves a summary of version history for a child document. Child version summaries contain a link
    to fetch the full child version representation.

    Args:
        object_type_name (str):
        document_id (str):
        version (str):
        child_doc_type (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        sort_by (str | Unset):  Default: "{child document's createdAt field name}:descending".
        include_display_label (bool | Unset):  Default: False.
        operation (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChildVersionSummaryCollection | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        version=version,
        child_doc_type=child_doc_type,
        start=start,
        limit=limit,
        sort_by=sort_by,
        include_display_label=include_display_label,
        operation=operation,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    document_id: str,
    version: str,
    child_doc_type: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    sort_by: str | Unset = "{child document's createdAt field name}:descending",
    include_display_label: bool | Unset = False,
    operation: str | Unset = UNSET,
) -> ChildVersionSummaryCollection | SasError | None:
    """Get a summary of version history for a child document

     Retrieves a summary of version history for a child document. Child version summaries contain a link
    to fetch the full child version representation.

    Args:
        object_type_name (str):
        document_id (str):
        version (str):
        child_doc_type (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        sort_by (str | Unset):  Default: "{child document's createdAt field name}:descending".
        include_display_label (bool | Unset):  Default: False.
        operation (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChildVersionSummaryCollection | SasError
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            document_id=document_id,
            version=version,
            child_doc_type=child_doc_type,
            client=client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            include_display_label=include_display_label,
            operation=operation,
        )
    ).parsed

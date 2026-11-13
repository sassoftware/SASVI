# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.sas_error import SasError
from ...models.version_summary_collection import VersionSummaryCollection
from ...types import UNSET, Response, Unset


def _get_kwargs(
    object_type_name: str,
    document_id: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    sort_by: str | Unset = "{field name of the document's version field}:descending",
    include_display_label: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["includeDisplayLabel"] = include_display_label

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{object_type_name}/{document_id}/versions".format(
            object_type_name=quote(str(object_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> SasError | VersionSummaryCollection | None:
    if response.status_code == 200:
        response_200 = VersionSummaryCollection.from_dict(response.json())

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
) -> Response[SasError | VersionSummaryCollection]:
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
    limit: int | Unset = 40,
    sort_by: str | Unset = "{field name of the document's version field}:descending",
    include_display_label: bool | Unset = False,
) -> Response[SasError | VersionSummaryCollection]:
    """Get summary of version history for a document

     Retrieves a summary of version history for a document. Version summaries contain a link to fetch the
    full version representation.

    Args:
        object_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        sort_by (str | Unset):  Default: "{field name of the document's version
            field}:descending".
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | VersionSummaryCollection]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        include_display_label=include_display_label,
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
    limit: int | Unset = 40,
    sort_by: str | Unset = "{field name of the document's version field}:descending",
    include_display_label: bool | Unset = False,
) -> SasError | VersionSummaryCollection | None:
    """Get summary of version history for a document

     Retrieves a summary of version history for a document. Version summaries contain a link to fetch the
    full version representation.

    Args:
        object_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        sort_by (str | Unset):  Default: "{field name of the document's version
            field}:descending".
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | VersionSummaryCollection
    """

    return sync_detailed(
        object_type_name=object_type_name,
        document_id=document_id,
        client=client,
        start=start,
        limit=limit,
        sort_by=sort_by,
        include_display_label=include_display_label,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    sort_by: str | Unset = "{field name of the document's version field}:descending",
    include_display_label: bool | Unset = False,
) -> Response[SasError | VersionSummaryCollection]:
    """Get summary of version history for a document

     Retrieves a summary of version history for a document. Version summaries contain a link to fetch the
    full version representation.

    Args:
        object_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        sort_by (str | Unset):  Default: "{field name of the document's version
            field}:descending".
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | VersionSummaryCollection]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        include_display_label=include_display_label,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    sort_by: str | Unset = "{field name of the document's version field}:descending",
    include_display_label: bool | Unset = False,
) -> SasError | VersionSummaryCollection | None:
    """Get summary of version history for a document

     Retrieves a summary of version history for a document. Version summaries contain a link to fetch the
    full version representation.

    Args:
        object_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        sort_by (str | Unset):  Default: "{field name of the document's version
            field}:descending".
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | VersionSummaryCollection
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            document_id=document_id,
            client=client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            include_display_label=include_display_label,
        )
    ).parsed

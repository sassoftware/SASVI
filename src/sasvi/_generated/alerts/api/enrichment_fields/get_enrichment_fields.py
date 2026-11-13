# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.enrichment_field_collection_rep import EnrichmentFieldCollectionRep
from ...models.get_enrichment_fields_accept_item import (
    GetEnrichmentFieldsAcceptItem,
)
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetEnrichmentFieldsAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["filter"] = filter_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/enrichmentFields",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> EnrichmentFieldCollectionRep | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = EnrichmentFieldCollectionRep.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ValidationFailure, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[EnrichmentFieldCollectionRep | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetEnrichmentFieldsAcceptItem | Unset = UNSET,
) -> Response[EnrichmentFieldCollectionRep | ValidationFailure]:
    """Get enrichment fields

     Returns enrichment fields using a standard filter.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        accept_item (GetEnrichmentFieldsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichmentFieldCollectionRep | ValidationFailure]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetEnrichmentFieldsAcceptItem | Unset = UNSET,
) -> EnrichmentFieldCollectionRep | ValidationFailure | None:
    """Get enrichment fields

     Returns enrichment fields using a standard filter.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        accept_item (GetEnrichmentFieldsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichmentFieldCollectionRep | ValidationFailure
    """

    return sync_detailed(
        client=client,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetEnrichmentFieldsAcceptItem | Unset = UNSET,
) -> Response[EnrichmentFieldCollectionRep | ValidationFailure]:
    """Get enrichment fields

     Returns enrichment fields using a standard filter.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        accept_item (GetEnrichmentFieldsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichmentFieldCollectionRep | ValidationFailure]
    """

    kwargs = _get_kwargs(
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "creationTimeStamp:descending",
    filter_: str | Unset = UNSET,
    accept_item: GetEnrichmentFieldsAcceptItem | Unset = UNSET,
) -> EnrichmentFieldCollectionRep | ValidationFailure | None:
    """Get enrichment fields

     Returns enrichment fields using a standard filter.

    Args:
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'creationTimeStamp:descending'.
        filter_ (str | Unset):
        accept_item (GetEnrichmentFieldsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichmentFieldCollectionRep | ValidationFailure
    """

    return (
        await asyncio_detailed(
            client=client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
            accept_item=accept_item,
        )
    ).parsed

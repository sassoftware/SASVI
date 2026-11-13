# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.headers_for_related_documents_accept_item import (
    HeadersForRelatedDocumentsAcceptItem,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entity_type_name: str,
    document_id: str,
    relationship_type_name: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    earliest_valid_from: datetime.datetime | Unset = UNSET,
    earliest_valid_to: datetime.datetime | Unset = UNSET,
    latest_valid_from: datetime.datetime | Unset = UNSET,
    latest_valid_to: datetime.datetime | Unset = UNSET,
    date_field_name: str | Unset = UNSET,
    accept_item: HeadersForRelatedDocumentsAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    json_earliest_valid_from: str | Unset = UNSET
    if not isinstance(earliest_valid_from, Unset):
        json_earliest_valid_from = earliest_valid_from.isoformat()
    params["earliestValidFrom"] = json_earliest_valid_from

    json_earliest_valid_to: str | Unset = UNSET
    if not isinstance(earliest_valid_to, Unset):
        json_earliest_valid_to = earliest_valid_to.isoformat()
    params["earliestValidTo"] = json_earliest_valid_to

    json_latest_valid_from: str | Unset = UNSET
    if not isinstance(latest_valid_from, Unset):
        json_latest_valid_from = latest_valid_from.isoformat()
    params["latestValidFrom"] = json_latest_valid_from

    json_latest_valid_to: str | Unset = UNSET
    if not isinstance(latest_valid_to, Unset):
        json_latest_valid_to = latest_valid_to.isoformat()
    params["latestValidTo"] = json_latest_valid_to

    params["dateFieldName"] = date_field_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "head",
        "url": "/documents/{entity_type_name}/{document_id}/{relationship_type_name}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
            relationship_type_name=quote(str(relationship_type_name), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | None:
    if response.status_code == 200:
        return None

    if response.status_code == 404:
        return None

    if response.status_code == 415:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    entity_type_name: str,
    document_id: str,
    relationship_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    earliest_valid_from: datetime.datetime | Unset = UNSET,
    earliest_valid_to: datetime.datetime | Unset = UNSET,
    latest_valid_from: datetime.datetime | Unset = UNSET,
    latest_valid_to: datetime.datetime | Unset = UNSET,
    date_field_name: str | Unset = UNSET,
    accept_item: HeadersForRelatedDocumentsAcceptItem | Unset = UNSET,
) -> Response[Any]:
    """Get headers for other documents related to an individual document

     For a given document and relationship type name, finds all the documents that are related to the
    given document according to the
    given relationship type.

    Since the child documents of a top-level document are related to it by a special relationship type,
    this endpoint can be used
    to fetch children of a document. In this case, the name of the relationship type is identical to the
    child entity type, so use
    the child entity type name as the `relationshipTypeName` path parameter.

    The related documents can be filtered by a date range using the date and time fields on the entity
    type of the related document.

    It is important to clarify that there are two entity types to consider:
    the entity type that is specified in the path and the related entity type that is returned.
    Distinguishing between the
    two is important when filtering by a date range.

    For example, assume there is a relationship type defined between an entity type named "entityTypeA"
    and another
    entity type named "entityTypeB" that is called "fromAToB". For the request GET
    /documents/entityTypeA/{documentId}/fromAtoB, "entityTypeB" is the related entity type and a
    collection of
    "entityTypeB" documents are returned.

    The number of related documents can be filtered by fields on the related entity type using a
    combination of the
    "earliestValidFrom", "latestValidFrom", "earliestValidTo", "latestValidTo", "dateFieldName",
    "earliestDate", and
    "latestDate" parameters. Each of these parameters refer to a Date, Timestamp, or Timestamp With Time
    Zone field
    on the related entity type.

    When using the "earliestValidFrom" and "latestValidFrom" parameters, the results are filtered by the
    field
    name that is specified in the "validFromFieldName" property in the related entity type.

    When using the "earliestValidTo" and "latestValidTo" parameters, the results are filtered by the
    field name that is
    specified in the "validToFieldName" property in the related entity type.

    The "dateFieldName" parameter is used to specify an arbitrary Date, Timestamp, or Timestamp With
    Time Zone field
    name on the related entity type. When specified, include "earliestDate", "latestDate", or both
    parameters.

    Args:
        entity_type_name (str):
        document_id (str):
        relationship_type_name (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        earliest_valid_from (datetime.datetime | Unset):
        earliest_valid_to (datetime.datetime | Unset):
        latest_valid_from (datetime.datetime | Unset):
        latest_valid_to (datetime.datetime | Unset):
        date_field_name (str | Unset):
        accept_item (HeadersForRelatedDocumentsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        relationship_type_name=relationship_type_name,
        start=start,
        limit=limit,
        earliest_valid_from=earliest_valid_from,
        earliest_valid_to=earliest_valid_to,
        latest_valid_from=latest_valid_from,
        latest_valid_to=latest_valid_to,
        date_field_name=date_field_name,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    relationship_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 40,
    earliest_valid_from: datetime.datetime | Unset = UNSET,
    earliest_valid_to: datetime.datetime | Unset = UNSET,
    latest_valid_from: datetime.datetime | Unset = UNSET,
    latest_valid_to: datetime.datetime | Unset = UNSET,
    date_field_name: str | Unset = UNSET,
    accept_item: HeadersForRelatedDocumentsAcceptItem | Unset = UNSET,
) -> Response[Any]:
    """Get headers for other documents related to an individual document

     For a given document and relationship type name, finds all the documents that are related to the
    given document according to the
    given relationship type.

    Since the child documents of a top-level document are related to it by a special relationship type,
    this endpoint can be used
    to fetch children of a document. In this case, the name of the relationship type is identical to the
    child entity type, so use
    the child entity type name as the `relationshipTypeName` path parameter.

    The related documents can be filtered by a date range using the date and time fields on the entity
    type of the related document.

    It is important to clarify that there are two entity types to consider:
    the entity type that is specified in the path and the related entity type that is returned.
    Distinguishing between the
    two is important when filtering by a date range.

    For example, assume there is a relationship type defined between an entity type named "entityTypeA"
    and another
    entity type named "entityTypeB" that is called "fromAToB". For the request GET
    /documents/entityTypeA/{documentId}/fromAtoB, "entityTypeB" is the related entity type and a
    collection of
    "entityTypeB" documents are returned.

    The number of related documents can be filtered by fields on the related entity type using a
    combination of the
    "earliestValidFrom", "latestValidFrom", "earliestValidTo", "latestValidTo", "dateFieldName",
    "earliestDate", and
    "latestDate" parameters. Each of these parameters refer to a Date, Timestamp, or Timestamp With Time
    Zone field
    on the related entity type.

    When using the "earliestValidFrom" and "latestValidFrom" parameters, the results are filtered by the
    field
    name that is specified in the "validFromFieldName" property in the related entity type.

    When using the "earliestValidTo" and "latestValidTo" parameters, the results are filtered by the
    field name that is
    specified in the "validToFieldName" property in the related entity type.

    The "dateFieldName" parameter is used to specify an arbitrary Date, Timestamp, or Timestamp With
    Time Zone field
    name on the related entity type. When specified, include "earliestDate", "latestDate", or both
    parameters.

    Args:
        entity_type_name (str):
        document_id (str):
        relationship_type_name (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 40.
        earliest_valid_from (datetime.datetime | Unset):
        earliest_valid_to (datetime.datetime | Unset):
        latest_valid_from (datetime.datetime | Unset):
        latest_valid_to (datetime.datetime | Unset):
        date_field_name (str | Unset):
        accept_item (HeadersForRelatedDocumentsAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        relationship_type_name=relationship_type_name,
        start=start,
        limit=limit,
        earliest_valid_from=earliest_valid_from,
        earliest_valid_to=earliest_valid_to,
        latest_valid_from=latest_valid_from,
        latest_valid_to=latest_valid_to,
        date_field_name=date_field_name,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.file_collection import FileCollection
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entity_type_name: str,
    document_id: str,
    *,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "uploadedAt:descending",
    filter_: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["start"] = start

    params["limit"] = limit

    params["sortBy"] = sort_by

    params["filter"] = filter_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{entity_type_name}/{document_id}/attachments".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> FileCollection | SasError | None:
    if response.status_code == 200:
        response_200 = FileCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[FileCollection | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "uploadedAt:descending",
    filter_: str | Unset = UNSET,
) -> Response[FileCollection | SasError]:
    """Get file attachment metadata

     Retrieves all file attachment metadata associated with a document. The "location" property in the
    response contains the relative URI path to the document. To retrieve the contents of an attachment,
    use that URI to download the document from the Files service:
    ``` GET ${hostAndPort}${valueOfLocationProperty} ``` . <br></br>
    Note that `hostAndPort` is the host and port of the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'uploadedAt:descending'.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FileCollection | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "uploadedAt:descending",
    filter_: str | Unset = UNSET,
) -> FileCollection | SasError | None:
    """Get file attachment metadata

     Retrieves all file attachment metadata associated with a document. The "location" property in the
    response contains the relative URI path to the document. To retrieve the contents of an attachment,
    use that URI to download the document from the Files service:
    ``` GET ${hostAndPort}${valueOfLocationProperty} ``` . <br></br>
    Note that `hostAndPort` is the host and port of the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'uploadedAt:descending'.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FileCollection | SasError
    """

    return sync_detailed(
        entity_type_name=entity_type_name,
        document_id=document_id,
        client=client,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
    ).parsed


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "uploadedAt:descending",
    filter_: str | Unset = UNSET,
) -> Response[FileCollection | SasError]:
    """Get file attachment metadata

     Retrieves all file attachment metadata associated with a document. The "location" property in the
    response contains the relative URI path to the document. To retrieve the contents of an attachment,
    use that URI to download the document from the Files service:
    ``` GET ${hostAndPort}${valueOfLocationProperty} ``` . <br></br>
    Note that `hostAndPort` is the host and port of the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'uploadedAt:descending'.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FileCollection | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        start=start,
        limit=limit,
        sort_by=sort_by,
        filter_=filter_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    start: int | Unset = 0,
    limit: int | Unset = 10,
    sort_by: str | Unset = "uploadedAt:descending",
    filter_: str | Unset = UNSET,
) -> FileCollection | SasError | None:
    """Get file attachment metadata

     Retrieves all file attachment metadata associated with a document. The "location" property in the
    response contains the relative URI path to the document. To retrieve the contents of an attachment,
    use that URI to download the document from the Files service:
    ``` GET ${hostAndPort}${valueOfLocationProperty} ``` . <br></br>
    Note that `hostAndPort` is the host and port of the Files service.

    Args:
        entity_type_name (str):
        document_id (str):
        start (int | Unset):  Default: 0.
        limit (int | Unset):  Default: 10.
        sort_by (str | Unset):  Default: 'uploadedAt:descending'.
        filter_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FileCollection | SasError
    """

    return (
        await asyncio_detailed(
            entity_type_name=entity_type_name,
            document_id=document_id,
            client=client,
            start=start,
            limit=limit,
            sort_by=sort_by,
            filter_=filter_,
        )
    ).parsed

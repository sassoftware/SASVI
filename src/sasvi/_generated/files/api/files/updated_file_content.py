# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.file_resource import FileResource
from ...models.updated_file_content_body import UpdatedFileContentBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    file_id: str,
    *,
    body: UpdatedFileContentBody | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
    content_type: str,
    content_disposition: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    if not isinstance(if_unmodified_since, Unset):
        headers["If-Unmodified-Since"] = if_unmodified_since

    headers["Content-Type"] = content_type

    if not isinstance(content_disposition, Unset):
        headers["Content-Disposition"] = content_disposition

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/files/{file_id}/content".format(
            file_id=quote(str(file_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error2 | FileResource | None:
    if response.status_code == 200:
        response_200 = FileResource.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if response.status_code == 412:
        response_412 = errors.parse_error_model(Error2, response)

        return response_412

    if response.status_code == 428:
        response_428 = errors.parse_error_model(Error2, response)

        return response_428

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error2 | FileResource]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdatedFileContentBody | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
    content_type: str,
    content_disposition: str | Unset = UNSET,
) -> Response[Error2 | FileResource]:
    """Update file resource content

     Updates the content of the file resource.

    Args:
        file_id (str):
        if_match (str | Unset):
        if_unmodified_since (str | Unset):
        content_type (str):
        content_disposition (str | Unset):
        body (UpdatedFileContentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResource]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        body=body,
        if_match=if_match,
        if_unmodified_since=if_unmodified_since,
        content_type=content_type,
        content_disposition=content_disposition,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdatedFileContentBody | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
    content_type: str,
    content_disposition: str | Unset = UNSET,
) -> Error2 | FileResource | None:
    """Update file resource content

     Updates the content of the file resource.

    Args:
        file_id (str):
        if_match (str | Unset):
        if_unmodified_since (str | Unset):
        content_type (str):
        content_disposition (str | Unset):
        body (UpdatedFileContentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResource
    """

    return sync_detailed(
        file_id=file_id,
        client=client,
        body=body,
        if_match=if_match,
        if_unmodified_since=if_unmodified_since,
        content_type=content_type,
        content_disposition=content_disposition,
    ).parsed


async def asyncio_detailed(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdatedFileContentBody | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
    content_type: str,
    content_disposition: str | Unset = UNSET,
) -> Response[Error2 | FileResource]:
    """Update file resource content

     Updates the content of the file resource.

    Args:
        file_id (str):
        if_match (str | Unset):
        if_unmodified_since (str | Unset):
        content_type (str):
        content_disposition (str | Unset):
        body (UpdatedFileContentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResource]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        body=body,
        if_match=if_match,
        if_unmodified_since=if_unmodified_since,
        content_type=content_type,
        content_disposition=content_disposition,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdatedFileContentBody | Unset = UNSET,
    if_match: str | Unset = UNSET,
    if_unmodified_since: str | Unset = UNSET,
    content_type: str,
    content_disposition: str | Unset = UNSET,
) -> Error2 | FileResource | None:
    """Update file resource content

     Updates the content of the file resource.

    Args:
        file_id (str):
        if_match (str | Unset):
        if_unmodified_since (str | Unset):
        content_type (str):
        content_disposition (str | Unset):
        body (UpdatedFileContentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResource
    """

    return (
        await asyncio_detailed(
            file_id=file_id,
            client=client,
            body=body,
            if_match=if_match,
            if_unmodified_since=if_unmodified_since,
            content_type=content_type,
            content_disposition=content_disposition,
        )
    ).parsed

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
from ...models.file_resource_summary import FileResourceSummary
from ...models.transfer_object import TransferObject
from ...types import Response


def _get_kwargs(
    file_id: str,
    *,
    body: TransferObject,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/files/{file_id}#updateTransferRepresentation".format(
            file_id=quote(str(file_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.transfer.object+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | FileResourceSummary | None:
    if response.status_code == 200:
        response_200 = FileResourceSummary.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(Error2, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | FileResourceSummary]:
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
    body: TransferObject,
) -> Response[Error2 | FileResourceSummary]:
    """Update a file resource from a transfer object

     Updates a file resource using a transfer object payload. The decoded file resource ID must match
    fileId when provided; otherwise, fileId is used.

    Args:
        file_id (str):
        body (TransferObject): Transfer object representation used for export and import
            operations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResourceSummary]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: TransferObject,
) -> Error2 | FileResourceSummary | None:
    """Update a file resource from a transfer object

     Updates a file resource using a transfer object payload. The decoded file resource ID must match
    fileId when provided; otherwise, fileId is used.

    Args:
        file_id (str):
        body (TransferObject): Transfer object representation used for export and import
            operations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResourceSummary
    """

    return sync_detailed(
        file_id=file_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: TransferObject,
) -> Response[Error2 | FileResourceSummary]:
    """Update a file resource from a transfer object

     Updates a file resource using a transfer object payload. The decoded file resource ID must match
    fileId when provided; otherwise, fileId is used.

    Args:
        file_id (str):
        body (TransferObject): Transfer object representation used for export and import
            operations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | FileResourceSummary]
    """

    kwargs = _get_kwargs(
        file_id=file_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    file_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: TransferObject,
) -> Error2 | FileResourceSummary | None:
    """Update a file resource from a transfer object

     Updates a file resource using a transfer object payload. The decoded file resource ID must match
    fileId when provided; otherwise, fileId is used.

    Args:
        file_id (str):
        body (TransferObject): Transfer object representation used for export and import
            operations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | FileResourceSummary
    """

    return (
        await asyncio_detailed(
            file_id=file_id,
            client=client,
            body=body,
        )
    ).parsed

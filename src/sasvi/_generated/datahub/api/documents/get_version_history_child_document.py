# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.child_version import ChildVersion
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    object_type_name: str,
    document_id: str,
    version: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    changed_only: bool | Unset = False,
    include_display_label: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["changedOnly"] = changed_only

    params["includeDisplayLabel"] = include_display_label

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{object_type_name}/{document_id}/versions/{version}/children/{child_doc_type}/{child_doc_id}".format(
            object_type_name=quote(str(object_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
            version=quote(str(version), safe=""),
            child_doc_type=quote(str(child_doc_type), safe=""),
            child_doc_id=quote(str(child_doc_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ChildVersion | SasError | None:
    if response.status_code == 200:
        response_200 = ChildVersion.from_dict(response.json())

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
) -> Response[ChildVersion | SasError]:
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
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    changed_only: bool | Unset = False,
    include_display_label: bool | Unset = False,
) -> Response[ChildVersion | SasError]:
    """Get a child version for a child document

     Retrieves the full representation of a child version from a child document's version history. A link
    to this representation is returned in the "links" property of a child version summary.

    Args:
        object_type_name (str):
        document_id (str):
        version (str):
        child_doc_type (str):
        child_doc_id (str):
        changed_only (bool | Unset):  Default: False.
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChildVersion | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        version=version,
        child_doc_type=child_doc_type,
        child_doc_id=child_doc_id,
        changed_only=changed_only,
        include_display_label=include_display_label,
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
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    changed_only: bool | Unset = False,
    include_display_label: bool | Unset = False,
) -> ChildVersion | SasError | None:
    """Get a child version for a child document

     Retrieves the full representation of a child version from a child document's version history. A link
    to this representation is returned in the "links" property of a child version summary.

    Args:
        object_type_name (str):
        document_id (str):
        version (str):
        child_doc_type (str):
        child_doc_id (str):
        changed_only (bool | Unset):  Default: False.
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChildVersion | SasError
    """

    return sync_detailed(
        object_type_name=object_type_name,
        document_id=document_id,
        version=version,
        child_doc_type=child_doc_type,
        child_doc_id=child_doc_id,
        client=client,
        changed_only=changed_only,
        include_display_label=include_display_label,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    document_id: str,
    version: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    changed_only: bool | Unset = False,
    include_display_label: bool | Unset = False,
) -> Response[ChildVersion | SasError]:
    """Get a child version for a child document

     Retrieves the full representation of a child version from a child document's version history. A link
    to this representation is returned in the "links" property of a child version summary.

    Args:
        object_type_name (str):
        document_id (str):
        version (str):
        child_doc_type (str):
        child_doc_id (str):
        changed_only (bool | Unset):  Default: False.
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChildVersion | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        version=version,
        child_doc_type=child_doc_type,
        child_doc_id=child_doc_id,
        changed_only=changed_only,
        include_display_label=include_display_label,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    document_id: str,
    version: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    changed_only: bool | Unset = False,
    include_display_label: bool | Unset = False,
) -> ChildVersion | SasError | None:
    """Get a child version for a child document

     Retrieves the full representation of a child version from a child document's version history. A link
    to this representation is returned in the "links" property of a child version summary.

    Args:
        object_type_name (str):
        document_id (str):
        version (str):
        child_doc_type (str):
        child_doc_id (str):
        changed_only (bool | Unset):  Default: False.
        include_display_label (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChildVersion | SasError
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            document_id=document_id,
            version=version,
            child_doc_type=child_doc_type,
            child_doc_id=child_doc_id,
            client=client,
            changed_only=changed_only,
            include_display_label=include_display_label,
        )
    ).parsed

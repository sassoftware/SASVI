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
from ...models.version import Version
from ...types import UNSET, Response, Unset


def _get_kwargs(
    version: str,
    *,
    field_id: str,
    include_display_label: bool | Unset = False,
    changed_only: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["_id"] = field_id

    params["includeDisplayLabel"] = include_display_label

    params["changedOnly"] = changed_only

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/links/@item/versions/{version}".format(
            version=quote(str(version), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> SasError | Version | None:
    if response.status_code == 200:
        response_200 = Version.from_dict(response.json())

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
) -> Response[SasError | Version]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    version: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    include_display_label: bool | Unset = False,
    changed_only: bool | Unset = False,
) -> Response[SasError | Version]:
    """Get a version from the version history of a link

     Retrieves the full representation of a version from a link's version history. The link to fetch the
    full representation is returned with version summaries.

    Args:
        version (str):
        field_id (str):
        include_display_label (bool | Unset):  Default: False.
        changed_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | Version]
    """

    kwargs = _get_kwargs(
        version=version,
        field_id=field_id,
        include_display_label=include_display_label,
        changed_only=changed_only,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    version: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    include_display_label: bool | Unset = False,
    changed_only: bool | Unset = False,
) -> SasError | Version | None:
    """Get a version from the version history of a link

     Retrieves the full representation of a version from a link's version history. The link to fetch the
    full representation is returned with version summaries.

    Args:
        version (str):
        field_id (str):
        include_display_label (bool | Unset):  Default: False.
        changed_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | Version
    """

    return sync_detailed(
        version=version,
        client=client,
        field_id=field_id,
        include_display_label=include_display_label,
        changed_only=changed_only,
    ).parsed


async def asyncio_detailed(
    version: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    include_display_label: bool | Unset = False,
    changed_only: bool | Unset = False,
) -> Response[SasError | Version]:
    """Get a version from the version history of a link

     Retrieves the full representation of a version from a link's version history. The link to fetch the
    full representation is returned with version summaries.

    Args:
        version (str):
        field_id (str):
        include_display_label (bool | Unset):  Default: False.
        changed_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | Version]
    """

    kwargs = _get_kwargs(
        version=version,
        field_id=field_id,
        include_display_label=include_display_label,
        changed_only=changed_only,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    version: str,
    *,
    client: AuthenticatedClient | Client,
    field_id: str,
    include_display_label: bool | Unset = False,
    changed_only: bool | Unset = False,
) -> SasError | Version | None:
    """Get a version from the version history of a link

     Retrieves the full representation of a version from a link's version history. The link to fetch the
    full representation is returned with version summaries.

    Args:
        version (str):
        field_id (str):
        include_display_label (bool | Unset):  Default: False.
        changed_only (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | Version
    """

    return (
        await asyncio_detailed(
            version=version,
            client=client,
            field_id=field_id,
            include_display_label=include_display_label,
            changed_only=changed_only,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.configuration import Configuration
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: Configuration | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["validateOnly"] = validate_only

    params["waitForRefresh"] = wait_for_refresh

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/admin/config",
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.config+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Error2 | None:
    if response.status_code == 200:
        response_200 = cast(Any, None)
        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Configuration | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Response[Any | Error2]:
    """Import configuration

     Imports the configuration for multiple types. This is designed for transferring configurations
    between systems; therefore, the request does not include version numbers, and any existing
    configuration are overwritten. If the new configuration contains breaking changes, such as the field
    type or events configuration has changed, the changes are saved but also require the data to be re-
    indexed to take effect. A localized message is included in the response if this is the case. The
    /admin/indices resource can be used to re-index the data.

    Args:
        validate_only (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        body (Configuration | Unset): The request and response for /admin/config when importing
            and exporting object and relationship types between systems.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
        validate_only=validate_only,
        wait_for_refresh=wait_for_refresh,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: Configuration | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Any | Error2 | None:
    """Import configuration

     Imports the configuration for multiple types. This is designed for transferring configurations
    between systems; therefore, the request does not include version numbers, and any existing
    configuration are overwritten. If the new configuration contains breaking changes, such as the field
    type or events configuration has changed, the changes are saved but also require the data to be re-
    indexed to take effect. A localized message is included in the response if this is the case. The
    /admin/indices resource can be used to re-index the data.

    Args:
        validate_only (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        body (Configuration | Unset): The request and response for /admin/config when importing
            and exporting object and relationship types between systems.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return sync_detailed(
        client=client,
        body=body,
        validate_only=validate_only,
        wait_for_refresh=wait_for_refresh,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Configuration | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Response[Any | Error2]:
    """Import configuration

     Imports the configuration for multiple types. This is designed for transferring configurations
    between systems; therefore, the request does not include version numbers, and any existing
    configuration are overwritten. If the new configuration contains breaking changes, such as the field
    type or events configuration has changed, the changes are saved but also require the data to be re-
    indexed to take effect. A localized message is included in the response if this is the case. The
    /admin/indices resource can be used to re-index the data.

    Args:
        validate_only (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        body (Configuration | Unset): The request and response for /admin/config when importing
            and exporting object and relationship types between systems.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
        validate_only=validate_only,
        wait_for_refresh=wait_for_refresh,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: Configuration | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
) -> Any | Error2 | None:
    """Import configuration

     Imports the configuration for multiple types. This is designed for transferring configurations
    between systems; therefore, the request does not include version numbers, and any existing
    configuration are overwritten. If the new configuration contains breaking changes, such as the field
    type or events configuration has changed, the changes are saved but also require the data to be re-
    indexed to take effect. A localized message is included in the response if this is the case. The
    /admin/indices resource can be used to re-index the data.

    Args:
        validate_only (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        body (Configuration | Unset): The request and response for /admin/config when importing
            and exporting object and relationship types between systems.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            validate_only=validate_only,
            wait_for_refresh=wait_for_refresh,
        )
    ).parsed

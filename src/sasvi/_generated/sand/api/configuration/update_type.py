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
from ...models.type_ import Type
from ...types import UNSET, Response, Unset


def _get_kwargs(
    type_: str,
    *,
    body: Type | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
    if_match: int,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["If-Match"] = str(if_match)

    params: dict[str, Any] = {}

    params["validateOnly"] = validate_only

    params["waitForRefresh"] = wait_for_refresh

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/admin/config/types/{type_}".format(
            type_=quote(str(type_), safe=""),
        ),
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.type+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Type | None:
    if response.status_code == 200:
        response_200 = Type.from_dict(response.json())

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
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | Type]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    body: Type | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
    if_match: int,
) -> Response[Error2 | Type]:
    """Update the configuration for a single object or relationship type

     Updates the configuration for the specified object or relationship type. The request is rejected
    unless the specified version number matches the current version. This is to ensure the latest
    version of the configuration is being edited and not an out-of-date version. If the new
    configuration contains breaking changes, such as the field type or events configuration has changed,
    the changes are saved, but also require the data to be re-indexed to take effect. A localized
    message is included in the response if this is the case. The /admin/indices resource can be used to
    re-index the data.

    Args:
        type_ (str):
        validate_only (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        if_match (int):
        body (Type | Unset): The request and response for /admin/config/types/{type} when
            retrieving or updating the configuration for a single object or relationship type.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Type]
    """

    kwargs = _get_kwargs(
        type_=type_,
        body=body,
        validate_only=validate_only,
        wait_for_refresh=wait_for_refresh,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    body: Type | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
    if_match: int,
) -> Error2 | Type | None:
    """Update the configuration for a single object or relationship type

     Updates the configuration for the specified object or relationship type. The request is rejected
    unless the specified version number matches the current version. This is to ensure the latest
    version of the configuration is being edited and not an out-of-date version. If the new
    configuration contains breaking changes, such as the field type or events configuration has changed,
    the changes are saved, but also require the data to be re-indexed to take effect. A localized
    message is included in the response if this is the case. The /admin/indices resource can be used to
    re-index the data.

    Args:
        type_ (str):
        validate_only (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        if_match (int):
        body (Type | Unset): The request and response for /admin/config/types/{type} when
            retrieving or updating the configuration for a single object or relationship type.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Type
    """

    return sync_detailed(
        type_=type_,
        client=client,
        body=body,
        validate_only=validate_only,
        wait_for_refresh=wait_for_refresh,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    body: Type | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
    if_match: int,
) -> Response[Error2 | Type]:
    """Update the configuration for a single object or relationship type

     Updates the configuration for the specified object or relationship type. The request is rejected
    unless the specified version number matches the current version. This is to ensure the latest
    version of the configuration is being edited and not an out-of-date version. If the new
    configuration contains breaking changes, such as the field type or events configuration has changed,
    the changes are saved, but also require the data to be re-indexed to take effect. A localized
    message is included in the response if this is the case. The /admin/indices resource can be used to
    re-index the data.

    Args:
        type_ (str):
        validate_only (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        if_match (int):
        body (Type | Unset): The request and response for /admin/config/types/{type} when
            retrieving or updating the configuration for a single object or relationship type.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Type]
    """

    kwargs = _get_kwargs(
        type_=type_,
        body=body,
        validate_only=validate_only,
        wait_for_refresh=wait_for_refresh,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    type_: str,
    *,
    client: AuthenticatedClient | Client,
    body: Type | Unset = UNSET,
    validate_only: bool | Unset = False,
    wait_for_refresh: bool | Unset = False,
    if_match: int,
) -> Error2 | Type | None:
    """Update the configuration for a single object or relationship type

     Updates the configuration for the specified object or relationship type. The request is rejected
    unless the specified version number matches the current version. This is to ensure the latest
    version of the configuration is being edited and not an out-of-date version. If the new
    configuration contains breaking changes, such as the field type or events configuration has changed,
    the changes are saved, but also require the data to be re-indexed to take effect. A localized
    message is included in the response if this is the case. The /admin/indices resource can be used to
    re-index the data.

    Args:
        type_ (str):
        validate_only (bool | Unset):  Default: False.
        wait_for_refresh (bool | Unset):  Default: False.
        if_match (int):
        body (Type | Unset): The request and response for /admin/config/types/{type} when
            retrieving or updating the configuration for a single object or relationship type.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Type
    """

    return (
        await asyncio_detailed(
            type_=type_,
            client=client,
            body=body,
            validate_only=validate_only,
            wait_for_refresh=wait_for_refresh,
            if_match=if_match,
        )
    ).parsed

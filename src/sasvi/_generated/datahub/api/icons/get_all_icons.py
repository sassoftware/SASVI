# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.icon import Icon
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    object_type_name: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["objectTypeName"] = object_type_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/icons",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Icon | list[Icon] | SasError | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> Icon | list[Icon]:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = Icon.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, list):
                raise TypeError()
            response_200_type_1 = []
            _response_200_type_1 = data
            for response_200_type_1_item_data in _response_200_type_1:
                response_200_type_1_item = Icon.from_dict(response_200_type_1_item_data)

                response_200_type_1.append(response_200_type_1_item)

            return response_200_type_1

        response_200 = _parse_response_200(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Icon | list[Icon] | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str | Unset = UNSET,
) -> Response[Icon | list[Icon] | SasError]:
    """Get metadata for one or more icons

     Retrieves metadata for one or more icons.

    Args:
        object_type_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Icon | list[Icon] | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str | Unset = UNSET,
) -> Icon | list[Icon] | SasError | None:
    """Get metadata for one or more icons

     Retrieves metadata for one or more icons.

    Args:
        object_type_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Icon | list[Icon] | SasError
    """

    return sync_detailed(
        client=client,
        object_type_name=object_type_name,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str | Unset = UNSET,
) -> Response[Icon | list[Icon] | SasError]:
    """Get metadata for one or more icons

     Retrieves metadata for one or more icons.

    Args:
        object_type_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Icon | list[Icon] | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    object_type_name: str | Unset = UNSET,
) -> Icon | list[Icon] | SasError | None:
    """Get metadata for one or more icons

     Retrieves metadata for one or more icons.

    Args:
        object_type_name (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Icon | list[Icon] | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            object_type_name=object_type_name,
        )
    ).parsed

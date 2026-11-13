# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.operation_request import OperationRequest
from ...models.operation_response import OperationResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: OperationRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept"] = "application/json"

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/admin/operations",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.operation.request+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | OperationResponse | None:
    if response.status_code == 200:
        response_200 = OperationResponse.from_dict(response.json())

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
) -> Response[Error2 | OperationResponse]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OperationRequest | Unset = UNSET,
) -> Response[Error2 | OperationResponse]:
    """Perform an administration-related operation

     Performs any one of the currently supported operations: 1. refreshConfiguration refreshes or just
    returns the status of the configuration in the cache and underlying search engine with respect to
    the stored configuration. 2. makeIndexSearchable makes any newly populated indices searchable and
    deletes any older indices. See the example [Use Case Five](#Use-Case-Five).

    Args:
        body (OperationRequest | Unset): The request to /admin/operations to perform an
            administration-related operation

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | OperationResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: OperationRequest | Unset = UNSET,
) -> Error2 | OperationResponse | None:
    """Perform an administration-related operation

     Performs any one of the currently supported operations: 1. refreshConfiguration refreshes or just
    returns the status of the configuration in the cache and underlying search engine with respect to
    the stored configuration. 2. makeIndexSearchable makes any newly populated indices searchable and
    deletes any older indices. See the example [Use Case Five](#Use-Case-Five).

    Args:
        body (OperationRequest | Unset): The request to /admin/operations to perform an
            administration-related operation

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | OperationResponse
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OperationRequest | Unset = UNSET,
) -> Response[Error2 | OperationResponse]:
    """Perform an administration-related operation

     Performs any one of the currently supported operations: 1. refreshConfiguration refreshes or just
    returns the status of the configuration in the cache and underlying search engine with respect to
    the stored configuration. 2. makeIndexSearchable makes any newly populated indices searchable and
    deletes any older indices. See the example [Use Case Five](#Use-Case-Five).

    Args:
        body (OperationRequest | Unset): The request to /admin/operations to perform an
            administration-related operation

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | OperationResponse]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OperationRequest | Unset = UNSET,
) -> Error2 | OperationResponse | None:
    """Perform an administration-related operation

     Performs any one of the currently supported operations: 1. refreshConfiguration refreshes or just
    returns the status of the configuration in the cache and underlying search engine with respect to
    the stored configuration. 2. makeIndexSearchable makes any newly populated indices searchable and
    deletes any older indices. See the example [Use Case Five](#Use-Case-Five).

    Args:
        body (OperationRequest | Unset): The request to /admin/operations to perform an
            administration-related operation

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | OperationResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

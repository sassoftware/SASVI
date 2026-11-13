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
from ...models.solution_publish_result import SolutionPublishResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    solution_name: str,
    *,
    body: Any | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/solutions/{solution_name}/publish".format(
            solution_name=quote(str(solution_name), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> SasError | SolutionPublishResult | None:
    if response.status_code == 200:
        response_200 = SolutionPublishResult.from_dict(response.json())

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
) -> Response[SasError | SolutionPublishResult]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    solution_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
) -> Response[SasError | SolutionPublishResult]:
    """Mark the items in a solution as published

     Marks all entity types, page templates, and page contexts as published. This makes it possible to
    differentiate published items from open and modified items.

    Args:
        solution_name (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | SolutionPublishResult]
    """

    kwargs = _get_kwargs(
        solution_name=solution_name,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    solution_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
) -> SasError | SolutionPublishResult | None:
    """Mark the items in a solution as published

     Marks all entity types, page templates, and page contexts as published. This makes it possible to
    differentiate published items from open and modified items.

    Args:
        solution_name (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | SolutionPublishResult
    """

    return sync_detailed(
        solution_name=solution_name,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    solution_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
) -> Response[SasError | SolutionPublishResult]:
    """Mark the items in a solution as published

     Marks all entity types, page templates, and page contexts as published. This makes it possible to
    differentiate published items from open and modified items.

    Args:
        solution_name (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SasError | SolutionPublishResult]
    """

    kwargs = _get_kwargs(
        solution_name=solution_name,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    solution_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: Any | Unset = UNSET,
) -> SasError | SolutionPublishResult | None:
    """Mark the items in a solution as published

     Marks all entity types, page templates, and page contexts as published. This makes it possible to
    differentiate published items from open and modified items.

    Args:
        solution_name (str):
        body (Any | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SasError | SolutionPublishResult
    """

    return (
        await asyncio_detailed(
            solution_name=solution_name,
            client=client,
            body=body,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.reference_list import ReferenceList
from ...models.reference_list_summary_collection import ReferenceListSummaryCollection
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    name: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["name"] = name

    params["start"] = start

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/lists",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ReferenceList | ReferenceListSummaryCollection | SasError | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> ReferenceList | ReferenceListSummaryCollection:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = ReferenceList.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_1 = ReferenceListSummaryCollection.from_dict(data)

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
) -> Response[ReferenceList | ReferenceListSummaryCollection | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    name: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[ReferenceList | ReferenceListSummaryCollection | SasError]:
    """Get all reference list or lists

     Retrieves all reference lists or a single reference list by specifying the name of the list.

    Args:
        name (str | Unset):
        start (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ReferenceList | ReferenceListSummaryCollection | SasError]
    """

    kwargs = _get_kwargs(
        name=name,
        start=start,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    name: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> ReferenceList | ReferenceListSummaryCollection | SasError | None:
    """Get all reference list or lists

     Retrieves all reference lists or a single reference list by specifying the name of the list.

    Args:
        name (str | Unset):
        start (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ReferenceList | ReferenceListSummaryCollection | SasError
    """

    return sync_detailed(
        client=client,
        name=name,
        start=start,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    name: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[ReferenceList | ReferenceListSummaryCollection | SasError]:
    """Get all reference list or lists

     Retrieves all reference lists or a single reference list by specifying the name of the list.

    Args:
        name (str | Unset):
        start (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ReferenceList | ReferenceListSummaryCollection | SasError]
    """

    kwargs = _get_kwargs(
        name=name,
        start=start,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    name: str | Unset = UNSET,
    start: int | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> ReferenceList | ReferenceListSummaryCollection | SasError | None:
    """Get all reference list or lists

     Retrieves all reference lists or a single reference list by specifying the name of the list.

    Args:
        name (str | Unset):
        start (int | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ReferenceList | ReferenceListSummaryCollection | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            name=name,
            start=start,
            limit=limit,
        )
    ).parsed

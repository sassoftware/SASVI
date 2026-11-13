# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.analytics_categories import AnalyticsCategories
from ...models.analytics_explore import AnalyticsExplore
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    job_id: str,
    *,
    body: AnalyticsExplore | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/analytics/{job_id}/categories".format(
            job_id=quote(str(job_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.analytics.explore+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AnalyticsCategories | Error2 | None:
    if response.status_code == 200:
        response_200 = AnalyticsCategories.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = Error2.from_dict(response.json())

        return response_202

    if response.status_code == 206:
        response_206 = AnalyticsCategories.from_dict(response.json())

        return response_206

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
) -> Response[AnalyticsCategories | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    job_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AnalyticsExplore | Unset = UNSET,
) -> Response[AnalyticsCategories | Error2]:
    """Get the categories of text analytics results

     Returns the categories of text analytics results that are available at the specified exploration
    level.

    Args:
        job_id (str):
        body (AnalyticsExplore | Unset): The request to /analytics/{jobId}/results and
            /analytics/{jobId}/categories to retrieve the text analytics results and categories of
            result, respectively at a given exploration level.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsCategories | Error2]
    """

    kwargs = _get_kwargs(
        job_id=job_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    job_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AnalyticsExplore | Unset = UNSET,
) -> AnalyticsCategories | Error2 | None:
    """Get the categories of text analytics results

     Returns the categories of text analytics results that are available at the specified exploration
    level.

    Args:
        job_id (str):
        body (AnalyticsExplore | Unset): The request to /analytics/{jobId}/results and
            /analytics/{jobId}/categories to retrieve the text analytics results and categories of
            result, respectively at a given exploration level.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsCategories | Error2
    """

    return sync_detailed(
        job_id=job_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    job_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AnalyticsExplore | Unset = UNSET,
) -> Response[AnalyticsCategories | Error2]:
    """Get the categories of text analytics results

     Returns the categories of text analytics results that are available at the specified exploration
    level.

    Args:
        job_id (str):
        body (AnalyticsExplore | Unset): The request to /analytics/{jobId}/results and
            /analytics/{jobId}/categories to retrieve the text analytics results and categories of
            result, respectively at a given exploration level.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsCategories | Error2]
    """

    kwargs = _get_kwargs(
        job_id=job_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    job_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AnalyticsExplore | Unset = UNSET,
) -> AnalyticsCategories | Error2 | None:
    """Get the categories of text analytics results

     Returns the categories of text analytics results that are available at the specified exploration
    level.

    Args:
        job_id (str):
        body (AnalyticsExplore | Unset): The request to /analytics/{jobId}/results and
            /analytics/{jobId}/categories to retrieve the text analytics results and categories of
            result, respectively at a given exploration level.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsCategories | Error2
    """

    return (
        await asyncio_detailed(
            job_id=job_id,
            client=client,
            body=body,
        )
    ).parsed

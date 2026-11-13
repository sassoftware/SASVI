# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.analytics_job import AnalyticsJob
from ...models.analytics_request import AnalyticsRequest
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AnalyticsRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/analytics",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.analytics.request+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AnalyticsJob | Error2 | None:
    if response.status_code == 202:
        response_202 = AnalyticsJob.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = errors.parse_error_model(Error2, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[AnalyticsJob | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AnalyticsRequest | Unset = UNSET,
) -> Response[AnalyticsJob | Error2]:
    """Start a new text analytics job

     Starts a new background job that performs text analytics on the unstructured text in the objects
    found by the search. The job extracts significant terms, phrases, and topics as well as resolving
    named person, location, and organization entities. The response includes the unique identifier to be
    used with the related API endpoints to navigate the results.

    Args:
        body (AnalyticsRequest | Unset): The request to /analytics to initiate a new text
            analytics job. The job analyses unstructured text in the matching search results to
            extract significant terms, phrases, and topics as well as resolve named person,
            organization, and location entities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsJob | Error2]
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
    body: AnalyticsRequest | Unset = UNSET,
) -> AnalyticsJob | Error2 | None:
    """Start a new text analytics job

     Starts a new background job that performs text analytics on the unstructured text in the objects
    found by the search. The job extracts significant terms, phrases, and topics as well as resolving
    named person, location, and organization entities. The response includes the unique identifier to be
    used with the related API endpoints to navigate the results.

    Args:
        body (AnalyticsRequest | Unset): The request to /analytics to initiate a new text
            analytics job. The job analyses unstructured text in the matching search results to
            extract significant terms, phrases, and topics as well as resolve named person,
            organization, and location entities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsJob | Error2
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AnalyticsRequest | Unset = UNSET,
) -> Response[AnalyticsJob | Error2]:
    """Start a new text analytics job

     Starts a new background job that performs text analytics on the unstructured text in the objects
    found by the search. The job extracts significant terms, phrases, and topics as well as resolving
    named person, location, and organization entities. The response includes the unique identifier to be
    used with the related API endpoints to navigate the results.

    Args:
        body (AnalyticsRequest | Unset): The request to /analytics to initiate a new text
            analytics job. The job analyses unstructured text in the matching search results to
            extract significant terms, phrases, and topics as well as resolve named person,
            organization, and location entities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsJob | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AnalyticsRequest | Unset = UNSET,
) -> AnalyticsJob | Error2 | None:
    """Start a new text analytics job

     Starts a new background job that performs text analytics on the unstructured text in the objects
    found by the search. The job extracts significant terms, phrases, and topics as well as resolving
    named person, location, and organization entities. The response includes the unique identifier to be
    used with the related API endpoints to navigate the results.

    Args:
        body (AnalyticsRequest | Unset): The request to /analytics to initiate a new text
            analytics job. The job analyses unstructured text in the matching search results to
            extract significant terms, phrases, and topics as well as resolve named person,
            organization, and location entities.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsJob | Error2
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

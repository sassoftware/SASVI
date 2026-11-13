# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.analytics_sankey_diagram import AnalyticsSankeyDiagram
from ...models.analytics_sankey_diagram_request import AnalyticsSankeyDiagramRequest
from ...models.error_2 import Error2
from ...types import UNSET, Response, Unset


def _get_kwargs(
    job_id: str,
    *,
    body: AnalyticsSankeyDiagramRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/analytics/{job_id}/sankeyDiagrams".format(
            job_id=quote(str(job_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.sand.analytics.sankey.diagram.request+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> AnalyticsSankeyDiagram | Error2 | None:
    if response.status_code == 200:
        response_200 = AnalyticsSankeyDiagram.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = Error2.from_dict(response.json())

        return response_202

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
) -> Response[AnalyticsSankeyDiagram | Error2]:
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
    body: AnalyticsSankeyDiagramRequest | Unset = UNSET,
) -> Response[AnalyticsSankeyDiagram | Error2]:
    """Generate text analytics Sankey diagram

     Retrieves related text analytics results as a Sankey diagram. There are two types of Sankey diagram:
    1) based on the pairs of values extracted from the `from` and `to` fields where nodes represent
    field values and links represent the objects containing the field values. 2) based on two categories
    of results where nodes represent the results of each category and links represent the objects
    containing results of both categories.

    Args:
        job_id (str):
        body (AnalyticsSankeyDiagramRequest | Unset): The request to
            /analytics/{jobId}/sankeyDiagrams to generate a Sankey diagram from the text analytics
            results at the specified exploration level.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsSankeyDiagram | Error2]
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
    body: AnalyticsSankeyDiagramRequest | Unset = UNSET,
) -> AnalyticsSankeyDiagram | Error2 | None:
    """Generate text analytics Sankey diagram

     Retrieves related text analytics results as a Sankey diagram. There are two types of Sankey diagram:
    1) based on the pairs of values extracted from the `from` and `to` fields where nodes represent
    field values and links represent the objects containing the field values. 2) based on two categories
    of results where nodes represent the results of each category and links represent the objects
    containing results of both categories.

    Args:
        job_id (str):
        body (AnalyticsSankeyDiagramRequest | Unset): The request to
            /analytics/{jobId}/sankeyDiagrams to generate a Sankey diagram from the text analytics
            results at the specified exploration level.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsSankeyDiagram | Error2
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
    body: AnalyticsSankeyDiagramRequest | Unset = UNSET,
) -> Response[AnalyticsSankeyDiagram | Error2]:
    """Generate text analytics Sankey diagram

     Retrieves related text analytics results as a Sankey diagram. There are two types of Sankey diagram:
    1) based on the pairs of values extracted from the `from` and `to` fields where nodes represent
    field values and links represent the objects containing the field values. 2) based on two categories
    of results where nodes represent the results of each category and links represent the objects
    containing results of both categories.

    Args:
        job_id (str):
        body (AnalyticsSankeyDiagramRequest | Unset): The request to
            /analytics/{jobId}/sankeyDiagrams to generate a Sankey diagram from the text analytics
            results at the specified exploration level.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AnalyticsSankeyDiagram | Error2]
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
    body: AnalyticsSankeyDiagramRequest | Unset = UNSET,
) -> AnalyticsSankeyDiagram | Error2 | None:
    """Generate text analytics Sankey diagram

     Retrieves related text analytics results as a Sankey diagram. There are two types of Sankey diagram:
    1) based on the pairs of values extracted from the `from` and `to` fields where nodes represent
    field values and links represent the objects containing the field values. 2) based on two categories
    of results where nodes represent the results of each category and links represent the objects
    containing results of both categories.

    Args:
        job_id (str):
        body (AnalyticsSankeyDiagramRequest | Unset): The request to
            /analytics/{jobId}/sankeyDiagrams to generate a Sankey diagram from the text analytics
            results at the specified exploration level.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AnalyticsSankeyDiagram | Error2
    """

    return (
        await asyncio_detailed(
            job_id=job_id,
            client=client,
            body=body,
        )
    ).parsed

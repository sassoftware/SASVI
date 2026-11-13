# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.enriched_document_collection_rep import EnrichedDocumentCollectionRep
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sfe_id: str,
    *,
    limit: int | Unset = 10000,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/scenarioFiredEvents/{sfe_id}/replicatedObjects".format(
            sfe_id=quote(str(sfe_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> EnrichedDocumentCollectionRep | Error2 | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = EnrichedDocumentCollectionRep.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(ValidationFailure, response)

        return response_400

    if response.status_code == 500:
        response_500 = errors.parse_error_model(Error2, response)

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[EnrichedDocumentCollectionRep | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10000,
) -> Response[EnrichedDocumentCollectionRep | Error2 | ValidationFailure]:
    """Get a scenario-fired event's enriched replicated objects

     Returns the enriched replicated objects for the scenario-fired event with the specified identifier.

    Args:
        sfe_id (str):
        limit (int | Unset):  Default: 10000.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocumentCollectionRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        sfe_id=sfe_id,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10000,
) -> EnrichedDocumentCollectionRep | Error2 | ValidationFailure | None:
    """Get a scenario-fired event's enriched replicated objects

     Returns the enriched replicated objects for the scenario-fired event with the specified identifier.

    Args:
        sfe_id (str):
        limit (int | Unset):  Default: 10000.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichedDocumentCollectionRep | Error2 | ValidationFailure
    """

    return sync_detailed(
        sfe_id=sfe_id,
        client=client,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10000,
) -> Response[EnrichedDocumentCollectionRep | Error2 | ValidationFailure]:
    """Get a scenario-fired event's enriched replicated objects

     Returns the enriched replicated objects for the scenario-fired event with the specified identifier.

    Args:
        sfe_id (str):
        limit (int | Unset):  Default: 10000.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocumentCollectionRep | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        sfe_id=sfe_id,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sfe_id: str,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 10000,
) -> EnrichedDocumentCollectionRep | Error2 | ValidationFailure | None:
    """Get a scenario-fired event's enriched replicated objects

     Returns the enriched replicated objects for the scenario-fired event with the specified identifier.

    Args:
        sfe_id (str):
        limit (int | Unset):  Default: 10000.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichedDocumentCollectionRep | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            sfe_id=sfe_id,
            client=client,
            limit=limit,
        )
    ).parsed

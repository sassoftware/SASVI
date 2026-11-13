# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.enrichment_field_rep import EnrichmentFieldRep
from ...models.error_2 import Error2
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    enrichment_field_id: str,
    *,
    body: EnrichmentFieldRep | EnrichmentFieldRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/enrichmentFields/{enrichment_field_id}".format(
            enrichment_field_id=quote(str(enrichment_field_id), safe=""),
        ),
    }

    if isinstance(body, EnrichmentFieldRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.enrichment.field+json"
    if isinstance(body, EnrichmentFieldRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> EnrichmentFieldRep | Error2 | Error2 | ValidationFailure | None:
    if response.status_code == 200:
        response_200 = EnrichmentFieldRep.from_dict(response.json())

        return response_200

    if response.status_code == 400:

        def _parse_response_400(data: object) -> Error2 | ValidationFailure:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_400_type_0 = Error2.from_dict(data)

                return response_400_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_400_type_1 = ValidationFailure.from_dict(data)

            return response_400_type_1

        response_400 = errors.parse_error_model(Error2, response, parse=_parse_response_400)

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

    if response.status_code == 500:
        response_500 = errors.parse_error_model(Error2, response)

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[EnrichmentFieldRep | Error2 | Error2 | ValidationFailure]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    enrichment_field_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EnrichmentFieldRep | EnrichmentFieldRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[EnrichmentFieldRep | Error2 | Error2 | ValidationFailure]:
    """Update an enrichment field

     Updates an enrichment field.

    Args:
        enrichment_field_id (str):
        if_match (str | Unset):
        body (EnrichmentFieldRep): An enrichment field representation.
        body (EnrichmentFieldRep): An enrichment field representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichmentFieldRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        enrichment_field_id=enrichment_field_id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    enrichment_field_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EnrichmentFieldRep | EnrichmentFieldRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> EnrichmentFieldRep | Error2 | Error2 | ValidationFailure | None:
    """Update an enrichment field

     Updates an enrichment field.

    Args:
        enrichment_field_id (str):
        if_match (str | Unset):
        body (EnrichmentFieldRep): An enrichment field representation.
        body (EnrichmentFieldRep): An enrichment field representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichmentFieldRep | Error2 | Error2 | ValidationFailure
    """

    return sync_detailed(
        enrichment_field_id=enrichment_field_id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    enrichment_field_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EnrichmentFieldRep | EnrichmentFieldRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[EnrichmentFieldRep | Error2 | Error2 | ValidationFailure]:
    """Update an enrichment field

     Updates an enrichment field.

    Args:
        enrichment_field_id (str):
        if_match (str | Unset):
        body (EnrichmentFieldRep): An enrichment field representation.
        body (EnrichmentFieldRep): An enrichment field representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichmentFieldRep | Error2 | Error2 | ValidationFailure]
    """

    kwargs = _get_kwargs(
        enrichment_field_id=enrichment_field_id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    enrichment_field_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EnrichmentFieldRep | EnrichmentFieldRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> EnrichmentFieldRep | Error2 | Error2 | ValidationFailure | None:
    """Update an enrichment field

     Updates an enrichment field.

    Args:
        enrichment_field_id (str):
        if_match (str | Unset):
        body (EnrichmentFieldRep): An enrichment field representation.
        body (EnrichmentFieldRep): An enrichment field representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichmentFieldRep | Error2 | Error2 | ValidationFailure
    """

    return (
        await asyncio_detailed(
            enrichment_field_id=enrichment_field_id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed

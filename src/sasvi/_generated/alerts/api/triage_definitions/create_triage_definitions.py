# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_triage_definitions_accept_item import (
    CreateTriageDefinitionsAcceptItem,
)
from ...models.error_2 import Error2
from ...models.triage_definition_collection_rep import TriageDefinitionCollectionRep
from ...models.triage_definition_rep import TriageDefinitionRep
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: TriageDefinitionRep | TriageDefinitionCollectionRep | TriageDefinitionRep | Unset = UNSET,
    accept_item: CreateTriageDefinitionsAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/triageDefinitions",
    }

    if isinstance(body, TriageDefinitionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.triage.definition+json"
    if isinstance(body, TriageDefinitionCollectionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.collection+json"
    if isinstance(body, TriageDefinitionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Error2 | ValidationFailure | TriageDefinitionRep | None:
    if response.status_code == 201:
        response_201 = TriageDefinitionRep.from_dict(response.json())

        return response_201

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

    if response.status_code == 500:
        response_500 = errors.parse_error_model(Error2, response)

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | Error2 | ValidationFailure | TriageDefinitionRep]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TriageDefinitionRep | TriageDefinitionCollectionRep | TriageDefinitionRep | Unset = UNSET,
    accept_item: CreateTriageDefinitionsAcceptItem | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | TriageDefinitionRep]:
    """Create a triage definition

     Create or update a triage definition.

    Args:
        accept_item (CreateTriageDefinitionsAcceptItem | Unset):
        body (TriageDefinitionRep): A triage definition representation.
        body (TriageDefinitionCollectionRep): A collection of triage definitions.
        body (TriageDefinitionRep): A triage definition representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | TriageDefinitionRep]
    """

    kwargs = _get_kwargs(
        body=body,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: TriageDefinitionRep | TriageDefinitionCollectionRep | TriageDefinitionRep | Unset = UNSET,
    accept_item: CreateTriageDefinitionsAcceptItem | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | TriageDefinitionRep | None:
    """Create a triage definition

     Create or update a triage definition.

    Args:
        accept_item (CreateTriageDefinitionsAcceptItem | Unset):
        body (TriageDefinitionRep): A triage definition representation.
        body (TriageDefinitionCollectionRep): A collection of triage definitions.
        body (TriageDefinitionRep): A triage definition representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | TriageDefinitionRep
    """

    return sync_detailed(
        client=client,
        body=body,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TriageDefinitionRep | TriageDefinitionCollectionRep | TriageDefinitionRep | Unset = UNSET,
    accept_item: CreateTriageDefinitionsAcceptItem | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | TriageDefinitionRep]:
    """Create a triage definition

     Create or update a triage definition.

    Args:
        accept_item (CreateTriageDefinitionsAcceptItem | Unset):
        body (TriageDefinitionRep): A triage definition representation.
        body (TriageDefinitionCollectionRep): A collection of triage definitions.
        body (TriageDefinitionRep): A triage definition representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | TriageDefinitionRep]
    """

    kwargs = _get_kwargs(
        body=body,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TriageDefinitionRep | TriageDefinitionCollectionRep | TriageDefinitionRep | Unset = UNSET,
    accept_item: CreateTriageDefinitionsAcceptItem | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | TriageDefinitionRep | None:
    """Create a triage definition

     Create or update a triage definition.

    Args:
        accept_item (CreateTriageDefinitionsAcceptItem | Unset):
        body (TriageDefinitionRep): A triage definition representation.
        body (TriageDefinitionCollectionRep): A collection of triage definitions.
        body (TriageDefinitionRep): A triage definition representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | TriageDefinitionRep
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            accept_item=accept_item,
        )
    ).parsed

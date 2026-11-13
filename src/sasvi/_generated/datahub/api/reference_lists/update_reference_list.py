# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.reference_list import ReferenceList
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    reference_list_id: str,
    *,
    body: ReferenceList | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/admin/lists/{reference_list_id}".format(
            reference_list_id=quote(str(reference_list_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ReferenceList | SasError | None:
    if response.status_code == 200:
        response_200 = ReferenceList.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if response.status_code == 412:
        response_412 = errors.parse_error_model(SasError, response)

        return response_412

    if response.status_code == 428:
        response_428 = errors.parse_error_model(SasError, response)

        return response_428

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ReferenceList | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    reference_list_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReferenceList | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[ReferenceList | SasError]:
    """Update a reference list

     Updates a reference list by ID.

    Args:
        reference_list_id (str):
        if_match (str | Unset):
        body (ReferenceList | Unset): Represents a list of choices that the user can select as the
            value for a field. Common examples might include "Size" (small, medium, large) or "Color"
            (red, green, blue). In the first example, "Size" is the list and (small, medium, large)
            are items of that list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ReferenceList | SasError]
    """

    kwargs = _get_kwargs(
        reference_list_id=reference_list_id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    reference_list_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReferenceList | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> ReferenceList | SasError | None:
    """Update a reference list

     Updates a reference list by ID.

    Args:
        reference_list_id (str):
        if_match (str | Unset):
        body (ReferenceList | Unset): Represents a list of choices that the user can select as the
            value for a field. Common examples might include "Size" (small, medium, large) or "Color"
            (red, green, blue). In the first example, "Size" is the list and (small, medium, large)
            are items of that list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ReferenceList | SasError
    """

    return sync_detailed(
        reference_list_id=reference_list_id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    reference_list_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReferenceList | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[ReferenceList | SasError]:
    """Update a reference list

     Updates a reference list by ID.

    Args:
        reference_list_id (str):
        if_match (str | Unset):
        body (ReferenceList | Unset): Represents a list of choices that the user can select as the
            value for a field. Common examples might include "Size" (small, medium, large) or "Color"
            (red, green, blue). In the first example, "Size" is the list and (small, medium, large)
            are items of that list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ReferenceList | SasError]
    """

    kwargs = _get_kwargs(
        reference_list_id=reference_list_id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    reference_list_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReferenceList | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> ReferenceList | SasError | None:
    """Update a reference list

     Updates a reference list by ID.

    Args:
        reference_list_id (str):
        if_match (str | Unset):
        body (ReferenceList | Unset): Represents a list of choices that the user can select as the
            value for a field. Common examples might include "Size" (small, medium, large) or "Color"
            (red, green, blue). In the first example, "Size" is the list and (small, medium, large)
            are items of that list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ReferenceList | SasError
    """

    return (
        await asyncio_detailed(
            reference_list_id=reference_list_id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed

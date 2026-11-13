# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.queue_rep import QueueRep
from ...models.validation_failure import ValidationFailure
from ...types import UNSET, Response, Unset


def _get_kwargs(
    queue_id: str,
    *,
    body: QueueRep | QueueRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/queues/{queue_id}".format(
            queue_id=quote(str(queue_id), safe=""),
        ),
    }

    if isinstance(body, QueueRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.triage.queue+json"
    if isinstance(body, QueueRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | Error2 | ValidationFailure | QueueRep | None:
    if response.status_code == 200:
        response_200 = QueueRep.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | Error2 | ValidationFailure | QueueRep]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    queue_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: QueueRep | QueueRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | QueueRep]:
    """Update a queue

     Updates the queue with the given queue identifier.

    Args:
        queue_id (str):
        if_match (str | Unset):
        body (QueueRep): A queue representation.
        body (QueueRep): A queue representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | QueueRep]
    """

    kwargs = _get_kwargs(
        queue_id=queue_id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    queue_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: QueueRep | QueueRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | QueueRep | None:
    """Update a queue

     Updates the queue with the given queue identifier.

    Args:
        queue_id (str):
        if_match (str | Unset):
        body (QueueRep): A queue representation.
        body (QueueRep): A queue representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | QueueRep
    """

    return sync_detailed(
        queue_id=queue_id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    queue_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: QueueRep | QueueRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Response[Error2 | Error2 | ValidationFailure | QueueRep]:
    """Update a queue

     Updates the queue with the given queue identifier.

    Args:
        queue_id (str):
        if_match (str | Unset):
        body (QueueRep): A queue representation.
        body (QueueRep): A queue representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | Error2 | ValidationFailure | QueueRep]
    """

    kwargs = _get_kwargs(
        queue_id=queue_id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    queue_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: QueueRep | QueueRep | Unset = UNSET,
    if_match: str | Unset = UNSET,
) -> Error2 | Error2 | ValidationFailure | QueueRep | None:
    """Update a queue

     Updates the queue with the given queue identifier.

    Args:
        queue_id (str):
        if_match (str | Unset):
        body (QueueRep): A queue representation.
        body (QueueRep): A queue representation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | Error2 | ValidationFailure | QueueRep
    """

    return (
        await asyncio_detailed(
            queue_id=queue_id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed

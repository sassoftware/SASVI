# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...types import Response


def _get_kwargs(
    entity_name: str,
    entity_instance_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/processes/entityName/{entity_name}/entityInstanceId/{entity_instance_id}/resumed".format(
            entity_name=quote(str(entity_name), safe=""),
            entity_instance_id=quote(str(entity_instance_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Error2 | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
) -> Response[Any | Error2]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    entity_name: str,
    entity_instance_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error2]:
    """Resume a previously suspended workflow process by entity instance ID

     Resumes a previously suspended workflow process by entity instance ID.

    Args:
        entity_name (str):
        entity_instance_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        entity_name=entity_name,
        entity_instance_id=entity_instance_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entity_name: str,
    entity_instance_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error2 | None:
    """Resume a previously suspended workflow process by entity instance ID

     Resumes a previously suspended workflow process by entity instance ID.

    Args:
        entity_name (str):
        entity_instance_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return sync_detailed(
        entity_name=entity_name,
        entity_instance_id=entity_instance_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    entity_name: str,
    entity_instance_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error2]:
    """Resume a previously suspended workflow process by entity instance ID

     Resumes a previously suspended workflow process by entity instance ID.

    Args:
        entity_name (str):
        entity_instance_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        entity_name=entity_name,
        entity_instance_id=entity_instance_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_name: str,
    entity_instance_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error2 | None:
    """Resume a previously suspended workflow process by entity instance ID

     Resumes a previously suspended workflow process by entity instance ID.

    Args:
        entity_name (str):
        entity_instance_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return (
        await asyncio_detailed(
            entity_name=entity_name,
            entity_instance_id=entity_instance_id,
            client=client,
        )
    ).parsed

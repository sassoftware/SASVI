# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.job import Job
from ...models.sas_error import SasError
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: Job,
    new: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept"] = "application/json"

    params: dict[str, Any] = {}

    params["new"] = new

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/admin/asyncJobs",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Job | SasError | None:
    if response.status_code == 201:
        response_201 = Job.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Job | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Job,
    new: str,
) -> Response[Job | SasError]:
    """Create jobs to be executed on the server asynchronously

     Creates a job to be executed asynchronously on the server. Submitting indexing jobs through this
    endpoint is deprecated and will be removed in a future release. Submit indexing requests directly
    through Job Execution Service (JES) using the svi-indexer provider instead. This applies to both the
    legacy request format and the common job model selected by the new query parameter. Existing
    indexing requests remain supported during the deprecation period. PROCESS_ATTACHMENTS jobs, job
    monitoring, and cancellation are unchanged.

    Args:
        new (str):
        body (Job): A Job describes a bundle of work to be performed asynchronously. It consists
            of one or more Tasks.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Job | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        new=new,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: Job,
    new: str,
) -> Job | SasError | None:
    """Create jobs to be executed on the server asynchronously

     Creates a job to be executed asynchronously on the server. Submitting indexing jobs through this
    endpoint is deprecated and will be removed in a future release. Submit indexing requests directly
    through Job Execution Service (JES) using the svi-indexer provider instead. This applies to both the
    legacy request format and the common job model selected by the new query parameter. Existing
    indexing requests remain supported during the deprecation period. PROCESS_ATTACHMENTS jobs, job
    monitoring, and cancellation are unchanged.

    Args:
        new (str):
        body (Job): A Job describes a bundle of work to be performed asynchronously. It consists
            of one or more Tasks.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Job | SasError
    """

    return sync_detailed(
        client=client,
        body=body,
        new=new,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Job,
    new: str,
) -> Response[Job | SasError]:
    """Create jobs to be executed on the server asynchronously

     Creates a job to be executed asynchronously on the server. Submitting indexing jobs through this
    endpoint is deprecated and will be removed in a future release. Submit indexing requests directly
    through Job Execution Service (JES) using the svi-indexer provider instead. This applies to both the
    legacy request format and the common job model selected by the new query parameter. Existing
    indexing requests remain supported during the deprecation period. PROCESS_ATTACHMENTS jobs, job
    monitoring, and cancellation are unchanged.

    Args:
        new (str):
        body (Job): A Job describes a bundle of work to be performed asynchronously. It consists
            of one or more Tasks.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Job | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        new=new,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: Job,
    new: str,
) -> Job | SasError | None:
    """Create jobs to be executed on the server asynchronously

     Creates a job to be executed asynchronously on the server. Submitting indexing jobs through this
    endpoint is deprecated and will be removed in a future release. Submit indexing requests directly
    through Job Execution Service (JES) using the svi-indexer provider instead. This applies to both the
    legacy request format and the common job model selected by the new query parameter. Existing
    indexing requests remain supported during the deprecation period. PROCESS_ATTACHMENTS jobs, job
    monitoring, and cancellation are unchanged.

    Args:
        new (str):
        body (Job): A Job describes a bundle of work to be performed asynchronously. It consists
            of one or more Tasks.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Job | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            new=new,
        )
    ).parsed

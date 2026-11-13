# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.selection_rep import SelectionRep
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: SelectionRep | SelectionRep | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/processes/tasks/claimReleased/administrator",
    }

    if isinstance(body, SelectionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.workflow.selection+json"
    if isinstance(body, SelectionRep):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    *,
    client: AuthenticatedClient | Client,
    body: SelectionRep | SelectionRep | Unset = UNSET,
) -> Response[Any | Error2]:
    """Release a claim on a selection of workflow tasks by the workflow administrator

     Releases a claim on a selection of workflow tasks by the workflow administrator. This follows the
    same design as the existing /workflows/processes/tasks/claimReleased REST API. The requirement on
    this API is that the user must have the workflow administrator capability
    (svi.administration.workflows.process). This request allows for 100 selections.

    Args:
        body (SelectionRep): A representation of the selected element.
        body (SelectionRep): A representation of the selected element.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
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
    body: SelectionRep | SelectionRep | Unset = UNSET,
) -> Any | Error2 | None:
    """Release a claim on a selection of workflow tasks by the workflow administrator

     Releases a claim on a selection of workflow tasks by the workflow administrator. This follows the
    same design as the existing /workflows/processes/tasks/claimReleased REST API. The requirement on
    this API is that the user must have the workflow administrator capability
    (svi.administration.workflows.process). This request allows for 100 selections.

    Args:
        body (SelectionRep): A representation of the selected element.
        body (SelectionRep): A representation of the selected element.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SelectionRep | SelectionRep | Unset = UNSET,
) -> Response[Any | Error2]:
    """Release a claim on a selection of workflow tasks by the workflow administrator

     Releases a claim on a selection of workflow tasks by the workflow administrator. This follows the
    same design as the existing /workflows/processes/tasks/claimReleased REST API. The requirement on
    this API is that the user must have the workflow administrator capability
    (svi.administration.workflows.process). This request allows for 100 selections.

    Args:
        body (SelectionRep): A representation of the selected element.
        body (SelectionRep): A representation of the selected element.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error2]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SelectionRep | SelectionRep | Unset = UNSET,
) -> Any | Error2 | None:
    """Release a claim on a selection of workflow tasks by the workflow administrator

     Releases a claim on a selection of workflow tasks by the workflow administrator. This follows the
    same design as the existing /workflows/processes/tasks/claimReleased REST API. The requirement on
    this API is that the user must have the workflow administrator capability
    (svi.administration.workflows.process). This request allows for 100 selections.

    Args:
        body (SelectionRep): A representation of the selected element.
        body (SelectionRep): A representation of the selected element.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error2
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

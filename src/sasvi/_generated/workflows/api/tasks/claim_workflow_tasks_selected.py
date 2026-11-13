# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
import xml.etree.ElementTree as ET
from typing import Any, cast

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.selection_rep import SelectionRep
from ...types import UNSET, Response, Unset


def _parse_error_response(response: httpx2.Response) -> Error2:
    if not response.content or not response.content.strip():
        return Error2(
            http_status_code=response.status_code,
            version=2,
            message=f"HTTP {response.status_code}",
        )
    try:
        payload = response.json()
    except ValueError:
        content = response.text.strip()
        try:
            root = ET.fromstring(content)
        except ET.ParseError:
            root = None
        if root is not None:
            details = [
                detail.text.strip()
                for detail in root.findall("./details/detail")
                if detail.text and detail.text.strip()
            ]
            version_text = root.findtext("version")
            try:
                version = int(version_text) if version_text is not None else 2
            except ValueError:
                version = 2
            error_code_text = root.attrib.get("errorCode")
            try:
                error_code = (
                    int(error_code_text) if error_code_text is not None else 0
                )
            except ValueError:
                error_code = 0
            return Error2(
                http_status_code=response.status_code,
                version=version,
                message=(root.findtext("message") or content)[:512],
                id=root.attrib.get("id", ""),
                error_code=error_code,
                details=details,
            )
        return Error2(
            http_status_code=response.status_code,
            version=2,
            message=content[:512] or f"HTTP {response.status_code}",
        )
    return Error2.from_dict(payload)


def _get_kwargs(
    *,
    body: SelectionRep | SelectionRep | Unset = UNSET,
    assignee: str,
    vi_client_application: str | Unset = "desktop",
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(vi_client_application, Unset):
        headers["VI-Client-Application"] = vi_client_application

    params: dict[str, Any] = {}

    params["assignee"] = assignee

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/processes/tasks/claimed",
        "params": params,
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
        response_400 = _parse_error_response(response)

        return response_400

    if response.status_code == 500:
        response_500 = _parse_error_response(response)

        return response_500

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
    assignee: str,
    vi_client_application: str | Unset = "desktop",
) -> Response[Any | Error2]:
    """Claim a selection of workflow tasks

     Claims a selection of workflow tasks. This request allows for 100 selections.

    Args:
        assignee (str):
        vi_client_application (str | Unset):  Default: 'desktop'.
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
        assignee=assignee,
        vi_client_application=vi_client_application,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SelectionRep | SelectionRep | Unset = UNSET,
    assignee: str,
    vi_client_application: str | Unset = "desktop",
) -> Any | Error2 | None:
    """Claim a selection of workflow tasks

     Claims a selection of workflow tasks. This request allows for 100 selections.

    Args:
        assignee (str):
        vi_client_application (str | Unset):  Default: 'desktop'.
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
        assignee=assignee,
        vi_client_application=vi_client_application,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SelectionRep | SelectionRep | Unset = UNSET,
    assignee: str,
    vi_client_application: str | Unset = "desktop",
) -> Response[Any | Error2]:
    """Claim a selection of workflow tasks

     Claims a selection of workflow tasks. This request allows for 100 selections.

    Args:
        assignee (str):
        vi_client_application (str | Unset):  Default: 'desktop'.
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
        assignee=assignee,
        vi_client_application=vi_client_application,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SelectionRep | SelectionRep | Unset = UNSET,
    assignee: str,
    vi_client_application: str | Unset = "desktop",
) -> Any | Error2 | None:
    """Claim a selection of workflow tasks

     Claims a selection of workflow tasks. This request allows for 100 selections.

    Args:
        assignee (str):
        vi_client_application (str | Unset):  Default: 'desktop'.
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
            assignee=assignee,
            vi_client_application=vi_client_application,
        )
    ).parsed

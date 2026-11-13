# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_2 import Error2
from ...models.workflow_instance_context_rep import WorkflowInstanceContextRep
from ...models.workflow_process_rep_resource_collection import WorkflowProcessRepResourceCollection
from ...types import UNSET, Response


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
    workflow_name: str,
    *,
    body: list[WorkflowInstanceContextRep] | list[WorkflowInstanceContextRep] | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/processes/workflowName/{workflow_name}".format(
            workflow_name=quote(str(workflow_name), safe=""),
        ),
    }

    if isinstance(body, list):
        _kwargs["json"] = []
        for body_item_data in body:
            body_item = body_item_data.to_dict()
            _kwargs["json"].append(body_item)

        headers["Content-Type"] = "application/vnd.sas.investigation.workflow.instance.context+json"
    if isinstance(body, list):
        _kwargs["json"] = []
        for body_item_data in body:
            body_item = body_item_data.to_dict()
            _kwargs["json"].append(body_item)

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Error2 | WorkflowProcessRepResourceCollection | None:
    if response.status_code == 200:
        response_200 = WorkflowProcessRepResourceCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = _parse_error_response(response)

        return response_400

    if response.status_code == 404:
        response_404 = _parse_error_response(response)

        return response_404

    if response.status_code == 500:
        response_500 = _parse_error_response(response)

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Error2 | WorkflowProcessRepResourceCollection]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    workflow_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: list[WorkflowInstanceContextRep] | list[WorkflowInstanceContextRep] | Unset = UNSET,
) -> Response[Error2 | WorkflowProcessRepResourceCollection]:
    """Start a workflow definition process instance

     Starts a workflow definition process instance.

    Args:
        workflow_name (str):
        body (list[WorkflowInstanceContextRep]):
        body (list[WorkflowInstanceContextRep]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | WorkflowProcessRepResourceCollection]
    """

    kwargs = _get_kwargs(
        workflow_name=workflow_name,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workflow_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: list[WorkflowInstanceContextRep] | list[WorkflowInstanceContextRep] | Unset = UNSET,
) -> Error2 | WorkflowProcessRepResourceCollection | None:
    """Start a workflow definition process instance

     Starts a workflow definition process instance.

    Args:
        workflow_name (str):
        body (list[WorkflowInstanceContextRep]):
        body (list[WorkflowInstanceContextRep]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | WorkflowProcessRepResourceCollection
    """

    return sync_detailed(
        workflow_name=workflow_name,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    workflow_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: list[WorkflowInstanceContextRep] | list[WorkflowInstanceContextRep] | Unset = UNSET,
) -> Response[Error2 | WorkflowProcessRepResourceCollection]:
    """Start a workflow definition process instance

     Starts a workflow definition process instance.

    Args:
        workflow_name (str):
        body (list[WorkflowInstanceContextRep]):
        body (list[WorkflowInstanceContextRep]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error2 | WorkflowProcessRepResourceCollection]
    """

    kwargs = _get_kwargs(
        workflow_name=workflow_name,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workflow_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: list[WorkflowInstanceContextRep] | list[WorkflowInstanceContextRep] | Unset = UNSET,
) -> Error2 | WorkflowProcessRepResourceCollection | None:
    """Start a workflow definition process instance

     Starts a workflow definition process instance.

    Args:
        workflow_name (str):
        body (list[WorkflowInstanceContextRep]):
        body (list[WorkflowInstanceContextRep]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error2 | WorkflowProcessRepResourceCollection
    """

    return (
        await asyncio_detailed(
            workflow_name=workflow_name,
            client=client,
            body=body,
        )
    ).parsed

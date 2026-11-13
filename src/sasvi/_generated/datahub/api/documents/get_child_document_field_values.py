# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.field_value_collection import FieldValueCollection
from ...models.sas_error import SasError
from ...types import UNSET, Response


def _get_kwargs(
    object_type_name: str,
    document_id: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    field_name: list[str],
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_field_name = field_name

    params["fieldName"] = json_field_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/documents/{object_type_name}/{document_id}/children/{child_doc_type}/{child_doc_id}/fields".format(
            object_type_name=quote(str(object_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
            child_doc_type=quote(str(child_doc_type), safe=""),
            child_doc_id=quote(str(child_doc_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> FieldValueCollection | SasError | None:
    if response.status_code == 200:
        response_200 = FieldValueCollection.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[FieldValueCollection | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    object_type_name: str,
    document_id: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    field_name: list[str],
) -> Response[FieldValueCollection | SasError]:
    """Get field values for child document

     Retrieves a representation of multiple fields values for a child document. If any of the fields is
    configured for masking, and if the requesting user is authorized to reveal the value of the masked
    field, the raw unmasked value of the field is returned. If any of the fields is configured for
    masking and the requesting user is not authorized to reveal the value of the masked field, the value
    will be omitted from the response.

    Args:
        object_type_name (str):
        document_id (str):
        child_doc_type (str):
        child_doc_id (str):
        field_name (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FieldValueCollection | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        child_doc_type=child_doc_type,
        child_doc_id=child_doc_id,
        field_name=field_name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    object_type_name: str,
    document_id: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    field_name: list[str],
) -> FieldValueCollection | SasError | None:
    """Get field values for child document

     Retrieves a representation of multiple fields values for a child document. If any of the fields is
    configured for masking, and if the requesting user is authorized to reveal the value of the masked
    field, the raw unmasked value of the field is returned. If any of the fields is configured for
    masking and the requesting user is not authorized to reveal the value of the masked field, the value
    will be omitted from the response.

    Args:
        object_type_name (str):
        document_id (str):
        child_doc_type (str):
        child_doc_id (str):
        field_name (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FieldValueCollection | SasError
    """

    return sync_detailed(
        object_type_name=object_type_name,
        document_id=document_id,
        child_doc_type=child_doc_type,
        child_doc_id=child_doc_id,
        client=client,
        field_name=field_name,
    ).parsed


async def asyncio_detailed(
    object_type_name: str,
    document_id: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    field_name: list[str],
) -> Response[FieldValueCollection | SasError]:
    """Get field values for child document

     Retrieves a representation of multiple fields values for a child document. If any of the fields is
    configured for masking, and if the requesting user is authorized to reveal the value of the masked
    field, the raw unmasked value of the field is returned. If any of the fields is configured for
    masking and the requesting user is not authorized to reveal the value of the masked field, the value
    will be omitted from the response.

    Args:
        object_type_name (str):
        document_id (str):
        child_doc_type (str):
        child_doc_id (str):
        field_name (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FieldValueCollection | SasError]
    """

    kwargs = _get_kwargs(
        object_type_name=object_type_name,
        document_id=document_id,
        child_doc_type=child_doc_type,
        child_doc_id=child_doc_id,
        field_name=field_name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    object_type_name: str,
    document_id: str,
    child_doc_type: str,
    child_doc_id: str,
    *,
    client: AuthenticatedClient | Client,
    field_name: list[str],
) -> FieldValueCollection | SasError | None:
    """Get field values for child document

     Retrieves a representation of multiple fields values for a child document. If any of the fields is
    configured for masking, and if the requesting user is authorized to reveal the value of the masked
    field, the raw unmasked value of the field is returned. If any of the fields is configured for
    masking and the requesting user is not authorized to reveal the value of the masked field, the value
    will be omitted from the response.

    Args:
        object_type_name (str):
        document_id (str):
        child_doc_type (str):
        child_doc_id (str):
        field_name (list[str]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FieldValueCollection | SasError
    """

    return (
        await asyncio_detailed(
            object_type_name=object_type_name,
            document_id=document_id,
            child_doc_type=child_doc_type,
            child_doc_id=child_doc_id,
            client=client,
            field_name=field_name,
        )
    ).parsed

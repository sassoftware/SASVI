# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_document_patch_item_collection import BulkDocumentPatchItemCollection
from ...models.bulk_operation_result_collection import BulkOperationResultCollection
from ...models.patch_bulk_documents_accept_item import (
    PatchBulkDocumentsAcceptItem,
)
from ...models.patch_bulk_documents_content_item_type import (
    PatchBulkDocumentsContentItemType,
)
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    root_entity_type_name: str,
    root_document_id: str,
    *,
    body: BulkDocumentPatchItemCollection | BulkDocumentPatchItemCollection | Unset = UNSET,
    manually_manage_locks: bool | Unset = False,
    content_item_type: PatchBulkDocumentsContentItemType | Unset = UNSET,
    accept_item: PatchBulkDocumentsAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(content_item_type, Unset):
        headers["Content-Item-Type"] = str(content_item_type)

    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["manuallyManageLocks"] = manually_manage_locks

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/documents/{root_entity_type_name}/{root_document_id}/bulk".format(
            root_entity_type_name=quote(str(root_entity_type_name), safe=""),
            root_document_id=quote(str(root_document_id), safe=""),
        ),
        "params": params,
    }

    if isinstance(body, BulkDocumentPatchItemCollection):
        if not isinstance(body, Unset):
            _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"
    if isinstance(body, BulkDocumentPatchItemCollection):
        if not isinstance(body, Unset):
            _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.collection+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> BulkOperationResultCollection | SasError | None:
    if response.status_code == 200:
        response_200 = BulkOperationResultCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if response.status_code == 412:
        response_412 = errors.parse_error_model(SasError, response)

        return response_412

    if response.status_code == 415:
        response_415 = errors.parse_error_model(SasError, response)

        return response_415

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[BulkOperationResultCollection | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    root_entity_type_name: str,
    root_document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: BulkDocumentPatchItemCollection | BulkDocumentPatchItemCollection | Unset = UNSET,
    manually_manage_locks: bool | Unset = False,
    content_item_type: PatchBulkDocumentsContentItemType | Unset = UNSET,
    accept_item: PatchBulkDocumentsAcceptItem | Unset = UNSET,
) -> Response[BulkOperationResultCollection | SasError]:
    """Bulk patch multiple documents

     Partially updates multiple documents in a single request. This endpoint reduces the number of
    round trips required to update multiple documents by allowing the client to send only the changed
    fields rather than the full document content.

    The root document, specified in the path, serves as an organizational anchor for the patches.
    Conceptually, it represents the page the user is currently viewing. The root document is not
    required to be related to the documents specified in the request body — any document the user
    has permission to modify can be patched.

    Patches are represented as JSON Patch objects. For more information, see
    [jsonpatch.com](https://jsonpatch.com).

    Only update operations are supported. The following JSON Patch operations are allowed:
    - `add`
    - `remove`
    - `replace`

    A document can only be referenced once in the collection of bulk patch operations.

    To manually control document lock acquisition and release, use the `manuallyManageLocks`
    query parameter.

    To include the full updated document in the response, use the `Accept-Item` header.

    Args:
        root_entity_type_name (str):
        root_document_id (str):
        manually_manage_locks (bool | Unset):  Default: False.
        content_item_type (PatchBulkDocumentsContentItemType | Unset):
        accept_item (PatchBulkDocumentsAcceptItem | Unset):
        body (BulkDocumentPatchItemCollection | Unset): A collection of bulk document patch items.
            Each item identifies a document and the JSON Patch operations to apply to it.
        body (BulkDocumentPatchItemCollection | Unset): A collection of bulk document patch items.
            Each item identifies a document and the JSON Patch operations to apply to it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkOperationResultCollection | SasError]
    """

    kwargs = _get_kwargs(
        root_entity_type_name=root_entity_type_name,
        root_document_id=root_document_id,
        body=body,
        manually_manage_locks=manually_manage_locks,
        content_item_type=content_item_type,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    root_entity_type_name: str,
    root_document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: BulkDocumentPatchItemCollection | BulkDocumentPatchItemCollection | Unset = UNSET,
    manually_manage_locks: bool | Unset = False,
    content_item_type: PatchBulkDocumentsContentItemType | Unset = UNSET,
    accept_item: PatchBulkDocumentsAcceptItem | Unset = UNSET,
) -> BulkOperationResultCollection | SasError | None:
    """Bulk patch multiple documents

     Partially updates multiple documents in a single request. This endpoint reduces the number of
    round trips required to update multiple documents by allowing the client to send only the changed
    fields rather than the full document content.

    The root document, specified in the path, serves as an organizational anchor for the patches.
    Conceptually, it represents the page the user is currently viewing. The root document is not
    required to be related to the documents specified in the request body — any document the user
    has permission to modify can be patched.

    Patches are represented as JSON Patch objects. For more information, see
    [jsonpatch.com](https://jsonpatch.com).

    Only update operations are supported. The following JSON Patch operations are allowed:
    - `add`
    - `remove`
    - `replace`

    A document can only be referenced once in the collection of bulk patch operations.

    To manually control document lock acquisition and release, use the `manuallyManageLocks`
    query parameter.

    To include the full updated document in the response, use the `Accept-Item` header.

    Args:
        root_entity_type_name (str):
        root_document_id (str):
        manually_manage_locks (bool | Unset):  Default: False.
        content_item_type (PatchBulkDocumentsContentItemType | Unset):
        accept_item (PatchBulkDocumentsAcceptItem | Unset):
        body (BulkDocumentPatchItemCollection | Unset): A collection of bulk document patch items.
            Each item identifies a document and the JSON Patch operations to apply to it.
        body (BulkDocumentPatchItemCollection | Unset): A collection of bulk document patch items.
            Each item identifies a document and the JSON Patch operations to apply to it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkOperationResultCollection | SasError
    """

    return sync_detailed(
        root_entity_type_name=root_entity_type_name,
        root_document_id=root_document_id,
        client=client,
        body=body,
        manually_manage_locks=manually_manage_locks,
        content_item_type=content_item_type,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    root_entity_type_name: str,
    root_document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: BulkDocumentPatchItemCollection | BulkDocumentPatchItemCollection | Unset = UNSET,
    manually_manage_locks: bool | Unset = False,
    content_item_type: PatchBulkDocumentsContentItemType | Unset = UNSET,
    accept_item: PatchBulkDocumentsAcceptItem | Unset = UNSET,
) -> Response[BulkOperationResultCollection | SasError]:
    """Bulk patch multiple documents

     Partially updates multiple documents in a single request. This endpoint reduces the number of
    round trips required to update multiple documents by allowing the client to send only the changed
    fields rather than the full document content.

    The root document, specified in the path, serves as an organizational anchor for the patches.
    Conceptually, it represents the page the user is currently viewing. The root document is not
    required to be related to the documents specified in the request body — any document the user
    has permission to modify can be patched.

    Patches are represented as JSON Patch objects. For more information, see
    [jsonpatch.com](https://jsonpatch.com).

    Only update operations are supported. The following JSON Patch operations are allowed:
    - `add`
    - `remove`
    - `replace`

    A document can only be referenced once in the collection of bulk patch operations.

    To manually control document lock acquisition and release, use the `manuallyManageLocks`
    query parameter.

    To include the full updated document in the response, use the `Accept-Item` header.

    Args:
        root_entity_type_name (str):
        root_document_id (str):
        manually_manage_locks (bool | Unset):  Default: False.
        content_item_type (PatchBulkDocumentsContentItemType | Unset):
        accept_item (PatchBulkDocumentsAcceptItem | Unset):
        body (BulkDocumentPatchItemCollection | Unset): A collection of bulk document patch items.
            Each item identifies a document and the JSON Patch operations to apply to it.
        body (BulkDocumentPatchItemCollection | Unset): A collection of bulk document patch items.
            Each item identifies a document and the JSON Patch operations to apply to it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkOperationResultCollection | SasError]
    """

    kwargs = _get_kwargs(
        root_entity_type_name=root_entity_type_name,
        root_document_id=root_document_id,
        body=body,
        manually_manage_locks=manually_manage_locks,
        content_item_type=content_item_type,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    root_entity_type_name: str,
    root_document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: BulkDocumentPatchItemCollection | BulkDocumentPatchItemCollection | Unset = UNSET,
    manually_manage_locks: bool | Unset = False,
    content_item_type: PatchBulkDocumentsContentItemType | Unset = UNSET,
    accept_item: PatchBulkDocumentsAcceptItem | Unset = UNSET,
) -> BulkOperationResultCollection | SasError | None:
    """Bulk patch multiple documents

     Partially updates multiple documents in a single request. This endpoint reduces the number of
    round trips required to update multiple documents by allowing the client to send only the changed
    fields rather than the full document content.

    The root document, specified in the path, serves as an organizational anchor for the patches.
    Conceptually, it represents the page the user is currently viewing. The root document is not
    required to be related to the documents specified in the request body — any document the user
    has permission to modify can be patched.

    Patches are represented as JSON Patch objects. For more information, see
    [jsonpatch.com](https://jsonpatch.com).

    Only update operations are supported. The following JSON Patch operations are allowed:
    - `add`
    - `remove`
    - `replace`

    A document can only be referenced once in the collection of bulk patch operations.

    To manually control document lock acquisition and release, use the `manuallyManageLocks`
    query parameter.

    To include the full updated document in the response, use the `Accept-Item` header.

    Args:
        root_entity_type_name (str):
        root_document_id (str):
        manually_manage_locks (bool | Unset):  Default: False.
        content_item_type (PatchBulkDocumentsContentItemType | Unset):
        accept_item (PatchBulkDocumentsAcceptItem | Unset):
        body (BulkDocumentPatchItemCollection | Unset): A collection of bulk document patch items.
            Each item identifies a document and the JSON Patch operations to apply to it.
        body (BulkDocumentPatchItemCollection | Unset): A collection of bulk document patch items.
            Each item identifies a document and the JSON Patch operations to apply to it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkOperationResultCollection | SasError
    """

    return (
        await asyncio_detailed(
            root_entity_type_name=root_entity_type_name,
            root_document_id=root_document_id,
            client=client,
            body=body,
            manually_manage_locks=manually_manage_locks,
            content_item_type=content_item_type,
            accept_item=accept_item,
        )
    ).parsed

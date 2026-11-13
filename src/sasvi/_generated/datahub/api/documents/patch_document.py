# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.enriched_document import EnrichedDocument
from ...models.json_patch_add_operation import JsonPatchAddOperation
from ...models.json_patch_copy_operation import JsonPatchCopyOperation
from ...models.json_patch_move_operation import JsonPatchMoveOperation
from ...models.json_patch_remove_operation import JsonPatchRemoveOperation
from ...models.json_patch_replace_operation import JsonPatchReplaceOperation
from ...models.json_patch_test_operation import JsonPatchTestOperation
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entity_type_name: str,
    document_id: str,
    *,
    body: list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | Unset = UNSET,
    if_match: int | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept"] = "application/json"
    if not isinstance(if_match, Unset):
        headers["If-Match"] = str(if_match)

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/documents/{entity_type_name}/{document_id}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
    }

    if isinstance(body, list):
        if not isinstance(body, Unset):
            _kwargs["json"] = []
            for componentsschemasjson_patch_item_data in body:
                componentsschemasjson_patch_item: dict[str, Any]
                if isinstance(componentsschemasjson_patch_item_data, JsonPatchAddOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                elif isinstance(componentsschemasjson_patch_item_data, JsonPatchReplaceOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                elif isinstance(componentsschemasjson_patch_item_data, JsonPatchTestOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                elif isinstance(componentsschemasjson_patch_item_data, JsonPatchRemoveOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                elif isinstance(componentsschemasjson_patch_item_data, JsonPatchMoveOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                else:
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )

                _kwargs["json"].append(componentsschemasjson_patch_item)

        headers["Content-Type"] = "application/json"
    if isinstance(body, list):
        if not isinstance(body, Unset):
            _kwargs["json"] = []
            for componentsschemasjson_patch_item_data in body:
                componentsschemasjson_patch_item: dict[str, Any]
                if isinstance(componentsschemasjson_patch_item_data, JsonPatchAddOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                elif isinstance(componentsschemasjson_patch_item_data, JsonPatchReplaceOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                elif isinstance(componentsschemasjson_patch_item_data, JsonPatchTestOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                elif isinstance(componentsschemasjson_patch_item_data, JsonPatchRemoveOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                elif isinstance(componentsschemasjson_patch_item_data, JsonPatchMoveOperation):
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )
                else:
                    componentsschemasjson_patch_item = (
                        componentsschemasjson_patch_item_data.to_dict()
                    )

                _kwargs["json"].append(componentsschemasjson_patch_item)

        headers["Content-Type"] = "application/json-patch+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> EnrichedDocument | SasError | None:
    if response.status_code == 200:
        response_200 = EnrichedDocument.from_dict(response.json())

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

    if response.status_code == 428:
        response_428 = errors.parse_error_model(SasError, response)

        return response_428

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[EnrichedDocument | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | Unset = UNSET,
    if_match: int | Unset = UNSET,
) -> Response[EnrichedDocument | SasError]:
    """Patch a document

     Applies a patch to a document. This enables a client to make changes to a document without needing
    to load the entire document. The request body contains a description of the changes to be made to
    the document, which is represented by a json-patch object. For more information about json-patch,
    refer to [jsonpatch.com](https://jsonpatch.com).

    Args:
        entity_type_name (str):
        document_id (str):
        if_match (int | Unset):
        body (list[JsonPatchAddOperation | JsonPatchCopyOperation | JsonPatchMoveOperation |
            JsonPatchRemoveOperation | JsonPatchReplaceOperation | JsonPatchTestOperation] | Unset): A
            specification of changes to make to an object. It consists of an array of patch
            operations.
        body (list[JsonPatchAddOperation | JsonPatchCopyOperation | JsonPatchMoveOperation |
            JsonPatchRemoveOperation | JsonPatchReplaceOperation | JsonPatchTestOperation] | Unset): A
            specification of changes to make to an object. It consists of an array of patch
            operations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocument | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | Unset = UNSET,
    if_match: int | Unset = UNSET,
) -> EnrichedDocument | SasError | None:
    """Patch a document

     Applies a patch to a document. This enables a client to make changes to a document without needing
    to load the entire document. The request body contains a description of the changes to be made to
    the document, which is represented by a json-patch object. For more information about json-patch,
    refer to [jsonpatch.com](https://jsonpatch.com).

    Args:
        entity_type_name (str):
        document_id (str):
        if_match (int | Unset):
        body (list[JsonPatchAddOperation | JsonPatchCopyOperation | JsonPatchMoveOperation |
            JsonPatchRemoveOperation | JsonPatchReplaceOperation | JsonPatchTestOperation] | Unset): A
            specification of changes to make to an object. It consists of an array of patch
            operations.
        body (list[JsonPatchAddOperation | JsonPatchCopyOperation | JsonPatchMoveOperation |
            JsonPatchRemoveOperation | JsonPatchReplaceOperation | JsonPatchTestOperation] | Unset): A
            specification of changes to make to an object. It consists of an array of patch
            operations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichedDocument | SasError
    """

    return sync_detailed(
        entity_type_name=entity_type_name,
        document_id=document_id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | Unset = UNSET,
    if_match: int | Unset = UNSET,
) -> Response[EnrichedDocument | SasError]:
    """Patch a document

     Applies a patch to a document. This enables a client to make changes to a document without needing
    to load the entire document. The request body contains a description of the changes to be made to
    the document, which is represented by a json-patch object. For more information about json-patch,
    refer to [jsonpatch.com](https://jsonpatch.com).

    Args:
        entity_type_name (str):
        document_id (str):
        if_match (int | Unset):
        body (list[JsonPatchAddOperation | JsonPatchCopyOperation | JsonPatchMoveOperation |
            JsonPatchRemoveOperation | JsonPatchReplaceOperation | JsonPatchTestOperation] | Unset): A
            specification of changes to make to an object. It consists of an array of patch
            operations.
        body (list[JsonPatchAddOperation | JsonPatchCopyOperation | JsonPatchMoveOperation |
            JsonPatchRemoveOperation | JsonPatchReplaceOperation | JsonPatchTestOperation] | Unset): A
            specification of changes to make to an object. It consists of an array of patch
            operations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocument | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        document_id=document_id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_name: str,
    document_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | list[
        JsonPatchAddOperation
        | JsonPatchCopyOperation
        | JsonPatchMoveOperation
        | JsonPatchRemoveOperation
        | JsonPatchReplaceOperation
        | JsonPatchTestOperation
    ]
    | Unset = UNSET,
    if_match: int | Unset = UNSET,
) -> EnrichedDocument | SasError | None:
    """Patch a document

     Applies a patch to a document. This enables a client to make changes to a document without needing
    to load the entire document. The request body contains a description of the changes to be made to
    the document, which is represented by a json-patch object. For more information about json-patch,
    refer to [jsonpatch.com](https://jsonpatch.com).

    Args:
        entity_type_name (str):
        document_id (str):
        if_match (int | Unset):
        body (list[JsonPatchAddOperation | JsonPatchCopyOperation | JsonPatchMoveOperation |
            JsonPatchRemoveOperation | JsonPatchReplaceOperation | JsonPatchTestOperation] | Unset): A
            specification of changes to make to an object. It consists of an array of patch
            operations.
        body (list[JsonPatchAddOperation | JsonPatchCopyOperation | JsonPatchMoveOperation |
            JsonPatchRemoveOperation | JsonPatchReplaceOperation | JsonPatchTestOperation] | Unset): A
            specification of changes to make to an object. It consists of an array of patch
            operations.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichedDocument | SasError
    """

    return (
        await asyncio_detailed(
            entity_type_name=entity_type_name,
            document_id=document_id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed

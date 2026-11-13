# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_operation_result_collection import BulkOperationResultCollection
from ...models.bulk_upload_internal_documents_content_item_type import (
    BulkUploadInternalDocumentsContentItemType,
)
from ...models.sas_collection import SasCollection
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SasCollection | Unset = UNSET,
    content_item_type: BulkUploadInternalDocumentsContentItemType | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(content_item_type, Unset):
        headers["Content-Item-Type"] = str(content_item_type)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/documents/bulk",
    }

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

    if response.status_code == 201:
        response_201 = BulkOperationResultCollection.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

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
    *,
    client: AuthenticatedClient | Client,
    body: SasCollection | Unset = UNSET,
    content_item_type: BulkUploadInternalDocumentsContentItemType | Unset = UNSET,
) -> Response[BulkOperationResultCollection | SasError]:
    """Bulk create and update documents

     Creates and updates internal documents in bulk. The input is a list of document objects. Each
    document represents
    either a Create or Update operation, depending on its form. The output is a list of operation
    summary results.

    The input for the request is a SAS collection, which looks like the following:
      ```json
      {
        "items":[...]
      }
      ```
    Each element in "items" represents a series of records to be inserted or updated. If a given record
    includes a primary
    key, then it is treated as an update. Otherwise, it is a Create operation. All locks, unlocks,
    creates,
    and updates are processed internally by the server.

    The response from the request is another SAS collection with summary results for each item that was
    sent.
    Result items are in the same order as the input collection. This is especially important if you need
    to capture the newly generated primary keys of values that were inserted. If there is a problem,
    there will
    be an "error" property in the results for the item that had issues. If some items return errors, it
    does
    not prevent other valid records from being successfully processed.

    Args:
        content_item_type (BulkUploadInternalDocumentsContentItemType | Unset):
        body (SasCollection | Unset): This is a base schema that is used to define paginated
            collections of resources. It is based on http://{SAS API
            Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can extend
            this base schema by adding an "items" array property.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkOperationResultCollection | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        content_item_type=content_item_type,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SasCollection | Unset = UNSET,
    content_item_type: BulkUploadInternalDocumentsContentItemType | Unset = UNSET,
) -> BulkOperationResultCollection | SasError | None:
    """Bulk create and update documents

     Creates and updates internal documents in bulk. The input is a list of document objects. Each
    document represents
    either a Create or Update operation, depending on its form. The output is a list of operation
    summary results.

    The input for the request is a SAS collection, which looks like the following:
      ```json
      {
        "items":[...]
      }
      ```
    Each element in "items" represents a series of records to be inserted or updated. If a given record
    includes a primary
    key, then it is treated as an update. Otherwise, it is a Create operation. All locks, unlocks,
    creates,
    and updates are processed internally by the server.

    The response from the request is another SAS collection with summary results for each item that was
    sent.
    Result items are in the same order as the input collection. This is especially important if you need
    to capture the newly generated primary keys of values that were inserted. If there is a problem,
    there will
    be an "error" property in the results for the item that had issues. If some items return errors, it
    does
    not prevent other valid records from being successfully processed.

    Args:
        content_item_type (BulkUploadInternalDocumentsContentItemType | Unset):
        body (SasCollection | Unset): This is a base schema that is used to define paginated
            collections of resources. It is based on http://{SAS API
            Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can extend
            this base schema by adding an "items" array property.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkOperationResultCollection | SasError
    """

    return sync_detailed(
        client=client,
        body=body,
        content_item_type=content_item_type,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SasCollection | Unset = UNSET,
    content_item_type: BulkUploadInternalDocumentsContentItemType | Unset = UNSET,
) -> Response[BulkOperationResultCollection | SasError]:
    """Bulk create and update documents

     Creates and updates internal documents in bulk. The input is a list of document objects. Each
    document represents
    either a Create or Update operation, depending on its form. The output is a list of operation
    summary results.

    The input for the request is a SAS collection, which looks like the following:
      ```json
      {
        "items":[...]
      }
      ```
    Each element in "items" represents a series of records to be inserted or updated. If a given record
    includes a primary
    key, then it is treated as an update. Otherwise, it is a Create operation. All locks, unlocks,
    creates,
    and updates are processed internally by the server.

    The response from the request is another SAS collection with summary results for each item that was
    sent.
    Result items are in the same order as the input collection. This is especially important if you need
    to capture the newly generated primary keys of values that were inserted. If there is a problem,
    there will
    be an "error" property in the results for the item that had issues. If some items return errors, it
    does
    not prevent other valid records from being successfully processed.

    Args:
        content_item_type (BulkUploadInternalDocumentsContentItemType | Unset):
        body (SasCollection | Unset): This is a base schema that is used to define paginated
            collections of resources. It is based on http://{SAS API
            Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can extend
            this base schema by adding an "items" array property.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkOperationResultCollection | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
        content_item_type=content_item_type,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SasCollection | Unset = UNSET,
    content_item_type: BulkUploadInternalDocumentsContentItemType | Unset = UNSET,
) -> BulkOperationResultCollection | SasError | None:
    """Bulk create and update documents

     Creates and updates internal documents in bulk. The input is a list of document objects. Each
    document represents
    either a Create or Update operation, depending on its form. The output is a list of operation
    summary results.

    The input for the request is a SAS collection, which looks like the following:
      ```json
      {
        "items":[...]
      }
      ```
    Each element in "items" represents a series of records to be inserted or updated. If a given record
    includes a primary
    key, then it is treated as an update. Otherwise, it is a Create operation. All locks, unlocks,
    creates,
    and updates are processed internally by the server.

    The response from the request is another SAS collection with summary results for each item that was
    sent.
    Result items are in the same order as the input collection. This is especially important if you need
    to capture the newly generated primary keys of values that were inserted. If there is a problem,
    there will
    be an "error" property in the results for the item that had issues. If some items return errors, it
    does
    not prevent other valid records from being successfully processed.

    Args:
        content_item_type (BulkUploadInternalDocumentsContentItemType | Unset):
        body (SasCollection | Unset): This is a base schema that is used to define paginated
            collections of resources. It is based on http://{SAS API
            Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can extend
            this base schema by adding an "items" array property.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkOperationResultCollection | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            content_item_type=content_item_type,
        )
    ).parsed

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.link_bulk_operation_result_collection import LinkBulkOperationResultCollection
from ...models.sas_collection import SasCollection
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SasCollection | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["Accept"] = "application/json"

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/links/bulk",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/vnd.sas.collection+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> LinkBulkOperationResultCollection | SasError | None:
    if response.status_code == 200:
        response_200 = LinkBulkOperationResultCollection.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[LinkBulkOperationResultCollection | SasError]:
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
) -> Response[LinkBulkOperationResultCollection | SasError]:
    """Bulk Create and Update links

     Creates and Updates internal links in bulk. The input is a list of link objects. Each link
    represents either a Create or Update operation, depending on its form. The output is a list of
    operation summary results.
    The input for the request is a SAS collection, which looks like the following:
      ```json
      {
        "items":[...]
      }
      ```
    Each element in "items" represents a series of records to be inserted or updated. If a specified
    record includes a link id, then it is treated as an Update operation. Otherwise, it is a Create
    operation. All Create and Update operations are processed internally by the server.
    The response from the request is another SAS collection with summary results for each item that was
    sent. Result items are in the same order as the input collection. If there is a problem, there will
    be an "error" property in the results for the item that had issues. If some items return errors, it
    does not prevent other valid records from being successfully processed.

    Args:
        body (SasCollection | Unset): This is a base schema that is used to define paginated
            collections of resources. It is based on http://{SAS API
            Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can extend
            this base schema by adding an "items" array property.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[LinkBulkOperationResultCollection | SasError]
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
    body: SasCollection | Unset = UNSET,
) -> LinkBulkOperationResultCollection | SasError | None:
    """Bulk Create and Update links

     Creates and Updates internal links in bulk. The input is a list of link objects. Each link
    represents either a Create or Update operation, depending on its form. The output is a list of
    operation summary results.
    The input for the request is a SAS collection, which looks like the following:
      ```json
      {
        "items":[...]
      }
      ```
    Each element in "items" represents a series of records to be inserted or updated. If a specified
    record includes a link id, then it is treated as an Update operation. Otherwise, it is a Create
    operation. All Create and Update operations are processed internally by the server.
    The response from the request is another SAS collection with summary results for each item that was
    sent. Result items are in the same order as the input collection. If there is a problem, there will
    be an "error" property in the results for the item that had issues. If some items return errors, it
    does not prevent other valid records from being successfully processed.

    Args:
        body (SasCollection | Unset): This is a base schema that is used to define paginated
            collections of resources. It is based on http://{SAS API
            Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can extend
            this base schema by adding an "items" array property.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        LinkBulkOperationResultCollection | SasError
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SasCollection | Unset = UNSET,
) -> Response[LinkBulkOperationResultCollection | SasError]:
    """Bulk Create and Update links

     Creates and Updates internal links in bulk. The input is a list of link objects. Each link
    represents either a Create or Update operation, depending on its form. The output is a list of
    operation summary results.
    The input for the request is a SAS collection, which looks like the following:
      ```json
      {
        "items":[...]
      }
      ```
    Each element in "items" represents a series of records to be inserted or updated. If a specified
    record includes a link id, then it is treated as an Update operation. Otherwise, it is a Create
    operation. All Create and Update operations are processed internally by the server.
    The response from the request is another SAS collection with summary results for each item that was
    sent. Result items are in the same order as the input collection. If there is a problem, there will
    be an "error" property in the results for the item that had issues. If some items return errors, it
    does not prevent other valid records from being successfully processed.

    Args:
        body (SasCollection | Unset): This is a base schema that is used to define paginated
            collections of resources. It is based on http://{SAS API
            Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can extend
            this base schema by adding an "items" array property.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[LinkBulkOperationResultCollection | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SasCollection | Unset = UNSET,
) -> LinkBulkOperationResultCollection | SasError | None:
    """Bulk Create and Update links

     Creates and Updates internal links in bulk. The input is a list of link objects. Each link
    represents either a Create or Update operation, depending on its form. The output is a list of
    operation summary results.
    The input for the request is a SAS collection, which looks like the following:
      ```json
      {
        "items":[...]
      }
      ```
    Each element in "items" represents a series of records to be inserted or updated. If a specified
    record includes a link id, then it is treated as an Update operation. Otherwise, it is a Create
    operation. All Create and Update operations are processed internally by the server.
    The response from the request is another SAS collection with summary results for each item that was
    sent. Result items are in the same order as the input collection. If there is a problem, there will
    be an "error" property in the results for the item that had issues. If some items return errors, it
    does not prevent other valid records from being successfully processed.

    Args:
        body (SasCollection | Unset): This is a base schema that is used to define paginated
            collections of resources. It is based on http://{SAS API
            Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can extend
            this base schema by adding an "items" array property.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        LinkBulkOperationResultCollection | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

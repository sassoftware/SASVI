# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_condition_evaluation_request import BulkConditionEvaluationRequest
from ...models.bulk_condition_evaluation_response import BulkConditionEvaluationResponse
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: BulkConditionEvaluationRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/conditionEvaluations",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> BulkConditionEvaluationResponse | SasError | None:
    if response.status_code == 201:
        response_201 = BulkConditionEvaluationResponse.from_dict(response.json())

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
) -> Response[BulkConditionEvaluationResponse | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkConditionEvaluationRequest | Unset = UNSET,
) -> Response[BulkConditionEvaluationResponse | SasError]:
    """Bulk evaluate conditions

     Evaluates a bulk condition evaluation request. The response is a bulk condition evaluation response
    indicating the results of evaluating the conditions. Each individual evaluation request in the bulk
    request can succeed or fail independently. Each successful evaluation yields a condition evaluation
    response object that contains a `result` property. Each failed evaluation yields a condition
    evaluation response object that contains error details. Duplicate condition evaluation request
    objects in the REST request are ignored, and together result in only one condition evaluation
    response object in the REST response. The order of the condition evaluation response objects in the
    REST response is not guaranteed. In order to determine which condition evaluation response
    corresponds to which condition evaluation request, do not use the ordering. Instead, check the
    `requested` property of the condition  evaluation response object to determine which request it
    corresponds to.

    Args:
        body (BulkConditionEvaluationRequest | Unset): A request to process multiple condition
            evaluation requests at the same time.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkConditionEvaluationResponse | SasError]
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
    body: BulkConditionEvaluationRequest | Unset = UNSET,
) -> BulkConditionEvaluationResponse | SasError | None:
    """Bulk evaluate conditions

     Evaluates a bulk condition evaluation request. The response is a bulk condition evaluation response
    indicating the results of evaluating the conditions. Each individual evaluation request in the bulk
    request can succeed or fail independently. Each successful evaluation yields a condition evaluation
    response object that contains a `result` property. Each failed evaluation yields a condition
    evaluation response object that contains error details. Duplicate condition evaluation request
    objects in the REST request are ignored, and together result in only one condition evaluation
    response object in the REST response. The order of the condition evaluation response objects in the
    REST response is not guaranteed. In order to determine which condition evaluation response
    corresponds to which condition evaluation request, do not use the ordering. Instead, check the
    `requested` property of the condition  evaluation response object to determine which request it
    corresponds to.

    Args:
        body (BulkConditionEvaluationRequest | Unset): A request to process multiple condition
            evaluation requests at the same time.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkConditionEvaluationResponse | SasError
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkConditionEvaluationRequest | Unset = UNSET,
) -> Response[BulkConditionEvaluationResponse | SasError]:
    """Bulk evaluate conditions

     Evaluates a bulk condition evaluation request. The response is a bulk condition evaluation response
    indicating the results of evaluating the conditions. Each individual evaluation request in the bulk
    request can succeed or fail independently. Each successful evaluation yields a condition evaluation
    response object that contains a `result` property. Each failed evaluation yields a condition
    evaluation response object that contains error details. Duplicate condition evaluation request
    objects in the REST request are ignored, and together result in only one condition evaluation
    response object in the REST response. The order of the condition evaluation response objects in the
    REST response is not guaranteed. In order to determine which condition evaluation response
    corresponds to which condition evaluation request, do not use the ordering. Instead, check the
    `requested` property of the condition  evaluation response object to determine which request it
    corresponds to.

    Args:
        body (BulkConditionEvaluationRequest | Unset): A request to process multiple condition
            evaluation requests at the same time.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkConditionEvaluationResponse | SasError]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BulkConditionEvaluationRequest | Unset = UNSET,
) -> BulkConditionEvaluationResponse | SasError | None:
    """Bulk evaluate conditions

     Evaluates a bulk condition evaluation request. The response is a bulk condition evaluation response
    indicating the results of evaluating the conditions. Each individual evaluation request in the bulk
    request can succeed or fail independently. Each successful evaluation yields a condition evaluation
    response object that contains a `result` property. Each failed evaluation yields a condition
    evaluation response object that contains error details. Duplicate condition evaluation request
    objects in the REST request are ignored, and together result in only one condition evaluation
    response object in the REST response. The order of the condition evaluation response objects in the
    REST response is not guaranteed. In order to determine which condition evaluation response
    corresponds to which condition evaluation request, do not use the ordering. Instead, check the
    `requested` property of the condition  evaluation response object to determine which request it
    corresponds to.

    Args:
        body (BulkConditionEvaluationRequest | Unset): A request to process multiple condition
            evaluation requests at the same time.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkConditionEvaluationResponse | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed

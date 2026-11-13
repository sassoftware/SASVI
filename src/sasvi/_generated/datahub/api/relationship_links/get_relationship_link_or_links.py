# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_relationship_link_or_links_accept_item import (
    GetRelationshipLinkOrLinksAcceptItem,
)
from ...models.masked_relationship_link_collection import MaskedRelationshipLinkCollection
from ...models.minimally_masked_relationship_link_collection import (
    MinimallyMaskedRelationshipLinkCollection,
)
from ...models.relationship_link import RelationshipLink
from ...models.relationship_link_collection import RelationshipLinkCollection
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    field_relationship_name: str | Unset = UNSET,
    field_from_entity_type_name: str | Unset = UNSET,
    field_entity_id: str | Unset = UNSET,
    field_entity_type_name: str | Unset = UNSET,
    field_include_entity_labels: bool | Unset = False,
    relationship_name: str | Unset = UNSET,
    from_entity_type_name: str | Unset = UNSET,
    from_entity_id: str | Unset = UNSET,
    to_entity_type_name: str | Unset = UNSET,
    to_entity_id: str | Unset = UNSET,
    include_entity_labels: bool | Unset = False,
    accept_item: GetRelationshipLinkOrLinksAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    params: dict[str, Any] = {}

    params["_relationshipName"] = field_relationship_name

    params["_fromEntityTypeName"] = field_from_entity_type_name

    params["_entityId"] = field_entity_id

    params["_entityTypeName"] = field_entity_type_name

    params["_includeEntityLabels"] = field_include_entity_labels

    params["relationshipName"] = relationship_name

    params["fromEntityTypeName"] = from_entity_type_name

    params["fromEntityId"] = from_entity_id

    params["toEntityTypeName"] = to_entity_type_name

    params["toEntityId"] = to_entity_id

    params["includeEntityLabels"] = include_entity_labels

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/links",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    MaskedRelationshipLinkCollection
    | MinimallyMaskedRelationshipLinkCollection
    | RelationshipLink
    | RelationshipLinkCollection
    | SasError
    | None
):
    if response.status_code == 200:

        def _parse_response_200(
            data: object,
        ) -> (
            MaskedRelationshipLinkCollection
            | MinimallyMaskedRelationshipLinkCollection
            | RelationshipLink
            | RelationshipLinkCollection
        ):
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = RelationshipLink.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_1 = RelationshipLinkCollection.from_dict(data)

                return response_200_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_2 = MaskedRelationshipLinkCollection.from_dict(data)

                return response_200_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_3 = MinimallyMaskedRelationshipLinkCollection.from_dict(data)

            return response_200_type_3

        response_200 = _parse_response_200(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = errors.parse_error_model(SasError, response)

        return response_404

    if response.status_code == 415:
        response_415 = errors.parse_error_model(SasError, response)

        return response_415

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    MaskedRelationshipLinkCollection
    | MinimallyMaskedRelationshipLinkCollection
    | RelationshipLink
    | RelationshipLinkCollection
    | SasError
]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    field_relationship_name: str | Unset = UNSET,
    field_from_entity_type_name: str | Unset = UNSET,
    field_entity_id: str | Unset = UNSET,
    field_entity_type_name: str | Unset = UNSET,
    field_include_entity_labels: bool | Unset = False,
    relationship_name: str | Unset = UNSET,
    from_entity_type_name: str | Unset = UNSET,
    from_entity_id: str | Unset = UNSET,
    to_entity_type_name: str | Unset = UNSET,
    to_entity_id: str | Unset = UNSET,
    include_entity_labels: bool | Unset = False,
    accept_item: GetRelationshipLinkOrLinksAcceptItem | Unset = UNSET,
) -> Response[
    MaskedRelationshipLinkCollection
    | MinimallyMaskedRelationshipLinkCollection
    | RelationshipLink
    | RelationshipLinkCollection
    | SasError
]:
    """Get a list of links or an individual link based on specific query parameters

     Retrieves either a list of links that are associated with a document or an individual link.  The
    type of request is determined by the included query parameters.  Do not mix the query parameters for
    both types of requests.
    <ul> <li>To fetch a list of all links that originate from a specific document, use these query
    parameters:
      <ul>
        <li>_relationshipName</li>
        <li>_fromEntityTypeName</li>
        <li>_entityId</li>
        <li>_entityTypeName</li>
        <li>_includeEntityLabels</li>
      </ul> </br>

    <li>To fetch an individual link between two documents, use these query parameters:
      <ul>
        <li>relationshipName</li>
        <li>fromEntityTypeName</li>
        <li>fromEntityId</li>
        <li>toEntityTypeName</li>
        <li>toEntityId</li>
        <li>includeEntityLabels</li>
      </ul>
    </ul>

    Args:
        field_relationship_name (str | Unset):
        field_from_entity_type_name (str | Unset):
        field_entity_id (str | Unset):
        field_entity_type_name (str | Unset):
        field_include_entity_labels (bool | Unset):  Default: False.
        relationship_name (str | Unset):
        from_entity_type_name (str | Unset):
        from_entity_id (str | Unset):
        to_entity_type_name (str | Unset):
        to_entity_id (str | Unset):
        include_entity_labels (bool | Unset):  Default: False.
        accept_item (GetRelationshipLinkOrLinksAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MaskedRelationshipLinkCollection | MinimallyMaskedRelationshipLinkCollection | RelationshipLink | RelationshipLinkCollection | SasError]
    """

    kwargs = _get_kwargs(
        field_relationship_name=field_relationship_name,
        field_from_entity_type_name=field_from_entity_type_name,
        field_entity_id=field_entity_id,
        field_entity_type_name=field_entity_type_name,
        field_include_entity_labels=field_include_entity_labels,
        relationship_name=relationship_name,
        from_entity_type_name=from_entity_type_name,
        from_entity_id=from_entity_id,
        to_entity_type_name=to_entity_type_name,
        to_entity_id=to_entity_id,
        include_entity_labels=include_entity_labels,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    field_relationship_name: str | Unset = UNSET,
    field_from_entity_type_name: str | Unset = UNSET,
    field_entity_id: str | Unset = UNSET,
    field_entity_type_name: str | Unset = UNSET,
    field_include_entity_labels: bool | Unset = False,
    relationship_name: str | Unset = UNSET,
    from_entity_type_name: str | Unset = UNSET,
    from_entity_id: str | Unset = UNSET,
    to_entity_type_name: str | Unset = UNSET,
    to_entity_id: str | Unset = UNSET,
    include_entity_labels: bool | Unset = False,
    accept_item: GetRelationshipLinkOrLinksAcceptItem | Unset = UNSET,
) -> (
    MaskedRelationshipLinkCollection
    | MinimallyMaskedRelationshipLinkCollection
    | RelationshipLink
    | RelationshipLinkCollection
    | SasError
    | None
):
    """Get a list of links or an individual link based on specific query parameters

     Retrieves either a list of links that are associated with a document or an individual link.  The
    type of request is determined by the included query parameters.  Do not mix the query parameters for
    both types of requests.
    <ul> <li>To fetch a list of all links that originate from a specific document, use these query
    parameters:
      <ul>
        <li>_relationshipName</li>
        <li>_fromEntityTypeName</li>
        <li>_entityId</li>
        <li>_entityTypeName</li>
        <li>_includeEntityLabels</li>
      </ul> </br>

    <li>To fetch an individual link between two documents, use these query parameters:
      <ul>
        <li>relationshipName</li>
        <li>fromEntityTypeName</li>
        <li>fromEntityId</li>
        <li>toEntityTypeName</li>
        <li>toEntityId</li>
        <li>includeEntityLabels</li>
      </ul>
    </ul>

    Args:
        field_relationship_name (str | Unset):
        field_from_entity_type_name (str | Unset):
        field_entity_id (str | Unset):
        field_entity_type_name (str | Unset):
        field_include_entity_labels (bool | Unset):  Default: False.
        relationship_name (str | Unset):
        from_entity_type_name (str | Unset):
        from_entity_id (str | Unset):
        to_entity_type_name (str | Unset):
        to_entity_id (str | Unset):
        include_entity_labels (bool | Unset):  Default: False.
        accept_item (GetRelationshipLinkOrLinksAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        MaskedRelationshipLinkCollection | MinimallyMaskedRelationshipLinkCollection | RelationshipLink | RelationshipLinkCollection | SasError
    """

    return sync_detailed(
        client=client,
        field_relationship_name=field_relationship_name,
        field_from_entity_type_name=field_from_entity_type_name,
        field_entity_id=field_entity_id,
        field_entity_type_name=field_entity_type_name,
        field_include_entity_labels=field_include_entity_labels,
        relationship_name=relationship_name,
        from_entity_type_name=from_entity_type_name,
        from_entity_id=from_entity_id,
        to_entity_type_name=to_entity_type_name,
        to_entity_id=to_entity_id,
        include_entity_labels=include_entity_labels,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    field_relationship_name: str | Unset = UNSET,
    field_from_entity_type_name: str | Unset = UNSET,
    field_entity_id: str | Unset = UNSET,
    field_entity_type_name: str | Unset = UNSET,
    field_include_entity_labels: bool | Unset = False,
    relationship_name: str | Unset = UNSET,
    from_entity_type_name: str | Unset = UNSET,
    from_entity_id: str | Unset = UNSET,
    to_entity_type_name: str | Unset = UNSET,
    to_entity_id: str | Unset = UNSET,
    include_entity_labels: bool | Unset = False,
    accept_item: GetRelationshipLinkOrLinksAcceptItem | Unset = UNSET,
) -> Response[
    MaskedRelationshipLinkCollection
    | MinimallyMaskedRelationshipLinkCollection
    | RelationshipLink
    | RelationshipLinkCollection
    | SasError
]:
    """Get a list of links or an individual link based on specific query parameters

     Retrieves either a list of links that are associated with a document or an individual link.  The
    type of request is determined by the included query parameters.  Do not mix the query parameters for
    both types of requests.
    <ul> <li>To fetch a list of all links that originate from a specific document, use these query
    parameters:
      <ul>
        <li>_relationshipName</li>
        <li>_fromEntityTypeName</li>
        <li>_entityId</li>
        <li>_entityTypeName</li>
        <li>_includeEntityLabels</li>
      </ul> </br>

    <li>To fetch an individual link between two documents, use these query parameters:
      <ul>
        <li>relationshipName</li>
        <li>fromEntityTypeName</li>
        <li>fromEntityId</li>
        <li>toEntityTypeName</li>
        <li>toEntityId</li>
        <li>includeEntityLabels</li>
      </ul>
    </ul>

    Args:
        field_relationship_name (str | Unset):
        field_from_entity_type_name (str | Unset):
        field_entity_id (str | Unset):
        field_entity_type_name (str | Unset):
        field_include_entity_labels (bool | Unset):  Default: False.
        relationship_name (str | Unset):
        from_entity_type_name (str | Unset):
        from_entity_id (str | Unset):
        to_entity_type_name (str | Unset):
        to_entity_id (str | Unset):
        include_entity_labels (bool | Unset):  Default: False.
        accept_item (GetRelationshipLinkOrLinksAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MaskedRelationshipLinkCollection | MinimallyMaskedRelationshipLinkCollection | RelationshipLink | RelationshipLinkCollection | SasError]
    """

    kwargs = _get_kwargs(
        field_relationship_name=field_relationship_name,
        field_from_entity_type_name=field_from_entity_type_name,
        field_entity_id=field_entity_id,
        field_entity_type_name=field_entity_type_name,
        field_include_entity_labels=field_include_entity_labels,
        relationship_name=relationship_name,
        from_entity_type_name=from_entity_type_name,
        from_entity_id=from_entity_id,
        to_entity_type_name=to_entity_type_name,
        to_entity_id=to_entity_id,
        include_entity_labels=include_entity_labels,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    field_relationship_name: str | Unset = UNSET,
    field_from_entity_type_name: str | Unset = UNSET,
    field_entity_id: str | Unset = UNSET,
    field_entity_type_name: str | Unset = UNSET,
    field_include_entity_labels: bool | Unset = False,
    relationship_name: str | Unset = UNSET,
    from_entity_type_name: str | Unset = UNSET,
    from_entity_id: str | Unset = UNSET,
    to_entity_type_name: str | Unset = UNSET,
    to_entity_id: str | Unset = UNSET,
    include_entity_labels: bool | Unset = False,
    accept_item: GetRelationshipLinkOrLinksAcceptItem | Unset = UNSET,
) -> (
    MaskedRelationshipLinkCollection
    | MinimallyMaskedRelationshipLinkCollection
    | RelationshipLink
    | RelationshipLinkCollection
    | SasError
    | None
):
    """Get a list of links or an individual link based on specific query parameters

     Retrieves either a list of links that are associated with a document or an individual link.  The
    type of request is determined by the included query parameters.  Do not mix the query parameters for
    both types of requests.
    <ul> <li>To fetch a list of all links that originate from a specific document, use these query
    parameters:
      <ul>
        <li>_relationshipName</li>
        <li>_fromEntityTypeName</li>
        <li>_entityId</li>
        <li>_entityTypeName</li>
        <li>_includeEntityLabels</li>
      </ul> </br>

    <li>To fetch an individual link between two documents, use these query parameters:
      <ul>
        <li>relationshipName</li>
        <li>fromEntityTypeName</li>
        <li>fromEntityId</li>
        <li>toEntityTypeName</li>
        <li>toEntityId</li>
        <li>includeEntityLabels</li>
      </ul>
    </ul>

    Args:
        field_relationship_name (str | Unset):
        field_from_entity_type_name (str | Unset):
        field_entity_id (str | Unset):
        field_entity_type_name (str | Unset):
        field_include_entity_labels (bool | Unset):  Default: False.
        relationship_name (str | Unset):
        from_entity_type_name (str | Unset):
        from_entity_id (str | Unset):
        to_entity_type_name (str | Unset):
        to_entity_id (str | Unset):
        include_entity_labels (bool | Unset):  Default: False.
        accept_item (GetRelationshipLinkOrLinksAcceptItem | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        MaskedRelationshipLinkCollection | MinimallyMaskedRelationshipLinkCollection | RelationshipLink | RelationshipLinkCollection | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            field_relationship_name=field_relationship_name,
            field_from_entity_type_name=field_from_entity_type_name,
            field_entity_id=field_entity_id,
            field_entity_type_name=field_entity_type_name,
            field_include_entity_labels=field_include_entity_labels,
            relationship_name=relationship_name,
            from_entity_type_name=from_entity_type_name,
            from_entity_id=from_entity_id,
            to_entity_type_name=to_entity_type_name,
            to_entity_id=to_entity_id,
            include_entity_labels=include_entity_labels,
            accept_item=accept_item,
        )
    ).parsed

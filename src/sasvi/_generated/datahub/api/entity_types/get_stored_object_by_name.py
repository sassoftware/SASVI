# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.entity_type import EntityType
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    name: str | Unset = UNSET,
    exclude_unauthorized: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["name"] = name

    params["excludeUnauthorized"] = exclude_unauthorized

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/admin/storedObjects",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> EntityType | SasError | None:
    if response.status_code == 200:
        response_200 = EntityType.from_dict(response.json())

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
) -> Response[EntityType | SasError]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    name: str | Unset = UNSET,
    exclude_unauthorized: bool | Unset = False,
) -> Response[EntityType | SasError]:
    """Get an entity type object by name

     Retrieves an entity type by name. An entity type is the metadata that is associated with documents.

    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    The client can request a representation that contains additional metadata from this endpoint by
    specifying one of the following media types in the Accept header.

    | Value in Accept header                                                  | Additional data in
    representation
    |
    |-------------------------------------------------------------------------|-------------------------
    ----------------------------------------------------------------------------------------------------
    -----------------------------------|
    | application/json                                                        | No additional data
    beyond the default Entity Type representation.
    |
    | application/vnd.sas.investigation.meta.entity.type.admin+json;version=2 | The default Entity Type
    representation, plus additional File Category metadata<sup>1</sup>.
    |
    | application/vnd.sas.investigation.meta.entity.type.admin.audit+json     | The default Entity Type
    representation, plus additional File Category metadata<sup>1</sup>, plus metadata for audit object
    virtual fields<sup>2</sup>. |

    <sup>1</sup> Additional File Category metadata includes, for each File Category in the Entity Type
    metadata,
    whether files exist under that File Category, and a collection of Templates that reference that File
    Category.

    <sup>2</sup> Audit object virtual fields expose the values in "Created By User" fields and "Last
    Updated By User"
    fields as serialized JSON objects that can be consumed by User/Group Selection controls. An Entity
    Type without
    a "Created By User" field (that is, a field that has a name similar to "created_by_user") will not
    have an
    audit object virtual field for "Created By User." Likewise, an Entity Type without a "Last Updated
    By User" field
    (as defined by the field's role) will not have a "Last Updated By User" audit object virtual field.

    Args:
        name (str | Unset):
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntityType | SasError]
    """

    kwargs = _get_kwargs(
        name=name,
        exclude_unauthorized=exclude_unauthorized,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    name: str | Unset = UNSET,
    exclude_unauthorized: bool | Unset = False,
) -> EntityType | SasError | None:
    """Get an entity type object by name

     Retrieves an entity type by name. An entity type is the metadata that is associated with documents.

    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    The client can request a representation that contains additional metadata from this endpoint by
    specifying one of the following media types in the Accept header.

    | Value in Accept header                                                  | Additional data in
    representation
    |
    |-------------------------------------------------------------------------|-------------------------
    ----------------------------------------------------------------------------------------------------
    -----------------------------------|
    | application/json                                                        | No additional data
    beyond the default Entity Type representation.
    |
    | application/vnd.sas.investigation.meta.entity.type.admin+json;version=2 | The default Entity Type
    representation, plus additional File Category metadata<sup>1</sup>.
    |
    | application/vnd.sas.investigation.meta.entity.type.admin.audit+json     | The default Entity Type
    representation, plus additional File Category metadata<sup>1</sup>, plus metadata for audit object
    virtual fields<sup>2</sup>. |

    <sup>1</sup> Additional File Category metadata includes, for each File Category in the Entity Type
    metadata,
    whether files exist under that File Category, and a collection of Templates that reference that File
    Category.

    <sup>2</sup> Audit object virtual fields expose the values in "Created By User" fields and "Last
    Updated By User"
    fields as serialized JSON objects that can be consumed by User/Group Selection controls. An Entity
    Type without
    a "Created By User" field (that is, a field that has a name similar to "created_by_user") will not
    have an
    audit object virtual field for "Created By User." Likewise, an Entity Type without a "Last Updated
    By User" field
    (as defined by the field's role) will not have a "Last Updated By User" audit object virtual field.

    Args:
        name (str | Unset):
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EntityType | SasError
    """

    return sync_detailed(
        client=client,
        name=name,
        exclude_unauthorized=exclude_unauthorized,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    name: str | Unset = UNSET,
    exclude_unauthorized: bool | Unset = False,
) -> Response[EntityType | SasError]:
    """Get an entity type object by name

     Retrieves an entity type by name. An entity type is the metadata that is associated with documents.

    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    The client can request a representation that contains additional metadata from this endpoint by
    specifying one of the following media types in the Accept header.

    | Value in Accept header                                                  | Additional data in
    representation
    |
    |-------------------------------------------------------------------------|-------------------------
    ----------------------------------------------------------------------------------------------------
    -----------------------------------|
    | application/json                                                        | No additional data
    beyond the default Entity Type representation.
    |
    | application/vnd.sas.investigation.meta.entity.type.admin+json;version=2 | The default Entity Type
    representation, plus additional File Category metadata<sup>1</sup>.
    |
    | application/vnd.sas.investigation.meta.entity.type.admin.audit+json     | The default Entity Type
    representation, plus additional File Category metadata<sup>1</sup>, plus metadata for audit object
    virtual fields<sup>2</sup>. |

    <sup>1</sup> Additional File Category metadata includes, for each File Category in the Entity Type
    metadata,
    whether files exist under that File Category, and a collection of Templates that reference that File
    Category.

    <sup>2</sup> Audit object virtual fields expose the values in "Created By User" fields and "Last
    Updated By User"
    fields as serialized JSON objects that can be consumed by User/Group Selection controls. An Entity
    Type without
    a "Created By User" field (that is, a field that has a name similar to "created_by_user") will not
    have an
    audit object virtual field for "Created By User." Likewise, an Entity Type without a "Last Updated
    By User" field
    (as defined by the field's role) will not have a "Last Updated By User" audit object virtual field.

    Args:
        name (str | Unset):
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntityType | SasError]
    """

    kwargs = _get_kwargs(
        name=name,
        exclude_unauthorized=exclude_unauthorized,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    name: str | Unset = UNSET,
    exclude_unauthorized: bool | Unset = False,
) -> EntityType | SasError | None:
    """Get an entity type object by name

     Retrieves an entity type by name. An entity type is the metadata that is associated with documents.

    See the [`attachmentsIndexedForSearch` property in the Entity Type
    schema](#/components/schemas/entityType) for requirements related to indexing attachment content
    when attachment download access is restricted.

    The client can request a representation that contains additional metadata from this endpoint by
    specifying one of the following media types in the Accept header.

    | Value in Accept header                                                  | Additional data in
    representation
    |
    |-------------------------------------------------------------------------|-------------------------
    ----------------------------------------------------------------------------------------------------
    -----------------------------------|
    | application/json                                                        | No additional data
    beyond the default Entity Type representation.
    |
    | application/vnd.sas.investigation.meta.entity.type.admin+json;version=2 | The default Entity Type
    representation, plus additional File Category metadata<sup>1</sup>.
    |
    | application/vnd.sas.investigation.meta.entity.type.admin.audit+json     | The default Entity Type
    representation, plus additional File Category metadata<sup>1</sup>, plus metadata for audit object
    virtual fields<sup>2</sup>. |

    <sup>1</sup> Additional File Category metadata includes, for each File Category in the Entity Type
    metadata,
    whether files exist under that File Category, and a collection of Templates that reference that File
    Category.

    <sup>2</sup> Audit object virtual fields expose the values in "Created By User" fields and "Last
    Updated By User"
    fields as serialized JSON objects that can be consumed by User/Group Selection controls. An Entity
    Type without
    a "Created By User" field (that is, a field that has a name similar to "created_by_user") will not
    have an
    audit object virtual field for "Created By User." Likewise, an Entity Type without a "Last Updated
    By User" field
    (as defined by the field's role) will not have a "Last Updated By User" audit object virtual field.

    Args:
        name (str | Unset):
        exclude_unauthorized (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EntityType | SasError
    """

    return (
        await asyncio_detailed(
            client=client,
            name=name,
            exclude_unauthorized=exclude_unauthorized,
        )
    ).parsed

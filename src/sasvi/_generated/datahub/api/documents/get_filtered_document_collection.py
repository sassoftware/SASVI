# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.document_filter_request import DocumentFilterRequest
from ...models.document_id_request import DocumentIdRequest
from ...models.enriched_document_collection import EnrichedDocumentCollection
from ...models.get_filtered_document_collection_accept_item import (
    GetFilteredDocumentCollectionAcceptItem,
)
from ...models.masked_document_collection import MaskedDocumentCollection
from ...models.masked_enriched_document_collection import MaskedEnrichedDocumentCollection
from ...models.plain_document_collection import PlainDocumentCollection
from ...models.sas_error import SasError
from ...types import UNSET, Response, Unset


def _get_kwargs(
    entity_type_name: str,
    *,
    body: DocumentFilterRequest | DocumentIdRequest | Unset = UNSET,
    accept_item: GetFilteredDocumentCollectionAcceptItem | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(accept_item, Unset):
        headers["Accept-Item"] = str(accept_item)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/documents/{entity_type_name}".format(
            entity_type_name=quote(str(entity_type_name), safe=""),
        ),
    }

    if isinstance(body, DocumentFilterRequest):
        if not isinstance(body, Unset):
            _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.data.document.filter.request+json"
    if isinstance(body, DocumentIdRequest):
        if not isinstance(body, Unset):
            _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/vnd.sas.investigation.data.document.id.request+json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    EnrichedDocumentCollection
    | MaskedDocumentCollection
    | MaskedEnrichedDocumentCollection
    | PlainDocumentCollection
    | SasError
    | None
):
    if response.status_code == 200:

        def _parse_response_200(
            data: object,
        ) -> (
            EnrichedDocumentCollection
            | MaskedDocumentCollection
            | MaskedEnrichedDocumentCollection
            | PlainDocumentCollection
        ):
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = EnrichedDocumentCollection.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_1 = PlainDocumentCollection.from_dict(data)

                return response_200_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_2 = MaskedEnrichedDocumentCollection.from_dict(data)

                return response_200_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_3 = MaskedDocumentCollection.from_dict(data)

            return response_200_type_3

        response_200 = _parse_response_200(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = errors.parse_error_model(SasError, response)

        return response_400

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
    EnrichedDocumentCollection
    | MaskedDocumentCollection
    | MaskedEnrichedDocumentCollection
    | PlainDocumentCollection
    | SasError
]:
    return Response(
        status_code=errors.response_status(response),
        content=response.content,
        headers=response.headers,
        parsed=errors.checked_parse(_parse_response, client=client, response=response),
    )


def sync_detailed(
    entity_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: DocumentFilterRequest | DocumentIdRequest | Unset = UNSET,
    accept_item: GetFilteredDocumentCollectionAcceptItem | Unset = UNSET,
) -> Response[
    EnrichedDocumentCollection
    | MaskedDocumentCollection
    | MaskedEnrichedDocumentCollection
    | PlainDocumentCollection
    | SasError
]:
    """Filter a collection of documents

     Filters a collection of documents by document ID or by using a custom filter.
    The type of filtering determines the media types to specify in the Content-Type header.
    This endpoint is a GET via POST. The need to use POST for this endpoint is explained for each type
    of request.

    The client can specify the type of document returned in the Accept-Item header for both types of
    requests.
    The options are:
    <ul>
      <li>application/vnd.sas.investigation.data.document+json</li>
      <li>application/vnd.sas.investigation.data.enriched.document+json</li>
    </ul>

    Enriched documents are the document plus sheets (i.e, workspaces) and comments. A regular document
    does not
    include the enrichment data. Getting enriched documents is potentially less efficient than getting a
    document.
    You should use "application/vnd.sas.investigation.data.document" unless the enrichment data is
    required.

    Specifying "application/json" in a header indicates that the client would like to use the default
    media type
    for that header. The default media types for this endpoint are:

    | HTTP Header  | Value in header  | Value interpreted by server
    |
    |--------------|------------------|-----------------------------------------------------------------
    ----|
    | Content-Type | application/json |
    application/vnd.sas.investigation.data.document.filter.request+json |
    | Accept       | application/json | application/vnd.sas.collection+json
    |
    | Accept-Item  | application/json | application/vnd.sas.investigation.data.enriched.document+json
    |

    Using the default value for the Content-Type header means that the user is making a Document Filter
    request.
    Document Filter requests are requests for collections of documents that use a custom filter.

    The default item type returned is an enriched document for legacy reasons.


    **Custom filter (Document Filter Request)**


    Filter a collection of documents given the type and a filter string. This is a GET via POST request.
    The
    endpoint uses this design to keep the values used for filtering (the value of the "filter" property)
    from
    being logged.

    This request must have the following header and value:

    | HTTP Header  | HTTP Header value                                                   |
    |--------------|---------------------------------------------------------------------|
    | Content-Type | application/vnd.sas.investigation.data.document.filter.request+json |

    The body of the request will be a Document Filter Request. See the Document Filter Request model for
    more details.

    Microsoft SQL Server and Azure SQL Server have limitations on the number of parameters that can be
    used
    when querying databases. When using this endpoint to filter documents that are stored in an SQL
    Server data store,
    large and complex filter strings that contain over 2000 parameters might fail. To circumvent this
    limitation,
    split your filter expression into smaller expressions and make multiple requests to this endpoint.
    Then, combine the
    results as appropriate.

    **Filter By ID (Document ID Request)**


    Request specific documents by providing an entity type name and an array of document ID values.  Use
    this request
    when many documents by ID need to be requested.  There is a similar document endpoint that accepts
    multiple
    "id" query parameters, but it is limited by the maximum URI size allowed.  This request overcomes
    that limitation
    by placing the list of IDs in the body of a POST request.

    Document ID Requests must have the following header and value:

    | HTTP Header  | HTTP Header value                                                   |
    |--------------|---------------------------------------------------------------------|
    | Content-Type | application/vnd.sas.investigation.data.document.id.request+json     |

    The body of the request will be a Document ID Request. See the Document ID Request model for
    more details.

    Filtering child documents is not supported.

    Args:
        entity_type_name (str):
        accept_item (GetFilteredDocumentCollectionAcceptItem | Unset):
        body (DocumentFilterRequest | Unset): A request to filter a collection of documents.
        body (DocumentIdRequest | Unset): A request for a collection of documents by ID.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocumentCollection | MaskedDocumentCollection | MaskedEnrichedDocumentCollection | PlainDocumentCollection | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        body=body,
        accept_item=accept_item,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    entity_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: DocumentFilterRequest | DocumentIdRequest | Unset = UNSET,
    accept_item: GetFilteredDocumentCollectionAcceptItem | Unset = UNSET,
) -> (
    EnrichedDocumentCollection
    | MaskedDocumentCollection
    | MaskedEnrichedDocumentCollection
    | PlainDocumentCollection
    | SasError
    | None
):
    """Filter a collection of documents

     Filters a collection of documents by document ID or by using a custom filter.
    The type of filtering determines the media types to specify in the Content-Type header.
    This endpoint is a GET via POST. The need to use POST for this endpoint is explained for each type
    of request.

    The client can specify the type of document returned in the Accept-Item header for both types of
    requests.
    The options are:
    <ul>
      <li>application/vnd.sas.investigation.data.document+json</li>
      <li>application/vnd.sas.investigation.data.enriched.document+json</li>
    </ul>

    Enriched documents are the document plus sheets (i.e, workspaces) and comments. A regular document
    does not
    include the enrichment data. Getting enriched documents is potentially less efficient than getting a
    document.
    You should use "application/vnd.sas.investigation.data.document" unless the enrichment data is
    required.

    Specifying "application/json" in a header indicates that the client would like to use the default
    media type
    for that header. The default media types for this endpoint are:

    | HTTP Header  | Value in header  | Value interpreted by server
    |
    |--------------|------------------|-----------------------------------------------------------------
    ----|
    | Content-Type | application/json |
    application/vnd.sas.investigation.data.document.filter.request+json |
    | Accept       | application/json | application/vnd.sas.collection+json
    |
    | Accept-Item  | application/json | application/vnd.sas.investigation.data.enriched.document+json
    |

    Using the default value for the Content-Type header means that the user is making a Document Filter
    request.
    Document Filter requests are requests for collections of documents that use a custom filter.

    The default item type returned is an enriched document for legacy reasons.


    **Custom filter (Document Filter Request)**


    Filter a collection of documents given the type and a filter string. This is a GET via POST request.
    The
    endpoint uses this design to keep the values used for filtering (the value of the "filter" property)
    from
    being logged.

    This request must have the following header and value:

    | HTTP Header  | HTTP Header value                                                   |
    |--------------|---------------------------------------------------------------------|
    | Content-Type | application/vnd.sas.investigation.data.document.filter.request+json |

    The body of the request will be a Document Filter Request. See the Document Filter Request model for
    more details.

    Microsoft SQL Server and Azure SQL Server have limitations on the number of parameters that can be
    used
    when querying databases. When using this endpoint to filter documents that are stored in an SQL
    Server data store,
    large and complex filter strings that contain over 2000 parameters might fail. To circumvent this
    limitation,
    split your filter expression into smaller expressions and make multiple requests to this endpoint.
    Then, combine the
    results as appropriate.

    **Filter By ID (Document ID Request)**


    Request specific documents by providing an entity type name and an array of document ID values.  Use
    this request
    when many documents by ID need to be requested.  There is a similar document endpoint that accepts
    multiple
    "id" query parameters, but it is limited by the maximum URI size allowed.  This request overcomes
    that limitation
    by placing the list of IDs in the body of a POST request.

    Document ID Requests must have the following header and value:

    | HTTP Header  | HTTP Header value                                                   |
    |--------------|---------------------------------------------------------------------|
    | Content-Type | application/vnd.sas.investigation.data.document.id.request+json     |

    The body of the request will be a Document ID Request. See the Document ID Request model for
    more details.

    Filtering child documents is not supported.

    Args:
        entity_type_name (str):
        accept_item (GetFilteredDocumentCollectionAcceptItem | Unset):
        body (DocumentFilterRequest | Unset): A request to filter a collection of documents.
        body (DocumentIdRequest | Unset): A request for a collection of documents by ID.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichedDocumentCollection | MaskedDocumentCollection | MaskedEnrichedDocumentCollection | PlainDocumentCollection | SasError
    """

    return sync_detailed(
        entity_type_name=entity_type_name,
        client=client,
        body=body,
        accept_item=accept_item,
    ).parsed


async def asyncio_detailed(
    entity_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: DocumentFilterRequest | DocumentIdRequest | Unset = UNSET,
    accept_item: GetFilteredDocumentCollectionAcceptItem | Unset = UNSET,
) -> Response[
    EnrichedDocumentCollection
    | MaskedDocumentCollection
    | MaskedEnrichedDocumentCollection
    | PlainDocumentCollection
    | SasError
]:
    """Filter a collection of documents

     Filters a collection of documents by document ID or by using a custom filter.
    The type of filtering determines the media types to specify in the Content-Type header.
    This endpoint is a GET via POST. The need to use POST for this endpoint is explained for each type
    of request.

    The client can specify the type of document returned in the Accept-Item header for both types of
    requests.
    The options are:
    <ul>
      <li>application/vnd.sas.investigation.data.document+json</li>
      <li>application/vnd.sas.investigation.data.enriched.document+json</li>
    </ul>

    Enriched documents are the document plus sheets (i.e, workspaces) and comments. A regular document
    does not
    include the enrichment data. Getting enriched documents is potentially less efficient than getting a
    document.
    You should use "application/vnd.sas.investigation.data.document" unless the enrichment data is
    required.

    Specifying "application/json" in a header indicates that the client would like to use the default
    media type
    for that header. The default media types for this endpoint are:

    | HTTP Header  | Value in header  | Value interpreted by server
    |
    |--------------|------------------|-----------------------------------------------------------------
    ----|
    | Content-Type | application/json |
    application/vnd.sas.investigation.data.document.filter.request+json |
    | Accept       | application/json | application/vnd.sas.collection+json
    |
    | Accept-Item  | application/json | application/vnd.sas.investigation.data.enriched.document+json
    |

    Using the default value for the Content-Type header means that the user is making a Document Filter
    request.
    Document Filter requests are requests for collections of documents that use a custom filter.

    The default item type returned is an enriched document for legacy reasons.


    **Custom filter (Document Filter Request)**


    Filter a collection of documents given the type and a filter string. This is a GET via POST request.
    The
    endpoint uses this design to keep the values used for filtering (the value of the "filter" property)
    from
    being logged.

    This request must have the following header and value:

    | HTTP Header  | HTTP Header value                                                   |
    |--------------|---------------------------------------------------------------------|
    | Content-Type | application/vnd.sas.investigation.data.document.filter.request+json |

    The body of the request will be a Document Filter Request. See the Document Filter Request model for
    more details.

    Microsoft SQL Server and Azure SQL Server have limitations on the number of parameters that can be
    used
    when querying databases. When using this endpoint to filter documents that are stored in an SQL
    Server data store,
    large and complex filter strings that contain over 2000 parameters might fail. To circumvent this
    limitation,
    split your filter expression into smaller expressions and make multiple requests to this endpoint.
    Then, combine the
    results as appropriate.

    **Filter By ID (Document ID Request)**


    Request specific documents by providing an entity type name and an array of document ID values.  Use
    this request
    when many documents by ID need to be requested.  There is a similar document endpoint that accepts
    multiple
    "id" query parameters, but it is limited by the maximum URI size allowed.  This request overcomes
    that limitation
    by placing the list of IDs in the body of a POST request.

    Document ID Requests must have the following header and value:

    | HTTP Header  | HTTP Header value                                                   |
    |--------------|---------------------------------------------------------------------|
    | Content-Type | application/vnd.sas.investigation.data.document.id.request+json     |

    The body of the request will be a Document ID Request. See the Document ID Request model for
    more details.

    Filtering child documents is not supported.

    Args:
        entity_type_name (str):
        accept_item (GetFilteredDocumentCollectionAcceptItem | Unset):
        body (DocumentFilterRequest | Unset): A request to filter a collection of documents.
        body (DocumentIdRequest | Unset): A request for a collection of documents by ID.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnrichedDocumentCollection | MaskedDocumentCollection | MaskedEnrichedDocumentCollection | PlainDocumentCollection | SasError]
    """

    kwargs = _get_kwargs(
        entity_type_name=entity_type_name,
        body=body,
        accept_item=accept_item,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    entity_type_name: str,
    *,
    client: AuthenticatedClient | Client,
    body: DocumentFilterRequest | DocumentIdRequest | Unset = UNSET,
    accept_item: GetFilteredDocumentCollectionAcceptItem | Unset = UNSET,
) -> (
    EnrichedDocumentCollection
    | MaskedDocumentCollection
    | MaskedEnrichedDocumentCollection
    | PlainDocumentCollection
    | SasError
    | None
):
    """Filter a collection of documents

     Filters a collection of documents by document ID or by using a custom filter.
    The type of filtering determines the media types to specify in the Content-Type header.
    This endpoint is a GET via POST. The need to use POST for this endpoint is explained for each type
    of request.

    The client can specify the type of document returned in the Accept-Item header for both types of
    requests.
    The options are:
    <ul>
      <li>application/vnd.sas.investigation.data.document+json</li>
      <li>application/vnd.sas.investigation.data.enriched.document+json</li>
    </ul>

    Enriched documents are the document plus sheets (i.e, workspaces) and comments. A regular document
    does not
    include the enrichment data. Getting enriched documents is potentially less efficient than getting a
    document.
    You should use "application/vnd.sas.investigation.data.document" unless the enrichment data is
    required.

    Specifying "application/json" in a header indicates that the client would like to use the default
    media type
    for that header. The default media types for this endpoint are:

    | HTTP Header  | Value in header  | Value interpreted by server
    |
    |--------------|------------------|-----------------------------------------------------------------
    ----|
    | Content-Type | application/json |
    application/vnd.sas.investigation.data.document.filter.request+json |
    | Accept       | application/json | application/vnd.sas.collection+json
    |
    | Accept-Item  | application/json | application/vnd.sas.investigation.data.enriched.document+json
    |

    Using the default value for the Content-Type header means that the user is making a Document Filter
    request.
    Document Filter requests are requests for collections of documents that use a custom filter.

    The default item type returned is an enriched document for legacy reasons.


    **Custom filter (Document Filter Request)**


    Filter a collection of documents given the type and a filter string. This is a GET via POST request.
    The
    endpoint uses this design to keep the values used for filtering (the value of the "filter" property)
    from
    being logged.

    This request must have the following header and value:

    | HTTP Header  | HTTP Header value                                                   |
    |--------------|---------------------------------------------------------------------|
    | Content-Type | application/vnd.sas.investigation.data.document.filter.request+json |

    The body of the request will be a Document Filter Request. See the Document Filter Request model for
    more details.

    Microsoft SQL Server and Azure SQL Server have limitations on the number of parameters that can be
    used
    when querying databases. When using this endpoint to filter documents that are stored in an SQL
    Server data store,
    large and complex filter strings that contain over 2000 parameters might fail. To circumvent this
    limitation,
    split your filter expression into smaller expressions and make multiple requests to this endpoint.
    Then, combine the
    results as appropriate.

    **Filter By ID (Document ID Request)**


    Request specific documents by providing an entity type name and an array of document ID values.  Use
    this request
    when many documents by ID need to be requested.  There is a similar document endpoint that accepts
    multiple
    "id" query parameters, but it is limited by the maximum URI size allowed.  This request overcomes
    that limitation
    by placing the list of IDs in the body of a POST request.

    Document ID Requests must have the following header and value:

    | HTTP Header  | HTTP Header value                                                   |
    |--------------|---------------------------------------------------------------------|
    | Content-Type | application/vnd.sas.investigation.data.document.id.request+json     |

    The body of the request will be a Document ID Request. See the Document ID Request model for
    more details.

    Filtering child documents is not supported.

    Args:
        entity_type_name (str):
        accept_item (GetFilteredDocumentCollectionAcceptItem | Unset):
        body (DocumentFilterRequest | Unset): A request to filter a collection of documents.
        body (DocumentIdRequest | Unset): A request for a collection of documents by ID.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnrichedDocumentCollection | MaskedDocumentCollection | MaskedEnrichedDocumentCollection | PlainDocumentCollection | SasError
    """

    return (
        await asyncio_detailed(
            entity_type_name=entity_type_name,
            client=client,
            body=body,
            accept_item=accept_item,
        )
    ).parsed

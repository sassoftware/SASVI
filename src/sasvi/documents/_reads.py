# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Request builders for document reads.

Pure functions that turn the ``list`` / ``list_all`` filter arguments and the
``get_many`` id list into Data Hub request bodies, and read an id-lookup page
back. None of them sends a request, so each can be tested without a client.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Final, cast

from .._filters import filter_and, filter_eq
from .._generated.datahub.models.document_filter_request import DocumentFilterRequest
from .._generated.datahub.models.document_id_request import DocumentIdRequest
from .._generated.datahub.models.enriched_document import EnrichedDocument
from .._generated.datahub.types import UNSET
from .._service_utils import Page, collection_items, server_count
from ..errors import DocumentOperationError
from ..handles import raw_get

# An unbounded id list in ``get_many`` would become one oversized POST
# body and one oversized response; the server documents no cap, so the SDK
# slices the request itself.
_GET_MANY_CHUNK = 100

_ENRICHED_DOCUMENT_ACCEPT_ITEM: Final = (
    "application/vnd.sas.investigation.data.enriched.document+json"
)


def _document_filter(
    filter_: str | None,
    where: Mapping[str, str | int | float | bool] | None,
) -> str | None:
    clauses = [filter_eq(name, value) for name, value in (where or {}).items()]
    return filter_and(filter_, *clauses)


def _document_filter_request(
    combined: str | None,
    *,
    start: int,
    limit: int,
    depth: str,
    sort_by: str | None,
) -> DocumentFilterRequest:
    return DocumentFilterRequest(
        filter_=combined if combined is not None else UNSET,
        start=start,
        limit=limit,
        depth=depth,
        include_display_label=True,
        sort_by=sort_by if sort_by is not None else UNSET,
    )


def _document_id_request(
    chunk: Sequence[str], *, depth: str, start: int = 0, limit: int | None = None
) -> DocumentIdRequest:
    return DocumentIdRequest(
        document_ids=list(chunk),
        start=start,
        limit=len(chunk) if limit is None else limit,
        depth=depth,
        include_display_label=True,
    )


def _id_lookup_page(result: object) -> Page[object]:
    rows = list(collection_items(result))
    return Page(items=rows, total=server_count(result), consumed=len(rows))


def _raw_id(item: object) -> object:
    return raw_get(item, "id")


def _distinct_document_ids(document_ids: Sequence[str]) -> list[str]:
    for index, document_id in enumerate(document_ids):
        if not isinstance(document_id, str) or not document_id:
            raise DocumentOperationError(
                f"document_ids[{index}] must be a non-empty string, got {document_id!r}"
            )
    return list(dict.fromkeys(document_ids))


def _chunked(values: Sequence[str], size: int) -> list[list[str]]:
    return [list(values[index : index + size]) for index in range(0, len(values), size)]


def _collect_by_id(found: dict[str, EnrichedDocument], items: Iterable[object]) -> None:
    for item in items:
        document_id = raw_get(item, "id")
        if isinstance(document_id, str) and document_id:
            found[document_id] = cast(EnrichedDocument, item)

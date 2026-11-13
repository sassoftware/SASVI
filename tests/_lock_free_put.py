# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A whole-document PUT with no lock, for tests that need a competing writer.

This used to live in ``sasvi._document_runtime_base``. Nothing in the SDK
called it: every SDK write runs inside ``locked_write``, with the body read
under the lock. Keeping a lock-free PUT importable from the package
invited exactly that bug, so it is a test helper now.
"""

from __future__ import annotations

from typing import Any

from sasvi._document_write import PutDocumentWrite, _send_once
from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
from sasvi.errors import DocumentOperationError


def _put_internal_document_with_if_match(
    *,
    datahub_api: Any,
    entity_type_name: str,
    document_id: str,
    body: EnrichedDocument,
    if_match: str | None,
) -> EnrichedDocument:
    """PUT ``/documents/{type}/{id}`` with an optional ``If-Match`` header.

    A test helper: it takes no lock and reads nothing, so it stands in for a
    writer that ignores the SDK's locking.

    The generated ``update_internal_document`` operation does not expose an
    ``if_match`` kwarg even though the server honors the precondition (and
    returns 412 / 428 on mismatch). This helper issues the PUT through the
    generated client's underlying ``httpx2.Client`` so callers can attach the
    header and surface 412 as a typed conflict error instead of silently
    clobbering concurrent edits.

    When the underlying generated client is unavailable (e.g. inside unit
    tests that supply a fake DatahubAPI), this helper falls back to the
    standard ``update_internal_document`` proxy so test fixtures keep working.
    The fallback drops the If-Match header on purpose. Production code always
    goes through the safe path. It logs a WARNING so the weakened concurrency
    contract is visible instead of silent.
    """
    # The send and its 412/428 mapping live in ``_document_write`` now, so
    # this standalone PUT and the locked writes cannot drift apart again.
    result = _send_once(
        datahub_api,
        PutDocumentWrite(body),
        if_match,
        operation="Update",
        document_type=entity_type_name,
        document_id=document_id,
    )
    if result is None:
        raise DocumentOperationError(
            f"Updating parent {entity_type_name}/{document_id} returned no payload"
        )
    return result

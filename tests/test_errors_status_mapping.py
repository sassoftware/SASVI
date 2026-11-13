# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""HTTP status → typed error class mapping in ``sasvi.errors``.

A 412 (precondition failed) is the optimistic-concurrency failure the
conflict classes exist for, so the shared resolver maps it alongside 409.
"""

from __future__ import annotations

import pytest

from sasvi._generated.datahub.models.sas_error import SasError
from sasvi.errors import (
    AdminConflictError,
    AdminOperationError,
    ConflictError,
    DocumentConflictError,
    DocumentNotFoundError,
    DocumentOperationError,
    WorkflowStateError,
    _resolve_error_class,
    ensure_admin_success,
    ensure_datahub_success,
)


@pytest.mark.parametrize("status", [409, 412])
def test_resolve_error_class_maps_409_and_412_to_the_conflict_class(status: int) -> None:
    """Both conflict statuses resolve to the registered conflict class."""
    assert (
        _resolve_error_class(DocumentOperationError, status, conflict=DocumentConflictError)
        is DocumentConflictError
    )
    assert _resolve_error_class(DocumentOperationError, status) is DocumentOperationError


def test_resolve_error_class_keeps_other_statuses_on_their_classes() -> None:
    assert (
        _resolve_error_class(
            DocumentOperationError,
            404,
            not_found=DocumentNotFoundError,
            conflict=DocumentConflictError,
        )
        is DocumentNotFoundError
    )
    assert (
        _resolve_error_class(DocumentOperationError, 428, conflict=DocumentConflictError)
        is DocumentOperationError
    )
    assert _resolve_error_class(DocumentOperationError, None, conflict=DocumentConflictError) is (
        DocumentOperationError
    )


def test_ensure_datahub_success_raises_conflict_on_412() -> None:
    """A Data Hub 412 surfaces as DocumentConflictError (a ConflictError)."""
    with pytest.raises(DocumentConflictError) as excinfo:
        ensure_datahub_success(SasError(http_status_code=412, message="stale ETag"))
    assert isinstance(excinfo.value, ConflictError)
    assert isinstance(excinfo.value, DocumentOperationError)
    assert excinfo.value.status_code == 412
    assert "stale ETag" in str(excinfo.value)


def test_ensure_admin_success_raises_conflict_on_412() -> None:
    with pytest.raises(AdminConflictError) as excinfo:
        ensure_admin_success(SasError(http_status_code=412, message="stale"))
    assert isinstance(excinfo.value, AdminOperationError)
    assert excinfo.value.status_code == 412


def test_workflow_state_error_is_the_workflow_conflict_class() -> None:
    assert issubclass(WorkflowStateError, ConflictError)

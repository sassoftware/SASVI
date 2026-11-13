# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One error contract, run across every family and every status.

The translation is centralized -- ``_resolve_error_class``,
``_status_error``, ``_http_status_error``, ``_translate_generated_error`` -- but
``tests/test_errors_status_mapping.py`` covered it with five tests parametrized
over ``[409, 412]``. Nothing asserted that "equivalent failures have equivalent
structured meaning across services", which is the property callers branch on.

This runs the same scenarios through every registered family, so a new family
or a changed marker class cannot pass unnoticed.
"""

from __future__ import annotations

import json

import pytest

from sasvi.errors import (
    _FAMILIES,
    ConflictError,
    MalformedResponseError,
    NotFoundError,
    SVIError,
    _http_status_error,
    _malformed_success_error,
)

FAMILIES = sorted(_FAMILIES)

_SERVER_BODY = json.dumps({
    "errorCode": "SVI-1234",
    "message": "the server said no",
    "details": ["first", "second"],
}).encode("utf-8")


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("status", [400, 401, 403, 404, 409, 412, 429, 500, 503])
def test_every_family_keeps_the_status_and_the_server_code(family: str, status: int) -> None:
    """Whatever the family, a caller can read what the server actually said."""
    error = _http_status_error(family, "doing the thing", status_code=status, content=_SERVER_BODY)

    assert isinstance(error, SVIError)
    assert isinstance(error, _FAMILIES[family].default), (
        f"{family} must raise its own family's error type"
    )
    assert error.status_code == status
    assert error.error_code == "SVI-1234"
    assert "the server said no" in str(error)


@pytest.mark.parametrize("family", FAMILIES)
def test_not_found_is_marked_where_the_family_declares_one(family: str) -> None:
    """A 404 must be catchable as ``NotFoundError`` wherever that is supported."""
    error = _http_status_error(family, "reading it", status_code=404, content=_SERVER_BODY)
    declared = _FAMILIES[family].not_found

    if declared is None:
        # Search has no not-found marker; it must still be its own family type.
        assert isinstance(error, _FAMILIES[family].default)
    else:
        assert isinstance(error, declared)
        assert isinstance(error, NotFoundError)


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("status", [409, 412])
def test_conflict_is_marked_where_the_family_declares_one(family: str, status: int) -> None:
    """409 and 412 must be catchable as ``ConflictError`` where supported."""
    error = _http_status_error(family, "writing it", status_code=status, content=_SERVER_BODY)
    declared = _FAMILIES[family].conflict

    if declared is None:
        assert isinstance(error, _FAMILIES[family].default)
    else:
        assert isinstance(error, declared)
        assert isinstance(error, ConflictError)
        assert error.status_code == status


@pytest.mark.parametrize("family", FAMILIES)
def test_a_body_the_sdk_cannot_read_never_loses_the_status(family: str) -> None:
    """A proxy's HTML must not cost the caller the status it needs."""
    error = _http_status_error(
        family, "doing the thing", status_code=502, content=b"<html>bad gateway</html>"
    )

    assert error.status_code == 502
    assert isinstance(error, _FAMILIES[family].default)


@pytest.mark.parametrize("family", FAMILIES)
def test_an_unreadable_success_body_is_uncertain_in_every_family(family: str) -> None:
    """An unreadable success body is uncertain in every family, not just documents."""
    error = _malformed_success_error(
        family, "writing it", status_code=200, content=b"<html>not json</html>"
    )

    assert isinstance(error, MalformedResponseError)
    assert error.status_code == 200
    assert "may have been applied" in str(error)


@pytest.mark.parametrize("family", FAMILIES)
def test_equivalent_failures_have_equivalent_structure_across_families(family: str) -> None:
    """The point of the contract: one shape, whichever service failed."""
    error = _http_status_error(family, "doing the thing", status_code=403, content=_SERVER_BODY)

    assert error.status_code == 403
    assert error.error_code == "SVI-1234"
    assert error.details == ("first", "second"), (
        f"{family} dropped the server's detail list: {error.details}"
    )


def test_the_contract_covers_every_registered_family() -> None:
    """A new family must be added here, not quietly skipped."""
    assert set(FAMILIES) == set(_FAMILIES), "the parametrization drifted from the family table"
    assert len(FAMILIES) >= 5, FAMILIES


def test_a_code_key_in_a_raw_error_body_is_read_like_the_model_path() -> None:
    # C13-11: the raw-bytes extractor read only ``errorCode``; the model path also
    # accepts ``error_code`` and ``code``.
    from sasvi.errors import _error_fields_from_content

    assert _error_fields_from_content(b'{"code": "VI-1234"}')["error_code"] == "VI-1234"
    assert _error_fields_from_content(b'{"error_code": "VI-2"}')["error_code"] == "VI-2"
    assert _error_fields_from_content(b'{"errorCode": 7}')["error_code"] == "7"
    assert _error_fields_from_content(b'{"code": true}')["error_code"] is None

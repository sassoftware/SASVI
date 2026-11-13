# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests for tools.spec_diff $ref / path-item / inline-enum blind spots.

spec_diff previously inspected only operation-level,
literal (non-``$ref``) parameters and request bodies and only top-level
component enums. Real committed specs use ``$ref``'d request bodies
(files-v9/folders-v6), path-item-level parameters, and inline enum params
(svi-alert-v6), so genuine changes read as "No differences found" and a
maintainer could wrongly skip regeneration. These tests pin the fix.
"""

from __future__ import annotations

import copy
from typing import Any

from tools.spec_diff import diff_specs, render_diff


def _ref_body_spec() -> dict[str, Any]:
    """Return a spec whose operation's request body is a ``$ref``."""
    return {
        "openapi": "3.0.1",
        "info": {"title": "Files", "version": "9"},
        "paths": {
            "/files": {
                "post": {
                    "operationId": "uploadFile",
                    "requestBody": {"$ref": "#/components/requestBodies/UploadBody"},
                    "responses": {"201": {"description": "created"}},
                },
            },
        },
        "components": {
            "requestBodies": {
                "UploadBody": {
                    "content": {
                        "application/json": {"schema": {"type": "object"}},
                        "application/octet-stream": {"schema": {"type": "string"}},
                    },
                },
            },
        },
    }


def _path_param_spec() -> dict[str, Any]:
    """Return a spec whose parameter is declared at the path-item level."""
    return {
        "openapi": "3.0.1",
        "info": {"title": "Alerts", "version": "6"},
        "paths": {
            "/alerts": {
                "parameters": [
                    {"name": "tenant", "in": "query", "required": False},
                ],
                "get": {
                    "operationId": "listAlerts",
                    "responses": {"200": {"description": "ok"}},
                },
            },
        },
    }


def _inline_enum_spec() -> dict[str, Any]:
    """Return a spec whose parameter carries an inline (non-component) enum."""
    return {
        "openapi": "3.0.1",
        "info": {"title": "Alerts", "version": "6"},
        "paths": {
            "/alerts": {
                "get": {
                    "operationId": "listAlerts",
                    "parameters": [
                        {
                            "name": "status",
                            "in": "query",
                            "schema": {"type": "string", "enum": ["OPEN", "CLOSED"]},
                        },
                    ],
                    "responses": {"200": {"description": "ok"}},
                },
            },
        },
    }


def test_refd_request_body_media_type_drop_is_reported() -> None:
    old = _ref_body_spec()
    new = copy.deepcopy(old)
    new["info"]["version"] = "10"
    # Drop the octet-stream media type from the $ref'd request body.
    del new["components"]["requestBodies"]["UploadBody"]["content"]["application/octet-stream"]

    diff = diff_specs(old, new)

    assert not diff.is_empty
    assert len(diff.operations_changed) == 1
    change = diff.operations_changed[0]
    assert change.key == "POST /files"
    assert change.request_content_types_removed == ["application/octet-stream"]

    output = render_diff(diff, old_label="Files 9", new_label="Files 10")
    assert "- application/octet-stream" in output


def test_path_item_level_param_becoming_required_is_reported() -> None:
    old = _path_param_spec()
    new = copy.deepcopy(old)
    new["info"]["version"] = "7"
    # The path-item-level parameter becomes required.
    new["paths"]["/alerts"]["parameters"][0]["required"] = True

    diff = diff_specs(old, new)

    assert not diff.is_empty
    assert len(diff.operations_changed) == 1
    change = diff.operations_changed[0]
    assert change.key == "GET /alerts"
    assert change.parameters_newly_required == ["query 'tenant'"]

    output = render_diff(diff, old_label="Alerts 6", new_label="Alerts 7")
    assert "parameters newly required: query 'tenant'" in output


def test_inline_enum_value_change_is_reported() -> None:
    old = _inline_enum_spec()
    new = copy.deepcopy(old)
    new["info"]["version"] = "7"
    # Change an inline enum value: CLOSED -> CLOSED_FALSE_POSITIVE.
    new["paths"]["/alerts"]["get"]["parameters"][0]["schema"]["enum"] = [
        "OPEN",
        "CLOSED_FALSE_POSITIVE",
    ]

    diff = diff_specs(old, new)

    assert not diff.is_empty
    assert len(diff.enum_changes) == 1
    location, added, removed = diff.enum_changes[0]
    assert "status" in location
    assert added == ["CLOSED_FALSE_POSITIVE"]
    assert removed == ["CLOSED"]

    output = render_diff(diff, old_label="Alerts 6", new_label="Alerts 7")
    assert "CLOSED_FALSE_POSITIVE" in output


def test_identical_specs_still_report_no_differences() -> None:
    for factory in (_ref_body_spec, _path_param_spec, _inline_enum_spec):
        spec = factory()
        diff = diff_specs(spec, copy.deepcopy(spec))
        assert diff.is_empty
        output = render_diff(diff, old_label="x", new_label="x")
        assert "No differences found." in output

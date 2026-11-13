# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for tools.spec_diff — the API version-update diff report."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

from tools.spec_diff import diff_specs, main, render_diff

_OLD_SPEC: dict[str, Any] = {
    "openapi": "3.0.1",
    "info": {"title": "Alerts", "version": "6"},
    "paths": {
        "/alerts": {
            "get": {
                "operationId": "listAlerts",
                "parameters": [{"name": "limit", "in": "query", "required": False}],
                "responses": {"200": {"description": "ok"}},
            },
            "post": {
                "operationId": "bulkCreate",
                "responses": {"201": {"description": "created"}},
            },
        },
        "/alerts/{id}/actions": {
            "post": {
                "operationId": "performAction",
                "parameters": [
                    {"name": "force", "in": "query", "required": False},
                ],
                "requestBody": {"content": {"application/json": {"schema": {}}}},
                "responses": {"200": {"description": "ok"}},
            },
        },
    },
    "components": {
        "schemas": {
            "alertRep": {
                "type": "object",
                "required": ["id"],
                "properties": {"id": {}, "tenantId": {}},
            },
            "dispositionType": {"type": "string", "enum": ["OPEN", "OBSOLETE"]},
            "legacyRep": {"type": "object"},
        }
    },
}


def _new_spec() -> dict[str, Any]:
    spec = copy.deepcopy(_OLD_SPEC)
    spec["info"]["version"] = "7"
    # Operation added / removed.
    spec["paths"]["/alerts/{id}/history"] = {
        "get": {"operationId": "getAlertHistory", "responses": {"200": {"description": "ok"}}}
    }
    del spec["paths"]["/alerts"]["post"]
    # Operation changed: parameter now required, new header param, vendor
    # request content type, new response code.
    action = spec["paths"]["/alerts/{id}/actions"]["post"]
    action["parameters"][0]["required"] = True
    action["parameters"].append({"name": "X-Tenant", "in": "header", "required": True})
    action["requestBody"]["content"]["application/vnd.sas.action+json"] = {"schema": {}}
    action["responses"]["403"] = {"description": "forbidden"}
    # Schema added / removed, enum churn, newly required field.
    schemas = spec["components"]["schemas"]
    schemas["alertHistoryRep"] = {"type": "object"}
    del schemas["legacyRep"]
    schemas["dispositionType"]["enum"] = ["OPEN", "CLOSED_FALSE_POSITIVE"]
    schemas["alertRep"]["required"] = ["id", "tenantId"]
    return spec


def test_diff_specs_reports_every_change_category() -> None:
    diff = diff_specs(_OLD_SPEC, _new_spec())

    assert diff.operations_added == [("GET /alerts/{id}/history", "getAlertHistory")]
    assert diff.operations_removed == [("POST /alerts", "bulkCreate")]

    assert len(diff.operations_changed) == 1
    change = diff.operations_changed[0]
    assert change.key == "POST /alerts/{id}/actions"
    assert change.parameters_added == ["header 'X-Tenant'"]
    assert change.parameters_newly_required == ["query 'force'"]
    assert change.request_content_types_added == ["application/vnd.sas.action+json"]
    assert change.responses_added == ["403"]

    assert diff.schemas_added == ["alertHistoryRep"]
    assert diff.schemas_removed == ["legacyRep"]
    assert diff.enum_changes == [("dispositionType", ["CLOSED_FALSE_POSITIVE"], ["OBSOLETE"])]
    assert diff.newly_required_fields == [("alertRep", ["tenantId"])]


def test_render_diff_groups_sections_readably() -> None:
    output = render_diff(
        diff_specs(_OLD_SPEC, _new_spec()),
        old_label="Alerts 6",
        new_label="Alerts 7",
    )

    assert "Title/version: Alerts 6 -> Alerts 7" in output
    assert "+ GET /alerts/{id}/history  (operationId: getAlertHistory)" in output
    assert "- POST /alerts  (operationId: bulkCreate)" in output
    assert "parameters newly required: query 'force'" in output
    assert "~ dispositionType: + CLOSED_FALSE_POSITIVE, - OBSOLETE" in output
    assert "~ alertRep: 'tenantId' now required" in output


def test_identical_specs_report_no_differences() -> None:
    diff = diff_specs(_OLD_SPEC, copy.deepcopy(_OLD_SPEC))

    assert diff.is_empty
    output = render_diff(diff, old_label="Alerts 6", new_label="Alerts 6")
    assert "No differences found." in output


def test_cli_reports_and_exits_zero(tmp_path: Path, capsys) -> None:
    old_path = tmp_path / "old.yml"
    new_path = tmp_path / "new.yml"
    old_path.write_text(yaml.safe_dump(_OLD_SPEC))
    new_path.write_text(yaml.safe_dump(_new_spec()))

    exit_code = main([str(old_path), str(new_path)])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert "Comparing old.yml -> new.yml" in output
    assert "getAlertHistory" in output

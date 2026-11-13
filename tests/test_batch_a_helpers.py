# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from datetime import date, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from sasvi._document_runtime import (
    _build_field_values,
    _document_identifier,
    _document_label,
    _error_message,
    _field_values,
    _folder_uri,
    _guess_content_type,
    _is_image_content_type,
    _json_compatible,
    _sanitize_sheet_cell_payload,
    _sanitize_sheet_payload,
    _sheet_type,
)
from sasvi._generated.sand.models.filter_type_terms import FilterTypeTerms
from sasvi._generated.sand.models.object_identifier import ObjectIdentifier
from sasvi._generated.sand.models.object_type_fields import ObjectTypeFields
from sasvi._generated.sand.models.query_type_text import QueryTypeText
from sasvi._generated.sand.models.selection import Selection
from sasvi._generated.sand.models.selection_query_and_object_references import (
    SelectionQueryAndObjectReferences,
)
from sasvi._generated.sand.models.visualization_request_order import VisualizationRequestOrder
from sasvi._generated.sand.types import UNSET
from sasvi.search import (
    FilterBooleanExpr,
    QueryBooleanExpr,
    QueryFilterExpr,
    SearchHit,
    SearchResultRef,
    SearchVisualization,
    SelectionSpec,
    TermsFilterExpr,
    TextQueryExpr,
    TypeFilterExpr,
)
from sasvi.search._expressions import (
    _coerce_filter_payload,
    _coerce_numeric_bound,
    _coerce_query_payload,
    _normalize_datetime,
    _serialize_term_value,
)
from sasvi.search._order import _coerce_order_payload
from sasvi.search._request import (
    _coerce_entity_fields,
    _coerce_visualization_request_payload,
    _compile_visualizations,
    _normalize_types,
)
from sasvi.search._selection import (
    _coerce_selection_payload,
    _selection_query_payload,
)
from sasvi.search._wire import _normalize_identifier


class _ToDictStub:
    def to_dict(self) -> dict[str, Any]:
        return {"when": date(2026, 4, 1), "items": (1, 2)}


class _ToVIDictStub:
    def to_vi_dict(self) -> dict[str, Any]:
        return {"stamp": datetime(2026, 4, 1, 12, 30, 0)}


class _ModelDumpStub:
    def model_dump(self, *, by_alias: bool, exclude_none: bool) -> dict[str, Any]:
        assert by_alias is True
        assert exclude_none is True
        return {"payload": {"values": (3, 4)}}


class _VisualizationStub:
    def to_dict(self) -> dict[str, Any]:
        return {"type": "summary", "limit": 10}


class _FakeDocuments:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def get(self, *, entity_type_name: str, document_id: str) -> str:
        self.calls.append((entity_type_name, document_id))
        return f"{entity_type_name}:{document_id}"


class _FakeAlerts:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def get(self, *, alert_id: str) -> str:
        self.calls.append(alert_id)
        return f"alerts:{alert_id}"


def test_document_runtime_identity_metadata_and_message_helpers() -> None:
    snapshot = SimpleNamespace(
        object_type_name="alerts",
        field_values=SimpleNamespace(
            additional_properties={
                "alert_id": "alert-42",
                "displayLabel": "Display Label",
            }
        ),
        message="Detailed error",
    )
    fallback_snapshot = SimpleNamespace(
        type_name="cases",
        field_values=SimpleNamespace(
            additional_properties={
                "entity_nm": "Entity Label",
            }
        ),
        message="",
    )

    assert _field_values(snapshot) == {"alert_id": "alert-42", "displayLabel": "Display Label"}
    assert _field_values(SimpleNamespace()) == {}
    assert _document_identifier(snapshot) == "alert-42"
    assert _document_label(snapshot) == "Display Label"
    assert _document_label(fallback_snapshot) == "Entity Label"
    built = _build_field_values({"status": "open", "score": 99})
    assert built.additional_properties == {"status": "open", "score": 99}
    assert _error_message(snapshot, "fallback") == "Detailed error"
    assert _error_message(fallback_snapshot, "fallback") == "fallback"
    assert _error_message(SimpleNamespace(), "fallback") == "fallback"


def test_document_runtime_file_inputs_and_content_types(tmp_path) -> None:
    assert _guess_content_type("evidence.png", None) == "image/png"
    assert _guess_content_type("evidence.png", "application/custom") == "application/custom"
    assert _guess_content_type("no-extension", None) == "application/octet-stream"
    assert _is_image_content_type("image/png") is True
    assert _is_image_content_type("text/plain") is False
    assert _is_image_content_type(None) is False


def test_document_runtime_sheet_and_json_helpers() -> None:
    payload = {
        "created": "server-only",
        "name": "Sheet",
        "cells": [
            {
                "type": "IMAGE",
                "createdBy": "server-only",
                "contents": {"src": "image.png"},
            },
            "literal-cell",
        ],
    }
    folder = SimpleNamespace(
        links=[
            SimpleNamespace(rel="child", uri="/folders/child"),
            SimpleNamespace(rel="self", uri="/folders/root"),
        ]
    )
    sheet = SimpleNamespace(type_="TEXT", name="Top-level", additional_properties={})
    extra_sheet = SimpleNamespace(additional_properties={"type": "IMAGE", "name": "From extra"})
    dict_payload = {
        "dict_value": _ToDictStub(),
        "vi_value": _ToVIDictStub(),
        "model_value": _ModelDumpStub(),
        "tuple_value": (1, 2),
    }

    assert _sheet_type(sheet) == "TEXT"
    assert _sheet_type(extra_sheet) == "IMAGE"
    assert _sanitize_sheet_cell_payload({
        "type": " live ",
        "created": "server-only",
        "lastModifiedBy": "server-only",
        "contents": {"src": "image.png"},
    }) == {
        "type": "Live",
        "contents": {"src": "image.png"},
    }
    sanitized = _sanitize_sheet_payload(payload)

    assert "created" not in sanitized
    assert sanitized["cells"][0]["type"] == "Image"
    assert "createdBy" not in sanitized["cells"][0]
    assert sanitized["cells"][1] == "literal-cell"
    assert _folder_uri(folder) == "/folders/root"
    assert _json_compatible(dict_payload) == {
        "dict_value": {"when": "2026-04-01", "items": [1, 2]},
        "vi_value": {"stamp": "2026-04-01T12:30:00"},
        "model_value": {"payload": {"values": [3, 4]}},
        "tuple_value": [1, 2],
    }


def test_search_identifier_normalization_accepts_supported_shapes() -> None:
    tuple_identifier = _normalize_identifier(("alerts", "alert-1"))
    object_identifier = _normalize_identifier(SimpleNamespace(type="cases", id=99))
    document_identifier = _normalize_identifier(
        SimpleNamespace(document_type="accounts", document_id="acct-7")
    )

    assert tuple_identifier == ObjectIdentifier(type_="alerts", id="alert-1")
    assert object_identifier == ObjectIdentifier(type_="cases", id="99")
    assert document_identifier == ObjectIdentifier(type_="accounts", id="acct-7")

    with pytest.raises(TypeError, match="Expected an ObjectIdentifier"):
        _normalize_identifier(SimpleNamespace(name="invalid"))


def test_search_type_normalization() -> None:
    assert _normalize_types(None) is UNSET
    assert _normalize_types("alerts") == ["alerts"]
    assert _normalize_types(("alerts", "cases")) == ["alerts", "cases"]


def test_search_boolean_flattening() -> None:
    query = TextQueryExpr("alpha") & TextQueryExpr("beta") & TextQueryExpr("gamma")
    assert isinstance(query, QueryBooleanExpr)
    assert query.operator == "and"
    assert len(query.queries) == 3

    filter_ = (
        TermsFilterExpr(field="status", terms=("open",))
        & QueryFilterExpr(query=TextQueryExpr("fraud ring"))
    ) | TypeFilterExpr(types=("alerts", "cases"))
    assert isinstance(filter_, FilterBooleanExpr)


def test_search_date_and_numeric_helpers() -> None:
    calendar_day = date(2026, 4, 1)
    timestamp = datetime(2026, 4, 1, 12, 30, 0)

    assert _normalize_datetime(calendar_day) == datetime(2026, 4, 1, 0, 0, 0)
    assert _normalize_datetime(timestamp) is timestamp
    assert _serialize_term_value(True) == "true"
    assert _serialize_term_value(timestamp) == "2026-04-01T12:30:00"
    assert _serialize_term_value(calendar_day) == "2026-04-01"
    assert _coerce_numeric_bound(2) == 2.0
    assert _coerce_numeric_bound(None) is None

    with pytest.raises(
        TypeError,
        match="Numerical range filters do not accept date or datetime values",
    ):
        _coerce_numeric_bound(calendar_day)


def test_search_coercion_helpers_cover_generated_models_and_invalid_inputs() -> None:
    generated_query = QueryTypeText(language="lucene", text="fraud")
    generated_filter = FilterTypeTerms(field="status", terms=["open"])
    generated_selection = Selection(
        filter_=generated_filter,
        include=SelectionQueryAndObjectReferences(query=generated_query),
    )

    assert _coerce_query_payload(TextQueryExpr("fraud")) == {
        "type": "text",
        "language": "lucene",
        "text": "fraud",
    }
    assert _coerce_query_payload(generated_query) == {
        "type": "text",
        "language": "lucene",
        "text": "fraud",
    }
    assert _coerce_query_payload({"type": "text", "text": "raw"}) == {
        "type": "text",
        "text": "raw",
    }
    assert _coerce_query_payload(None) is None

    assert _coerce_filter_payload(TermsFilterExpr(field="status", terms=("open",))) == {
        "type": "terms",
        "field": "status",
        "terms": ["open"],
    }
    generated_filter_payload = _coerce_filter_payload(generated_filter)
    assert generated_filter_payload is not None
    assert generated_filter_payload["type"] == "terms"
    assert generated_filter_payload["field"] == "status"
    assert generated_filter_payload["terms"] == ["open"]
    # An unset optional field stays off the wire; it used to leak as a copied Unset.
    assert "objectType" not in generated_filter_payload
    assert _coerce_filter_payload({"type": "terms", "field": "status"}) == {
        "type": "terms",
        "field": "status",
    }
    assert _coerce_filter_payload(None) is None

    selection = (
        SelectionSpec()
        .filter(TermsFilterExpr(field="status", terms=("open",)))
        .include(query=TextQueryExpr("fraud"), ids=[("alerts", "alert-1")], compound_values=["A"])
        .deselect(ids=[("cases", "case-1")], compound_values=["B"])
    )
    assert _coerce_selection_payload(selection) == {
        "filter": {"type": "terms", "field": "status", "terms": ["open"]},
        "include": {
            "query": {"type": "text", "language": "lucene", "text": "fraud"},
            "objectIds": [{"type": "alerts", "id": "alert-1"}],
            "compoundValues": ["A"],
        },
        "exclude": {
            "objectIds": [{"type": "cases", "id": "case-1"}],
            "compoundValues": ["B"],
        },
    }
    generated_selection_payload = _coerce_selection_payload(generated_selection)
    assert generated_selection_payload is not None
    assert generated_selection_payload["filter"]["type"] == "terms"
    assert generated_selection_payload["filter"]["field"] == "status"
    assert generated_selection_payload["filter"]["terms"] == ["open"]
    assert "objectType" not in generated_selection_payload["filter"]
    assert generated_selection_payload["include"] == {
        "query": {"language": "lucene", "text": "fraud", "type": "text"}
    }
    assert "version" not in generated_selection_payload
    assert _coerce_selection_payload({"include": {"compoundValues": ["A"]}}) == {
        "include": {"compoundValues": ["A"]}
    }
    assert _coerce_selection_payload(None) is None

    assert _selection_query_payload(TextQueryExpr("fraud"), None, None) == {
        "query": {"type": "text", "language": "lucene", "text": "fraud"}
    }
    assert _selection_query_payload(
        None,
        [ObjectIdentifier(type_="alerts", id="alert-1")],
        None,
    ) == {"objectIds": [{"type": "alerts", "id": "alert-1"}]}
    assert _selection_query_payload(None, None, ["A"]) == {"compoundValues": ["A"]}
    assert _selection_query_payload(None, None, None) is None

    with pytest.raises(TypeError, match="Expected a search query expression"):
        _coerce_query_payload(123)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected a search filter expression"):
        _coerce_filter_payload(123)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected a selection spec"):
        _coerce_selection_payload(123)  # type: ignore[arg-type]


def test_search_entity_field_order_and_visualization_coercion_helpers() -> None:
    entity_fields = ObjectTypeFields(entity_name="alerts", field_names=["status"])
    order = VisualizationRequestOrder(type_="doc", direction="ascending")

    assert _coerce_entity_fields([
        entity_fields,
        {"entityName": "cases", "fieldNames": ["title"]},
    ]) == [
        {"entityName": "alerts", "fieldNames": ["status"]},
        {"entityName": "cases", "fieldNames": ["title"]},
    ]
    assert _coerce_entity_fields(None) is None
    assert _coerce_order_payload(order) == {"type": "doc", "direction": "ascending"}
    assert _coerce_order_payload({"type": "score"}) == {"type": "score"}
    assert _coerce_order_payload(None) is None

    assert _coerce_visualization_request_payload({"type": "summary"}) == {"type": "summary"}
    assert _coerce_visualization_request_payload(_VisualizationStub()) == {
        "type": "summary",
        "limit": 10,
    }
    # The visualization order takes every form Search.sort takes.
    with pytest.raises(TypeError, match="Expected an OrderExpr, a string"):
        _coerce_order_payload(123)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected a visualization request model or mapping"):
        _coerce_visualization_request_payload(123)

    compiled = _compile_visualizations([
        SearchVisualization.summary(name="named-summary"),
        SearchVisualization.table(name="custom-table"),
        {"summary_alias": {"type": "summary", "limit": 5}},
        {"type": "summary", "limit": 20},
        _VisualizationStub(),
    ])
    assert compiled == {
        "named-summary": {"type": "summary", "start": 1, "limit": 50},
        "custom-table": {"type": "table", "start": 1, "limit": 50},
        "summary_alias": {"type": "summary", "limit": 5},
        "summary": {"type": "summary", "limit": 20},
        "summary_2": {"type": "summary", "limit": 10},
    }


def test_search_result_wrappers_hydrate_bound_objects_and_refs() -> None:
    documents = _FakeDocuments()
    alerts = _FakeAlerts()

    alert_ref = SearchResultRef(
        entity_type_name="alerts",
        document_id="alert-1",
        label="Alert",
        _documents=documents,
        _alerts=alerts,
    )
    case_ref = SearchResultRef(
        entity_type_name="cases",
        document_id="case-1",
        label="Case",
        _documents=documents,
        _alerts=alerts,
    )

    assert alert_ref.hydrate() == "alerts:alert-1"
    assert case_ref.hydrate() == "cases:case-1"
    assert alerts.calls == ["alert-1"]
    assert documents.calls == [("cases", "case-1")]

    unbound = SearchResultRef(entity_type_name="alerts", document_id="alert-2")
    with pytest.raises(
        Exception,
        match="SearchResultRef is not bound to a search service",
    ):
        unbound.hydrate()

    alert_hit = SearchHit(
        entity_type_name="alerts",
        document_id="alert-3",
        label="Alert 3",
        fields={"status": "open"},
        raw={"id": "alert-3"},
        documents=documents,
        alerts=alerts,
    )
    case_hit = SearchHit(
        entity_type_name="cases",
        document_id="case-2",
        label="Case 2",
        fields={"status": "open"},
        raw={"id": "case-2"},
        documents=documents,
        alerts=alerts,
    )

    assert alert_hit.hydrate() == "alerts:alert-3"
    assert case_hit.hydrate() == "cases:case-2"
    assert alert_hit.entity_type_name == "alerts"
    assert alert_hit.document_id == "alert-3"
    # SearchHit behaves as a Mapping[str, Any] over its field values.
    assert alert_hit["status"] == "open"
    assert "status" in alert_hit
    assert list(iter(alert_hit)) == ["status"]
    assert len(alert_hit) == 1
    case_ref_from_hit = case_hit.to_ref()
    assert case_ref_from_hit.entity_type_name == "cases"
    assert case_ref_from_hit.document_id == "case-2"

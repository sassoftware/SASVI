# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Behavioral coverage for insights/workspaces service, models, handles, and markdown.

These tests complement ``tests/test_insights.py`` and ``tests/test_insight_markdown.py``
by exercising uncovered branches: model helper constructors and normalization,
service list/get/create fallback + error paths (sync and async), the markdown HTML
parser and href sanitizer, and the bound insight/workspace handle managers via the
DocumentRuntime harness reused from ``tests.test_insights``.
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timezone
from types import SimpleNamespace
from typing import Any

import pytest

from sasvi._document_runtime import DocumentRuntimeError
from sasvi.documents import (
    ImageInsightCellHandle,
    MapInsightCellHandle,
    NetworkInsightCellHandle,
    SummaryInsightCellHandle,
    TableInsightCellHandle,
)
from sasvi.documents import _insight_markdown as md
from sasvi.insights import (
    InsightCell,
    InsightUpdate,
    MapCell,
    NetworkCell,
    SummaryCell,
    TableCell,
    TimelineCell,
)
from sasvi.insights import models as m
from tests.test_insights import (
    FakeDatahubAPI,
    _make_sheet,
    client_document,
)


def _ns(**kwargs: Any) -> SimpleNamespace:
    return SimpleNamespace(**kwargs)


# ---------------------------------------------------------------------------
# insights/models.py — spec constructors and normalization helpers
# ---------------------------------------------------------------------------


def test_table_column_constructors_carry_field_label_and_type() -> None:
    assert m.TableColumn.field_spec("amount", label="Amount", type="numeric") == m.TableColumn(
        field="amount", label="Amount", type="numeric"
    )
    assert m.TableColumn.text("name", label="Name").type == "text"
    assert m.TableColumn.integer("count").type == "integer"
    # ``field`` is the data field again, not a monkeypatched constructor.
    assert not callable(getattr(m.TableColumn, "field", None))


def test_summary_field_spec_constructors() -> None:
    assert m.SummaryFieldSpec.field_spec("status", label="Status", type="text").field_name == (
        "status"
    )
    assert m.SummaryFieldSpec.text("status").type == "text"
    assert m.SummaryFieldSpec.integer("score").type == "integer"
    assert not callable(getattr(m.SummaryFieldSpec, "field", None))


def test_timeline_event_and_network_link_specs() -> None:
    event = m.TimelineEventSpec.field(
        "event_dttm",
        label="When",
        event_label="Opened",
        description_field="notes",
        type="object",
    )
    assert event.timestamp_field == "event_dttm"
    assert event.event_label == "Opened"

    link = m.NetworkLinkSpec.between(
        "a",
        "b",
        id="l1",
        label="knows",
        subtype="social",
        type="rel",
        width=2,
        style={"dash": "dot"},
    )
    assert (link.source, link.target, link.id) == ("a", "b", "l1")
    assert link.style == {"dash": "dot"}


def test_normalize_insight_document_from_mapping_payload_variants() -> None:
    doc = m._normalize_insight_document({
        "type": "supplier",
        "id": "S-1",
        "fields": {"title": "Acme"},
        "attachmentsCount": 3,
    })
    assert doc.document_type == "supplier"
    assert doc.document_id == "S-1"
    assert doc.label == "Acme"
    assert doc.attachments_count == 3
    assert doc.type_label == "Supplier"

    # fieldValues alias and displayLabel resolution.
    doc2 = m._normalize_insight_document({
        "objectTypeName": "account",
        "document_id": "A-1",
        "fieldValues": {"name": "Bank"},
    })
    assert doc2.document_type == "account"
    assert doc2.label == "Bank"


def test_normalize_insight_document_rejects_unknown_input() -> None:
    from sasvi.errors import InsightInputError

    # A typed error that is still a ValueError, no longer a bare TypeError.
    with pytest.raises(InsightInputError, match="Document handles or mapping payloads"):
        m._normalize_insight_document(object())


def test_insight_field_value_supports_dotted_and_missing_paths() -> None:
    fields = {"address": {"city": "Denver"}}
    assert m._insight_field_value(fields, "address.city") == "Denver"
    assert m._insight_field_value(fields, "address.zip") is None
    assert m._insight_field_value(fields, "missing") is None


def test_insight_row_value_maps_builtin_columns() -> None:
    doc = m._NormalizedInsightDocument(
        document_type="supplier",
        document_id="S-1",
        label="Acme",
        fields={"score": 7},
        attachments_count=2,
        type_label="Supplier",
        field_infos={},
    )
    assert m._insight_row_value(doc, "_type") == "supplier"
    assert m._insight_row_value(doc, "_label") == "Acme"
    assert m._insight_row_value(doc, "id") == "S-1"
    assert m._insight_row_value(doc, "_attachments_count") == 2
    assert m._insight_row_value(doc, "score") == 7


def test_coerce_float_and_timestamp_helpers() -> None:
    assert m._coerce_float(True) is None
    assert m._coerce_float(3) == 3.0
    assert m._coerce_float(" 4.5 ") == 4.5
    assert m._coerce_float("") is None
    assert m._coerce_float("nope") is None
    assert m._coerce_float(None) is None

    assert m._coerce_timestamp_string(None) is None
    aware = datetime(2026, 1, 2, 3, 4, tzinfo=timezone.utc)
    assert m._coerce_timestamp_string(aware).endswith("Z")
    assert m._coerce_timestamp_string(date(2026, 1, 2)) == "2026-01-02"
    assert m._coerce_timestamp_string("  2026  ") == "2026"
    assert m._coerce_timestamp_string("   ") is None
    assert m._coerce_timestamp_string(object()) is None


def test_timestamp_sort_value_orders_valid_before_invalid() -> None:
    valid = m._timestamp_sort_value("2026-01-02T00:00:00Z")
    invalid = m._timestamp_sort_value("not-a-date")
    assert valid[0] == 0
    assert invalid[0] == 1


def test_map_initial_view_input_accepts_multiple_shapes() -> None:
    assert m._map_initial_view_input(None) is None
    view = m.MapInitialView(viewCoordinates=[[1.0, 2.0]])
    assert m._map_initial_view_input(view) is view
    from_mapping = m._map_initial_view_input({"viewCoordinates": [[3.0, 4.0]]})
    assert from_mapping is not None
    assert from_mapping.view_coordinates == [[3.0, 4.0]]
    from_pairs = m._map_initial_view_input([[5, 6], [7, 8]])
    assert from_pairs is not None
    assert from_pairs.view_coordinates == [[5.0, 6.0], [7.0, 8.0]]


def test_network_node_id_requires_type_and_id() -> None:
    doc = m._NormalizedInsightDocument(
        document_type=None,
        document_id="x",
        label=None,
        fields={},
        attachments_count=None,
        type_label=None,
        field_infos={},
    )
    with pytest.raises(ValueError, match="type and id"):
        m._network_node_id(doc)


def test_network_link_resolve_endpoint_ambiguous_and_missing() -> None:
    node_ids = {"supplier~S-1"}
    with pytest.raises(ValueError, match="ambiguous"):
        m._network_link_resolve_endpoint("dup", node_ids=node_ids, document_ids={"dup": None})
    with pytest.raises(ValueError, match="does not match"):
        m._network_link_resolve_endpoint("nope", node_ids=node_ids, document_ids={})
    assert (
        m._network_link_resolve_endpoint(
            "S-1", node_ids=node_ids, document_ids={"S-1": "supplier~S-1"}
        )
        == "supplier~S-1"
    )


def test_visualization_cell_result_accessors_return_none_when_result_missing() -> None:
    assert TableCell().table_result is None
    assert SummaryCell().summary_result is None
    map_cell = MapCell()
    assert map_cell.map_result is None
    assert map_cell.tile_provider is None
    assert map_cell.initial_view is None
    timeline = TimelineCell()
    assert timeline.timeline_result is None
    assert timeline.timeline_view_range is None
    network = NetworkCell()
    assert network.network_data is None
    assert network.nodes == {}
    assert network.links == []


def test_parse_insight_cell_promotes_live_network_to_static_result() -> None:
    cell = m.parse_insight_cell({
        "type": "LIVE",
        "visualizationType": "Network",
        "networkData": {"nodes": {}, "links": [], "numNodes": 0},
        "zoomLevel": 3,
    })
    assert isinstance(cell, NetworkCell)
    assert cell.type == "STATIC"
    assert cell.result is not None
    assert cell.result.zoom_level == 3


def test_parse_insight_cell_passes_through_typed_instance() -> None:
    typed = InsightCell.text("hi")
    assert m.parse_insight_cell(typed) is typed


def test_insight_update_coerces_and_clears_cells() -> None:
    update = InsightUpdate(name="X", cells=[{"type": "TEXT", "contents": "<p>x</p>"}])
    assert isinstance(update.cells[0], m.TextInsightCell)
    assert InsightUpdate(name="Y").cells is None


def test_table_and_summary_from_documents_derive_rows_from_mappings() -> None:
    documents = [
        {"type": "supplier", "id": "S-1", "fields": {"name": "Acme", "score": 10}},
        {"type": "supplier", "id": "S-2", "fields": {"name": "Globex", "score": 20}},
    ]
    table = InsightCell.table_from_documents(documents=documents, columns=["name", ("score", "S")])
    result = table.table_result
    assert result is not None
    assert result.table is not None
    assert result.table.hit_count == 2
    labels = [heading.label for heading in result.table.column_headings]
    assert labels == ["Name", "S"]

    summary = InsightCell.summary_from_documents(documents=documents, fields=["name"])
    summary_result = summary.summary_result
    assert summary_result is not None
    assert summary_result.hit_count == 2


def test_table_from_documents_mixed_types_uses_generic_columns() -> None:
    documents = [
        {"type": "supplier", "id": "S-1", "fields": {"name": "Acme"}},
        {"type": "account", "id": "A-1", "fields": {"name": "Bank"}},
    ]
    table = InsightCell.table_from_documents(documents=documents, columns=["name"])
    result = table.table_result
    assert result is not None
    assert result.table is not None
    fields = [heading.field for heading in result.table.column_headings]
    assert fields == ["type", "label", "id"]


def test_from_documents_builders_reject_result_combination() -> None:
    documents = [{"type": "supplier", "id": "S-1", "fields": {}}]
    with pytest.raises(ValueError, match="manual control"):
        InsightCell.table_from_documents(documents=documents, columns=["x"], result={"a": 1})
    with pytest.raises(ValueError, match="manual control"):
        InsightCell.summary_from_documents(documents=documents, fields=["x"], result={"a": 1})


def test_map_from_documents_requires_valid_coordinates() -> None:
    with pytest.raises(ValueError, match="valid coordinates"):
        InsightCell.map_from_documents(
            documents=[{"type": "s", "id": "1", "fields": {"lat": "x", "lon": "y"}}],
            latitude_field="lat",
            longitude_field="lon",
        )


def test_map_from_documents_single_point_sets_default_zoom() -> None:
    cell = InsightCell.map_from_documents(
        documents=[{"type": "s", "id": "1", "fields": {"lat": 39.7, "lon": -105.0, "_label": "A"}}],
        latitude_field="lat",
        longitude_field="lon",
    )
    assert cell.result is not None
    assert cell.result.zoom == 18
    assert cell.map_result is not None
    assert cell.map_result.feature_count == 1


def test_timeline_from_documents_requires_a_timestamp() -> None:
    with pytest.raises(ValueError, match="non-null timestamp"):
        InsightCell.timeline_from_documents(
            documents=[{"type": "s", "id": "1", "fields": {}}],
            events=["event_dttm"],
        )


def test_network_from_documents_builds_nodes_and_resolved_links() -> None:
    documents = [
        {"type": "supplier", "id": "S-1", "fields": {"name": "Acme"}},
        {"type": "supplier", "id": "S-2", "fields": {"name": "Globex"}},
    ]
    cell = InsightCell.network_from_documents(
        documents=documents,
        links=[("S-1", "S-2")],
        zoom_level=2,
    )
    assert isinstance(cell, NetworkCell)
    data = cell.network_data
    assert data is not None
    assert set(data.nodes) == {"supplier~S-1", "supplier~S-2"}
    assert data.links[0].source == "supplier~S-1"
    assert data.links[0].target == "supplier~S-2"


# ---------------------------------------------------------------------------
# _insight_markdown.py — pure renderers, HTML parser, href sanitizer
# ---------------------------------------------------------------------------


def test_cell_label_covers_image_and_typed_and_unknown() -> None:
    assert md._cell_label(m.ImageInsightCell()) == "Image Cell"
    assert md._cell_label(_ns(type="custom", visualization_type=None)) == "Custom Cell"
    assert md._cell_label(_ns(type=None, visualization_type=None)) == "Insight Cell"


def test_render_image_cell_uses_image_location_fallback() -> None:
    rendered = md._render_image_cell(
        _ns(contents=None, image_url=None, image_location="/documents/a/b/files/1/content"),
        base_url="https://viya.example.test/svi-datahub",
    )
    assert rendered.startswith("![Insight image](https://viya.example.test/svi-datahub/documents/")


def test_render_table_cell_summary_only_when_headings_missing() -> None:
    cell = _ns(
        table_result=_ns(
            hits=_ns(hit_count=3),
            table=_ns(column_headings=[], data=[{"a": 1}]),
        )
    )
    rendered = md._render_table_cell(cell)
    assert rendered == "_3 hits • 1 rows_"


def test_render_summary_cell_counts_results_and_bare_entries() -> None:
    cell = _ns(
        summary_result=_ns(
            hit_count=None,
            results=[_ns(id="r1", label=None, type_label=None, type=None, fields=[])],
        )
    )
    rendered = md._render_summary_cell(cell)
    assert "_1 results_" in rendered
    assert "- r1" in rendered


def test_render_network_cell_link_without_label() -> None:
    nodes = {"n0": _ns(id="n0", label="N0", type_label=None, type=None)}
    cell = _ns(
        network_data=_ns(
            nodes=nodes,
            links=[
                _ns(source="n0", target="n0", label=None, type_label=None, type=None, subtype=None)
            ],
            num_nodes=1,
        ),
        zoom_level=None,
        result=None,
    )
    rendered = md._render_network_cell(cell)
    assert "- N0 -> N0" in rendered
    assert "N0 -> N0:" not in rendered


def test_render_text_analytics_falls_back_to_json_block() -> None:
    # A payload of only empty scalars yields no recursive lines, so the renderer
    # falls back to a fenced JSON block.
    rendered = md._render_text_analytics_cell(_ns(result=[None, ""]))
    assert rendered.startswith("```json")


def test_render_unknown_cell_uses_cell_when_payload_missing() -> None:
    rendered = md._render_unknown_cell(_ns(payload=None, cell={"type": "MYSTERY"}))
    assert "_Unsupported insight cell_" in rendered
    assert "MYSTERY" in rendered


def test_extract_image_details_non_string_non_mapping() -> None:
    source, alt, metadata = md._extract_image_details(42)
    assert source is None
    assert alt == "Insight image"
    assert metadata == {"contents": 42}


def test_absolute_markdown_url_documents_path_uses_datahub_base_path() -> None:
    absolute = md._absolute_markdown_url(
        "/documents/alerts/a/files/9/content",
        base_url="https://viya.example.test/svi-datahub/",
    )
    assert absolute == ("https://viya.example.test/svi-datahub/documents/alerts/a/files/9/content")
    # No base_url leaves relative source untouched.
    assert md._absolute_markdown_url("/x", base_url=None) == "/x"
    # Schemeless base_url is ignored.
    assert md._absolute_markdown_url("/x", base_url="not a url") == "/x"


def test_point_coordinates_rejects_short_or_non_numeric() -> None:
    assert md._point_coordinates([1.0]) is None
    assert md._point_coordinates("xy") is None


def test_recursive_markdown_lines_depth_limit_and_sequences() -> None:
    assert md._recursive_markdown_lines({"a": 1}, depth=3) == []
    lines = md._recursive_markdown_lines(["one", "two", {"nested": "deep"}])
    assert "- one" in lines
    assert any("nested" in line for line in lines)
    overflow = md._recursive_markdown_lines(list(range(7)))
    assert any("more items" in line for line in overflow)


def test_html_to_markdown_covers_inline_blocks_lists_headings_and_links() -> None:
    html = (
        "<h3>Title</h3>"
        "<p>Hello <strong>bold</strong> <em>it</em> <code>x</code><br>line</p>"
        "<ul><li>one</li><li>two</li></ul>"
        "<ol><li>first</li><li>second</li></ol>"
        '<a href="https://ok.example/a">link</a>'
        '<a href="javascript:alert(1)">bad</a>'
    )
    rendered = md._html_to_markdown(html)
    assert "### Title" in rendered
    assert "**bold**" in rendered
    assert "*it*" in rendered
    assert "`x`" in rendered
    assert "- one" in rendered
    assert "1. first" in rendered
    assert "2. second" in rendered
    assert "[link](https://ok.example/a)" in rendered
    # The javascript: href is dropped, leaving a bare bracketed label.
    assert "[bad]" in rendered
    assert "javascript:" not in rendered


def test_html_to_markdown_regex_fallback_on_parser_failure(monkeypatch: Any) -> None:
    class _Boom:
        def __init__(self) -> None:
            raise RuntimeError("boom")

    monkeypatch.setattr(md, "_HTMLToMarkdownParser", _Boom)
    assert md._html_to_markdown("<p>Hello <b>world</b></p>") == "Hello world"


def test_strip_html_tags_collapses_markup_and_whitespace() -> None:
    assert md._strip_html_tags("<p>Hello   <b>there</b></p>") == "Hello there"


def test_validate_href_accepts_safe_and_rejects_unsafe() -> None:
    assert md._validate_href(None) is None
    assert md._validate_href("   ") is None
    assert md._validate_href("https://ok.example/a") == "https://ok.example/a"
    assert md._validate_href("mailto:a@b.com") == "mailto:a@b.com"
    assert md._validate_href("/local/path") == "/local/path"
    assert md._validate_href("#anchor") == "#anchor"
    assert md._validate_href("javascript:alert(1)") is None
    assert md._validate_href("data:text/html;base64,AAAA") is None
    # Metacharacters that would corrupt the markdown link are percent-encoded.
    assert md._validate_href("/a(b)c") == "/a%28b%29c"


def test_validate_href_truncates_overlong_values() -> None:
    long = "https://ok.example/" + "a" * 5000
    result = md._validate_href(long)
    assert result is not None
    assert len(result) <= md._MAX_HREF_LENGTH


def test_format_scalar_covers_bool_number_str_and_container() -> None:
    assert md._format_scalar(None) == ""
    assert md._format_scalar(True) == "true"
    assert md._format_scalar(False) == "false"
    assert md._format_scalar(7) == "7"
    assert md._format_scalar("  x  ") == "x"
    assert md._format_scalar({"b": 1, "a": 2}) == '{"a": 2, "b": 1}'
    assert md._format_scalar(object()).startswith("<object")


def test_network_endpoint_label_handles_missing_nodes() -> None:
    assert md._network_endpoint_label({}, None) == "Unknown"
    assert md._network_endpoint_label({}, "n0") == "n0"


def test_italicized_summary_empty_placeholder() -> None:
    assert md._italicized_summary([], empty="Empty") == "_Empty_"


# ---------------------------------------------------------------------------
# insights/service.py — list/get/create/update/delete sync + async branches
# ---------------------------------------------------------------------------


def m_UNSET() -> Any:
    from sasvi._generated.datahub.types import UNSET

    return UNSET


# ---------------------------------------------------------------------------
# documents/insights.py — bound handle managers and cell handles
# ---------------------------------------------------------------------------


def _insight_with_cells(*cells: dict[str, Any], sheet_id: int = 100) -> Any:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=sheet_id, name="Notes", cells=list(cells))])
    document = client_document(api)
    insight = document.insights.get(insight_id=sheet_id)
    assert insight is not None
    return api, insight


def test_insight_handle_to_dict_and_refresh_and_delete() -> None:
    api, insight = _insight_with_cells(
        {"id": 5, "type": "TEXT", "contents": "<p>hi</p>"}, sheet_id=101
    )
    snapshot = insight.to_dict()
    assert snapshot["id"] == 101
    assert snapshot["name"] == "Notes"
    assert snapshot["cells"][0]["contents"] == "<p>hi</p>"

    refreshed = insight.refresh()
    assert refreshed.id == 101

    insight.delete()
    assert api.sheets == []


def test_insight_handle_refresh_and_delete_require_id() -> None:
    api = FakeDatahubAPI()
    document = client_document(api)
    insight = document.insights.create(name="Fresh")
    # Force the handle to lose its id to hit the no-id guards.
    object.__setattr__(insight, "_payload", {"name": "Fresh", "type": "NOTESHEET"})
    with pytest.raises(DocumentRuntimeError, match="has no id"):
        insight.refresh()
    with pytest.raises(DocumentRuntimeError, match="has no id"):
        insight.delete()


def test_insight_update_rejects_unknown_fields() -> None:
    _api, insight = _insight_with_cells({"id": 5, "type": "TEXT", "contents": "x"}, sheet_id=102)
    with pytest.raises(DocumentRuntimeError, match="Unsupported"):
        insight.update(not_a_field=1)


def test_insight_cells_get_returns_none_for_missing_cell() -> None:
    _api, insight = _insight_with_cells({"id": 5, "type": "TEXT", "contents": "x"}, sheet_id=103)
    assert insight.cells.get(cell_id=999) is None


def test_insight_cells_update_and_move_missing_cell_raise() -> None:
    _api, insight = _insight_with_cells({"id": 5, "type": "TEXT", "contents": "x"}, sheet_id=104)
    with pytest.raises(DocumentRuntimeError, match="Cell 999 was not found"):
        insight.cells.update(cell_id=999, cell=InsightCell.text("y"))
    with pytest.raises(DocumentRuntimeError, match="Cell 999 was not found"):
        insight.cells.move(cell_id=999, position=0)


def test_insight_cell_handle_refresh_to_dict_and_delete() -> None:
    _api, insight = _insight_with_cells(
        {"id": 5, "type": "TEXT", "contents": "<p>a</p>"},
        {"id": 6, "type": "TEXT", "contents": "<p>b</p>"},
        sheet_id=105,
    )
    cell = insight.cells.get(cell_id=5)
    assert cell is not None
    refreshed = cell.refresh()
    assert refreshed.id == 5
    assert refreshed.to_dict()["contents"] == "<p>a</p>"
    cell.remove()
    remaining = [c.id for c in insight.cells.list()]
    assert remaining == [6]


def test_insight_cell_handle_repr_includes_layout_details() -> None:
    _api, insight = _insight_with_cells(
        {"id": 5, "type": "TEXT", "contents": "x", "row": 2, "position": 1}, sheet_id=106
    )
    cell = insight.cells.get(cell_id=5)
    assert cell is not None
    text = repr(cell)
    assert "row=2" in text
    assert "position=1" in text


def test_visualization_cell_handles_expose_typed_accessors() -> None:
    table_cell = InsightCell.table_from_documents(
        documents=[{"type": "supplier", "id": "S-1", "fields": {"name": "Acme"}}],
        columns=["name"],
    ).model_dump(by_alias=True, exclude_none=True)
    table_cell["id"] = 10
    table_cell["filterModel"] = {"allFacets": [], "objectTypes": {}}
    table_cell["resultsPerPage"] = 25
    table_cell["visualizationOptions"] = {}

    _api, insight = _insight_with_cells(table_cell, sheet_id=107)
    handle = insight.cells.get(cell_id=10)
    assert isinstance(handle, TableInsightCellHandle)
    assert handle.result is not None
    assert handle.table_result is not None
    assert handle.results_per_page == 25
    assert handle.filter_model is not None
    assert handle.visualization_options is not None
    assert handle.documents == list(handle.cell.documents)
    assert handle.type == "STATIC"
    assert handle.visualization_type == "Table"


def test_summary_map_timeline_network_handles_resolve_typed_results() -> None:
    documents = [
        {"type": "supplier", "id": "S-1", "fields": {"name": "Acme", "lat": 39.7, "lon": -105.0}},
    ]
    summary = InsightCell.summary_from_documents(documents=documents, fields=["name"]).model_dump(
        by_alias=True, exclude_none=True
    )
    summary["id"] = 20
    map_cell = InsightCell.map_from_documents(
        documents=documents, latitude_field="lat", longitude_field="lon", label_field="name"
    ).model_dump(by_alias=True, exclude_none=True)
    map_cell["id"] = 21

    _api, insight = _insight_with_cells(summary, map_cell, sheet_id=108)
    summary_handle = insight.cells.get(cell_id=20)
    map_handle = insight.cells.get(cell_id=21)
    assert isinstance(summary_handle, SummaryInsightCellHandle)
    assert summary_handle.summary_result is not None
    assert isinstance(map_handle, MapInsightCellHandle)
    assert map_handle.map_result is not None
    assert map_handle.tile_provider == "SAS Open Street Map"
    assert map_handle.initial_view is not None


def test_network_handle_exposes_nodes_links_and_zoom() -> None:
    documents = [
        {"type": "supplier", "id": "S-1", "fields": {"name": "Acme"}},
        {"type": "supplier", "id": "S-2", "fields": {"name": "Globex"}},
    ]
    network = InsightCell.network_from_documents(
        documents=documents, links=[("S-1", "S-2")], zoom_level=4
    ).model_dump(by_alias=True, exclude_none=True)
    network["id"] = 30

    _api, insight = _insight_with_cells(network, sheet_id=109)
    handle = insight.cells.get(cell_id=30)
    assert isinstance(handle, NetworkInsightCellHandle)
    assert set(handle.nodes) == {"supplier~S-1", "supplier~S-2"}
    assert len(handle.links) == 1
    assert handle.zoom_level == 4
    assert handle.network_data is not None


def test_insight_add_image_cell_from_url_string_sets_image_location() -> None:
    _api, insight = _insight_with_cells(sheet_id=110)
    handle = insight.cells.add_image(contents="https://cdn.example.test/pic.png")
    assert isinstance(handle, ImageInsightCellHandle)
    payload = handle.to_dict()
    assert payload["image"] == "https://cdn.example.test/pic.png"


def test_insight_to_markdown_with_cell_headings() -> None:
    _api, insight = _insight_with_cells(
        {"id": 5, "type": "TEXT", "contents": "<p>hello</p>"}, sheet_id=111
    )
    rendered = insight.to_markdown(include_cell_headings=True)
    assert "[INSIGHT CELL 1 START" in rendered
    assert "hello" in rendered


def test_insights_manager_async_lifecycle() -> None:
    api = FakeDatahubAPI()
    document = client_document(api)

    created = asyncio.run(document.insights.create_async(name="Async Notes"))
    assert created.name == "Async Notes"

    listed = asyncio.run(document.insights.list_async())
    assert [i.name for i in listed] == ["Async Notes"]

    fetched = asyncio.run(document.insights.get_async(insight_id=created.id or 0))
    assert fetched is not None

    updated = asyncio.run(
        document.insights.update_async(
            insight_id=created.id or 0,
            insight=InsightUpdate(name="Async Updated"),
        )
    )
    assert updated.name == "Async Updated"

    asyncio.run(document.insights.delete_async(insight_id=created.id or 0))
    assert api.sheets == []


def test_insights_manager_get_returns_none_when_missing() -> None:
    api = FakeDatahubAPI()
    document = client_document(api)
    assert document.insights.get(insight_id=999) is None
    assert asyncio.run(document.insights.get_async(insight_id=999)) is None


def test_insights_manager_update_sync_replaces_payload() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=40, name="Notes")])
    document = client_document(api)
    updated = document.insights.update(insight_id=40, insight=InsightUpdate(name="Renamed"))
    assert updated.name == "Renamed"


# ---------------------------------------------------------------------------
# documents/workspaces.py — nodes, relationships, layout, async manager
# ---------------------------------------------------------------------------


def _plain_workspace(**overrides: Any) -> Any:
    payload: dict[str, Any] = {
        "sheet_id": 200,
        "name": "Workspace",
        "type_": "WORKSHEET",
        "nodes": [
            {
                "id": "node-1",
                "userDefinedLabel": "Supplier",
                "entityTypeName": "supplier",
                "documentId": "S-1",
                "x": 1,
                "y": 2,
            }
        ],
        "relationships": [
            {"id": "relationship-1", "sourceId": "node-1", "targetId": "node-1", "label": "self"}
        ],
    }
    payload.update(overrides)
    api = FakeDatahubAPI(sheets=[_make_sheet(**payload)])
    document = client_document(api)
    workspace = document.workspaces.get(workspace_id=payload["sheet_id"])
    assert workspace is not None
    return api, workspace


def test_workspace_node_property_fallbacks() -> None:
    _api, workspace = _plain_workspace()
    node = workspace.nodes.get(node_id="node-1")
    assert node is not None
    # x/y expand into a position mapping.
    assert node.position == {"x": 1, "y": 2}
    assert node.entity_type_name == "supplier"


def test_workspace_node_entity_type_and_document_id_from_type_and_composite_id() -> None:
    _api, workspace = _plain_workspace(
        nodes=[{"id": "supplier~S-9", "type": "supplier", "label": "S"}]
    )
    node = workspace.nodes.get(node_id="supplier~S-9")
    assert node is not None
    # entity_type_name falls back to "type"; document_id parsed from the id.
    assert node.entity_type_name == "supplier"
    assert node.document_id == "S-9"


def test_workspace_node_style_sets_all_fields() -> None:
    _api, workspace = _plain_workspace()
    node = workspace.nodes.get(node_id="node-1")
    assert node is not None
    styled = node.style(
        color="#111111",
        border_color="#222222",
        border_width=3,
        node_shape="hexagon",
        scale=1.25,
    )
    assert styled.color == "#111111"
    assert styled.border_color == "#222222"
    assert styled.border_width == 3
    assert styled.node_shape == "hexagon"
    assert styled.scale == 1.25


def test_workspace_node_refresh_and_missing_id_guards() -> None:
    _api, workspace = _plain_workspace()
    node = workspace.nodes.get(node_id="node-1")
    assert node is not None
    assert node.refresh().id == "node-1"

    object.__setattr__(node, "_payload", {"label": "orphan"})
    with pytest.raises(DocumentRuntimeError, match="has no id"):
        node.refresh()
    with pytest.raises(DocumentRuntimeError, match="has no id"):
        node.update(color="#000000")


def test_workspace_relationship_refresh_update_and_guards() -> None:
    _api, workspace = _plain_workspace()
    relationship = workspace.relationships.get(relationship_id="relationship-1")
    assert relationship is not None
    assert relationship.refresh().id == "relationship-1"

    updated = relationship.update(color="#abcdef", dash_type="dotted", width=2)
    assert updated.styling["color"] == "#abcdef"
    assert updated.styling["dash_type"] == "dotted"
    assert updated.to_dict()["width"] == 2

    object.__setattr__(relationship, "_payload", {"label": "orphan"})
    with pytest.raises(DocumentRuntimeError, match="has no id"):
        relationship.refresh()
    with pytest.raises(DocumentRuntimeError, match="has no id"):
        relationship.update(color="#000000")


def test_workspace_relationships_add_non_network_with_styling() -> None:
    _api, workspace = _plain_workspace()
    relationship = workspace.relationships.add(
        source_id="node-1",
        target_id="node-1",
        label="owns",
        color="#123456",
        dash_type="dashed",
        width=4,
        default_arrow_type="both",
        visible=True,
        custom=True,
        user_added=True,
    )
    payload = relationship.payload
    assert payload["sourceId"] == "node-1"
    assert payload["defaultArrowType"] == "both"
    assert payload["dashType"] == "dashed"
    assert payload["isCustom"] is True
    assert payload["userAdded"] is True


def test_workspace_relationships_get_and_node_get_return_none_when_missing() -> None:
    _api, workspace = _plain_workspace()
    assert workspace.relationships.get(relationship_id="missing") is None
    assert workspace.nodes.get(node_id="missing") is None


def test_workspace_nodes_add_entity_non_network_full_styling() -> None:
    _api, workspace = _plain_workspace()
    node = workspace.nodes.add_entity(
        entity_type_name="account",
        document_id="A-1",
        label="Account",
        position=(5, 6),
        color="#ff0000",
        shape="circle",
        node_shape="hexagon",
        border_color="#00ff00",
        border_width=2,
        scale=1.5,
        visible=True,
        node_id="custom-node",
    )
    assert node.id == "custom-node"
    assert node.color == "#ff0000"
    assert node.node_shape == "hexagon"
    assert node.border_color == "#00ff00"
    assert node.border_width == 2
    assert node.scale == 1.5


def test_workspace_nodes_remove_drops_node_and_incident_edges() -> None:
    _api, workspace = _plain_workspace()
    workspace.nodes.remove(node_id="node-1")
    assert workspace.nodes.list() == []
    assert workspace.relationships.list() == []


def test_workspace_relationships_remove_by_id() -> None:
    _api, workspace = _plain_workspace()
    workspace.relationships.remove(relationship_id="relationship-1")
    assert workspace.relationships.list() == []


def test_workspace_layout_get_returns_json_layout_and_handles_bad_json() -> None:
    _api, workspace = _plain_workspace(jsonLayout='{"mode":"force"}')
    assert workspace.layout.get() == {"mode": "force"}

    _api2, workspace2 = _plain_workspace(sheet_id=201, jsonLayout="{not json")
    # Invalid JSON is returned verbatim rather than raising.
    assert workspace2.layout.get() == "{not json"


def test_workspace_network_add_entity_rejects_conflicting_custom_id() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=210,
                name="Workspace",
                type_="WORKSHEET",
                cells=[
                    {
                        "id": 1,
                        "type": "LIVE",
                        "visualizationType": "Network",
                        "documents": [],
                        "networkData": {"nodes": {}, "links": [], "numNodes": 0},
                    }
                ],
            )
        ]
    )
    workspace = client_document(api).workspaces.get(workspace_id=210)
    assert workspace is not None
    with pytest.raises(DocumentRuntimeError, match="canonical VI id"):
        workspace.nodes.add_entity(
            entity_type_name="supplier", document_id="S-1", node_id="wrong-id"
        )


def test_workspace_network_add_entity_returns_existing_node() -> None:
    api = FakeDatahubAPI(
        sheets=[
            _make_sheet(
                sheet_id=211,
                name="Workspace",
                type_="WORKSHEET",
                cells=[
                    {
                        "id": 1,
                        "type": "LIVE",
                        "visualizationType": "Network",
                        "documents": [
                            {"type": "supplier", "id": "S-1", "uniqueId": "supplier#S-1"}
                        ],
                        "networkData": {
                            "nodes": {"supplier~S-1": {"id": "supplier~S-1", "type": "supplier"}},
                            "links": [],
                            "numNodes": 1,
                        },
                    }
                ],
            )
        ]
    )
    workspace = client_document(api).workspaces.get(workspace_id=211)
    assert workspace is not None
    existing = workspace.nodes.add_entity(entity_type_name="supplier", document_id="S-1")
    assert existing.id == "supplier~S-1"


def test_workspaces_manager_async_lifecycle() -> None:
    api = FakeDatahubAPI()
    document = client_document(api)

    created = asyncio.run(document.workspaces.create_async(name="WS Async"))
    assert created.name == "WS Async"

    listed = asyncio.run(document.workspaces.list_async())
    assert [w.name for w in listed] == ["WS Async"]

    fetched = asyncio.run(document.workspaces.get_async(workspace_id=created.id or 0))
    assert fetched is not None

    asyncio.run(document.workspaces.delete_async(workspace_id=created.id or 0))
    assert api.sheets == []


def test_workspaces_manager_get_returns_none_when_missing() -> None:
    api = FakeDatahubAPI()
    document = client_document(api)
    assert document.workspaces.get(workspace_id=999) is None
    assert asyncio.run(document.workspaces.get_async(workspace_id=999)) is None


# --- Workspace and cell builder inputs ----------------------------------------


def _network_workspace(api: FakeDatahubAPI, *, sheet_id: int = 212) -> Any:
    api.sheets.append(
        _make_sheet(
            sheet_id=sheet_id,
            name="Workspace",
            type_="WORKSHEET",
            cells=[
                {
                    "id": 1,
                    "type": "LIVE",
                    "visualizationType": "Network",
                    "documents": [],
                    "networkData": {"nodes": {}, "links": [], "numNodes": 0},
                }
            ],
        )
    )
    workspace = client_document(api).workspaces.get(workspace_id=sheet_id)
    assert workspace is not None
    return workspace


def test_extra_fields_cannot_override_a_network_node_identity() -> None:
    workspace = _network_workspace(FakeDatahubAPI())
    with pytest.raises(DocumentRuntimeError, match="conflict with the node's identity"):
        workspace.nodes.add_entity(entity_type_name="supplier", document_id="S-1", id="custom")


def test_removing_a_node_whose_document_id_has_a_tilde_removes_its_document() -> None:
    api = FakeDatahubAPI()
    workspace = _network_workspace(api)
    node = workspace.nodes.add_entity(entity_type_name="supplier", document_id="part~tail")
    workspace.nodes.remove(node_id=node.id)
    cell = api.sheets[-1].to_dict()["cells"][0]
    assert cell["documents"] == []
    assert cell["networkData"]["nodes"] == {}


def test_add_image_passes_its_upload_options() -> None:
    api = FakeDatahubAPI(sheets=[_make_sheet(sheet_id=71, name="Image Notes")])
    insight = client_document(api).insights.get(insight_id=71)
    assert insight is not None
    insight.cells.add_image(
        contents=b"\x89PNG\r\n\x1a\npayload",
        name="evidence.png",
        category="Evidence",
        description="desc",
    )
    # An image with a category is filed through the files route.
    stored = api.files[-1]
    assert getattr(stored, "name", None) == "evidence.png"
    assert getattr(stored, "category", None) == "Evidence"
    assert getattr(stored, "description", None) == "desc"


def test_timeline_sorts_date_only_and_zoned_timestamps_together() -> None:
    cell = InsightCell.timeline_from_documents(
        documents=[
            {"type": "alerts", "id": "a1", "fieldValues": {"opened": "2026-01-02"}},
            {"type": "alerts", "id": "a2", "fieldValues": {"opened": "2026-01-01T12:00:00Z"}},
        ],
        events=["opened"],
    )
    assert cell.timeline_result is not None
    assert cell.timeline_result.event_count == 2


@pytest.mark.parametrize("bad", ["NaN", "Infinity", "1e999", float("nan")])
def test_map_points_with_non_finite_coordinates_are_skipped(bad: Any) -> None:
    import json

    cell = InsightCell.map_from_documents(
        documents=[
            {"type": "site", "id": "s1", "fieldValues": {"lat": bad, "lon": 1.0}},
            {"type": "site", "id": "s2", "fieldValues": {"lat": 10.0, "lon": 20.0}},
        ],
        latitude_field="lat",
        longitude_field="lon",
    )
    json.dumps(cell.to_vi_dict(), allow_nan=False)
    assert cell.map_result is not None
    assert cell.map_result.feature_count == 1


# Builder input errors are typed, name the input, and check tuple shapes.


def test_builder_input_errors_are_sasvi_errors_and_value_errors() -> None:
    from sasvi.errors import InsightInputError, SVIError, ValidationError

    assert issubclass(InsightInputError, SVIError)
    assert issubclass(InsightInputError, ValidationError)
    assert issubclass(InsightInputError, ValueError)

    with pytest.raises(InsightInputError, match="documents must contain"):
        InsightCell.map_from_documents(documents=[1], latitude_field="a", longitude_field="b")
    with pytest.raises(InsightInputError, match="ambiguous|does not match"):
        InsightCell.network_from_documents(
            documents=[{"type": "a", "id": "1"}], links=[("1", "nope")]
        )
    with pytest.raises(InsightInputError, match="requires at least one document"):
        InsightCell.map_from_documents(
            documents=[{"type": "a", "id": "1"}], latitude_field="lat", longitude_field="lon"
        )
    with pytest.raises(InsightInputError, match="result="):
        InsightCell.table_from_documents(documents=[], columns=["a"], result={"x": 1})


@pytest.mark.parametrize(
    ("build", "name"),
    [
        (
            lambda: InsightCell.table_from_documents(documents=[], columns=[("a", "b", "c")]),
            "column",
        ),
        (lambda: InsightCell.summary_from_documents(documents=[], fields=[("a",)]), "field"),
        (
            lambda: InsightCell.timeline_from_documents(documents=[], events=[("a", "b", "c")]),
            "event",
        ),
        (lambda: InsightCell.network_from_documents(documents=[], links=[("a",)]), "link"),
    ],
    ids=["column", "field", "event", "link"],
)
def test_a_tuple_of_the_wrong_length_names_the_input(build: Any, name: str) -> None:
    from sasvi.errors import InsightInputError

    with pytest.raises(InsightInputError, match=f"{name}.*tuple"):
        build()


def test_a_bad_cell_in_a_list_names_its_index() -> None:
    import pydantic

    with pytest.raises(pydantic.ValidationError, match=r"cells\[1\]"):
        m.InsightCreate(
            name="x", cells=[{"type": "TEXT", "contents": "ok"}, {"type": "TEXT", "contents": 1}]
        )


# Builder contract gaps.


def test_network_from_documents_deduplicates_documents_by_type_and_id() -> None:
    first = {"type": "alerts", "id": "a-1", "displayLabel": "Alert 1"}
    second = {"type": "alerts", "id": "a-2", "displayLabel": "Alert 2"}

    cell = InsightCell.network_from_documents(
        documents=[first, first, second], links=[("a-1", "a-2")]
    )

    assert cell.network_data is not None
    assert cell.network_data.num_nodes == 2
    # The two nodes take the first two grid slots; no slot is left empty.
    assert [(node.x, node.y) for node in cell.nodes.values()] == [(0, 0), (240, 0)]
    assert [(link.source, link.target) for link in cell.links] == [("alerts~a-1", "alerts~a-2")]


def test_a_bare_id_is_ambiguous_only_across_different_types() -> None:
    from sasvi.errors import InsightInputError

    same_type = {"type": "alerts", "id": "a-1"}
    cell = InsightCell.network_from_documents(
        documents=[same_type, same_type], links=[("a-1", "a-1")]
    )
    assert [(link.source, link.target) for link in cell.links] == [("alerts~a-1", "alerts~a-1")]

    with pytest.raises(InsightInputError, match="ambiguous"):
        InsightCell.network_from_documents(
            documents=[{"type": "alerts", "id": "x"}, {"type": "person", "id": "x"}],
            links=[("x", "x")],
        )


def test_map_from_documents_skips_coordinates_out_of_range() -> None:
    from sasvi.errors import InsightInputError

    valid = {"type": "a", "id": "1", "fieldValues": {"lat": 35.8, "lon": -78.6}}
    invalid = {"type": "a", "id": "2", "fieldValues": {"lat": 999, "lon": -999}}
    cell = InsightCell.map_from_documents(
        documents=[valid, invalid], latitude_field="lat", longitude_field="lon"
    )
    assert cell.map_result is not None
    assert cell.map_result.feature_count == 1

    with pytest.raises(InsightInputError, match="valid coordinates"):
        InsightCell.map_from_documents(
            documents=[invalid], latitude_field="lat", longitude_field="lon"
        )


def test_timeline_from_documents_accepts_epoch_millisecond_timestamps() -> None:
    cell = InsightCell.timeline_from_documents(
        documents=[{"type": "a", "id": "1", "fieldValues": {"t": 1700000000000}}],
        events=["t"],
    )
    assert cell.timeline_result is not None
    assert cell.timeline_result.swim_lane_entries[0].start_timestamp == "2023-11-14T22:13:20Z"


def test_normalized_cell_keeps_an_extra_whose_value_is_none() -> None:
    cell = InsightCell.text("x", metadata=None)

    wire = m.normalize_insight_cell_payload(cell)

    assert "metadata" in wire and wire["metadata"] is None
    assert m.parse_insight_cell(wire) == cell


def test_insight_create_has_no_version_claim_by_default() -> None:
    assert m.InsightCreate(name="x").version is None
    assert m.Insight(name="x").version is None

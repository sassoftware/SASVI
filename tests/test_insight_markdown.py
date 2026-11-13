# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from sasvi.documents._insight_markdown import (
    _absolute_markdown_url,
    _cell_label,
    _extract_image_details,
    _html_to_markdown,
    _HTMLToMarkdownParser,
    _inline,
    _markdown_table,
    _metadata_lines,
    _point_coordinates,
    _render_image_cell,
    _render_live_reference_fallback,
    _render_map_cell,
    _render_network_cell,
    _render_summary_cell,
    _render_table_cell,
    _render_text_analytics_cell,
    _render_text_cell,
    _render_timeline_cell,
    _render_unknown_cell,
    _typed_cell,
    render_insight_markdown,
)


def _ns(**kwargs: Any) -> SimpleNamespace:
    return SimpleNamespace(**kwargs)


def test_plain_text_javascript_link_is_neutralized() -> None:
    # A plain-markdown text cell must not pass a live javascript: link
    # through to the rendered markdown (the href guard only covered <a href>).
    rendered = _html_to_markdown("Click [here](javascript:alert(document.cookie))")
    # The label bracket is escaped, so no [label](url) link can form.
    assert "[here]" not in rendered
    assert "\\[here\\]" in rendered


def test_html_wrapped_link_syntax_is_neutralized() -> None:
    # Link syntax inside HTML text nodes must also be escaped once the
    # surrounding tags are stripped.
    rendered = _html_to_markdown("<p>Click [here](javascript:alert(1))</p>")
    assert "[here]" not in rendered
    assert "\\[here\\]" in rendered


def test_image_cell_rejects_javascript_source() -> None:
    # A javascript: image source must be dropped, not emitted as a live
    # ![](javascript:...) image.
    cell = _ns(
        contents=None,
        image_url="javascript:alert(1)",
        image_location=None,
    )
    rendered = _render_image_cell(cell, base_url=None)
    assert "javascript:" not in rendered
    assert rendered.startswith("_Image cell_")


def test_image_cell_escapes_alt_text() -> None:
    # Tenant-controlled alt text must not break out of the ![...] label.
    cell = _ns(
        contents=None,
        image_url="https://img.example.com/x.png",
        image_location=None,
        alt_text="x](javascript:alert(1)) [y",
    )
    rendered = _render_image_cell(cell, base_url=None)
    # The injected label-breakout brackets are escaped.
    assert "](javascript:alert(1))" not in rendered


def test_render_text_helpers_cover_html_and_scalar_fallbacks() -> None:
    rich = _ns(contents="<h2>Title</h2><p>Hello <strong>World</strong></p><ul><li>One</li></ul>")

    assert "## Title" in _render_text_cell(rich)
    assert "Hello **World**" in _render_text_cell(rich)
    assert "- One" in _render_text_cell(rich)
    assert _render_text_cell(_ns(contents={"status": "OPEN"})) == '{"status": "OPEN"}'
    assert _html_to_markdown("plain text") == "plain text"
    assert _cell_label(_ns(type="STATIC", visualization_type="Table")) == "Table Cell"
    assert _typed_cell(_ns(cell=rich)).contents == rich.contents


def test_render_image_helpers_cover_document_urls_fallbacks_and_metadata() -> None:
    base_url = "https://viya.example.test/svi-datahub"
    mapped = _ns(
        contents={
            "src": "/documents/alerts/alert-1/files/123/content",
            "alt": "Evidence",
            "category": "profile",
        }
    )

    rendered = _render_image_cell(mapped, base_url=base_url)
    assert (
        "![Evidence](https://viya.example.test/svi-datahub/documents/alerts/alert-1/files/123/content)"
        in rendered
    )
    assert "- category: profile" in rendered

    fallback = _render_image_cell(
        _ns(contents={"label": "Missing image", "category": "evidence"}),
        base_url=base_url,
    )
    assert fallback.splitlines()[0] == "_Image cell_"
    assert "- label: Missing image" in fallback

    image_url = _render_image_cell(
        _ns(contents={}, image_url="https://cdn.example.test/image.png", image_location=None),
        base_url=base_url,
    )
    assert image_url == "![Insight image](https://cdn.example.test/image.png)"

    assert _extract_image_details(" /images/example.png ") == (
        "/images/example.png",
        "Insight image",
        {},
    )
    assert _absolute_markdown_url("/files/123/content", base_url=base_url) == (
        "https://viya.example.test/files/123/content"
    )


def test_render_table_and_summary_cells_cover_fallbacks_previews_and_overflow() -> None:
    headings = [
        _ns(label="Name", field="name"),
        _ns(label="Score", field="score"),
    ]
    rows = [{"name": f"Item {index}", "score": index} for index in range(6)]
    table_cell = _ns(
        table_result=_ns(
            hits=_ns(hit_count=6),
            table=_ns(column_headings=headings, data=rows),
        )
    )

    rendered_table = _render_table_cell(table_cell)
    assert "_6 hits • 6 rows_" in rendered_table
    assert "| Name | Score |" in rendered_table
    assert "| Item 0 | 0 |" in rendered_table
    assert "…and 1 more row" in rendered_table
    assert _render_table_cell(_ns(table_result=None, documents=[1, 2])) == (
        "_Table cell referencing 2 documents._"
    )

    summary_results = [
        _ns(
            id=f"item-{index}",
            label=f"Alert {index}",
            type_label="Alert",
            type="alerts",
            fields=[
                _ns(name="Status", field_name="status", formatted_value="Open", value=None),
                _ns(name="Score", field_name="score", formatted_value=None, value=index),
            ],
        )
        for index in range(6)
    ]
    summary_cell = _ns(summary_result=_ns(hit_count=6, results=summary_results))
    rendered_summary = _render_summary_cell(summary_cell)
    assert "_6 results_" in rendered_summary
    assert "- Alert 0 (Alert): Status: Open; Score: 0" in rendered_summary
    assert "…and 1 more result" in rendered_summary
    assert _render_summary_cell(_ns(summary_result=None, documents=[])) == "_Summary cell_"


def test_render_map_timeline_and_network_cells_cover_previews_and_fallbacks() -> None:
    features = [
        _ns(
            uuid=f"feature-{index}",
            geometry=_ns(type="Point", coordinates=[-105.0 - index, 39.7 + index]),
            properties=_ns(event_count=index + 1),
        )
        for index in range(6)
    ]
    map_cell = _ns(
        map_result=_ns(feature_count=6, event_count=12, features=_ns(features=features)),
        tile_provider="SAS Open Street Map",
        initial_view=_ns(view_coordinates=[[0, 0], [1, 1]]),
    )
    rendered_map = _render_map_cell(map_cell)
    assert "_6 features • 12 events • SAS Open Street Map • view set_" in rendered_map
    assert "- Point (1 events) [feature-0] @ 39.7, -105.0" in rendered_map
    assert "…and 1 more feature" in rendered_map

    entries = [
        _ns(
            start_timestamp=f"2026-04-0{index + 1}T00:00:00Z",
            event_label=f"Event {index}",
            event_id=f"event-{index}",
            event_description=None,
            group="Case A",
        )
        for index in range(6)
    ]
    timeline_cell = _ns(
        timeline_result=_ns(event_count=6, swim_lane_entries=entries),
        timeline_view_range=_ns(start="2026-04-01T00:00:00Z", end="2026-04-30T23:59:59Z"),
    )
    rendered_timeline = _render_timeline_cell(timeline_cell)
    assert "_6 events • 2026-04-01T00:00:00Z -> 2026-04-30T23:59:59Z_" in rendered_timeline
    assert "- 2026-04-01T00:00:00Z - Event 0 - Case A" in rendered_timeline
    assert "…and 1 more event" in rendered_timeline

    nodes = {
        f"node-{index}": _ns(id=f"node-{index}", label=f"Node {index}", type_label="Entity")
        for index in range(6)
    }
    links = [
        _ns(
            source="node-0",
            target=f"node-{index + 1}",
            label=f"Link {index}",
            type=None,
            type_label=None,
            subtype=None,
        )
        for index in range(6)
    ]
    network_cell = _ns(network_data=_ns(nodes=nodes, links=links, num_nodes=6), zoom_level=2)
    rendered_network = _render_network_cell(network_cell)
    assert "_6 nodes • 6 links • zoom 2_" in rendered_network
    assert "**Nodes**" in rendered_network
    assert "- Node 0 (Entity)" in rendered_network
    assert "**Links**" in rendered_network
    assert "- Node 0 -> Node 1: Link 0" in rendered_network
    assert "…and 1 more node" in rendered_network
    assert "…and 1 more link" in rendered_network
    assert _render_network_cell(_ns(network_data=None, documents=[1])) == (
        "_Network cell referencing 1 documents._"
    )


def test_render_text_analytics_unknown_and_misc_helpers_cover_nested_payloads() -> None:
    analytics = _render_text_analytics_cell(
        _ns(
            result={
                "sentiment": "negative",
                "topics": [{"label": "risk"}, {"label": "fraud"}],
                "nested": {"a": 1, "b": 2, "c": 3, "d": 4, "e": 5, "f": 6},
            }
        )
    )
    assert "- **sentiment**: negative" in analytics
    assert "- **topics**:" in analytics
    assert "- **label**: risk" in analytics
    assert "…and 1 more entries" in analytics
    assert _render_text_analytics_cell(_ns(result=None, documents=[1, 2])) == (
        "_Text Analytics cell referencing 2 documents._"
    )

    unknown = _render_unknown_cell(_ns(payload={"foo": "bar"}))
    assert "_Unsupported insight cell_" in unknown
    assert '"foo": "bar"' in unknown

    assert _point_coordinates([-105.0, 39.7, 0]) == (39.7, -105.0)
    assert _point_coordinates(["x", "y"]) is None
    assert _metadata_lines({"label": "Evidence", "empty": None}) == ["- label: Evidence"]
    assert _markdown_table(
        labels=["Name|Value"],
        fields=["name"],
        rows=[{"name": "Alert\n1"}],
    ) == [
        "| Name\\|Value |",
        "| --- |",
        "| Alert 1 |",
    ]
    assert _render_live_reference_fallback("timeline", _ns(documents=[])) == "_Timeline cell_"
    assert render_insight_markdown(insight_name=None, cells=[]) == "_No insight cells._"


# Every tenant string the renderer emits is escaped, not only image alt
# text and HTML text nodes. The output feeds MCP tools and LLM-facing surfaces.
_LINK = "[x](javascript:alert(1))"
_TAG = "<img src=x onerror=alert(1)>"


def _assert_inert(rendered: str) -> None:
    assert "](javascript:" not in rendered.replace("\\]", "")
    assert "<img" not in rendered
    assert "&lt;img" in rendered or "\\[x\\]" in rendered


def test_title_is_escaped() -> None:
    rendered = render_insight_markdown(insight_name=f"{_LINK} {_TAG}\n# injected", cells=[])
    first = rendered.splitlines()[0]
    assert first.startswith("# ")
    assert "\\[x\\]" in first and "&lt;img" in first
    assert "\n# injected" not in rendered


def test_text_cell_with_entity_encoded_html_stays_text() -> None:
    rendered = _html_to_markdown("<p>&lt;img src=x onerror=alert(1)&gt;</p>")
    assert "<img" not in rendered
    assert "&lt;img src=x onerror=alert(1)&gt;" in rendered


def test_table_headers_and_cells_are_escaped() -> None:
    cell = _ns(
        table_result=_ns(
            hits=_ns(hit_count=1),
            table=_ns(
                column_headings=[_ns(label=_LINK, field="name")],
                data=[{"name": _TAG}],
            ),
        )
    )
    rendered = _render_table_cell(cell)
    _assert_inert(rendered)
    assert "\\[x\\]" in rendered and "&lt;img" in rendered


def test_summary_labels_and_values_are_escaped() -> None:
    cell = _ns(
        summary_result=_ns(
            hit_count=1,
            results=[
                _ns(
                    id="a",
                    label=_LINK,
                    type_label=_TAG,
                    type="alerts",
                    fields=[_ns(name=_TAG, field_name="f", formatted_value=_LINK, value=None)],
                )
            ],
        )
    )
    _assert_inert(_render_summary_cell(cell))


def test_image_metadata_is_escaped() -> None:
    lines = _metadata_lines({_LINK: _TAG})
    _assert_inert("\n".join(lines))


# The renderer feeds svi_get_insight, so its output is bounded, its HTML
# parser is linear, and tenant text cannot break the markdown it is placed in.


def _big_value() -> dict[str, str]:
    return {f"k{index}": "v" * 100 for index in range(2000)}


def test_table_values_columns_and_rows_are_bounded() -> None:
    headings = [_ns(label=f"C{index}", field=f"c{index}") for index in range(500)]
    rows = [{"c0": _big_value()}] * 100
    cell = _ns(
        table_result=_ns(hits=_ns(hit_count=100), table=_ns(column_headings=headings, data=rows))
    )

    rendered = _render_table_cell(cell)

    assert len(rendered) < 20_000
    assert "…and 490 more columns" in rendered
    assert "…and 95 more rows" in rendered
    assert "chars)" in rendered


def test_summary_values_are_bounded() -> None:
    results = [
        _ns(
            id="1",
            label="Alert",
            type_label=None,
            type=None,
            fields=[_ns(name="f", field_name="f", formatted_value=None, value=_big_value())],
        )
    ]
    rendered = _render_summary_cell(_ns(summary_result=_ns(hit_count=1, results=results)))

    assert len(rendered) < 2_000
    assert "chars)" in rendered


def test_json_blocks_are_bounded() -> None:
    unknown = _render_unknown_cell(_ns(payload={"blob": "x" * 2_000_000}))
    assert len(unknown) < 6_000
    assert "truncated (4096 of" in unknown

    analytics = _render_text_analytics_cell(_ns(result={"a": {"b": {"c": {"d": "x" * 500_000}}}}))
    assert len(analytics) < 6_000
    assert "truncated (4096 of" in analytics


def test_inline_image_data_is_not_echoed() -> None:
    under_key = _render_image_cell(
        _ns(
            contents={"data": "iVBOR" + "A" * 100_000, "alt": "x"},
            image_url=None,
            image_location=None,
        ),
        base_url=None,
    )
    assert len(under_key) < 500
    assert "inline image data omitted" in under_key

    bare = _render_image_cell(
        _ns(contents="iVBOR" + "A" * 100_000, image_url=None, image_location=None),
        base_url=None,
    )
    assert bare.splitlines()[0] == "_Image cell_"
    assert len(bare) < 500

    as_data_url = _render_image_cell(
        _ns(
            contents={"src": "data:image/png;base64," + "A" * 100_000},
            image_url=None,
            image_location=None,
        ),
        base_url=None,
    )
    assert len(as_data_url) < 500


class _CountingParts(list[str]):
    iterations = 0

    def __iter__(self) -> Any:
        self.iterations += 1
        return super().__iter__()


def test_html_parser_does_not_rejoin_its_output_on_every_block() -> None:
    parser = _HTMLToMarkdownParser()
    parts = _CountingParts()
    parser._parts = parts
    parser.feed("<p>para</p>" * 1000)
    parser.close()

    rendered = parser.render()

    assert rendered.count("para") == 1000
    # Only render() reads the parts; a block break must not join them all.
    assert parts.iterations == 1


def test_block_breaks_render_as_before() -> None:
    assert (
        _html_to_markdown(
            "<p>a</p><br><p>b</p><ul><li>x</li><li>y</li></ul><ol><li>one</li><li>two</li></ol>"
            "<h2>H</h2>tail"
        )
        == "a\n\nb\n\n- x\n\n- y\n\n1. one\n\n2. two\n\n## H\n\ntail"
    )
    assert _html_to_markdown("<div>a<br><br></div><p>b</p>") == "a\n\nb"
    assert _html_to_markdown("lead<p>a</p><p>b</p>") == "lead\n\na\n\nb"
    assert _html_to_markdown("<ul><li>a<ul><li>b</li></ul></li></ul>") == "- a\n\n  - b"


def test_emphasis_characters_in_tenant_text_are_escaped() -> None:
    assert _inline("*c* _d_ `e`") == "\\*c\\* \\_d\\_ \\`e\\`"
    cell = _ns(
        map_result=_ns(feature_count=1, event_count=None, features=_ns(features=[])),
        tile_provider="ESRI_World_Imagery",
        initial_view=None,
    )
    assert _render_map_cell(cell).splitlines()[0] == "_1 features • ESRI\\_World\\_Imagery_"

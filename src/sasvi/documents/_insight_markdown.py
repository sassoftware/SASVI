# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Render document insight cells as human-readable Markdown.

Converts insight cell payloads into a compact Markdown document suitable for
previews and exports. The payloads are text cells, whose HTML is normalized to
Markdown, image cells, and network-graph cells.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from html.parser import HTMLParser
from typing import Any, cast
from urllib.parse import urlsplit

from ..entities.base import BaseVIEntity
from ..insights.models import (
    ImageInsightCell,
    InsightCell,
    InsightNetworkData,
    InsightNetworkNode,
    NetworkCell,
    TextInsightCell,
)

_CELL_PREVIEW_LIMIT = 5
_JSON_FENCE = "```json"
# The output feeds svi_get_insight and LLM prompts, and nothing bounded
# it. A table with a 200 KB JSON field value, a STATIC cell with megabytes of
# contents or an image cell holding inline base64 rendered in full.
_TABLE_COLUMN_PREVIEW_LIMIT = 10
_SCALAR_PREVIEW_LIMIT = 200
_JSON_BLOCK_LIMIT = 4096
_INLINE_IMAGE_DATA_MIN_LENGTH = 512
_BASE64_TEXT = re.compile(r"[A-Za-z0-9+/=\s]+")


def render_insight_markdown(
    *,
    insight_name: str | None,
    cells: Sequence[Any],
    base_url: str | None = None,
    include_cell_headings: bool = False,
) -> str:
    """Render insight cells into readable markdown.

    Args:
        insight_name: Optional insight title used as the markdown heading.
        cells: Insight cell handles, models, or payloads to render.
        base_url: Optional Viya base URL used to absolutize image links.
        include_cell_headings: Whether to add explicit cell boundary headings.

    Returns:
        Markdown representation of the supplied insight cells.
    """
    sections: list[str] = []
    if isinstance(insight_name, str) and insight_name.strip():
        sections.append(f"# {_inline(insight_name)}")

    for index, handle in enumerate(cells, start=1):
        cell = _typed_cell(handle)
        body = _render_cell(handle, cell, base_url=base_url).strip() or "_Empty cell._"
        if include_cell_headings:
            sections.append(
                "\n".join([
                    f"[INSIGHT CELL {index} START | {_cell_label(cell)}]",
                    body,
                    f"[INSIGHT CELL {index} END]",
                ])
            )
        else:
            sections.append(body)

    if not sections:
        return "_No insight cells._"
    return "\n\n".join(section for section in sections if section.strip())


def _typed_cell(handle: Any) -> InsightCell:
    cell = getattr(handle, "cell", handle)
    return cast(InsightCell, cell)


def _cell_label(cell: InsightCell) -> str:
    if isinstance(cell, TextInsightCell):
        return "Text Cell"
    if isinstance(cell, ImageInsightCell):
        return "Image Cell"
    visualization_type = getattr(cell, "visualization_type", None)
    if isinstance(visualization_type, str) and visualization_type.strip():
        return f"{_inline(visualization_type)} Cell"
    cell_type = getattr(cell, "type", None)
    if isinstance(cell_type, str) and cell_type.strip():
        return f"{_inline(cell_type).title()} Cell"
    return "Insight Cell"


def _render_cell(handle: Any, cell: InsightCell, *, base_url: str | None) -> str:
    if isinstance(cell, TextInsightCell):
        return _render_text_cell(cell)
    if isinstance(cell, ImageInsightCell):
        return _render_image_cell(cell, base_url=base_url)

    visualization_type = getattr(cell, "visualization_type", None)
    if visualization_type == "Table":
        return _render_table_cell(cell)
    if visualization_type == "Summary":
        return _render_summary_cell(cell)
    if visualization_type == "Map":
        return _render_map_cell(cell)
    if visualization_type == "Timeline":
        return _render_timeline_cell(cell)
    if visualization_type == "Network":
        return _render_network_cell(cell)
    if visualization_type == "TextAnalytics":
        return _render_text_analytics_cell(cell)
    return _render_unknown_cell(handle)


def _render_text_cell(cell: TextInsightCell) -> str:
    contents = cell.contents
    if not isinstance(contents, str):
        return _format_scalar(contents) or "_Empty text cell._"
    converted = _html_to_markdown(contents)
    return converted or "_Empty text cell._"


def _render_image_cell(cell: ImageInsightCell, *, base_url: str | None) -> str:
    source, alt_text, metadata = _extract_image_details(cell.contents)
    image = getattr(cell, "image_url", None)
    if source is None and isinstance(image, str) and image.strip():
        source = image.strip()
    image_location = getattr(cell, "image_location", None)
    if source is None and isinstance(image_location, str) and image_location.strip():
        source = image_location.strip()
    if source is not None:
        source = _absolute_markdown_url(source, base_url=base_url)
        # Both the alt text and the source are tenant-controlled. Escape
        # the alt so it cannot break out of the ![...] label into injected
        # markdown, and validate the source scheme (dropping javascript:/data:)
        # exactly as the <a href> check does — a rejected source degrades to a
        # plain "_Image cell_" rather than emitting a live unsafe link.
        safe_source = _validate_image_source(source)
        if safe_source is not None:
            safe_alt = _inline(alt_text) if isinstance(alt_text, str) else ""
            lines = [f"![{safe_alt}]({safe_source})"]
            if metadata:
                lines.extend(_metadata_lines(metadata))
            return "\n".join(lines)

    lines = ["_Image cell_"]
    lines.extend(_metadata_lines(metadata))
    return "\n".join(lines)


def _render_table_cell(cell: InsightCell) -> str:
    table_result = getattr(cell, "table_result", None)
    if table_result is None:
        return _render_live_reference_fallback("table", cell)

    rows = list(getattr(getattr(table_result, "table", None), "data", []) or [])
    headings = list(getattr(getattr(table_result, "table", None), "column_headings", []) or [])
    hit_count = getattr(getattr(table_result, "hits", None), "hit_count", None)
    summary_parts = []
    if isinstance(hit_count, int):
        summary_parts.append(f"{hit_count} hits")
    if rows:
        summary_parts.append(f"{len(rows)} rows")

    lines = [_italicized_summary(summary_parts, empty="Table cell")]
    if not rows or not headings:
        return "\n".join(lines)

    preview_rows = rows[:_CELL_PREVIEW_LIMIT]
    # Rows were bounded, columns were not.
    preview_headings = headings[:_TABLE_COLUMN_PREVIEW_LIMIT]
    labels = [heading.label or heading.field or "Value" for heading in preview_headings]
    fields = [heading.field or heading.label or "" for heading in preview_headings]

    lines.append("")
    lines.extend(_markdown_table(labels=labels, fields=fields, rows=preview_rows))
    lines.extend(_overflow_lines(total=len(headings), shown=len(preview_headings), noun="columns"))
    lines.extend(_overflow_lines(total=len(rows), shown=len(preview_rows), noun="rows"))
    return "\n".join(line for line in lines if line is not None)


def _render_summary_cell(cell: InsightCell) -> str:
    summary_result = getattr(cell, "summary_result", None)
    if summary_result is None:
        return _render_live_reference_fallback("summary", cell)

    results = list(getattr(summary_result, "results", []) or [])
    summary_parts = []
    hit_count = getattr(summary_result, "hit_count", None)
    if isinstance(hit_count, int):
        summary_parts.append(f"{hit_count} results")
    elif results:
        summary_parts.append(f"{len(results)} results")

    lines = [_italicized_summary(summary_parts, empty="Summary cell")]
    preview_results = results[:_CELL_PREVIEW_LIMIT]
    for entry in preview_results:
        title = _inline(entry.label or entry.id or "Result")
        if entry.type_label or entry.type:
            title = f"{title} ({_inline(entry.type_label or entry.type)})"
        details = []
        for field in list(entry.fields or [])[:_CELL_PREVIEW_LIMIT]:
            label = _inline(field.name or field.field_name or "Field")
            value = field.formatted_value
            if value is None:
                value = field.value
            formatted = _inline(_format_scalar(value))
            if formatted:
                details.append(f"{label}: {formatted}")
        if details:
            lines.append(f"- {title}: {'; '.join(details)}")
        else:
            lines.append(f"- {title}")
    lines.extend(_overflow_lines(total=len(results), shown=len(preview_results), noun="results"))
    return "\n".join(lines)


def _render_map_cell(cell: InsightCell) -> str:
    map_result = getattr(cell, "map_result", None)
    tile_provider = getattr(cell, "tile_provider", None)
    initial_view = getattr(cell, "initial_view", None)
    if map_result is None:
        return _render_live_reference_fallback("map", cell)

    summary_parts = []
    feature_count = getattr(map_result, "feature_count", None)
    event_count = getattr(map_result, "event_count", None)
    if isinstance(feature_count, int):
        summary_parts.append(f"{feature_count} features")
    if isinstance(event_count, int):
        summary_parts.append(f"{event_count} events")
    if isinstance(tile_provider, str) and tile_provider:
        summary_parts.append(_inline(tile_provider))
    if initial_view is not None and getattr(initial_view, "view_coordinates", None):
        summary_parts.append("view set")

    lines = [_italicized_summary(summary_parts, empty="Map cell")]
    features = list(getattr(getattr(map_result, "features", None), "features", []) or [])
    preview_features = features[:_CELL_PREVIEW_LIMIT]
    for feature in preview_features:
        geometry_type = getattr(getattr(feature, "geometry", None), "type", None) or "Feature"
        preview = _inline(geometry_type)
        event_count = getattr(getattr(feature, "properties", None), "event_count", None)
        if isinstance(event_count, int):
            preview = f"{preview} ({event_count} events)"
        if feature.uuid:
            preview = f"{preview} [{_inline(feature.uuid)}]"
        coordinates = getattr(getattr(feature, "geometry", None), "coordinates", None)
        point_coordinates = _point_coordinates(coordinates)
        if point_coordinates is not None:
            latitude, longitude = point_coordinates
            preview = f"{preview} @ {latitude}, {longitude}"
        lines.append(f"- {preview}")
    lines.extend(_overflow_lines(total=len(features), shown=len(preview_features), noun="features"))
    return "\n".join(lines)


def _render_timeline_cell(cell: InsightCell) -> str:
    timeline_result = getattr(cell, "timeline_result", None)
    view_range = getattr(cell, "timeline_view_range", None)
    if timeline_result is None:
        return _render_live_reference_fallback("timeline", cell)

    summary_parts = []
    event_count = getattr(timeline_result, "event_count", None)
    if isinstance(event_count, int):
        summary_parts.append(f"{event_count} events")
    if view_range is not None and (view_range.start or view_range.end):
        summary_parts.append(
            f"{_inline(view_range.start or '?')} -> {_inline(view_range.end or '?')}"
        )

    lines = [_italicized_summary(summary_parts, empty="Timeline cell")]
    entries = list(getattr(timeline_result, "swim_lane_entries", []) or [])
    preview_entries = entries[:_CELL_PREVIEW_LIMIT]
    for entry in preview_entries:
        label = entry.event_label or entry.event_id or entry.event_description or "Event"
        parts = [_inline(entry.start_timestamp or "Unknown time"), _inline(label)]
        if entry.group:
            parts.append(_inline(entry.group))
        lines.append(f"- {' - '.join(part for part in parts if part)}")
    lines.extend(_overflow_lines(total=len(entries), shown=len(preview_entries), noun="events"))
    return "\n".join(lines)


def _render_network_cell(cell: InsightCell) -> str:
    network = _network_data(cell)
    if network is None:
        return _render_live_reference_fallback("network", cell)

    node_count = len(network.nodes) if network.nodes else cast(int | None, network.num_nodes)
    link_count = len(network.links)
    zoom_level = getattr(cell, "zoom_level", None)
    if zoom_level is None:
        zoom_level = getattr(getattr(cell, "result", None), "zoom_level", None)
    summary_parts = []
    if isinstance(node_count, int):
        summary_parts.append(f"{node_count} nodes")
    if isinstance(link_count, int):
        summary_parts.append(f"{link_count} links")
    if isinstance(zoom_level, int | float):
        summary_parts.append(f"zoom {zoom_level}")

    lines = [_italicized_summary(summary_parts, empty="Network cell")]

    node_values = list(network.nodes.values())
    preview_nodes = node_values[:_CELL_PREVIEW_LIMIT]
    if preview_nodes:
        lines.append("")
        lines.append("**Nodes**")
        for node in preview_nodes:
            label = _inline(node.label or node.id or "Node")
            if node.type_label or node.type:
                label = f"{label} ({_inline(node.type_label or node.type)})"
            lines.append(f"- {label}")
        lines.extend(
            _overflow_lines(total=len(node_values), shown=len(preview_nodes), noun="nodes")
        )

    preview_links = network.links[:_CELL_PREVIEW_LIMIT]
    if preview_links:
        lines.append("")
        lines.append("**Links**")
        for link in preview_links:
            source = _inline(_network_endpoint_label(network.nodes, link.source))
            target = _inline(_network_endpoint_label(network.nodes, link.target))
            link_label = link.label or link.type_label or link.type or link.subtype
            if link_label:
                lines.append(f"- {source} -> {target}: {_inline(link_label)}")
            else:
                lines.append(f"- {source} -> {target}")
        lines.extend(
            _overflow_lines(total=len(network.links), shown=len(preview_links), noun="links")
        )
    return "\n".join(lines)


def _render_text_analytics_cell(cell: InsightCell) -> str:
    payload = _to_python(getattr(cell, "result", None))
    if payload in (None, {}, []):
        return _render_live_reference_fallback("text analytics", cell)

    lines = _recursive_markdown_lines(payload)
    if lines:
        return "\n".join(lines)
    return _json_block(payload)


def _render_unknown_cell(handle: Any) -> str:
    payload = getattr(handle, "payload", None)
    if payload is None:
        payload = _to_python(getattr(handle, "cell", handle))
    return "\n".join([
        "_Unsupported insight cell_",
        _json_block(payload),
    ])


def _network_data(cell: InsightCell) -> InsightNetworkData | None:
    if isinstance(cell, NetworkCell):
        return cell.network_data
    return cast(InsightNetworkData | None, getattr(cell, "network_data", None))


def _render_live_reference_fallback(name: str, cell: InsightCell) -> str:
    documents = list(getattr(cell, "documents", []) or [])
    if documents:
        return f"_{name.title()} cell referencing {len(documents)} documents._"
    return f"_{name.title()} cell_"


def _markdown_table(
    *,
    labels: Sequence[str],
    fields: Sequence[str],
    rows: Sequence[Any],
) -> list[str]:
    header = "| " + " | ".join(_escape_table_cell(_inline(label)) for label in labels) + " |"
    separator = "| " + " | ".join("---" for _ in labels) + " |"
    lines = [header, separator]
    for row in rows:
        payload = _to_python(row)
        if not isinstance(payload, Mapping):
            payload = {}
        values = [
            _escape_table_cell(_inline(_format_scalar(payload.get(field)))) for field in fields
        ]
        lines.append("| " + " | ".join(values) + " |")
    return lines


def _looks_like_inline_image_data(value: Any) -> bool:
    """Whether ``value`` is a ``data:`` URL or a long run of base64 text."""
    if not isinstance(value, str):
        return False
    stripped = value.strip()
    if stripped[:5].lower() == "data:":
        return True
    return (
        len(stripped) >= _INLINE_IMAGE_DATA_MIN_LENGTH
        and _BASE64_TEXT.fullmatch(stripped) is not None
    )


def _inline_image_data_marker(value: str) -> str:
    return f"(inline image data omitted, {len(value)} characters)"


def _extract_image_details(contents: Any) -> tuple[str | None, str, dict[str, Any]]:
    payload = _to_python(contents)
    if isinstance(payload, str) and payload.strip():
        # A bare base64 body became a megabyte-long image link.
        if _looks_like_inline_image_data(payload):
            return None, "Insight image", {"contents": _inline_image_data_marker(payload)}
        return payload.strip(), "Insight image", {}

    metadata: dict[str, Any] = {}
    if isinstance(payload, Mapping):
        # Inline image data under any key was printed as a metadata line.
        metadata = {
            str(key): (
                _inline_image_data_marker(value) if _looks_like_inline_image_data(value) else value
            )
            for key, value in payload.items()
        }
        source = _first_string(
            metadata.get("image"),
            metadata.get("imageLocation"),
            metadata.get("location"),
            metadata.get("src"),
            metadata.get("url"),
            metadata.get("href"),
            metadata.get("path"),
        )
        alt_text = (
            _first_string(
                metadata.get("alt"),
                metadata.get("label"),
                metadata.get("title"),
                metadata.get("name"),
            )
            or "Insight image"
        )
        if source is not None:
            metadata = {
                key: value
                for key, value in metadata.items()
                if key
                not in {"image", "imageLocation", "location", "src", "url", "href", "path", "alt"}
            }
        return source, alt_text, metadata

    return None, "Insight image", {"contents": payload} if payload is not None else {}


def _absolute_markdown_url(source: str, *, base_url: str | None) -> str:
    if not source.startswith("/") or base_url is None:
        return source
    parsed = urlsplit(base_url)
    if not parsed.scheme or not parsed.netloc:
        return source
    if source.startswith("/documents/"):
        base_path = parsed.path.rstrip("/")
        return f"{parsed.scheme}://{parsed.netloc}{base_path}{source}"
    return f"{parsed.scheme}://{parsed.netloc}{source}"


def _point_coordinates(value: Any) -> tuple[float, float] | None:
    if not isinstance(value, Sequence) or isinstance(value, str | bytes) or len(value) < 2:
        return None
    longitude = value[0]
    latitude = value[1]
    if not isinstance(longitude, int | float) or not isinstance(latitude, int | float):
        return None
    return (float(latitude), float(longitude))


def _metadata_lines(metadata: Mapping[str, Any]) -> list[str]:
    lines: list[str] = []
    for key, value in list(metadata.items())[:_CELL_PREVIEW_LIMIT]:
        formatted = _inline(_format_scalar(value))
        if not formatted:
            continue
        lines.append(f"- {_inline(key)}: {formatted}")
    return lines


def _recursive_markdown_lines(value: Any, *, depth: int = 0) -> list[str]:
    if depth > 2:
        return []

    if isinstance(value, Mapping):
        lines: list[str] = []
        for key, item in list(value.items())[:_CELL_PREVIEW_LIMIT]:
            if _is_scalar(item):
                formatted = _inline(_format_scalar(item))
                if formatted:
                    lines.append(f"{'  ' * depth}- **{_inline(key)}**: {formatted}")
                continue
            child_lines = _recursive_markdown_lines(item, depth=depth + 1)
            if child_lines:
                lines.append(f"{'  ' * depth}- **{_inline(key)}**:")
                lines.extend(child_lines)
        if len(value) > _CELL_PREVIEW_LIMIT:
            lines.append(f"{'  ' * depth}- …and {len(value) - _CELL_PREVIEW_LIMIT} more entries")
        return lines

    if isinstance(value, Sequence) and not isinstance(value, str | bytes | bytearray):
        lines = []
        preview_items = list(value[:_CELL_PREVIEW_LIMIT])
        for item in preview_items:
            if _is_scalar(item):
                formatted = _inline(_format_scalar(item))
                if formatted:
                    lines.append(f"{'  ' * depth}- {formatted}")
                continue
            child_lines = _recursive_markdown_lines(item, depth=depth + 1)
            if child_lines:
                lines.extend(child_lines)
        if len(value) > _CELL_PREVIEW_LIMIT:
            lines.append(f"{'  ' * depth}- …and {len(value) - _CELL_PREVIEW_LIMIT} more items")
        return lines

    return []


def _escape_markdown_link_syntax(text: str) -> str:
    """Neutralize markdown link/image structure in tenant-provided text.

    The ``<a href>`` scheme check left plain-text link/image syntax
    (``[label](javascript:...)`` / ``![alt](...)``) intact, so a ``javascript:``
    or ``data:`` link could still reach the rendered markdown. Escaping the
    label brackets means such text renders as literal characters and never
    becomes a clickable link, regardless of the URL.

    Args:
        text: Tenant-provided text that will be embedded in generated markdown.

    Returns:
        The text with backslash, ``[`` and ``]`` backslash-escaped.
    """
    return text.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def _escape_html_angles(text: str) -> str:
    """Write ``<`` and ``>`` as entities so text never forms an HTML tag."""
    return text.replace("<", "&lt;").replace(">", "&gt;")


def _inline(value: Any) -> str:
    """Escape tenant text for one line of generated markdown.

    Titles, labels, table cells, metadata and field values are tenant-controlled.
    This neutralizes link and image syntax, raw HTML tags and line breaks that
    would start a new block, so the text renders as the literal characters.

    Args:
        value: Tenant-provided text, or any value rendered as text.

    Returns:
        The escaped text on one line.
    """
    # Only image alt text and HTML text nodes were escaped.
    # An insight title, a table header or cell, a summary label or a metadata
    # value carrying [x](javascript:...) or <img onerror=...> reached the MCP
    # rendering surface as a live link or raw HTML.
    # "*", "_" and "`" were not escaped, so a tile provider such as
    # ESRI_World_Imagery closed the renderer's own italics.
    text = " ".join(str(value).split())
    return _escape_html_angles(_escape_emphasis(_escape_markdown_link_syntax(text)))


def _escape_emphasis(text: str) -> str:
    """Backslash-escape the characters that start markdown emphasis or code."""
    return text.replace("*", "\\*").replace("_", "\\_").replace("`", "\\`")


def _html_to_markdown(contents: str) -> str:
    if "<" not in contents and ">" not in contents:
        # A plain-text cell can still carry [label](javascript:...) link
        # syntax; escape the label brackets so it renders as literal text.
        return _escape_markdown_link_syntax(contents.strip())
    try:
        parser = _HTMLToMarkdownParser()
        parser.feed(contents)
        parser.close()
        rendered = parser.render()
        if rendered:
            return rendered
    except Exception:
        # Surface the parser failure at DEBUG so the silent fallback to
        # the regex-based tag stripper is observable in diagnostics. Avoid
        # exc_info=True so locals-capture handlers (Sentry) do not serialize
        # potentially sensitive insight content via captured frame locals.
        import logging

        logging.getLogger(__name__).debug(
            "Insight markdown HTML-to-markdown parser raised; falling back to regex strip",
        )
    return _strip_html_tags(contents)


def _strip_html_tags(contents: str) -> str:
    stripped = re.sub(r"<[^>]+>", " ", contents)
    stripped = re.sub(r"\s+", " ", stripped)
    return stripped.strip()


# Schemes accepted in <a href="..."> values. Anything else (javascript:,
# data:, vbscript:, file:, unknown) is dropped so generated markdown cannot
# carry an XSS-equivalent into an LLM/MCP rendering surface.
_SAFE_HREF_SCHEMES: frozenset[str] = frozenset({"http", "https", "mailto"})
_MAX_HREF_LENGTH: int = 2048


def _validate_href(href: str | None) -> str | None:
    """Return a markdown-safe href or ``None`` to drop the link."""
    if not href:
        return None
    candidate = href.strip()
    if not candidate:
        return None
    if len(candidate) > _MAX_HREF_LENGTH:
        candidate = candidate[:_MAX_HREF_LENGTH]
    if candidate.startswith(("/", "./", "../", "#")):
        return _quote_href_metachars(candidate)
    from urllib.parse import urlsplit

    try:
        parsed = urlsplit(candidate)
    except ValueError:
        return None
    scheme = (parsed.scheme or "").lower()
    if scheme in _SAFE_HREF_SCHEMES and parsed.netloc:
        return _quote_href_metachars(candidate)
    if scheme == "mailto" and parsed.path:
        return _quote_href_metachars(candidate)
    return None


def _validate_image_source(source: str | None) -> str | None:
    """Return a markdown-safe image source or ``None`` to drop it.

    Unlike :func:`_validate_href`, image sources are frequently relative server
    paths (no netloc), so this permits schemeless/relative values and rejects
    only an explicit unsafe scheme (``javascript:``, ``data:``, ``vbscript:``,
    ``file:``, or any scheme other than http/https/mailto).

    Args:
        source: Tenant-provided image source URL or path.

    Returns:
        The metachar-quoted source, or ``None`` when it carries an unsafe scheme.
    """
    if not source:
        return None
    candidate = source.strip()
    if not candidate:
        return None
    if len(candidate) > _MAX_HREF_LENGTH:
        candidate = candidate[:_MAX_HREF_LENGTH]
    from urllib.parse import urlsplit

    try:
        scheme = (urlsplit(candidate).scheme or "").lower()
    except ValueError:
        return None
    if scheme and scheme not in _SAFE_HREF_SCHEMES:
        return None
    return _quote_href_metachars(candidate)


def _quote_href_metachars(href: str) -> str:
    """Percent-encode characters that would corrupt markdown link structure."""
    return (
        href
        .replace("\\", "%5C")
        .replace(")", "%29")
        .replace("(", "%28")
        .replace("\n", "%0A")
        .replace("\r", "%0D")
        .replace("\t", "%09")
    )


class _HTMLToMarkdownParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._list_stack: list[tuple[str, int]] = []
        self._href_stack: list[str | None] = []
        self._trailing_newlines = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag in {"p", "div"}:
            self._block_break()
            return
        if tag in {"br"}:
            self._append("\n")
            return
        if tag in {"strong", "b"}:
            self._append("**")
            return
        if tag in {"em", "i"}:
            self._append("*")
            return
        if tag in {"code"}:
            self._append("`")
            return
        if tag in {"ul"}:
            self._block_break()
            self._list_stack.append(("ul", 0))
            return
        if tag in {"ol"}:
            self._block_break()
            self._list_stack.append(("ol", 1))
            return
        if tag in {"li"}:
            self._list_item()
            return
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._block_break()
            self._append("#" * int(tag[1]) + " ")
            return
        if tag == "a":
            # Validate the href scheme before stashing it on the stack.
            # Unsafe (javascript:, data:, etc.) hrefs become None so the
            # endtag emits a bare "]" with no link target.
            self._href_stack.append(_validate_href(attrs_dict.get("href")))
            self._append("[")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"p", "div"}:
            self._block_break()
            return
        if tag in {"strong", "b"}:
            self._append("**")
            return
        if tag in {"em", "i"}:
            self._append("*")
            return
        if tag in {"code"}:
            self._append("`")
            return
        if tag in {"ul", "ol"}:
            if self._list_stack:
                self._list_stack.pop()
            self._block_break()
            return
        if tag in {"li"}:
            self._append("\n")
            return
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._block_break()
            return
        if tag == "a":
            href = self._href_stack.pop() if self._href_stack else None
            if href:
                self._append(f"]({href})")
            else:
                self._append("]")

    def handle_data(self, data: str) -> None:
        text = re.sub(r"\s+", " ", data)
        if text:
            # Escape link/image label brackets in text nodes so
            # HTML-wrapped [label](javascript:...) content cannot form a live
            # markdown link once the surrounding tags are stripped.
            # The parser decodes entities, so a literal "<img onerror=...>"
            # an analyst typed (stored as &lt;img...&gt;) came out as raw HTML.
            self._append(_escape_html_angles(_escape_markdown_link_syntax(text)))

    def render(self) -> str:
        rendered = "".join(self._parts)
        rendered = re.sub(r"[ \t]+\n", "\n", rendered)
        rendered = re.sub(r"\n{3,}", "\n\n", rendered)
        return rendered.strip()

    def _append(self, text: str) -> None:
        self._parts.append(text)
        body = text.rstrip("\n")
        if body:
            self._trailing_newlines = len(text) - len(body)
        else:
            self._trailing_newlines += len(text)

    def _block_break(self) -> None:
        # This joined every part emitted so far to look at the last two
        # characters, on every block tag, so a note with thousands of
        # paragraphs took seconds. The trailing newline count is tracked instead.
        if not self._parts:
            return
        if self._trailing_newlines >= 2:
            return
        if self._trailing_newlines == 1:
            self._append("\n")
            return
        self._append("\n\n")

    def _list_item(self) -> None:
        self._block_break()
        depth = max(len(self._list_stack) - 1, 0)
        marker = "- "
        if self._list_stack and self._list_stack[-1][0] == "ol":
            ordered_depth = len(self._list_stack) - 1
            current_type, current_index = self._list_stack[-1]
            marker = f"{current_index}. "
            self._list_stack[ordered_depth] = (current_type, current_index + 1)
        self._append(f"{'  ' * depth}{marker}")


def _to_python(value: Any) -> Any:
    if isinstance(value, BaseVIEntity):
        return value.model_dump(by_alias=True, exclude_none=True)
    if isinstance(value, Mapping):
        return {key: _to_python(item) for key, item in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, str | bytes | bytearray):
        return [_to_python(item) for item in value]
    return value


def _format_scalar(value: Any) -> str:
    # A JSON object field value (an alert's enrichment document) or a
    # long string reached the output whole.
    return _truncate(_format_scalar_unbounded(value), _SCALAR_PREVIEW_LIMIT)


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return f"{text[:limit]}… (+{len(text) - limit} chars)"


def _format_scalar_unbounded(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, BaseVIEntity):
        return _format_scalar_unbounded(_to_python(value))
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return str(value)
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, Mapping | list):
        return json.dumps(_to_python(value), sort_keys=True, default=str)
    return str(value)


def _is_scalar(value: Any) -> bool:
    return value is None or isinstance(value, str | bool | int | float)


def _first_string(*values: Any) -> str | None:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _overflow_lines(*, total: int, shown: int, noun: str) -> list[str]:
    if total <= shown:
        return []
    remaining = total - shown
    # The nouns passed in are plural ("rows", "results", …); singularize when
    # exactly one item overflows so the line reads "…and 1 more row".
    label = noun[:-1] if remaining == 1 and noun.endswith("s") else noun
    return [f"…and {remaining} more {label}"]


def _network_endpoint_label(
    nodes: Mapping[str, InsightNetworkNode],
    node_id: str | None,
) -> str:
    if node_id is None:
        return "Unknown"
    node = nodes.get(node_id)
    if node is None:
        return node_id
    return node.label or node.id or node_id


def _escape_table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def _italicized_summary(parts: Sequence[str], *, empty: str) -> str:
    if parts:
        return f"_{' • '.join(part for part in parts if part)}_"
    return f"_{empty}_"


def _json_block(value: Any) -> str:
    rendered = json.dumps(_to_python(value), indent=2, sort_keys=True, default=str)
    lines = [_JSON_FENCE, rendered[:_JSON_BLOCK_LIMIT], "```"]
    # An unknown cell or a text-analytics fallback dumped its whole payload.
    if len(rendered) > _JSON_BLOCK_LIMIT:
        lines.append(f"… truncated ({_JSON_BLOCK_LIMIT} of {len(rendered)} characters shown)")
    return "\n".join(lines)

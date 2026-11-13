# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Reverse parsers: SVI wire payloads -> Pydantic specs.

These are best-effort. The wire schema sometimes loses information that the
high-level spec carries (e.g. `kind="string"` vs `"ref"` both serialize to
`STRING/length=255`), so the inverse can only return a canonical representative.
"""

from __future__ import annotations

from typing import Any, cast

from tests.live_fixtures._provision.admin.constants import (
    DEFAULT_TEXT_LENGTH,
    JSON_TEXT_LENGTH,
    LONG_TEXT_LENGTH,
    SOLUTION_NAME,
)
from tests.live_fixtures._provision.specs.entity import (
    ChildEntitySpec,
    EntitySpec,
    FileCategorySpec,
)
from tests.live_fixtures._provision.specs.field import FieldKind, FieldSpec, RevealPrincipal
from tests.live_fixtures._provision.specs.permission import (
    PermissionCondition,
    PermissionSet,
    PermissionSpec,
)
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec
from tests.live_fixtures._provision.specs.visual import (
    DEFAULT_BORDER_COLOR,
    DEFAULT_BORDER_WIDTH,
    DEFAULT_MARKER_COLOR,
    DEFAULT_NODE_COLOR,
    DEFAULT_NODE_SHAPE,
    DEFAULT_SCALE,
    EntityVisualConfig,
    NodeShape,
)

# ──────────────────────────────────────────────────────────────────────────
# Fields
# ──────────────────────────────────────────────────────────────────────────


def _is_system_field(field: dict[str, Any]) -> bool:
    if field.get("systemReserved"):
        return True
    if field.get("primaryKeyField"):
        return True
    name = field.get("name")
    return name in {
        "created_by_user_id",
        "last_updated_by_user_id",
        "created_at_dttm",
        "last_updated_at_dttm",
        "version",
    }


def _description_from_wire(payload: dict[str, Any]) -> str | None:
    """First localized description text, or None. Mirrors how the payload
    builder stores `description` -> `localizedDescriptions[0].description`
    (the server's DescriptionLocalized shape; older drafts used `label`)."""
    descriptions = payload.get("localizedDescriptions") or []
    if isinstance(descriptions, list) and descriptions:
        first = descriptions[0]
        if isinstance(first, dict) and (first.get("description") or first.get("label")):
            return cast(str, first.get("description") or first.get("label"))
    return None


def _string_kind(length: int | None) -> FieldKind:
    if length == LONG_TEXT_LENGTH or length == JSON_TEXT_LENGTH:
        # Ambiguous on the wire: text / object_json / list_json all use STRING+4000.
        # Discovery picks "text" — the user can hand-edit to the JSON variants
        # when they know better.
        return "text"
    if length == DEFAULT_TEXT_LENGTH:
        # Ambiguous on the wire: string vs ref both use STRING+255. Pick "string".
        return "string"
    return "string"


def _reveal_principals_from_wire(raw: Any) -> tuple[RevealPrincipal, ...]:
    """Parse a field's `authorizedToRevealMasked` list (userGroupChooserSelection)."""
    if not isinstance(raw, list):
        return ()
    out: list[RevealPrincipal] = []
    for entry in raw:
        if isinstance(entry, dict) and entry.get("id"):
            kind = "user" if entry.get("type") == "user" else "group"
            out.append(RevealPrincipal(id=cast(str, entry["id"]), type=kind))
    return tuple(out)


def field_from_wire(field: dict[str, Any]) -> FieldSpec | None:
    """Convert one wire field dict into a FieldSpec. Returns None for system fields."""
    if _is_system_field(field):
        return None

    data_type = field.get("dataType")
    name = cast(str, field["name"])
    label = field.get("label")
    required = bool(field.get("required", False))
    indexed = bool(field.get("indexedForSearch", True))
    column = field.get("columnName")
    vi_name = column if column and column != name else None

    kind: FieldKind
    reference_list_name: str | None = None
    user_selection_strategy: str | None = None
    allow_multiple_selections: bool | None = None

    if data_type == "STRING":
        kind = _string_kind(field.get("length"))
    elif data_type == "REFERENCE_DATA":
        kind = "enum"
        reference_list_name = field.get("constrainingListName")
    elif data_type == "USER_GROUP":
        kind = "user_ref"
        user_selection_strategy = field.get("userSelectionStrategy")
        allow_multiple_selections = field.get("allowMultipleSelections")
    elif data_type == "BOOLEAN":
        kind = "boolean"
    elif data_type == "DATE":
        kind = "date"
    elif data_type == "TIMESTAMP":
        kind = "datetime"
    elif data_type == "INTEGER":
        kind = "integer"
    elif data_type in {"DOUBLE", "NUMERIC", "FLOAT"}:
        # NUMERIC is a `number` carrying precision/scale (see build_business_field).
        kind = "number"
    else:
        # Unknown wire type — best-effort string.
        kind = "string"

    precision = field.get("precision")
    scale = field.get("scale")
    reveal = _reveal_principals_from_wire(field.get("authorizedToRevealMasked"))
    # The server invariant: a masked field always carries a non-empty reveal
    # list. Stay defensive on read-back so discovery never trips the spec
    # validator on a malformed field.
    masked = bool(field.get("masked", False)) and bool(reveal)
    return FieldSpec(
        name=name,
        kind=kind,
        required=required,
        label=label,
        description=_description_from_wire(field),
        indexed_for_search=indexed,
        reference_list_name=reference_list_name,
        user_selection_strategy=user_selection_strategy,
        allow_multiple_selections=allow_multiple_selections,
        unique=bool(field.get("unique", False)),
        precision=precision if isinstance(precision, int) else None,
        scale=scale if isinstance(scale, int) else None,
        masked=masked,
        authorized_to_reveal_masked=reveal if masked else (),
        facet=bool(field.get("facet", False)),
        vi_name=vi_name,
    )


# ──────────────────────────────────────────────────────────────────────────
# Entities
# ──────────────────────────────────────────────────────────────────────────


def _primary_key_name(payload: dict[str, Any]) -> str:
    for field in payload.get("fields", []):
        if isinstance(field, dict) and field.get("primaryKeyField"):
            return cast(str, field["name"])
    raise ValueError(f"Entity payload {payload.get('name')!r} has no primary key field")


def _display_field_name(payload: dict[str, Any]) -> str:
    display = payload.get("displayTextFields") or []
    if display and isinstance(display, list):
        first = display[0]
        if isinstance(first, dict) and first.get("name"):
            return cast(str, first["name"])
    # Fall back to the first non-system field's name.
    for field in payload.get("fields", []):
        if isinstance(field, dict) and not _is_system_field(field):
            return cast(str, field["name"])
    return _primary_key_name(payload)


def _entity_fields(payload: dict[str, Any]) -> tuple[FieldSpec, ...]:
    out: list[FieldSpec] = []
    for field in payload.get("fields", []):
        if not isinstance(field, dict):
            continue
        spec = field_from_wire(field)
        if spec is not None:
            out.append(spec)
    return tuple(out)


def solution_from_wire(payload: dict[str, Any]) -> str | None:
    """The object's solution, with the tenant default normalized to None so
    round-trip diffs stay empty for objects in the default solution (mirrors
    `visual_from_wire`'s default-stripping)."""
    name = payload.get("solutionName")
    if not name or name == SOLUTION_NAME:
        return None
    return cast(str, name)


def visual_from_wire(payload: dict[str, Any]) -> EntityVisualConfig | None:
    """Extract an EntityVisualConfig if the wire payload diverges from the
    veritas defaults. Returns None when every visual field is already at the
    default — keeps round-trip diffs empty for entities that never customized
    their look.
    """
    name = cast(str, payload.get("name") or "")
    label = cast(str | None, payload.get("label"))
    node_shape = cast(str | None, payload.get("nodeShape"))
    node_color = cast(str | None, payload.get("nodeColor"))
    marker_color = cast(str | None, payload.get("markerColor"))
    border_color = cast(str | None, payload.get("borderColor"))
    border_width = payload.get("borderWidth")
    scale = payload.get("scale")
    icon = payload.get("defaultRegularIcon")
    icon_name = cast(str, icon["name"]) if isinstance(icon, dict) and icon.get("name") else None

    deltas: dict[str, Any] = {}
    if label and label != name:
        deltas["label"] = label
    if node_shape and node_shape != DEFAULT_NODE_SHAPE:
        deltas["node_shape"] = cast(NodeShape, node_shape)
    if node_color and node_color.upper() != DEFAULT_NODE_COLOR.upper():
        deltas["node_color"] = node_color
    if marker_color and marker_color.upper() != DEFAULT_MARKER_COLOR.upper():
        deltas["marker_color"] = marker_color
    if border_color and border_color.upper() != DEFAULT_BORDER_COLOR.upper():
        deltas["border_color"] = border_color
    if isinstance(border_width, (int, float)) and float(border_width) != DEFAULT_BORDER_WIDTH:
        deltas["border_width"] = float(border_width)
    if isinstance(scale, (int, float)) and float(scale) != DEFAULT_SCALE:
        deltas["scale"] = float(scale)
    if icon_name:
        deltas["icon_name"] = icon_name
    return EntityVisualConfig(**deltas) if deltas else None


def _entity_attrs_from_wire(payload: dict[str, Any]) -> dict[str, Any]:
    """High-value entity settings, read back so they round-trip. Each default
    matches the spec default, so an unconfigured entity yields an empty diff."""
    return {
        "description": _description_from_wire(payload),
        "history_enabled": bool(payload.get("historyEnabled", False)),
        "archived": bool(payload.get("archived", False)),
        "read_only": bool(payload.get("readOnly", False)),
        "indexed_for_search": bool(payload.get("indexedForSearch", True)),
        "file_categories": _file_categories_from_wire(payload),
    }


def _file_categories_from_wire(payload: dict[str, Any]) -> tuple[FileCategorySpec, ...]:
    """VENDOR-PATCH(svi-sdk): read image categories back so they round-trip."""
    raw = payload.get("fileCategories") or []
    return tuple(
        FileCategorySpec(
            name=str(item["name"]),
            label=str(item.get("displayName") or item["name"]),
            required=bool(item.get("required", False)),
            allow_multiple=bool(item.get("allowMultiple", False)),
        )
        for item in raw
        if isinstance(item, dict) and item.get("name")
    )


def entity_from_wire(payload: dict[str, Any]) -> EntitySpec:
    """Convert one wire entity payload into an EntitySpec.

    Children are *not* attached here — the caller is responsible for walking
    `parentName` relationships across the listAll output to assemble parent->children.
    """
    return EntitySpec(
        name=cast(str, payload["name"]),
        table_name=cast(str, payload["tableName"]),
        primary_key_name=_primary_key_name(payload),
        display_field_name=_display_field_name(payload),
        fields=_entity_fields(payload),
        visual=visual_from_wire(payload),
        solution=solution_from_wire(payload),
        **_entity_attrs_from_wire(payload),
    )


def child_entity_from_wire(payload: dict[str, Any]) -> ChildEntitySpec:
    return ChildEntitySpec(
        name=cast(str, payload["name"]),
        table_name=cast(str, payload["tableName"]),
        primary_key_name=_primary_key_name(payload),
        display_field_name=_display_field_name(payload),
        fields=_entity_fields(payload),
        visual=visual_from_wire(payload),
        solution=solution_from_wire(payload),
        **_entity_attrs_from_wire(payload),
    )


# ──────────────────────────────────────────────────────────────────────────
# Relationships
# ──────────────────────────────────────────────────────────────────────────


def relationship_from_wire(payload: dict[str, Any]) -> RelationshipSpec:
    """Convert one relationship summary into a RelationshipSpec.

    The listing endpoint returns a slim summary (no `tableName`, no `fields`,
    no `joinConditions`). We synthesize stable values from `qualifiedName` so
    discovery never crashes on a slim record.
    """
    name = cast(str, payload.get("name") or "")
    qualified = cast(str, payload.get("qualifiedName") or name)
    table_name = cast(str, payload.get("tableName") or qualified or name)
    to_object_name = payload.get("toObjectName")
    has_dynamic = payload.get("toObjectTypeFieldName") is not None and to_object_name in (None, "")

    # Style is default-stripped (like visual_from_wire): an edge left at the SVI
    # defaults reads back as None/None/None so a round-trip stays an empty plan.
    color = payload.get("color")
    color = None if not color or str(color).lower() == "#c3c3c3" else cast(str, color)
    raw_width = payload.get("width")
    width = (
        float(raw_width)
        if isinstance(raw_width, (int, float)) and float(raw_width) != 1.0
        else None
    )
    dash = payload.get("dashType")
    dash = None if not dash or dash == "solid" else cast(Any, dash)

    return RelationshipSpec(
        key=qualified or name,
        relationship_name=name,
        label=cast(str, payload.get("label") or name),
        reverse_name=payload.get("reverseName"),
        reverse_label=cast(str, payload.get("reverseLabel") or name),
        table_name=table_name,
        from_entity=cast(str, payload.get("fromObjectName") or ""),
        to_entity=None if has_dynamic else (to_object_name or None),
        cardinality=cast(Any, payload.get("cardinality") or "ONE_TO_MANY"),
        relationship_type=cast(
            Any, payload.get("relationshipType") or payload.get("type") or "LINK"
        ),
        color=color,
        width=width,
        dash_type=dash,
        symmetric=bool(payload.get("symmetric", False)),
        required=bool(payload.get("required", False)),
        dynamic_target=has_dynamic,
        to_object_type_field_name=payload.get("toObjectTypeFieldName"),
        join_key_field_name=payload.get("joinKeyFieldName"),
        solution=solution_from_wire(payload),
    )


# ──────────────────────────────────────────────────────────────────────────
# Permissions
# ──────────────────────────────────────────────────────────────────────────


def permissions_from_wire(payload: dict[str, Any]) -> list[PermissionSpec]:
    """Convert one entity's rules block into a list of PermissionSpecs.

    Wire shape (from `GET /svi-datahub/access/{entity_name}`):
        {"version": int, "name": "<entity_name>", "rules": [...]}
    """
    entity_name = cast(str, payload.get("name") or "")
    out: list[PermissionSpec] = []
    for rule in payload.get("rules") or []:
        if not isinstance(rule, dict):
            continue
        perms_data = rule.get("permissions") or {}
        perms = PermissionSet(
            create=bool(perms_data.get("create")),
            read=bool(perms_data.get("read")),
            update=bool(perms_data.get("update")),
            delete=bool(perms_data.get("delete")),
        )
        conditions = tuple(
            PermissionCondition(
                type=str(c.get("type") or ""),
                field=str(c.get("field") or ""),
                value=str(c.get("value") or ""),
            )
            for c in rule.get("conditions") or []
            if isinstance(c, dict)
        )
        out.append(
            PermissionSpec(
                target_entity_name=entity_name,
                principal_type="group",
                principal=cast(str, rule.get("group") or ""),
                principal_label=rule.get("conditionName"),
                perms=perms,
                conditions=conditions,
            )
        )
    return out


__all__ = [
    "child_entity_from_wire",
    "entity_from_wire",
    "field_from_wire",
    "permissions_from_wire",
    "relationship_from_wire",
    "solution_from_wire",
    "visual_from_wire",
]

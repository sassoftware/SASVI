# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Wire-payload builders for SVI private admin endpoints.

Pure functions: each one takes a typed spec (and, for relationships, the
already-fetched entity payloads to source primary-key fields from) and returns
the JSON-able dict the SVI admin endpoint expects.

Lifted from the original veritas bootstrap scripts
(`_vi_entity_bootstrap.py` / `_vi_relationship_bootstrap.py`, pre-migration);
the wire shapes were verified byte-for-byte against that reference.
"""

from __future__ import annotations

from typing import Any, Literal

from tests.live_fixtures._provision.admin.constants import (
    DATA_STORE_NAME,
    DEFAULT_ACCESS_GROUP,
    DEFAULT_ACCESS_GROUP_LABEL,
    DEFAULT_TEXT_LENGTH,
    JSON_TEXT_LENGTH,
    LONG_TEXT_LENGTH,
    REFERENCE_DATA_LENGTH,
    SOLUTION_LABEL,
    SOLUTION_NAME,
)
from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, EntitySpec
from tests.live_fixtures._provision.specs.field import FieldSpec, _titleize
from tests.live_fixtures._provision.specs.permission import PermissionSpec
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec
from tests.live_fixtures._provision.specs.visual import (
    DEFAULT_BORDER_COLOR,
    DEFAULT_BORDER_WIDTH,
    DEFAULT_MARKER_COLOR,
    DEFAULT_NODE_COLOR,
    DEFAULT_NODE_SHAPE,
    DEFAULT_SCALE,
)

# ──────────────────────────────────────────────────────────────────────────
# Field payloads
# ──────────────────────────────────────────────────────────────────────────


def _string_field(
    name: str,
    label: str,
    *,
    length: int,
    required: bool,
    indexed_for_search: bool,
    display_index: int,
) -> dict[str, Any]:
    return {
        "id": 0,
        "name": name,
        "columnName": name,
        "dataType": "STRING",
        "length": length,
        "label": label,
        "localizedLabels": [{"localeCd": "en-US", "label": label}],
        "localizedDescriptions": [],
        "precision": None,
        "scale": None,
        "primaryKeyField": False,
        "primaryKeySeqNo": None,
        "unique": False,
        "required": required,
        "jsonSchema": None,
        "systemReserved": False,
        "readOnly": False,
        "archived": False,
        "html": False,
        "indexedForSearch": indexed_for_search,
        "facet": False,
        "analyzeForSearch": False,
        "phonetic": False,
        "synonym": False,
        "displayIndex": display_index,
    }


def _reference_data_field(field_spec: FieldSpec, display_index: int) -> dict[str, Any]:
    storage_name = field_spec.storage_name
    return {
        "id": 0,
        "name": storage_name,
        "columnName": storage_name,
        "dataType": "REFERENCE_DATA",
        "length": REFERENCE_DATA_LENGTH,
        "label": field_spec.resolved_label,
        "localizedLabels": [{"localeCd": "en-US", "label": field_spec.resolved_label}],
        "localizedDescriptions": [],
        "precision": None,
        "scale": None,
        "primaryKeyField": False,
        "primaryKeySeqNo": None,
        "unique": False,
        "required": field_spec.required,
        "jsonSchema": None,
        "systemReserved": False,
        "readOnly": False,
        "archived": False,
        "html": None,
        "indexedForSearch": field_spec.indexed_for_search,
        "facet": False,
        "analyzeForSearch": True,
        "indexAnalyzer": "default",
        "phonetic": None,
        "synonym": None,
        "constrainingListName": field_spec.reference_list_name,
        "userSelectionStrategy": None,
        # Hardcoded None, so a manifest could never declare a
        # multi-select reference-data field.
        "allowMultipleSelections": field_spec.allow_multiple_selections,
        "displayIndex": display_index,
    }


def _user_group_field(field_spec: FieldSpec, display_index: int) -> dict[str, Any]:
    storage_name = field_spec.storage_name
    return {
        "id": 0,
        "name": storage_name,
        "columnName": storage_name,
        "dataType": "USER_GROUP",
        "length": None,
        "label": field_spec.resolved_label,
        "localizedLabels": [{"localeCd": "en-US", "label": field_spec.resolved_label}],
        "localizedDescriptions": [],
        "precision": None,
        "scale": None,
        "primaryKeyField": False,
        "primaryKeySeqNo": None,
        "unique": False,
        "required": field_spec.required,
        "jsonSchema": None,
        "systemReserved": False,
        "readOnly": False,
        "archived": False,
        "html": None,
        "indexedForSearch": field_spec.indexed_for_search,
        "facet": False,
        "analyzeForSearch": True,
        "indexAnalyzer": "default",
        "phonetic": None,
        "synonym": None,
        "constrainingListName": None,
        "allowMultipleSelections": field_spec.allow_multiple_selections,
        "userSelectionStrategy": field_spec.user_selection_strategy,
        "displayIndex": display_index,
    }


def _non_string_field(
    name: str,
    label: str,
    *,
    data_type: str,
    required: bool,
    indexed_for_search: bool,
    display_index: int,
) -> dict[str, Any]:
    return {
        "id": 0,
        "name": name,
        "columnName": name,
        "dataType": data_type,
        "length": None,
        "label": label,
        "localizedLabels": [{"localeCd": "en-US", "label": label}],
        "localizedDescriptions": [],
        "precision": None,
        "scale": None,
        "primaryKeyField": False,
        "primaryKeySeqNo": None,
        "unique": False,
        "required": required,
        "jsonSchema": None,
        "systemReserved": False,
        "readOnly": False,
        "archived": False,
        "indexedForSearch": indexed_for_search,
        "facet": False,
        "includeInAll": False,
        "displayIndex": display_index,
    }


def _apply_field_overrides(base: dict[str, Any], field_spec: FieldSpec) -> dict[str, Any]:
    """Layer the high-value, kind-agnostic settings onto a built field dict.

    `unique`/`facet` already exist on every builder's output at their default
    (False), so writing the spec value back is a no-op when unset — preserving
    byte parity. `masked`, `precision`, `scale`, and a non-empty `description`
    are only added when set, so an unconfigured field is unchanged."""
    base["unique"] = field_spec.unique
    base["facet"] = field_spec.facet
    if field_spec.precision is not None:
        base["precision"] = field_spec.precision
    if field_spec.scale is not None:
        base["scale"] = field_spec.scale
    if field_spec.masked:
        base["masked"] = True
        base["authorizedToRevealMasked"] = [
            {"id": p.id, "type": p.type} for p in field_spec.authorized_to_reveal_masked
        ]
    if field_spec.description:
        base["localizedDescriptions"] = [
            {"localeCd": "en-US", "description": field_spec.description}
        ]
    return base


def build_business_field(field_spec: FieldSpec, display_index: int) -> dict[str, Any]:
    """Return the SVI-shaped JSON for one business (non-system) field."""
    storage_name = field_spec.storage_name
    kind = field_spec.kind
    label = field_spec.resolved_label

    if kind == "enum":
        base = _reference_data_field(field_spec, display_index)
    elif kind == "user_ref":
        base = _user_group_field(field_spec, display_index)
    elif kind in {"string", "ref"}:
        base = _string_field(
            storage_name,
            label,
            length=DEFAULT_TEXT_LENGTH,
            required=field_spec.required,
            indexed_for_search=field_spec.indexed_for_search,
            display_index=display_index,
        )
    elif kind == "text":
        base = _string_field(
            storage_name,
            label,
            length=LONG_TEXT_LENGTH,
            required=field_spec.required,
            indexed_for_search=field_spec.indexed_for_search,
            display_index=display_index,
        )
    elif kind in {"object_json", "list_json"}:
        base = _string_field(
            storage_name,
            label,
            length=JSON_TEXT_LENGTH,
            required=field_spec.required,
            indexed_for_search=field_spec.indexed_for_search,
            display_index=display_index,
        )
    else:
        # Scalar / temporal kinds all share _non_string_field; the dataType is
        # the only thing that differs.
        data_type = {
            "boolean": "BOOLEAN",
            "date": "DATE",
            "datetime": "TIMESTAMP",
            "integer": "INTEGER",
            "number": "DOUBLE",
        }.get(kind)
        if data_type is None:
            raise ValueError(f"Unsupported field kind: {kind}")
        # The server only accepts precision/scale on a NUMERIC column; a plain
        # DOUBLE rejects them (DH3082). Promote a `number` with either set to
        # NUMERIC so the high-value precision/scale knobs actually apply.
        if kind == "number" and (field_spec.precision is not None or field_spec.scale is not None):
            data_type = "NUMERIC"
        base = _non_string_field(
            storage_name,
            label,
            data_type=data_type,
            required=field_spec.required,
            indexed_for_search=field_spec.indexed_for_search,
            display_index=display_index,
        )

    return _apply_field_overrides(base, field_spec)


def display_field_problem(spec: EntitySpec | ChildEntitySpec) -> str | None:
    """Why ``spec.display_field_name`` cannot be built, or ``None`` when it can.

    The display field is named in the wire (storage) namespace: the primary
    key, or a business field's ``storage_name`` (its ``vi_name``, else its
    ``name``). A logical name whose ``vi_name`` differs passed
    validation and then failed payload construction with a bare
    ``StopIteration``, and the SAND label pointed at a field that did not exist.
    """
    allowed = {spec.primary_key_name} | {field.storage_name for field in spec.fields}
    wanted = spec.display_field_name
    if wanted in allowed:
        return None
    renamed = [field for field in spec.fields if field.name == wanted]
    if renamed:
        return (
            f"{spec.name}: display_field_name {wanted!r} is a logical field name; "
            f"use its storage name {renamed[0].storage_name!r}"
        )
    return f"{spec.name}: display_field_name {wanted!r} is not one of {sorted(allowed)}"


def _require_display_field(spec: EntitySpec | ChildEntitySpec) -> None:
    problem = display_field_problem(spec)
    if problem is not None:
        raise ValueError(problem)


def system_fields(primary_key_name: str) -> list[dict[str, Any]]:
    """Standard system fields appended in front of business fields."""
    return [
        {
            "id": 0,
            "name": primary_key_name,
            "columnName": primary_key_name,
            "dataType": "STRING",
            "length": 36,
            "label": _titleize(primary_key_name),
            "localizedLabels": [{"localeCd": "en-US", "label": _titleize(primary_key_name)}],
            "localizedDescriptions": [],
            "precision": None,
            "scale": None,
            "primaryKeyField": True,
            "primaryKeySeqNo": None,
            "unique": True,
            "autoGenerated": True,
            "required": True,
            "jsonSchema": None,
            "systemReserved": True,
            "readOnly": True,
            "autoIncrementStartValue": 1,
            "archived": False,
            "html": False,
            "indexedForSearch": True,
            "facet": False,
            "analyzeForSearch": False,
            "phonetic": False,
            "synonym": False,
            "displayIndex": 0,
        },
        _string_field(
            "created_by_user_id",
            "Created By",
            length=255,
            required=False,
            indexed_for_search=True,
            display_index=1,
        )
        | {"systemReserved": True, "readOnly": True},
        _string_field(
            "last_updated_by_user_id",
            "Last Modified By",
            length=255,
            required=False,
            indexed_for_search=True,
            display_index=2,
        )
        | {"systemReserved": True, "readOnly": True},
        _non_string_field(
            "created_at_dttm",
            "Date-Time Created",
            data_type="TIMESTAMP",
            required=False,
            indexed_for_search=True,
            display_index=3,
        )
        | {"systemReserved": True, "readOnly": True},
        _non_string_field(
            "last_updated_at_dttm",
            "Last Modified Date-Time",
            data_type="TIMESTAMP",
            required=False,
            indexed_for_search=True,
            display_index=4,
        )
        | {"systemReserved": True, "readOnly": True},
        _non_string_field(
            "version",
            "Version",
            data_type="LONG",
            required=True,
            indexed_for_search=True,
            display_index=5,
        )
        | {"systemReserved": True, "readOnly": True},
    ]


# ──────────────────────────────────────────────────────────────────────────
# Entity payload (POST /svi-datahub/admin/storedObjects)
# ──────────────────────────────────────────────────────────────────────────


def stored_object_payload(
    spec: EntitySpec | ChildEntitySpec,
    *,
    parent_name: str | None = None,
    solution_label: str | None = None,
) -> dict[str, Any]:
    """JSON for `POST /svi-datahub/admin/storedObjects`.

    For a child entity, pass `parent_name` (the parent's `EntitySpec.name`).
    Visual fields (`label`, `nodeShape`, …) fall back to the veritas-era
    defaults when `spec.visual` is None — preserving byte parity. When
    `spec.visual` is set, each non-None field there overrides its default.

    `spec.solution` (None = tenant default) decides `solutionName`; pass
    `solution_label` resolved against the live tenant (admin.solutions) so
    labels stay consistent across objects in the same solution.
    """
    fields = system_fields(spec.primary_key_name)
    start_index = len(fields)
    fields.extend(
        build_business_field(field_spec, start_index + index)
        for index, field_spec in enumerate(spec.fields)
    )
    _require_display_field(spec)
    display_field = next(field for field in fields if field["name"] == spec.display_field_name)
    indexed_fields = [field for field in fields if field.get("indexedForSearch")]

    visual = spec.visual
    label = visual.label if visual and visual.label else spec.name
    node_shape = visual.node_shape if visual and visual.node_shape else DEFAULT_NODE_SHAPE
    node_color = visual.node_color if visual and visual.node_color else DEFAULT_NODE_COLOR
    marker_color = visual.marker_color if visual and visual.marker_color else DEFAULT_MARKER_COLOR
    border_color = visual.border_color if visual and visual.border_color else DEFAULT_BORDER_COLOR
    border_width: float | int = (
        visual.border_width if visual and visual.border_width is not None else DEFAULT_BORDER_WIDTH
    )
    scale: float | int = visual.scale if visual and visual.scale is not None else DEFAULT_SCALE
    # Veritas emits these as ints to match the live tenant; preserve that.
    if isinstance(border_width, float) and border_width.is_integer():
        border_width = int(border_width)
    if isinstance(scale, float) and scale.is_integer():
        scale = int(scale)
    default_regular_icon = {"name": visual.icon_name} if visual and visual.icon_name else None

    from tests.live_fixtures._provision.admin.solutions import humanize

    solution_name = spec.solution or SOLUTION_NAME
    if solution_label is None:
        solution_label = (
            SOLUTION_LABEL if solution_name == SOLUTION_NAME else humanize(solution_name)
        )

    localized_descriptions = (
        [{"localeCd": "en-US", "description": spec.description}] if spec.description else []
    )

    return {
        "id": 0,
        "name": spec.name,
        "dataStoreName": DATA_STORE_NAME,
        "tableName": spec.table_name,
        "localizedLabels": [{"localeCd": "en-US", "label": label}],
        "localizedDescriptions": localized_descriptions,
        "cached": False,
        "cacheTimeout": 0,
        "readOnly": spec.read_only,
        "historyEnabled": spec.history_enabled,
        "systemReserved": False,
        "indexedForSearch": spec.indexed_for_search,
        "type": "MANAGED",
        "parentName": parent_name,
        "relationshipsFrom": [],
        "relationshipsTo": [],
        "fields": fields,
        "defaultRegularIcon": default_regular_icon,
        "defaultMapIcon": None,
        "nodeShape": node_shape,
        "nodeColor": node_color,
        "markerColor": marker_color,
        "borderColor": border_color,
        "borderWidth": border_width,
        "scale": scale,
        "archived": spec.archived,
        "displayTextFields": [display_field | {"displayIndex": 0}],
        "indexedForSearchFields": indexed_fields,
        "label": label,
        "solutionName": solution_name,
        "solutionLabel": solution_label,
        "nodeDecoration": {"icons": [], "label": ""},
        "styles": [],
        "conditions": [],
        # VENDOR-PATCH(svi-sdk): image categories; the label travels as displayName.
        "fileCategories": [
            {
                "name": category.name,
                "displayName": category.label,
                "required": category.required,
                "allowMultiple": category.allow_multiple,
            }
            for category in spec.file_categories
        ],
    }


# ──────────────────────────────────────────────────────────────────────────
# Child-entity parent linkage (VENDOR-PATCH(svi-sdk))
#
# POST /svi-datahub/admin/storedObjects silently ignores a bare `parentName`:
# the created object reads back with `parentName: null`, no DIRECT_CHILD
# relationship is registered, and every data-plane child create then fails
# with 500 DH9000. POST /svi-datahub/admin/relationships refuses to create
# the relationship separately (500 DH6123 'Relationship must be of type
# "LINK"'). The only working wire shape (live-verified, 2026-07) mirrors
# UI-created children like `Case`/`case_item`: the child payload itself must
# carry (a) the parent-FK column as its first field and (b) the DIRECT_CHILD
# relationship embedded in `relationshipsTo`. Listed in _provision/__init__.
# ──────────────────────────────────────────────────────────────────────────


def parent_fk_field(parent_pk_name: str) -> dict[str, Any]:
    """The child-side foreign-key column mirroring the parent's primary key.

    Wire shape copied from UI-created children (``case_item.case_id``):
    STRING(36), required, ``systemReserved`` (so discovery's system-field
    filter skips it on read-back), not a primary-key field itself.
    """
    label = _titleize(parent_pk_name)
    return {
        "id": 0,
        "name": parent_pk_name,
        "columnName": parent_pk_name,
        "dataType": "STRING",
        "length": 36,
        "label": label,
        "localizedLabels": [{"localeCd": "en-US", "label": label}],
        "localizedDescriptions": [],
        "precision": None,
        "scale": None,
        "primaryKeyField": False,
        "primaryKeySeqNo": 1,
        "unique": False,
        "autoGenerated": False,
        "required": True,
        "jsonSchema": None,
        "systemReserved": True,
        "readOnly": False,
        "autoIncrementStartValue": 1,
        "archived": False,
        "html": False,
        "indexedForSearch": True,
        "facet": False,
        "analyzeForSearch": False,
        "phonetic": False,
        "synonym": False,
        "displayIndex": 0,
    }


def direct_child_relationship_payload(
    child: ChildEntitySpec,
    *,
    parent_name: str,
    parent_label: str,
    parent_pk_name: str,
    solution_name: str,
    solution_label: str | None,
) -> dict[str, Any]:
    """The DIRECT_CHILD relationship embedded in the child's ``relationshipsTo``.

    Joins ``parent.<parent_pk>`` to the child's FK column of the same name
    (see :func:`parent_fk_field`); shape copied from the ``Case__case_item``
    read-back.
    """
    child_label = child.visual.label if child.visual and child.visual.label else child.name
    return {
        "name": child.name,
        "label": child_label,
        "reverseName": parent_name,
        "reverseLabel": parent_label,
        "fromObjectName": parent_name,
        "fromObjectLabel": parent_label,
        "toObjectName": child.name,
        "toObjectLabel": child_label,
        "required": False,
        "cardinality": "ONE_TO_MANY",
        "type": "DIRECT_CHILD",
        "symmetric": False,
        "managed": True,
        "historyEnabled": False,
        "systemReserved": False,
        "solutionName": solution_name,
        "solutionLabel": solution_label,
        "joinConditions": [
            {
                "type": "Conditional",
                "leftOperand": {
                    "type": "FieldRef",
                    "objectName": parent_name,
                    "fieldName": parent_pk_name,
                },
                "operator": "EQ",
                "rightOperands": [
                    {
                        "type": "FieldRef",
                        "objectName": child.name,
                        "fieldName": parent_pk_name,
                    }
                ],
            }
        ],
    }


def embed_parent_linkage(
    payload: dict[str, Any],
    child: ChildEntitySpec,
    *,
    parent_name: str,
    parent_label: str,
    parent_pk_name: str,
    solution_name: str,
    solution_label: str | None,
) -> dict[str, Any]:
    """Mutate a child ``stored_object_payload`` with the parent linkage.

    Prepends the parent-FK column (re-stamping ``displayIndex``) and embeds
    the DIRECT_CHILD relationship; returns the same dict for chaining.
    """
    payload["fields"] = [parent_fk_field(parent_pk_name), *payload["fields"]]
    for index, field in enumerate(payload["fields"]):
        field["displayIndex"] = index
    payload["relationshipsTo"] = [
        direct_child_relationship_payload(
            child,
            parent_name=parent_name,
            parent_label=parent_label,
            parent_pk_name=parent_pk_name,
            solution_name=solution_name,
            solution_label=solution_label,
        )
    ]
    return payload


# ──────────────────────────────────────────────────────────────────────────
# Search-type payload (POST /svi-sand/admin/config/types)
# ──────────────────────────────────────────────────────────────────────────


def _search_type_for_field(field_spec: FieldSpec) -> dict[str, Any]:
    if field_spec.kind == "boolean":
        field_type = "boolean"
        options: dict[str, Any] = {"indexed_for_search": field_spec.indexed_for_search}
    elif field_spec.kind in {"date", "datetime"}:
        field_type = "date"
        options = {
            "indexed_for_search": field_spec.indexed_for_search,
            "include_in_all": False,
        }
    elif field_spec.kind == "integer":
        field_type = "integer"
        options = {
            "indexed_for_search": field_spec.indexed_for_search,
            "include_in_all": False,
        }
    elif field_spec.kind == "number":
        field_type = "double"
        options = {
            "indexed_for_search": field_spec.indexed_for_search,
            "include_in_all": False,
        }
    else:
        field_type = "text"
        options = {
            "indexed_for_search": field_spec.indexed_for_search,
            "features": ["search"] if field_spec.indexed_for_search else [],
        }
    return {
        "type": field_type,
        "displayName": field_spec.resolved_label,
        "options": options,
    }


def search_type_payload(spec: EntitySpec | ChildEntitySpec) -> dict[str, Any]:
    """JSON for `POST /svi-sand/admin/config/types`."""
    _require_display_field(spec)
    fields: dict[str, Any] = {}
    for field in system_fields(spec.primary_key_name):
        data_type = field["dataType"]
        if data_type == "TIMESTAMP":
            field_type = "date"
        elif data_type == "LONG":
            field_type = "long"
        else:
            field_type = "text"
        if field_type == "text":
            options: dict[str, Any] = {"features": [], "indexed_for_search": True}
        else:
            options = {"include_in_all": False, "indexed_for_search": True}
        fields[field["name"]] = {
            "type": field_type,
            "displayName": field["label"],
            "options": options,
        }
    for field_spec in spec.fields:
        fields[field_spec.storage_name] = _search_type_for_field(field_spec)
    from tests.live_fixtures._provision.specs.event import event_to_wire

    events = [event_to_wire(e) for e in spec.events]
    return {
        "category": "entity",
        "fields": fields,
        "options": {"indexed_for_search": True, "external_entity": False},
        "config": {
            "summary": {"fields": [], "highlighting": {}},
            "table": {"fields": []},
            "textAnalytics": {"fields": [], "toFields": []},
            "events": events,
            "facets": [],
            "graph": {"fields": []},
            "label": {"template": "{0}", "values": [spec.display_field_name]},
        },
        "name": spec.table_name,
        "solution": spec.solution or SOLUTION_NAME,
        "displayName": spec.name,
    }


# ──────────────────────────────────────────────────────────────────────────
# Access payload (POST /svi-datahub/access/{table_name})
# ──────────────────────────────────────────────────────────────────────────


def access_payload(
    spec: EntitySpec | ChildEntitySpec,
    *,
    access_group: str = DEFAULT_ACCESS_GROUP,
    access_group_label: str = DEFAULT_ACCESS_GROUP_LABEL,
    perms: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """[LEGACY] JSON for `POST /svi-datahub/access/{table_name}` — veritas shape.

    Byte-parity preserved for the veritas reference. Live probing in Phase 4
    revealed two divergences from the real SVI wire format:
      - The URL path takes the *entity name*, not the *table_name*.
      - The per-rule label key is `conditionName`, not `name`.
    For new code prefer `permission_rules_payload` + the `permissions.*` MCP tools.
    """
    return {
        "name": spec.table_name,
        "rules": [
            {
                "group": access_group,
                "permissions": perms
                or {"read": True, "create": True, "update": True, "delete": True},
                "name": access_group_label,
            }
        ],
    }


def permission_rules_payload(
    *,
    entity_name: str,
    permissions: list[PermissionSpec],
) -> dict[str, Any]:
    """JSON for `POST /svi-datahub/access/{entity_name}` matching the live wire shape.

    The endpoint replaces the *entire* rule set for the entity — partial updates
    are not supported. Callers that want incremental edits should fetch current
    rules, merge, and POST the merged set.
    """
    return {
        "name": entity_name,
        "rules": [_rule_payload(p) for p in permissions],
    }


def _rule_payload(perm: PermissionSpec) -> dict[str, Any]:
    rule: dict[str, Any] = {
        "group": perm.principal,
        "permissions": {
            "create": perm.perms.create,
            "read": perm.perms.read,
            "update": perm.perms.update,
            "delete": perm.perms.delete,
        },
    }
    if perm.principal_label:
        rule["conditionName"] = perm.principal_label
    if perm.conditions:
        rule["conditions"] = [
            {"type": c.type, "field": c.field, "value": c.value} for c in perm.conditions
        ]
    return rule


# ──────────────────────────────────────────────────────────────────────────
# Relationship payload (POST /svi-datahub/admin/relationships)
# ──────────────────────────────────────────────────────────────────────────


def _localized_label(label: str) -> list[dict[str, str]]:
    return [{"localeCd": "en-US", "label": label}]


def _bridge_pk_field(
    raw_field: dict[str, Any],
    *,
    role: Literal["from", "to"],
) -> dict[str, Any]:
    label = str(raw_field.get("label") or raw_field.get("fieldLabel") or raw_field["name"])
    payload: dict[str, Any] = {
        "id": 0,
        "name": raw_field["name"],
        "columnName": raw_field.get("columnName", raw_field["name"]),
        "dataType": raw_field["dataType"],
        "length": raw_field.get("length"),
        "label": label,
        "localizedLabels": _localized_label(label),
        "localizedDescriptions": [],
        "precision": raw_field.get("precision"),
        "scale": raw_field.get("scale"),
        "primaryKeyField": True,
        "primaryKeySeqNo": 1,
        "unique": True,
        "autoGenerated": False,
        "required": True,
        "jsonSchema": raw_field.get("jsonSchema"),
        "systemReserved": True,
        "readOnly": False,
        "autoIncrementStartValue": 1,
        "archived": False,
        "html": False,
        "indexedForSearch": False,
        "fieldLabel": label,
        "bridgeField": True,
    }
    if role == "from":
        payload["fromObjectForeignKey"] = True
    else:
        payload["toObjectForeignKey"] = True
    return payload


def _bridge_system_fields() -> list[dict[str, Any]]:
    return [
        {
            "id": 0,
            "name": "created_by_user_id",
            "columnName": "created_by_user_id",
            "dataType": "STRING",
            "length": 255,
            "label": "Created By",
            "localizedLabels": _localized_label("Created By"),
            "localizedDescriptions": [],
            "precision": None,
            "scale": None,
            "primaryKeyField": False,
            "primaryKeySeqNo": None,
            "unique": False,
            "autoGenerated": False,
            "required": False,
            "jsonSchema": None,
            "systemReserved": True,
            "readOnly": False,
            "archived": False,
            "html": False,
            "indexedForSearch": False,
            "bridgeField": True,
            "fieldLabel": "Created By",
        },
        {
            "id": 0,
            "name": "last_updated_by_user_id",
            "columnName": "last_updated_by_user_id",
            "dataType": "STRING",
            "length": 255,
            "label": "Last Modified By",
            "localizedLabels": _localized_label("Last Modified By"),
            "localizedDescriptions": [],
            "precision": None,
            "scale": None,
            "primaryKeyField": False,
            "primaryKeySeqNo": None,
            "unique": False,
            "autoGenerated": False,
            "required": False,
            "jsonSchema": None,
            "systemReserved": True,
            "readOnly": False,
            "archived": False,
            "html": False,
            "indexedForSearch": False,
            "bridgeField": True,
            "fieldLabel": "Last Modified By",
        },
        {
            "id": 0,
            "name": "created_at_dttm",
            "columnName": "created_at_dttm",
            "dataType": "TIMESTAMP",
            "length": None,
            "label": "Date-Time Created",
            "localizedLabels": _localized_label("Date-Time Created"),
            "localizedDescriptions": [],
            "precision": None,
            "scale": None,
            "primaryKeyField": False,
            "primaryKeySeqNo": None,
            "unique": False,
            "autoGenerated": False,
            "required": False,
            "jsonSchema": None,
            "systemReserved": True,
            "readOnly": False,
            "archived": False,
            "indexedForSearch": False,
            "bridgeField": True,
        },
        {
            "id": 0,
            "name": "last_updated_at_dttm",
            "columnName": "last_updated_at_dttm",
            "dataType": "TIMESTAMP",
            "length": None,
            "label": "Last Modified Date-Time",
            "localizedLabels": _localized_label("Last Modified Date-Time"),
            "localizedDescriptions": [],
            "precision": None,
            "scale": None,
            "primaryKeyField": False,
            "primaryKeySeqNo": None,
            "unique": False,
            "autoGenerated": False,
            "required": False,
            "jsonSchema": None,
            "systemReserved": True,
            "readOnly": False,
            "archived": False,
            "indexedForSearch": False,
            "bridgeField": True,
        },
        {
            "id": 0,
            "name": "version",
            "columnName": "version",
            "dataType": "LONG",
            "length": None,
            "label": "Version",
            "localizedLabels": _localized_label("Version"),
            "localizedDescriptions": [],
            "precision": None,
            "scale": None,
            "primaryKeyField": False,
            "primaryKeySeqNo": None,
            "unique": False,
            "autoGenerated": False,
            "required": True,
            "jsonSchema": None,
            "systemReserved": True,
            "readOnly": False,
            "archived": False,
            "indexedForSearch": False,
            "bridgeField": True,
            "fieldLabel": "Version",
        },
    ]


def _dynamic_target_fields(
    *,
    to_object_type_field_name: str,
    join_key_field_name: str,
) -> list[dict[str, Any]]:
    return [
        {
            "id": 0,
            "name": to_object_type_field_name,
            "columnName": to_object_type_field_name,
            "dataType": "STRING",
            "length": 36,
            "label": "To Entity Type Name",
            "localizedLabels": _localized_label("To Entity Type Name"),
            "localizedDescriptions": [],
            "precision": None,
            "scale": None,
            "primaryKeyField": False,
            "primaryKeySeqNo": None,
            "unique": False,
            "autoGenerated": False,
            "required": True,
            "jsonSchema": None,
            "systemReserved": True,
            "readOnly": False,
            "archived": False,
            "html": False,
            "indexedForSearch": False,
            "bridgeField": True,
        },
        {
            "id": 0,
            "name": join_key_field_name,
            "columnName": join_key_field_name,
            "dataType": "STRING",
            "length": 36,
            "label": "To Entity Type ID",
            "localizedLabels": _localized_label("To Entity Type ID"),
            "localizedDescriptions": [],
            "precision": None,
            "scale": None,
            "primaryKeyField": False,
            "primaryKeySeqNo": None,
            "unique": False,
            "autoGenerated": False,
            "required": True,
            "jsonSchema": None,
            "systemReserved": True,
            "readOnly": False,
            "archived": False,
            "html": False,
            "indexedForSearch": False,
            "bridgeField": True,
        },
    ]


def _find_field(entity_payload: dict[str, Any], field_name: str) -> dict[str, Any]:
    for field in entity_payload.get("fields", []):
        if isinstance(field, dict) and field.get("name") == field_name:
            return field
    raise RuntimeError(
        f"Could not resolve field {field_name!r} in entity payload {entity_payload.get('name')!r}"
    )


def relationship_payload(
    spec: RelationshipSpec,
    *,
    from_entity_payload: dict[str, Any],
    from_actual_name: str,
    from_pk_field_name: str,
    to_entity_payload: dict[str, Any] | None = None,
    to_actual_name: str | None = None,
    to_pk_field_name: str | None = None,
    solution_label: str | None = None,
) -> dict[str, Any]:
    """JSON for `POST /svi-datahub/admin/relationships`.

    The entity payloads must be the same shape as `stored_object_payload(...)`
    returns; in production they come from `GET /svi-datahub/admin/storedObjects`.
    """
    from_pk = _find_field(from_entity_payload, from_pk_field_name)
    from_label = str(from_entity_payload.get("label") or spec.from_entity)
    fields: list[dict[str, Any]] = [
        _bridge_pk_field(from_pk, role="from"),
        *_bridge_system_fields(),
    ]

    join_conditions: list[dict[str, Any]] = []
    to_label: str | None = None

    if spec.dynamic_target:
        if spec.to_object_type_field_name is None or spec.join_key_field_name is None:
            raise ValueError(
                f"Dynamic relationship {spec.relationship_name} requires "
                "to_object_type_field_name and join_key_field_name"
            )
        fields.extend(
            _dynamic_target_fields(
                to_object_type_field_name=spec.to_object_type_field_name,
                join_key_field_name=spec.join_key_field_name,
            )
        )
    else:
        if to_entity_payload is None or to_actual_name is None or to_pk_field_name is None:
            raise ValueError(
                f"Relationship {spec.relationship_name} is missing its target entity resolution"
            )
        to_pk = _find_field(to_entity_payload, to_pk_field_name)
        to_label = str(to_entity_payload.get("label") or (spec.to_entity or ""))
        to_bridge = _bridge_pk_field(to_pk, role="to")
        relation_to_field_name = to_pk_field_name
        # VENDOR-PATCH(svi-sdk): a self-referencing relationship derives both
        # bridge FK columns from the same primary key; the server rejects the
        # duplicate column (DH9000) and then the duplicate label (DH3706).
        # Disambiguate the to-side bridge field name and label (live-verified:
        # 201). Listed in _provision/__init__.
        if from_actual_name == to_actual_name:
            relation_to_field_name = f"{to_pk_field_name}_to"
            bridge_label = f"{to_bridge['label']} (to)"
            to_bridge = to_bridge | {
                "name": relation_to_field_name,
                "columnName": relation_to_field_name,
                "label": bridge_label,
                "fieldLabel": bridge_label,
                "localizedLabels": _localized_label(bridge_label),
            }
        join_conditions = [
            {
                "type": "Conditional",
                "leftOperand": {
                    "type": "FieldRef",
                    "fieldName": from_pk_field_name,
                    "objectName": from_actual_name,
                },
                "operator": "EQ",
                "rightOperands": [
                    {
                        "type": "FieldRef",
                        "fieldName": from_pk_field_name,
                        "objectName": "^RELATION^",
                    }
                ],
                "enabled": True,
                "fieldConstraints": from_pk | {"fieldLabel": from_pk.get("label", from_pk["name"])},
            },
            {
                "type": "Conditional",
                "leftOperand": {
                    "type": "FieldRef",
                    # VENDOR-PATCH(svi-sdk): the ^RELATION^ side must reference
                    # the (possibly disambiguated) bridge field, not the entity
                    # PK, or a self-relationship's join is ambiguous.
                    "fieldName": relation_to_field_name,
                    "objectName": "^RELATION^",
                },
                "operator": "EQ",
                "rightOperands": [
                    {
                        "type": "FieldRef",
                        "fieldName": to_pk_field_name,
                        "objectName": to_actual_name,
                    }
                ],
                "enabled": True,
                "fieldConstraints": to_pk
                | {
                    "name": to_bridge["name"],
                    "columnName": to_bridge["columnName"],
                    "label": to_bridge["label"],
                    "fieldLabel": to_bridge["label"],
                    "localizedLabels": to_bridge["localizedLabels"],
                },
            },
        ]
        fields.insert(1, to_bridge)

    from tests.live_fixtures._provision.admin.solutions import humanize

    solution_name = spec.solution or SOLUTION_NAME
    if solution_label is None:
        solution_label = (
            SOLUTION_LABEL if solution_name == SOLUTION_NAME else humanize(solution_name)
        )

    rel_color = spec.color or "#c3c3c3"
    rel_width: float | int = spec.width if spec.width is not None else 1
    if isinstance(rel_width, float) and rel_width.is_integer():
        rel_width = int(rel_width)
    rel_dash = spec.dash_type or "solid"

    return {
        "id": 0,
        "name": spec.relationship_name,
        "reverseName": spec.reverse_name,
        "label": spec.label,
        "reverseLabel": spec.reverse_label,
        "localizedLabels": _localized_label(spec.label),
        "localizedReverseLabels": _localized_label(spec.reverse_label),
        "type": spec.relationship_type,
        "relationshipType": spec.relationship_type,
        "cardinality": spec.cardinality,
        "symmetric": spec.symmetric,
        "required": spec.required,
        "joinConditions": join_conditions,
        "managed": True,
        "dataStoreName": DATA_STORE_NAME,
        "tableName": spec.table_name,
        "fields": fields,
        "readOnly": False,
        "archived": False,
        "indexedForSearch": True,
        "systemReserved": False,
        "color": rel_color,
        "width": rel_width,
        "dashType": rel_dash,
        "displayTextFields": [],
        "fromObjectName": from_actual_name,
        "fromObjectLabel": from_label,
        "toObjectName": to_actual_name,
        "toObjectTypeFieldName": spec.to_object_type_field_name,
        "joinKeyFieldName": spec.join_key_field_name,
        "toObjectLabel": to_label,
        "toObjectTypeNames": None,
        "solutionName": solution_name,
        "solutionLabel": solution_label,
        "historyEnabled": True,
        "styles": [],
        "conditions": [],
    }

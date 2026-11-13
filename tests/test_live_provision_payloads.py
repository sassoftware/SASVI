# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Payload parity for the live-fixture manifest (offline, no network).

Builds the SVI admin wire payloads from the *actual* specs in
``tests/live_fixtures/manifest.yaml`` and asserts the wire shapes the live
provisioning harness depends on: masked-field reveal grants, NUMERIC
promotion for precision/scale numbers, SAND event entries, relationship
bridge/join structure, and permission rules. Also proves the read-back
parsers in ``_provision/admin/_wire.py`` recover the field kinds (modulo the
documented wire-lossy groups: ref->string, object_json/list_json->text).
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.live_fixtures._provision.admin._wire import (
    entity_from_wire,
    permissions_from_wire,
)
from tests.live_fixtures._provision.admin.payloads import (
    embed_parent_linkage,
    permission_rules_payload,
    relationship_payload,
    search_type_payload,
    stored_object_payload,
)
from tests.live_fixtures._provision.specs.entity import EntitySpec
from tests.live_fixtures._provision.specs.manifest import TenantManifest
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec
from tests.live_fixtures.provision import load_manifest

# Wire-lossy kind groups (see tests/live_fixtures/provision.py): the create
# payloads within each group are byte-identical, so read-back can only return
# the canonical representative.
WIRE_CANONICAL_KIND = {"ref": "string", "object_json": "text", "list_json": "text"}


@pytest.fixture(scope="module")
def manifest() -> TenantManifest:
    return load_manifest()


def _entity(manifest: TenantManifest, name: str) -> EntitySpec:
    for entity in manifest.entities:
        if entity.name == name:
            return entity
    raise AssertionError(f"manifest has no entity {name!r}")


def _relationship(manifest: TenantManifest, key: str) -> RelationshipSpec:
    for rel in manifest.relationships:
        if rel.key == key:
            return rel
    raise AssertionError(f"manifest has no relationship {key!r}")


def _field(payload: dict[str, Any], name: str) -> dict[str, Any]:
    for field in payload["fields"]:
        if field["name"] == name:
            return field
    raise AssertionError(f"payload {payload.get('name')!r} has no field {name!r}")


@pytest.fixture(scope="module")
def person_payload(manifest: TenantManifest) -> dict[str, Any]:
    return stored_object_payload(
        _entity(manifest, "sdt_person"), solution_label="SAS Visual Investigator"
    )


@pytest.fixture(scope="module")
def org_payload(manifest: TenantManifest) -> dict[str, Any]:
    return stored_object_payload(
        _entity(manifest, "sdt_org"), solution_label="SAS Visual Investigator"
    )


# ──────────────────────────────────────────────────────────────────────────
# stored_object_payload
# ──────────────────────────────────────────────────────────────────────────


def test_stored_object_payload_basics(person_payload: dict[str, Any]) -> None:
    assert person_payload["name"] == "sdt_person"
    assert person_payload["tableName"] == "sdt_person"
    assert person_payload["parentName"] is None
    assert person_payload["solutionName"] == "sas_visual_investigator_default"
    assert person_payload["solutionLabel"] == "SAS Visual Investigator"
    assert person_payload["displayTextFields"][0]["name"] == "full_name"
    pk = _field(person_payload, "sdt_person_id")
    assert pk["primaryKeyField"] is True
    assert pk["systemReserved"] is True


def test_masked_national_id_carries_reveal_wire_shape(person_payload: dict[str, Any]) -> None:
    field = _field(person_payload, "national_id")
    assert field["dataType"] == "STRING"
    assert field["masked"] is True
    # userGroupChooserSelection shape: {"id": <account name>, "type": ...}
    assert field["authorizedToRevealMasked"] == [{"id": "sviusrs", "type": "group"}]


def test_unmasked_fields_omit_mask_keys(person_payload: dict[str, Any]) -> None:
    field = _field(person_payload, "full_name")
    assert "masked" not in field
    assert "authorizedToRevealMasked" not in field


def test_risk_score_promoted_to_numeric_with_precision_scale(
    person_payload: dict[str, Any],
) -> None:
    field = _field(person_payload, "risk_score")
    # DOUBLE rejects precision/scale (DH3082); a number with either set must
    # go out as NUMERIC so the knobs actually apply.
    assert field["dataType"] == "NUMERIC"
    assert field["precision"] == 10
    assert field["scale"] == 2


def test_plain_number_stays_double(person_payload: dict[str, Any]) -> None:
    field = _field(person_payload, "last_lat")
    assert field["dataType"] == "DOUBLE"
    assert field["precision"] is None
    assert field["scale"] is None


def test_enum_and_user_ref_wire_shapes(person_payload: dict[str, Any]) -> None:
    status = _field(person_payload, "status")
    assert status["dataType"] == "REFERENCE_DATA"
    assert status["constrainingListName"] == "sdt_status"
    assigned = _field(person_payload, "assigned_to")
    assert assigned["dataType"] == "USER_GROUP"


def test_child_payload_carries_parent_name(manifest: TenantManifest) -> None:
    person = _entity(manifest, "sdt_person")
    child = person.children[0]
    payload = stored_object_payload(child, parent_name=person.name)
    assert payload["name"] == "sdt_note"
    assert payload["parentName"] == "sdt_person"


def test_child_payload_embeds_parent_linkage(manifest: TenantManifest) -> None:
    """The create payload must carry the parent-FK column and the embedded
    DIRECT_CHILD relationship — a bare `parentName` is silently ignored by
    the server (child reads back top-level; data-plane child creates 500
    DH9000). Live-verified 2026-07."""
    person = _entity(manifest, "sdt_person")
    child = person.children[0]
    payload = embed_parent_linkage(
        stored_object_payload(child, parent_name=person.name),
        child,
        parent_name=person.name,
        parent_label="sdt_person",
        parent_pk_name=person.primary_key_name,
        solution_name="sas_visual_investigator_default",
        solution_label="SAS Visual Investigator",
    )

    # Parent FK column: first field, system-reserved (so discovery skips it),
    # STRING(36) mirroring the parent's primary key, not itself a PK.
    fk = payload["fields"][0]
    assert fk["name"] == "sdt_person_id"
    assert fk["dataType"] == "STRING"
    assert fk["length"] == 36
    assert fk["required"] is True
    assert fk["systemReserved"] is True
    assert fk["primaryKeyField"] is False
    # displayIndex re-stamped: contiguous from 0, child PK follows the FK.
    assert [f["displayIndex"] for f in payload["fields"]] == list(range(len(payload["fields"])))
    assert payload["fields"][1]["name"] == "sdt_note_id"

    # Embedded DIRECT_CHILD relationship joining parent PK to the child FK.
    (rel,) = payload["relationshipsTo"]
    assert rel["type"] == "DIRECT_CHILD"
    assert rel["fromObjectName"] == "sdt_person"
    assert rel["toObjectName"] == "sdt_note"
    assert rel["cardinality"] == "ONE_TO_MANY"
    assert rel["managed"] is True
    (join,) = rel["joinConditions"]
    assert join["leftOperand"] == {
        "type": "FieldRef",
        "objectName": "sdt_person",
        "fieldName": "sdt_person_id",
    }
    assert join["rightOperands"] == [
        {"type": "FieldRef", "objectName": "sdt_note", "fieldName": "sdt_person_id"}
    ]


# ──────────────────────────────────────────────────────────────────────────
# search_type_payload — SAND config.events entries
# ──────────────────────────────────────────────────────────────────────────


def test_search_type_payload_person_events(manifest: TenantManifest) -> None:
    payload = search_type_payload(_entity(manifest, "sdt_person"))
    assert payload["category"] == "entity"
    assert payload["name"] == "sdt_person"
    events = payload["config"]["events"]
    assert len(events) == 2

    seen = next(e for e in events if e["fields"].get("category") == "seen")
    # Timestamps are tokenized text; label rides along in `fields`.
    assert seen["fields"]["pointTimestamp"] == "{last_seen_at}"
    assert seen["fields"]["label"] == "Last seen"
    assert "latitude" not in seen["fields"]
    assert "id" not in seen  # manifest events are id-less on create

    position = next(e for e in events if e["fields"].get("category") == "position")
    # Latitude/longitude are bare field specifiers, not tokenized.
    assert position["fields"]["latitude"] == "last_lat"
    assert position["fields"]["longitude"] == "last_lon"
    assert "pointTimestamp" not in position["fields"]


def test_search_type_payload_org_location_event(manifest: TenantManifest) -> None:
    payload = search_type_payload(_entity(manifest, "sdt_org"))
    events = payload["config"]["events"]
    assert len(events) == 1
    assert events[0]["fields"]["category"] == "hq"
    assert events[0]["fields"]["latitude"] == "hq_lat"
    assert events[0]["fields"]["longitude"] == "hq_lon"


def test_search_type_payload_field_types(manifest: TenantManifest) -> None:
    payload = search_type_payload(_entity(manifest, "sdt_person"))
    fields = payload["fields"]
    assert fields["risk_score"]["type"] == "double"
    assert fields["visit_count"]["type"] == "integer"
    assert fields["is_active"]["type"] == "boolean"
    assert fields["born_on"]["type"] == "date"
    assert fields["full_name"]["type"] == "text"
    assert payload["config"]["label"] == {"template": "{0}", "values": ["full_name"]}


# ──────────────────────────────────────────────────────────────────────────
# relationship_payload — style + bridge join structure
# ──────────────────────────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def employment_payload(
    manifest: TenantManifest,
    person_payload: dict[str, Any],
    org_payload: dict[str, Any],
) -> dict[str, Any]:
    return relationship_payload(
        _relationship(manifest, "sdt_employment"),
        from_entity_payload=person_payload,
        from_actual_name="sdt_person",
        from_pk_field_name="sdt_person_id",
        to_entity_payload=org_payload,
        to_actual_name="sdt_org",
        to_pk_field_name="sdt_org_id",
        solution_label="SAS Visual Investigator",
    )


def test_relationship_payload_names_and_style(employment_payload: dict[str, Any]) -> None:
    payload = employment_payload
    assert payload["name"] == "sdt_employment"
    assert payload["reverseName"] == "sdt_employs"
    assert payload["label"] == "Works at"
    assert payload["reverseLabel"] == "Employs"
    assert payload["cardinality"] == "MANY_TO_MANY"
    assert payload["color"] == "#1F77B4"
    assert payload["width"] == 2 and isinstance(payload["width"], int)
    assert payload["dashType"] == "dashed"
    assert payload["fromObjectName"] == "sdt_person"
    assert payload["toObjectName"] == "sdt_org"
    assert payload["tableName"] == "sdt_employment"


def test_relationship_payload_bridge_fields(employment_payload: dict[str, Any]) -> None:
    fields = employment_payload["fields"]
    from_pk = fields[0]
    assert from_pk["name"] == "sdt_person_id"
    assert from_pk["bridgeField"] is True
    assert from_pk["primaryKeyField"] is True
    assert from_pk.get("fromObjectForeignKey") is True
    to_pk = fields[1]
    assert to_pk["name"] == "sdt_org_id"
    assert to_pk["bridgeField"] is True
    assert to_pk.get("toObjectForeignKey") is True
    # The bridge table carries the standard audit columns.
    names = {f["name"] for f in fields}
    assert {"created_by_user_id", "created_at_dttm", "version"} <= names


def test_relationship_payload_join_conditions(employment_payload: dict[str, Any]) -> None:
    joins = employment_payload["joinConditions"]
    assert len(joins) == 2

    from_join, to_join = joins
    assert from_join["type"] == "Conditional"
    assert from_join["operator"] == "EQ"
    assert from_join["leftOperand"] == {
        "type": "FieldRef",
        "fieldName": "sdt_person_id",
        "objectName": "sdt_person",
    }
    assert from_join["rightOperands"] == [
        {"type": "FieldRef", "fieldName": "sdt_person_id", "objectName": "^RELATION^"}
    ]

    assert to_join["leftOperand"] == {
        "type": "FieldRef",
        "fieldName": "sdt_org_id",
        "objectName": "^RELATION^",
    }
    assert to_join["rightOperands"] == [
        {"type": "FieldRef", "fieldName": "sdt_org_id", "objectName": "sdt_org"}
    ]


def test_relationship_payload_default_style(
    manifest: TenantManifest, person_payload: dict[str, Any]
) -> None:
    payload = relationship_payload(
        _relationship(manifest, "sdt_knows"),
        from_entity_payload=person_payload,
        from_actual_name="sdt_person",
        from_pk_field_name="sdt_person_id",
        to_entity_payload=person_payload,
        to_actual_name="sdt_person",
        to_pk_field_name="sdt_person_id",
        solution_label="SAS Visual Investigator",
    )
    assert payload["symmetric"] is True
    assert payload["color"] == "#c3c3c3"
    assert payload["width"] == 1
    assert payload["dashType"] == "solid"


# ──────────────────────────────────────────────────────────────────────────
# permission_rules_payload
# ──────────────────────────────────────────────────────────────────────────


def test_permission_rules_payload_sviusrs_crud(manifest: TenantManifest) -> None:
    perms = [p for p in manifest.permissions if p.target_entity_name == "sdt_person"]
    assert perms, "manifest declares no sdt_person permissions"
    payload = permission_rules_payload(entity_name="sdt_person", permissions=perms)
    assert payload["name"] == "sdt_person"
    assert len(payload["rules"]) == 1
    rule = payload["rules"][0]
    assert rule["group"] == "sviusrs"
    assert rule["permissions"] == {"create": True, "read": True, "update": True, "delete": True}
    # Matches the auto-grant label so the reconcile diff stays empty.
    assert rule["conditionName"] == "Visual Investigator Users"
    assert "conditions" not in rule


def test_permission_rules_round_trip(manifest: TenantManifest) -> None:
    perms = [p for p in manifest.permissions if p.target_entity_name == "sdt_org"]
    payload = permission_rules_payload(entity_name="sdt_org", permissions=perms)
    recovered = permissions_from_wire(payload)
    assert [p.model_dump() for p in recovered] == [p.model_dump() for p in perms]


# ──────────────────────────────────────────────────────────────────────────
# Wire round-trip: stored_object_payload -> entity_from_wire
# ──────────────────────────────────────────────────────────────────────────


def test_entity_round_trip_identity(
    manifest: TenantManifest, person_payload: dict[str, Any]
) -> None:
    spec = _entity(manifest, "sdt_person")
    recovered = entity_from_wire(person_payload)
    assert recovered.name == spec.name
    assert recovered.table_name == spec.table_name
    assert recovered.primary_key_name == spec.primary_key_name
    assert recovered.display_field_name == spec.display_field_name
    # Default visuals / default solution strip back to None (empty-diff parity).
    assert recovered.visual is None
    assert recovered.solution is None


def test_entity_round_trip_recovers_field_kinds(
    manifest: TenantManifest, person_payload: dict[str, Any]
) -> None:
    spec = _entity(manifest, "sdt_person")
    recovered = entity_from_wire(person_payload)
    # No system fields leak into the recovered business fields.
    assert [f.name for f in recovered.fields] == [f.name for f in spec.fields]
    expected = {f.name: WIRE_CANONICAL_KIND.get(f.kind, f.kind) for f in spec.fields}
    assert {f.name: f.kind for f in recovered.fields} == expected


def test_entity_round_trip_recovers_masking_and_precision(
    manifest: TenantManifest, person_payload: dict[str, Any]
) -> None:
    recovered = {f.name: f for f in entity_from_wire(person_payload).fields}

    national_id = recovered["national_id"]
    assert national_id.masked is True
    assert len(national_id.authorized_to_reveal_masked) == 1
    principal = national_id.authorized_to_reveal_masked[0]
    assert (principal.id, principal.type) == ("sviusrs", "group")

    risk_score = recovered["risk_score"]
    assert risk_score.kind == "number"
    assert (risk_score.precision, risk_score.scale) == (10, 2)

    # An unmasked plain number reads back clean.
    last_lat = recovered["last_lat"]
    assert last_lat.masked is False
    assert (last_lat.precision, last_lat.scale) == (None, None)

    status = recovered["status"]
    assert status.reference_list_name == "sdt_status"
    assert recovered["full_name"].required is True


# ──────────────────────────────────────────────────────────────────────────
# Image categories
# ──────────────────────────────────────────────────────────────────────────


def test_manifest_declares_an_image_category_for_every_image_test_type(
    manifest: TenantManifest,
) -> None:
    """The image tests fail at tier 3 on a type with no image category."""
    person = _entity(manifest, "sdt_person")
    (note,) = (child for child in person.children if child.name == "sdt_note")
    for spec in (person, _entity(manifest, "sdt_org"), note):
        assert spec.file_categories, spec.name


def test_file_categories_go_out_with_a_display_name(person_payload: dict[str, Any]) -> None:
    # The server refuses a category without displayName (DH5203, live 2026-10-20).
    assert person_payload["fileCategories"] == [
        {"name": "photo", "displayName": "Photo", "required": False, "allowMultiple": True}
    ]


def test_child_payload_carries_its_file_categories(manifest: TenantManifest) -> None:
    person = _entity(manifest, "sdt_person")
    (note,) = (child for child in person.children if child.name == "sdt_note")
    payload = stored_object_payload(note, parent_name="sdt_person")
    assert [item["name"] for item in payload["fileCategories"]] == ["scan"]


def test_an_entity_without_categories_sends_an_empty_list(manifest: TenantManifest) -> None:
    spec = _entity(manifest, "sdt_org").model_copy(update={"file_categories": ()})
    assert stored_object_payload(spec)["fileCategories"] == []


def test_file_categories_round_trip_through_the_server_shape(
    manifest: TenantManifest, person_payload: dict[str, Any]
) -> None:
    """The read-back drops the server-added documentLockRequired, so the plan stays empty."""
    stored = dict(person_payload)
    stored["fileCategories"] = [
        {**item, "documentLockRequired": False} for item in person_payload["fileCategories"]
    ]
    assert (
        entity_from_wire(stored).file_categories == _entity(manifest, "sdt_person").file_categories
    )
    assert entity_from_wire({**stored, "fileCategories": None}).file_categories == ()

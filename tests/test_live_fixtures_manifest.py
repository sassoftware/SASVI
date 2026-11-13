# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline guards for the sdt_ live-fixture manifest and its validator.

Runs with zero env vars and no network: everything here is file + CPU.
"""

from __future__ import annotations

from typing import get_args

import pytest

from tests.live_fixtures._provision.specs.entity import EntitySpec
from tests.live_fixtures._provision.specs.field import FieldKind, FieldSpec
from tests.live_fixtures._provision.specs.manifest import TenantManifest
from tests.live_fixtures._provision.specs.permission import PermissionSet, PermissionSpec
from tests.live_fixtures._provision.specs.reference_list import ReferenceListSpec
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec
from tests.live_fixtures.provision import (
    child_ids,
    entity_ids,
    field_matrix_ids,
    link_ids,
    load_manifest,
    validate_manifest,
)

SDT_PREFIX = "sdt_"


@pytest.fixture(scope="module")
def manifest() -> TenantManifest:
    return load_manifest()


def _all_fields(manifest: TenantManifest) -> list[tuple[str, FieldSpec]]:
    """Every (owner, field) pair across top-level entities and their children."""
    pairs: list[tuple[str, FieldSpec]] = []
    for entity in manifest.entities:
        pairs.extend((entity.name, f) for f in entity.fields)
        for child in entity.children:
            pairs.extend((f"{entity.name}/{child.name}", f) for f in child.fields)
    return pairs


# ──────────────────────────────────────────────────────────────────────────
# Manifest content guards
# ──────────────────────────────────────────────────────────────────────────


def test_load_manifest_parses(manifest: TenantManifest) -> None:
    assert isinstance(manifest, TenantManifest)
    assert manifest.entities
    assert manifest.relationships
    assert manifest.reference_lists
    assert manifest.permissions


def test_every_field_kind_is_exercised(manifest: TenantManifest) -> None:
    kinds_used = {field.kind for _, field in _all_fields(manifest)}
    missing = set(get_args(FieldKind)) - kinds_used
    assert not missing, f"FieldKind values with no manifest field: {sorted(missing)}"


def test_exactly_risk_score_carries_precision_and_scale(manifest: TenantManifest) -> None:
    carriers = [
        (owner, field)
        for owner, field in _all_fields(manifest)
        if field.precision is not None or field.scale is not None
    ]
    assert [(owner, field.name) for owner, field in carriers] == [("sdt_person", "risk_score")]
    ((_, risk_score),) = carriers
    assert risk_score.kind == "number"
    assert risk_score.precision is not None
    assert risk_score.scale is not None


def test_enum_fields_reference_declared_lists(manifest: TenantManifest) -> None:
    declared = {r.name for r in manifest.reference_lists}
    enums = [(owner, field) for owner, field in _all_fields(manifest) if field.kind == "enum"]
    assert enums, "manifest exercises no enum field"
    for owner, field in enums:
        assert field.reference_list_name, f"{owner}.{field.name}: enum without reference list"
        assert field.reference_list_name in declared, (
            f"{owner}.{field.name}: undeclared reference list {field.reference_list_name!r}"
        )


def test_every_entity_and_child_has_sviusrs_grant(manifest: TenantManifest) -> None:
    granted = {
        p.target_entity_name
        for p in manifest.permissions
        if p.principal == "sviusrs" and p.principal_type == "group"
    }
    for entity in manifest.entities:
        assert entity.name in granted, f"{entity.name} has no sviusrs grant"
        for child in entity.children:
            assert child.name in granted, f"{entity.name}/{child.name} has no sviusrs grant"


def test_relationship_keys_names_and_lengths(manifest: TenantManifest) -> None:
    for rel in manifest.relationships:
        assert rel.key == rel.relationship_name
        assert rel.reverse_name, f"{rel.relationship_name} has no reverse_name"
        assert len(rel.relationship_name) <= 25
        assert len(rel.reverse_name) <= 25


def test_one_symmetric_and_one_styled_relationship(manifest: TenantManifest) -> None:
    symmetric = [r for r in manifest.relationships if r.symmetric]
    styled = [
        r
        for r in manifest.relationships
        if r.color is not None and r.width is not None and r.dash_type is not None
    ]
    assert symmetric, "no symmetric relationship in the manifest"
    assert styled, "no relationship carries color/width/dash style"


def test_sdt_note_is_child_of_sdt_person(manifest: TenantManifest) -> None:
    person = next(e for e in manifest.entities if e.name == "sdt_person")
    assert "sdt_note" in {c.name for c in person.children}


def test_id_helpers_return_stable_sdt_prefixed_lists(manifest: TenantManifest) -> None:
    assert entity_ids(manifest) == ["sdt_person", "sdt_org"]
    assert link_ids(manifest) == ["sdt_employment", "sdt_knows"]
    assert child_ids(manifest) == ["sdt_person/sdt_note"]

    for entity_name in entity_ids(manifest):
        ids = field_matrix_ids(manifest, entity_name)
        assert ids, f"{entity_name} has no business fields"
        assert all(i.startswith(f"{entity_name}.") for i in ids)
    assert "sdt_person.risk_score" in field_matrix_ids(manifest, "sdt_person")

    child_field_ids = field_matrix_ids(manifest, "sdt_person/sdt_note")
    assert child_field_ids
    assert all(i.startswith("sdt_note.") for i in child_field_ids)

    # Stable: repeated calls agree, and everything is namespaced.
    assert entity_ids(manifest) == entity_ids(manifest)
    for ids in (entity_ids(manifest), link_ids(manifest), child_ids(manifest)):
        assert all(i.startswith(SDT_PREFIX) for i in ids)


# ──────────────────────────────────────────────────────────────────────────
# validate_manifest negative cases (programmatically built variants)
# ──────────────────────────────────────────────────────────────────────────


def _entity(name: str, fields: tuple[FieldSpec, ...] = ()) -> EntitySpec:
    if not fields:
        fields = (FieldSpec(name="label", kind="string", required=True),)
    return EntitySpec(
        name=name,
        table_name=name,
        primary_key_name=f"{name}_id",
        display_field_name="label",
        fields=fields,
    )


def _grant(target: str) -> PermissionSpec:
    return PermissionSpec(
        target_entity_name=target,
        principal="sviusrs",
        perms=PermissionSet(create=True, read=True, update=True, delete=True),
    )


def _relationship(key: str, relationship_name: str, entity: str) -> RelationshipSpec:
    return RelationshipSpec(
        key=key,
        relationship_name=relationship_name,
        label="Link",
        reverse_name="sdt_linked",
        reverse_label="Linked",
        table_name=relationship_name,
        from_entity=entity,
        to_entity=entity,
    )


def test_validate_manifest_accepts_minimal_valid_manifest() -> None:
    valid = TenantManifest(
        reference_lists=(ReferenceListSpec(name="sdt_colors", label="Colors"),),
        entities=(_entity("sdt_thing"),),
        relationships=(_relationship("sdt_link", "sdt_link", "sdt_thing"),),
        permissions=(_grant("sdt_thing"),),
    )
    validate_manifest(valid)  # must not raise


def test_validate_manifest_rejects_unprefixed_entity() -> None:
    bad = TenantManifest(entities=(_entity("person"),), permissions=(_grant("person"),))
    with pytest.raises(ValueError, match="'person' is not sdt_-prefixed"):
        validate_manifest(bad)


def test_validate_manifest_rejects_enum_with_undeclared_list() -> None:
    enum_field = FieldSpec(
        name="status", kind="enum", required=False, reference_list_name="sdt_missing"
    )
    bad = TenantManifest(
        entities=(_entity("sdt_thing", fields=(enum_field,)),),
        permissions=(_grant("sdt_thing"),),
    )
    with pytest.raises(ValueError, match="undeclared reference list 'sdt_missing'"):
        validate_manifest(bad)


def test_validate_manifest_rejects_key_mismatch() -> None:
    bad = TenantManifest(
        entities=(_entity("sdt_thing"),),
        relationships=(_relationship("sdt_a", "sdt_b", "sdt_thing"),),
        permissions=(_grant("sdt_thing"),),
    )
    with pytest.raises(ValueError, match=r"key 'sdt_a' != relationship_name 'sdt_b'"):
        validate_manifest(bad)


def test_validate_manifest_rejects_missing_grant() -> None:
    bad = TenantManifest(entities=(_entity("sdt_thing"),))
    with pytest.raises(ValueError, match="'sdt_thing' has no sviusrs group grant"):
        validate_manifest(bad)


def test_validate_manifest_collects_all_violations_in_one_error() -> None:
    enum_field = FieldSpec(
        name="status", kind="enum", required=False, reference_list_name="sdt_missing"
    )
    bad = TenantManifest(
        entities=(
            _entity("person"),  # bad prefix + missing grant
            _entity("sdt_thing", fields=(enum_field,)),  # undeclared enum list
        ),
        relationships=(_relationship("sdt_a", "sdt_b", "sdt_thing"),),  # key mismatch
        permissions=(_grant("sdt_thing"),),
    )
    with pytest.raises(ValueError) as excinfo:
        validate_manifest(bad)
    message = str(excinfo.value)
    for expected in (
        "entity 'person' is not sdt_-prefixed",
        "undeclared reference list 'sdt_missing'",
        "key 'sdt_a' != relationship_name 'sdt_b'",
        "'person' has no sviusrs group grant",
    ):
        assert expected in message, f"missing violation in collected error: {expected}"

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Golden planner tests for the live-fixture provisioning harness.

Exercises the vendored planner (``tests/live_fixtures/_provision/planner.py``)
plus the harness-owned scoping/normalization layer with synthetic
``TenantManifest`` objects only — no network, no env vars.
"""

from __future__ import annotations

import pytest

from tests.live_fixtures._provision.manifest_io import from_yaml, to_yaml
from tests.live_fixtures._provision.planner import Action, Plan, diff
from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, EntitySpec
from tests.live_fixtures._provision.specs.event import EventItemSpec
from tests.live_fixtures._provision.specs.field import FieldSpec
from tests.live_fixtures._provision.specs.manifest import TenantManifest
from tests.live_fixtures._provision.specs.permission import PermissionSet, PermissionSpec
from tests.live_fixtures._provision.specs.reference_list import (
    ReferenceListItem,
    ReferenceListSpec,
)
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec
from tests.live_fixtures.scoping import (
    align_observed_to_desired,
    assert_namespace_safe,
    normalize_observed,
    scope_to_namespace,
)


def _make_manifest() -> TenantManifest:
    """A small but representative sdt_-namespaced manifest."""
    person = EntitySpec(
        name="sdt_person",
        table_name="sdt_person",
        primary_key_name="sdt_person_id",
        display_field_name="full_name",
        fields=(
            FieldSpec(name="full_name", kind="string", required=True),
            FieldSpec(name="risk_score", kind="number", required=False),
            FieldSpec(
                name="region", kind="enum", required=False, reference_list_name="sdt_regions"
            ),
        ),
        children=(
            ChildEntitySpec(
                name="sdt_address",
                table_name="sdt_address",
                primary_key_name="sdt_address_id",
                display_field_name="street",
                fields=(FieldSpec(name="street", kind="string", required=True),),
            ),
        ),
        events=(EventItemSpec(category="created", point_timestamp="{created_at}"),),
    )
    org = EntitySpec(
        name="sdt_org",
        table_name="sdt_org",
        primary_key_name="sdt_org_id",
        display_field_name="org_name",
        fields=(FieldSpec(name="org_name", kind="string", required=True),),
    )
    return TenantManifest(
        reference_lists=(
            ReferenceListSpec(
                name="sdt_regions",
                label="SDT Regions",
                items=(ReferenceListItem(code="emea", label="EMEA"),),
            ),
        ),
        entities=(person, org),
        relationships=(
            RelationshipSpec(
                key="sdt_person_org",
                relationship_name="sdt_person_org",
                label="Works at",
                reverse_label="Employs",
                table_name="sdt_person_org",
                from_entity="sdt_person",
                to_entity="sdt_org",
            ),
        ),
        permissions=(
            PermissionSpec(
                target_entity_name="sdt_person",
                principal="sviusrs",
                perms=PermissionSet(create=True, read=True, update=True),
            ),
        ),
    )


def _foreign_observed() -> TenantManifest:
    """An observed snapshot containing only NON-sdt_ (shared tenant) objects."""
    return TenantManifest(
        reference_lists=(ReferenceListSpec(name="regions", label="Regions"),),
        entities=(
            EntitySpec(
                name="customer",
                table_name="customer",
                primary_key_name="customer_id",
                display_field_name="name",
                fields=(FieldSpec(name="name", kind="string", required=True),),
            ),
        ),
        relationships=(
            RelationshipSpec(
                key="cust_rel",
                relationship_name="cust_rel",
                label="Related to",
                reverse_label="Related from",
                table_name="cust_rel",
                from_entity="customer",
                to_entity="customer",
            ),
        ),
        permissions=(
            PermissionSpec(
                target_entity_name="customer",
                principal="sviusrs",
                perms=PermissionSet(read=True),
            ),
        ),
    )


def test_diff_against_empty_tenant_creates_everything_in_dependency_order():
    manifest = _make_manifest()
    plan = diff(manifest, TenantManifest())

    assert not plan.is_empty
    assert all(action.op == "create" for action in plan.actions)
    assert [(a.kind, a.target) for a in plan.actions] == [
        ("reference_list", "sdt_regions"),
        ("entity", "sdt_org"),
        ("entity", "sdt_person"),
        ("child_entity", "sdt_address"),
        ("relationship", "sdt_person_org"),
        ("permission", "sdt_person:group:sviusrs"),
    ]
    child = next(a for a in plan.actions if a.kind == "child_entity")
    assert child.parent == "sdt_person"
    assert not plan.has_destructive


def test_diff_against_identical_observed_is_empty():
    manifest = _make_manifest()
    observed = from_yaml(to_yaml(manifest))

    assert observed == manifest  # round-trip is lossless
    plan = diff(manifest, observed)
    assert plan.is_empty
    assert plan.summary() == {}


def test_field_drift_produces_exactly_one_entity_update():
    manifest = _make_manifest()
    observed = from_yaml(to_yaml(manifest))

    drifted_entities = []
    for entity in observed.entities:
        if entity.name == "sdt_person":
            drifted_fields = tuple(
                f.model_copy(update={"indexed_for_search": False}) if f.name == "risk_score" else f
                for f in entity.fields
            )
            entity = entity.model_copy(update={"fields": drifted_fields})
        drifted_entities.append(entity)
    drifted = observed.model_copy(update={"entities": tuple(drifted_entities)})

    plan = diff(manifest, drifted)
    assert len(plan.actions) == 1
    action = plan.actions[0]
    assert action.op == "update"
    assert action.kind == "entity"
    assert action.target == "sdt_person"
    assert "risk_score" in action.detail


def test_scope_to_namespace_stages_no_deletes_for_foreign_objects():
    manifest = _make_manifest()
    foreign = _foreign_observed()

    # Sanity: an unscoped diff WOULD stage deletes for the shared objects.
    unscoped_deletes = [a for a in diff(manifest, foreign).actions if a.op == "delete"]
    assert {a.target for a in unscoped_deletes} == {
        "regions",
        "customer",
        "cust_rel",
        "customer:group:sviusrs",
    }

    scoped = scope_to_namespace(foreign)
    plan = diff(manifest, scoped)
    assert not plan.has_destructive
    assert all(action.op == "create" for action in plan.actions)
    foreign_names = {"regions", "customer", "cust_rel", "customer:group:sviusrs"}
    assert not foreign_names & {action.target for action in plan.actions}
    assert_namespace_safe(plan)  # the scoped plan passes the guard


def test_assert_namespace_safe_raises_on_foreign_target():
    plan = Plan(
        actions=(
            Action(op="create", kind="entity", target="sdt_person"),
            Action(op="delete", kind="entity", target="customer"),
        )
    )
    with pytest.raises(RuntimeError, match="customer"):
        assert_namespace_safe(plan)


def test_assert_namespace_safe_raises_on_foreign_parent():
    plan = Plan(
        actions=(Action(op="create", kind="child_entity", target="sdt_child", parent="customer"),)
    )
    with pytest.raises(RuntimeError, match="customer/sdt_child"):
        assert_namespace_safe(plan)


def test_normalize_observed_rekeys_relationships_and_strips_event_ids():
    manifest = _make_manifest()
    observed = from_yaml(to_yaml(manifest))

    # Simulate discovery read-back quirks: relationships keyed by qualifiedName
    # and server-assigned event ids.
    quirky_relationships = tuple(
        r.model_copy(update={"key": f"tenant.{r.relationship_name}"})
        for r in observed.relationships
    )
    quirky_entities = tuple(
        e.model_copy(
            update={"events": tuple(ev.model_copy(update={"id": "serverhex"}) for ev in e.events)}
        )
        for e in observed.entities
    )
    quirky = observed.model_copy(
        update={"relationships": quirky_relationships, "entities": quirky_entities}
    )

    # Without normalization the quirks show up as diffs.
    assert not diff(manifest, quirky).is_empty

    normalized = normalize_observed(quirky)
    assert all(r.key == r.relationship_name for r in normalized.relationships)
    person = next(e for e in normalized.entities if e.name == "sdt_person")
    assert all(ev.id is None for ev in person.events)
    assert diff(manifest, normalized).is_empty


def test_normalize_observed_drops_direct_child_relationships():
    """A correctly-linked child entity materializes an implicit DIRECT_CHILD
    relationship on the tenant (embedded in the child's `relationshipsTo` at
    create time). The manifest models the linkage as a nested child spec, so
    the standalone relationship record must not diff as an unexpected delete."""
    manifest = _make_manifest()
    observed = from_yaml(to_yaml(manifest))
    direct_child = RelationshipSpec(
        key="sdt_person__sdt_address",
        relationship_name="sdt_address",
        label="sdt_address",
        reverse_label="sdt_person",
        table_name="sdt_address",
        from_entity="sdt_person",
        to_entity="sdt_address",
        relationship_type="DIRECT_CHILD",
    )
    quirky = observed.model_copy(update={"relationships": (*observed.relationships, direct_child)})

    # Without normalization the implicit relationship diffs as a delete.
    assert not diff(manifest, quirky).is_empty

    normalized = normalize_observed(quirky)
    assert [r.relationship_name for r in normalized.relationships] == ["sdt_person_org"]
    assert diff(manifest, normalized).is_empty


def test_align_observed_drops_archived_orphan_reference_lists():
    """The server has no hard delete for reference lists: destroy/gc and
    throwaway-list test cleanup can only archive them, and discovery keeps
    reading the archived record back. An archived list the manifest does not
    declare must not stage a perpetual delete (a non-destructive apply refuses
    it, poisoning every tier-3 session after the first ref-list CRUD test).
    Manifest-declared lists survive even when archived, so an unarchive still
    diffs as an update."""
    manifest = _make_manifest()
    observed = from_yaml(to_yaml(manifest))
    orphan = ReferenceListSpec(
        name="sdt_rl_20260101000000_9a9077_4057cf", label="Throwaway", archived=True
    )
    archived_declared = observed.reference_lists[0].model_copy(update={"archived": True})
    quirky = observed.model_copy(update={"reference_lists": (archived_declared, orphan)})

    # Without alignment the tombstone stages a (refusable) delete.
    assert any(action.op == "delete" for action in diff(manifest, quirky).actions)

    aligned = align_observed_to_desired(manifest, quirky)
    assert [r.name for r in aligned.reference_lists] == ["sdt_regions"]
    plan = diff(manifest, aligned)
    assert all(action.op != "delete" for action in plan.actions)
    # The archived-but-declared list is kept, so it diffs back to the manifest.
    assert any(action.op == "update" and action.target == "sdt_regions" for action in plan.actions)


def test_a_missing_image_category_plans_one_update_per_entity():
    """`live_provision apply` adds image categories to an existing tenant."""
    from tests.live_fixtures.provision import load_manifest

    manifest = load_manifest()
    bare = from_yaml(to_yaml(manifest))
    stripped = []
    for entity in bare.entities:
        children = tuple(c.model_copy(update={"file_categories": ()}) for c in entity.children)
        stripped.append(entity.model_copy(update={"file_categories": (), "children": children}))
    observed = bare.model_copy(update={"entities": tuple(stripped)})

    assert from_yaml(to_yaml(manifest)) == manifest
    plan = diff(manifest, observed)
    assert sorted((a.op, a.kind, a.target) for a in plan.actions) == [
        ("update", "child_entity", "sdt_note"),
        ("update", "entity", "sdt_org"),
        ("update", "entity", "sdt_person"),
    ]

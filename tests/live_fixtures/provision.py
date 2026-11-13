# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Manifest-driven provisioning of the ``sdt_`` fixture namespace.

Wraps the vendored provisioning core (``tests/live_fixtures/_provision``) with
the harness-owned correctness gaps:

- **Full-state diff scoping**: ``planner.diff()`` stages deletes for every
  observed object the manifest omits, so every diff here runs against
  :func:`snapshot_scoped` (namespace-filtered + read-back-normalized) and is
  double-checked with ``assert_namespace_safe``.
- **Events don't round-trip through discovery**: timeline/map event items live
  in the SAND search-type config, not the datahub storedObject that
  ``discovery.snapshot`` reads. :func:`snapshot_scoped` attaches an id-stripped
  ``events.list_events`` read-back per ``sdt_`` entity so a manifest with
  events diffs to empty, and :func:`ensure_events` reconciles via
  ``events.set_events`` after apply (entity create/replace only writes the
  storedObject side).
- **Wire-lossy field kinds**: ``ref`` and ``string`` serialize identically
  (STRING/255), as do ``text``/``object_json``/``list_json`` (STRING/4000), so
  discovery can only read back the canonical representative. Diffs therefore
  run against a kind-canonicalized copy of the desired manifest; the manifest
  (and the FixtureMap built from it) keeps the true kinds.

**Destructive caveat**: the executor implements a relationship *update* as a
drop + recreate of the bridge table (the wire schema has no in-place edit), so
any link data in that relationship is lost. That is acceptable inside the
``sdt_`` namespace — fixture link data is disposable by design.

Reference lists have no hard delete on the server; ``destroy_provision``
archives them instead, and a later re-provision un-archives via update.

Everything here is import-safe offline: only the functions that take a client
touch the network.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from sasvi import SVIClient
from tests.live_fixtures._provision import discovery
from tests.live_fixtures._provision.admin import events as admin_events
from tests.live_fixtures._provision.admin import permissions as admin_perms
from tests.live_fixtures._provision.admin.constants import DEFAULT_ACCESS_GROUP
from tests.live_fixtures._provision.admin.payloads import display_field_problem
from tests.live_fixtures._provision.executor import ApplyResult, apply_plan
from tests.live_fixtures._provision.manifest_io import from_yaml
from tests.live_fixtures._provision.planner import Plan, diff
from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, EntitySpec
from tests.live_fixtures._provision.specs.event import EventItemSpec
from tests.live_fixtures._provision.specs.field import FieldSpec
from tests.live_fixtures._provision.specs.manifest import TenantManifest
from tests.live_fixtures.scoping import (
    SDT_PREFIX,
    align_observed_to_desired,
    assert_namespace_safe,
    normalize_observed,
    scope_to_namespace,
    strip_event_ids,
)

logger = logging.getLogger(__name__)

MANIFEST_PATH: Path = Path(__file__).resolve().parent / "manifest.yaml"

_GRANT_PRINCIPAL = "sviusrs"

# Wire-canonical representatives for kinds the SVI wire format cannot
# distinguish on read-back. The create payloads are byte-identical within each
# group, so diffing (and applying) the canonical kind is lossless on the wire.
_WIRE_CANONICAL_KIND = {"ref": "string", "object_json": "text", "list_json": "text"}


# ──────────────────────────────────────────────────────────────────────────
# Manifest loading + validation (pure: file + CPU, env-free)
# ──────────────────────────────────────────────────────────────────────────


def load_manifest(path: Path = MANIFEST_PATH) -> TenantManifest:
    """Parse and validate the fixture manifest. Pure file + CPU; no env, no I/O
    beyond reading `path`."""
    manifest = from_yaml(path.read_text(encoding="utf-8"))
    validate_manifest(manifest)
    return manifest


def _validate_fields(owner: str, fields: tuple[FieldSpec, ...], lists: set[str]) -> list[str]:
    problems: list[str] = []
    for field in fields:
        if field.kind == "enum":
            if not field.reference_list_name:
                problems.append(f"{owner}.{field.name}: enum field has no reference_list_name")
            elif field.reference_list_name not in lists:
                problems.append(
                    f"{owner}.{field.name}: enum references undeclared reference list "
                    f"{field.reference_list_name!r}"
                )
        # Pydantic already enforces this on construction; re-check cheaply so a
        # hand-built manifest object can't sneak past either.
        if field.masked and not field.authorized_to_reveal_masked:
            problems.append(
                f"{owner}.{field.name}: masked field has empty authorized_to_reveal_masked"
            )
    return problems


def _validate_events(owner: str, events: tuple[EventItemSpec, ...]) -> list[str]:
    return [
        f"{owner}: event item carries a server-assigned id ({event.id!r}); "
        "manifest events must be id-less"
        for event in events
        if event.id
    ]


def validate_manifest(manifest: TenantManifest) -> None:
    """Collect ALL rule violations and raise a single ValueError listing them."""
    problems: list[str] = []
    prefix = SDT_PREFIX

    declared_lists = {r.name for r in manifest.reference_lists}
    entity_names = {e.name for e in manifest.entities}
    child_names = {c.name for e in manifest.entities for c in e.children}
    grantable = entity_names | child_names

    for ref in manifest.reference_lists:
        if not ref.name.startswith(prefix):
            problems.append(f"reference list {ref.name!r} is not {prefix}-prefixed")
        # Live-verified: the server title-cases reference-list labels on write,
        # so any other casing can never converge to an empty plan.
        if ref.label is not None and ref.label != ref.label.title():
            problems.append(
                f"reference list {ref.name!r} label {ref.label!r} is not title-case "
                f"(the server rewrites it to {ref.label.title()!r} and the diff "
                "never converges)"
            )

    for entity in manifest.entities:
        if not entity.name.startswith(prefix):
            problems.append(f"entity {entity.name!r} is not {prefix}-prefixed")
        problems.extend(_validate_fields(entity.name, entity.fields, declared_lists))
        problems.extend(_validate_events(entity.name, entity.events))
        problems.extend(filter(None, [display_field_problem(entity)]))
        for child in entity.children:
            child_id = f"{entity.name}/{child.name}"
            if not child.name.startswith(prefix):
                problems.append(f"child entity {child_id!r} is not {prefix}-prefixed")
            problems.extend(_validate_fields(child_id, child.fields, declared_lists))
            problems.extend(_validate_events(child_id, child.events))
            problems.extend(filter(None, [display_field_problem(child)]))

    for rel in manifest.relationships:
        if not rel.relationship_name.startswith(prefix):
            problems.append(f"relationship {rel.relationship_name!r} is not {prefix}-prefixed")
        if not rel.reverse_name:
            problems.append(f"relationship {rel.relationship_name!r} has no reverse_name")
        elif not rel.reverse_name.startswith(prefix):
            problems.append(
                f"relationship {rel.relationship_name!r} reverse_name "
                f"{rel.reverse_name!r} is not {prefix}-prefixed"
            )
        if rel.key != rel.relationship_name:
            problems.append(
                f"relationship key {rel.key!r} != relationship_name {rel.relationship_name!r}"
            )
        if rel.from_entity not in entity_names:
            problems.append(
                f"relationship {rel.relationship_name!r}: from_entity "
                f"{rel.from_entity!r} is not a declared entity"
            )
        if not rel.dynamic_target:
            if rel.to_entity is None:
                problems.append(f"relationship {rel.relationship_name!r} has no to_entity")
            elif rel.to_entity not in entity_names:
                problems.append(
                    f"relationship {rel.relationship_name!r}: to_entity "
                    f"{rel.to_entity!r} is not a declared entity"
                )

    granted = {
        p.target_entity_name
        for p in manifest.permissions
        if p.principal == _GRANT_PRINCIPAL and p.principal_type == "group"
    }
    for name in sorted(grantable - granted):
        problems.append(f"entity {name!r} has no {_GRANT_PRINCIPAL} group grant")
    for perm in manifest.permissions:
        if perm.target_entity_name not in grantable:
            problems.append(f"permission targets undeclared entity {perm.target_entity_name!r}")

    if problems:
        raise ValueError("Manifest validation failed:\n- " + "\n- ".join(problems))


# ──────────────────────────────────────────────────────────────────────────
# Manifest introspection helpers (pure)
# ──────────────────────────────────────────────────────────────────────────


def entity_ids(manifest: TenantManifest) -> list[str]:
    """Top-level entity names, in manifest order."""
    return [e.name for e in manifest.entities]


def link_ids(manifest: TenantManifest) -> list[str]:
    """Relationship keys (== relationship names), in manifest order."""
    return [r.key for r in manifest.relationships]


def child_ids(manifest: TenantManifest) -> list[str]:
    """Child entity ids as ``parent/child``, in manifest order."""
    return [f"{e.name}/{c.name}" for e in manifest.entities for c in e.children]


def field_matrix_ids(manifest: TenantManifest, entity_name: str) -> list[str]:
    """``sdt_person.risk_score``-style ids, one per business field of `entity_name`.

    `entity_name` may be a top-level entity, a child name, or a
    ``parent/child`` composite.
    """
    for entity in manifest.entities:
        if entity.name == entity_name:
            return [f"{entity.name}.{f.name}" for f in entity.fields]
        for child in entity.children:
            if entity_name in (child.name, f"{entity.name}/{child.name}"):
                return [f"{child.name}.{f.name}" for f in child.fields]
    raise ValueError(f"Entity {entity_name!r} is not declared in the manifest")


# ──────────────────────────────────────────────────────────────────────────
# Wire-canonical desired state
# ──────────────────────────────────────────────────────────────────────────


def _canonical_field(field: FieldSpec) -> FieldSpec:
    kind = _WIRE_CANONICAL_KIND.get(field.kind)
    return field.model_copy(update={"kind": kind}) if kind else field


def _canonical_child(child: ChildEntitySpec) -> ChildEntitySpec:
    return child.model_copy(update={"fields": tuple(_canonical_field(f) for f in child.fields)})


def _canonical_entity(entity: EntitySpec) -> EntitySpec:
    return entity.model_copy(
        update={
            "fields": tuple(_canonical_field(f) for f in entity.fields),
            "children": tuple(_canonical_child(c) for c in entity.children),
        }
    )


def _canonical_desired(manifest: TenantManifest) -> TenantManifest:
    """Map field kinds to their wire-canonical representative before diffing,
    so a provisioned tenant (which can only read back the representative)
    round-trips to an empty plan. Create payloads are identical within each
    canonical group, so applying the canonical kind changes nothing on-wire."""
    return manifest.model_copy(
        update={"entities": tuple(_canonical_entity(e) for e in manifest.entities)}
    )


# ──────────────────────────────────────────────────────────────────────────
# Snapshot / plan / apply / verify / destroy (network)
# ──────────────────────────────────────────────────────────────────────────


def _read_events(client: SVIClient, sand_type_name: str) -> tuple[EventItemSpec, ...] | None:
    """Id-stripped event read-back for one SAND search type.

    Returns ``None`` when the type config is missing or forbidden (403/404).
    That used to read as "no events", so an entity whose search type
    was never created verified whenever the manifest declared no events. The
    caller now records it as unverifiable. Any other failure raises.
    """
    try:
        return strip_event_ids(tuple(admin_events.list_events(client, sand_type_name)))
    except RuntimeError as exc:
        cause = exc.__cause__
        status = getattr(getattr(cause, "response", None), "status_code", None)
        if status not in (403, 404):
            raise
        logger.warning("SAND type %s is unreadable (HTTP %s)", sand_type_name, status)
        return None


@dataclass(frozen=True)
class _Observed:
    """A scoped snapshot plus the evidence alignment and verify need."""

    manifest: TenantManifest
    #: Unordered entity-name pairs joined by a DIRECT_CHILD relationship.
    direct_children: frozenset[frozenset[str]]
    #: Entity and child names whose SAND search type could not be read.
    unreadable_events: frozenset[str]


def _observe(client: SVIClient) -> _Observed:
    raw = discovery.snapshot(client)
    direct_children = frozenset(
        frozenset((r.from_entity, r.to_entity))
        for r in raw.relationships
        if r.relationship_type == "DIRECT_CHILD" and r.to_entity
    )
    scoped = normalize_observed(scope_to_namespace(raw))
    unreadable: set[str] = set()

    def events_of(name: str) -> tuple[EventItemSpec, ...]:
        events = _read_events(client, name)
        if events is None:
            unreadable.add(name)
            return ()
        return events

    entities: list[EntitySpec] = []
    for entity in scoped.entities:
        events = events_of(entity.table_name)
        children = tuple(
            child.model_copy(update={"events": events_of(child.table_name)})
            for child in entity.children
        )
        entities.append(entity.model_copy(update={"events": events, "children": children}))
    return _Observed(
        manifest=scoped.model_copy(update={"entities": tuple(entities)}),
        direct_children=direct_children,
        unreadable_events=frozenset(unreadable),
    )


def snapshot_scoped(client: SVIClient) -> TenantManifest:
    """Namespace-scoped, read-back-normalized tenant snapshot.

    ``discovery.snapshot`` -> :func:`scope_to_namespace` ->
    :func:`normalize_observed`, then the SAND event read-back (id-stripped) is
    attached per ``sdt_`` entity and child — events live outside the
    storedObject discovery reads, so without this a manifest with events would
    never diff to empty.
    """
    return _observe(client).manifest


def plan_provision(client: SVIClient, manifest: TenantManifest) -> Plan:
    """Diff the (wire-canonicalized) manifest against the scoped snapshot.

    The observed side is additionally aligned to declared intent
    (:func:`~tests.live_fixtures.scoping.align_observed_to_desired`), which
    resolves the read-back quirks only the manifest can disambiguate:
    ``user_ref`` reading back as STRING (it cannot be desired-canonicalized —
    its create payload is genuinely USER_GROUP) and child types that some VI
    builds report as top-level entities (``parentName`` missing from listAll).
    """
    return _plan(client, manifest)[0]


def _plan(client: SVIClient, manifest: TenantManifest) -> tuple[Plan, _Observed]:
    desired = _canonical_desired(manifest)
    seen = _observe(client)
    observed = align_observed_to_desired(
        desired, seen.manifest, direct_children=seen.direct_children
    )
    plan = diff(desired, observed)
    assert_namespace_safe(plan)
    return plan, seen


def _entity_specs(manifest: TenantManifest) -> list[EntitySpec | ChildEntitySpec]:
    out: list[EntitySpec | ChildEntitySpec] = []
    for entity in manifest.entities:
        out.append(entity)
        out.extend(entity.children)
    return out


def ensure_events(client: SVIClient, manifest: TenantManifest) -> list[str]:
    """Reconcile SAND event items for every manifest entity/child.

    Entity create/replace only writes the datahub storedObject (plus the
    initial search type on create); this pass compares the id-stripped SAND
    read-back with the manifest and calls ``set_events`` where they differ.
    Returns the names of entities whose events were (re)written.
    """
    touched: list[str] = []
    for spec in _entity_specs(manifest):
        desired = tuple(spec.events)
        observed = _read_events(client, spec.table_name)
        if observed is None:
            raise RuntimeError(
                f"Cannot reconcile events for {spec.name}: its SAND search type "
                f"{spec.table_name} is missing or unreadable"
            )
        if desired != observed:
            admin_events.set_events(client, spec.table_name, list(desired))
            touched.append(spec.name)
    return touched


def ensure_enrichment_access(client: SVIClient, manifest: TenantManifest) -> list[str]:
    """Let the default access group download attachments on every manifest entity/child.

    Entity create writes only the record access rules. Viya Stable 2026.10 also
    needs an enrichment rule granting ``DOWNLOAD_ATTACHMENT``, or every attachment
    download answers 403 (see ``admin_perms.enrichment_rules``). Returns the names
    of entity types whose enrichment rules were (re)written.
    """
    return [
        spec.name
        for spec in _entity_specs(manifest)
        if admin_perms.ensure_enrichment_download(client, entity_name=spec.name)
    ]


def apply_provision(
    client: SVIClient,
    manifest: TenantManifest,
    *,
    dry_run: bool = False,
    allow_destructive: bool = False,
) -> ApplyResult:
    """Plan, apply, then reconcile events (skipped on dry-run or failed apply)."""
    if not dry_run:
        admin_perms.ensure_caller_in_access_group(client)
    plan = plan_provision(client, manifest)
    result = apply_plan(client, plan, dry_run=dry_run, allow_destructive=allow_destructive)
    if not dry_run and result.ok:
        ensure_events(client, manifest)
        ensure_enrichment_access(client, manifest)
    return result


@dataclass(frozen=True)
class VerifyResult:
    """Read-only verification outcome.

    `objects` maps ``kind:identifier`` (e.g. ``"entity:sdt_person"``,
    ``"child_entity:sdt_person/sdt_note"``) to ``"verified"`` / ``"missing"``
    / ``"drifted"`` for every manifest object. `ok` is True iff the residual
    plan is empty (orphan deletes count as drift — clean them via gc/destroy).
    """

    ok: bool
    residual: Plan
    objects: dict[str, str]


def _object_key(kind: str, target: str, parent: str | None) -> str:
    if kind == "child_entity" and parent:
        return f"{kind}:{parent}/{target}"
    return f"{kind}:{target}"


def _manifest_object_keys(manifest: TenantManifest) -> list[str]:
    keys = [f"reference_list:{r.name}" for r in manifest.reference_lists]
    for entity in manifest.entities:
        keys.append(f"entity:{entity.name}")
        keys.extend(f"child_entity:{entity.name}/{c.name}" for c in entity.children)
    keys.extend(f"relationship:{r.key}" for r in manifest.relationships)
    keys.extend(
        f"permission:{p.target_entity_name}:{p.principal_type}:{p.principal}"
        for p in manifest.permissions
    )
    return keys


def verify_provision(client: SVIClient, manifest: TenantManifest) -> VerifyResult:
    """Diff-only verification: no mutation, ever.

    An entity or child whose search type could not be read is reported
    ``drifted`` and fails the verify, whatever its events.
    """
    residual, seen = _plan(client, manifest)
    status_by_key: dict[str, str] = {}
    for action in residual.actions:
        key = _object_key(action.kind, action.target, action.parent)
        status_by_key[key] = "missing" if action.op == "create" else "drifted"
    for entity in manifest.entities:
        if entity.table_name in seen.unreadable_events:
            status_by_key.setdefault(f"entity:{entity.name}", "drifted")
        for child in entity.children:
            if child.table_name in seen.unreadable_events:
                status_by_key.setdefault(f"child_entity:{entity.name}/{child.name}", "drifted")
    if residual.is_empty:
        # An entity type without the download grant passes every other check
        # and then fails each attachment download with 403.
        for entity in manifest.entities:
            owners = [(f"entity:{entity.name}", entity.name)] + [
                (f"child_entity:{entity.name}/{c.name}", c.name) for c in entity.children
            ]
            for key, name in owners:
                rules = admin_perms.enrichment_rules(client, entity_name=name)
                if not admin_perms.grants_download(rules, group=DEFAULT_ACCESS_GROUP):
                    status_by_key.setdefault(key, "drifted")
    objects = {key: status_by_key.get(key, "verified") for key in _manifest_object_keys(manifest)}
    unverified = {"drifted", "missing"} & set(objects.values())
    ok = residual.is_empty and not unverified
    return VerifyResult(ok=ok, residual=residual, objects=objects)


def _restrict_to_manifest(observed: TenantManifest, manifest: TenantManifest) -> TenantManifest:
    """Keep only observed objects the manifest declares (destroy without
    orphan sweep)."""
    list_names = {r.name for r in manifest.reference_lists}
    entity_names = {e.name for e in manifest.entities}
    child_names = {c.name for e in manifest.entities for c in e.children}
    rel_keys = {r.key for r in manifest.relationships}
    perm_keys = {
        (p.target_entity_name, p.principal_type, p.principal) for p in manifest.permissions
    }

    entities: list[EntitySpec] = []
    for entity in observed.entities:
        if entity.name not in entity_names:
            continue
        kept = tuple(c for c in entity.children if c.name in child_names)
        if kept != entity.children:
            entity = entity.model_copy(update={"children": kept})
        entities.append(entity)
    return TenantManifest(
        version=observed.version,
        reference_lists=tuple(r for r in observed.reference_lists if r.name in list_names),
        entities=tuple(entities),
        relationships=tuple(r for r in observed.relationships if r.key in rel_keys),
        permissions=tuple(
            p
            for p in observed.permissions
            if (p.target_entity_name, p.principal_type, p.principal) in perm_keys
        ),
    )


def destroy_provision(
    client: SVIClient,
    manifest: TenantManifest,
    *,
    include_orphans: bool = True,
) -> ApplyResult:
    """Tear down the ``sdt_`` namespace: diff an empty desired state against
    the scoped snapshot and apply with destruction allowed.

    Reference lists are ARCHIVED (the server has no hard delete for them); a
    later re-provision un-archives via update. With `include_orphans` (the
    default) every ``sdt_`` object goes, manifest-declared or not; otherwise
    only objects the manifest declares are removed.
    """
    observed = snapshot_scoped(client)
    if not include_orphans:
        observed = _restrict_to_manifest(observed, manifest)
    plan = diff(TenantManifest(), observed)
    assert_namespace_safe(plan)
    return apply_plan(client, plan, allow_destructive=True)


__all__ = [
    "MANIFEST_PATH",
    "VerifyResult",
    "apply_provision",
    "child_ids",
    "destroy_provision",
    "ensure_enrichment_access",
    "ensure_events",
    "entity_ids",
    "field_matrix_ids",
    "link_ids",
    "load_manifest",
    "plan_provision",
    "snapshot_scoped",
    "validate_manifest",
    "verify_provision",
]

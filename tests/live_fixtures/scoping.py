# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Namespace scoping and read-back normalization for the live fixture harness.

The vendored ``planner.diff()`` is **full-state**: it stages a delete for every
observed object that the desired manifest does not mention. Diffing our
``sdt_``-namespaced fixture manifest against a raw tenant snapshot would
therefore stage deletes for every real object on the tenant. The harness owns
that gap here:

- :func:`scope_to_namespace` keeps only ``sdt_``-prefixed objects in an
  observed snapshot, so the diff is confined to the fixture namespace.
- :func:`normalize_observed` quarantines the known read-back quirks of the
  vendored discovery layer so a provisioned tenant round-trips to an empty
  plan (see the function docstring for the exact quirks).
- :func:`assert_namespace_safe` is defense in depth *after* the diff: it
  raises if any planned action targets an object outside the namespace, so a
  scoping bug can never reach the executor.
"""

from __future__ import annotations

from tests.live_fixtures._provision.planner import Plan
from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, EntitySpec
from tests.live_fixtures._provision.specs.event import EventItemSpec
from tests.live_fixtures._provision.specs.field import FieldSpec, _titleize
from tests.live_fixtures._provision.specs.manifest import TenantManifest

SDT_PREFIX = "sdt_"


def scope_to_namespace(observed: TenantManifest, prefix: str = SDT_PREFIX) -> TenantManifest:
    """Drop every observed object whose name is outside the fixture namespace.

    Filters reference lists and entities by ``name``, children by ``name``
    (namespace ownership is purely name-based), relationships by
    ``relationship_name``, and permissions by ``target_entity_name``. Must run
    on the observed snapshot *before* ``planner.diff`` — otherwise the
    full-state diff stages deletes for every real object on the tenant.
    """
    entities: list[EntitySpec] = []
    for entity in observed.entities:
        if not entity.name.startswith(prefix):
            continue
        kept_children = tuple(c for c in entity.children if c.name.startswith(prefix))
        if kept_children != entity.children:
            entity = entity.model_copy(update={"children": kept_children})
        entities.append(entity)
    return TenantManifest(
        version=observed.version,
        reference_lists=tuple(r for r in observed.reference_lists if r.name.startswith(prefix)),
        entities=tuple(entities),
        relationships=tuple(
            r for r in observed.relationships if r.relationship_name.startswith(prefix)
        ),
        permissions=tuple(
            p for p in observed.permissions if p.target_entity_name.startswith(prefix)
        ),
    )


def _strip_default_field_labels(fields: tuple[FieldSpec, ...]) -> tuple[FieldSpec, ...]:
    """Read-back quirk: the payload builder writes ``resolved_label`` (the
    titleized name) for fields the manifest left unlabeled, and discovery reads
    it back verbatim. Strip labels equal to the titleized default so an
    unlabeled manifest field round-trips to an empty diff. (Corollary: never
    set an explicit manifest label equal to the titleized default.)"""
    return tuple(
        f.model_copy(update={"label": None})
        if f.label is not None and f.label == _titleize(f.name)
        else f
        for f in fields
    )


def strip_event_ids(events: tuple[EventItemSpec, ...]) -> tuple[EventItemSpec, ...]:
    """Drop server-assigned event ids so read-back events compare equal to the
    manifest's (which never carries ids)."""
    return tuple(e.model_copy(update={"id": None}) if e.id else e for e in events)


def _strip_default_visual(entity: EntitySpec | ChildEntitySpec) -> EntitySpec | ChildEntitySpec:
    """Read-back quirk: the server auto-assigns a default icon on create (seen
    live: ``EntityObject_dkBlue``), so an entity the manifest declared with no
    visual reads back as an icon-only visual and would diff as a perpetual
    update. Strip visuals whose only set attribute is ``icon_name``.
    (Corollary: the manifest must not declare an icon-only visual — set at
    least one other attribute if you ever need a specific icon.)"""
    visual = entity.visual
    if visual is None:
        return entity
    attrs = visual.model_dump()
    icon_only = attrs.pop("icon_name", None) is not None and all(v is None for v in attrs.values())
    if icon_only:
        return entity.model_copy(update={"visual": None})
    return entity


def _normalize_child(child: ChildEntitySpec) -> ChildEntitySpec:
    child = child.model_copy(
        update={
            "fields": _strip_default_field_labels(child.fields),
            "events": strip_event_ids(child.events),
        }
    )
    return _strip_default_visual(child)  # type: ignore[return-value]


def _normalize_entity(entity: EntitySpec) -> EntitySpec:
    entity = entity.model_copy(
        update={
            "fields": _strip_default_field_labels(entity.fields),
            "events": strip_event_ids(entity.events),
            "children": tuple(_normalize_child(c) for c in entity.children),
        }
    )
    return _strip_default_visual(entity)  # type: ignore[return-value]


def normalize_observed(observed: TenantManifest) -> TenantManifest:
    """Quarantine discovery's read-back quirks so round-trips diff to empty.

    - Relationships are re-keyed so ``key == relationship_name`` (discovery
      keys them by ``qualifiedName``, which the manifest never knows).
    - DIRECT_CHILD relationships are dropped: a correctly-linked child entity
      materializes one implicitly (it is embedded in the child's
      ``relationshipsTo`` at create time), and the manifest models that
      linkage as a nested child spec — the standalone relationship record is
      read-back noise that would otherwise diff as an unexpected delete.
    - Server-assigned event ids are stripped (events are id-less in the
      manifest; ``set_events`` stamps ids on write).
    - Field labels equal to the titleized default are stripped back to None
      (the payload builder materializes them on create).
    """
    return observed.model_copy(
        update={
            "entities": tuple(_normalize_entity(e) for e in observed.entities),
            "relationships": tuple(
                r
                if r.key == r.relationship_name
                else r.model_copy(update={"key": r.relationship_name})
                for r in observed.relationships
                if r.relationship_type != "DIRECT_CHILD"
            ),
        }
    )


# Field kinds whose wire dataType is indistinguishable from a plainer kind on
# read-back (all live-verified): `ref` and `user_ref` come back as STRING(255)
# -> "string"; `object_json` and `list_json` come back as STRING(4000) ->
# "text". Discovery therefore can never recover them, and only the desired
# manifest knows the intent.
_LOSSY_KIND_IMAGE: dict[str, str] = {
    "ref": "string",
    "user_ref": "string",
    "object_json": "text",
    "list_json": "text",
}


def _align_fields(
    desired_fields: tuple[FieldSpec, ...], observed_fields: tuple[FieldSpec, ...]
) -> tuple[FieldSpec, ...]:
    desired_kind = {f.name: f.kind for f in desired_fields}
    aligned: list[FieldSpec] = []
    for field in observed_fields:
        want = desired_kind.get(field.name)
        if want is not None and want != field.kind and _LOSSY_KIND_IMAGE.get(want) == field.kind:
            field = field.model_copy(update={"kind": want})
        aligned.append(field)
    return tuple(aligned)


def _to_child_spec(entity: EntitySpec) -> ChildEntitySpec:
    data = entity.model_dump()
    data.pop("children", None)
    return ChildEntitySpec.model_validate(data)


def align_observed_to_desired(
    desired: TenantManifest,
    observed: TenantManifest,
    *,
    direct_children: frozenset[frozenset[str]] = frozenset(),
) -> TenantManifest:
    """Desired-aware read-back canonicalization (both live-verified quirks):

    - **Lossy field kinds**: rewrite an observed field's kind to the desired
      kind when the desired kind's wire image equals what discovery read back
      (see ``_LOSSY_KIND_IMAGE``). Anything else still diffs normally.
    - **Child re-nesting**: some VI builds omit ``parentName`` from the
      storedObject listAll summaries, so discovery reports DIRECT_CHILD types
      as top-level entities. Re-nest an observed top-level entity under its
      parent when the desired manifest declares it as that parent's child AND
      the tenant has a DIRECT_CHILD relationship between the two types
      (``direct_children``, unordered name pairs from discovery). The
      re-nest used to copy the manifest's intent into the observed state, so a
      child that had lost its parent linkage still verified.
    - **Archived reference-list tombstones**: the server has no hard delete
      for reference lists — destroy/gc (and throwaway-list test cleanup) can
      only *archive* them, yet discovery keeps reading the archived record
      back. An archived list the manifest does not declare is a tombstone,
      not live config; keeping it would stage a perpetual delete that a
      non-destructive apply refuses, poisoning every tier-3 session after
      the first ref-list CRUD test. Manifest-declared lists are kept even
      when archived so an unarchive still diffs as an update.

    Runs between :func:`snapshot_scoped` and ``planner.diff``; it only ever
    *reinterprets* observed state toward declared intent — it never invents
    objects, so genuinely missing/drifted objects still produce plan actions.
    """
    desired_list_names = {r.name for r in desired.reference_lists}
    reference_lists = tuple(
        r for r in observed.reference_lists if not (r.archived and r.name not in desired_list_names)
    )
    desired_entities = {e.name: e for e in desired.entities}
    child_to_parent: dict[str, str] = {
        child.name: entity.name for entity in desired.entities for child in entity.children
    }

    top_level: dict[str, EntitySpec] = {e.name: e for e in observed.entities}
    renested: dict[str, list[ChildEntitySpec]] = {}
    for child_name, parent_name in child_to_parent.items():
        candidate = top_level.get(child_name)
        parent = top_level.get(parent_name)
        if candidate is None or parent is None:
            continue
        if any(c.name == child_name for c in parent.children):
            continue  # already nested — nothing to do
        if frozenset((parent_name, child_name)) not in direct_children:
            continue  # no linkage on the tenant: leave it top-level, so it drifts
        renested.setdefault(parent_name, []).append(_to_child_spec(candidate))
        del top_level[child_name]

    entities: list[EntitySpec] = []
    for name, entity in top_level.items():
        moved = renested.get(name)
        if moved:
            entity = entity.model_copy(update={"children": entity.children + tuple(moved)})
        want = desired_entities.get(name)
        if want is not None:
            want_children = {c.name: c for c in want.children}
            entity = entity.model_copy(
                update={
                    "fields": _align_fields(want.fields, entity.fields),
                    "children": tuple(
                        c.model_copy(
                            update={"fields": _align_fields(want_children[c.name].fields, c.fields)}
                        )
                        if c.name in want_children
                        else c
                        for c in entity.children
                    ),
                }
            )
        entities.append(entity)
    return observed.model_copy(
        update={"entities": tuple(entities), "reference_lists": reference_lists}
    )


def assert_namespace_safe(plan: Plan, prefix: str = SDT_PREFIX) -> None:
    """Raise RuntimeError if any planned action touches a non-namespaced object.

    Defense in depth after :func:`scope_to_namespace`: every action's target
    (and parent, for child entities) must carry the namespace prefix.
    Permission targets are ``<entity>:<type>:<principal>`` composites, so the
    prefix check on the leading entity name still applies.
    """
    offenders = [
        action
        for action in plan.actions
        if not action.target.startswith(prefix)
        or (action.parent is not None and not action.parent.startswith(prefix))
    ]
    if offenders:
        listing = "; ".join(
            f"{a.op} {a.kind}:{f'{a.parent}/' if a.parent else ''}{a.target}" for a in offenders
        )
        raise RuntimeError(
            f"Plan contains {len(offenders)} action(s) outside the {prefix!r} "
            f"namespace — refusing to touch shared tenant config: {listing}"
        )


__all__ = [
    "SDT_PREFIX",
    "align_observed_to_desired",
    "assert_namespace_safe",
    "normalize_observed",
    "scope_to_namespace",
    "strip_event_ids",
]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Diff a desired `TenantManifest` against an observed one and produce an
ordered `Plan` of CREATE/UPDATE/DELETE actions.

Ordering rules:
- CREATE / UPDATE: dependencies first.
  reference_lists -> entities -> child_entities -> relationships -> permissions
- DELETE: reverse (dependents first).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, EntitySpec
from tests.live_fixtures._provision.specs.manifest import TenantManifest
from tests.live_fixtures._provision.specs.permission import PermissionSpec
from tests.live_fixtures._provision.specs.reference_list import ReferenceListSpec
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec

ActionKind = Literal[
    "reference_list",
    "entity",
    "child_entity",
    "relationship",
    "permission",
]
ActionOp = Literal["create", "update", "delete"]


class Action(BaseModel):
    """One mutation in a plan."""

    model_config = ConfigDict(extra="forbid")

    op: ActionOp
    kind: ActionKind
    target: str
    """Stable identifier of the affected resource (name/key/composite)."""
    parent: str | None = None
    """For child_entity actions: the parent entity name."""
    desired: dict | None = None
    """JSON-able dump of the desired spec (for create/update)."""
    observed: dict | None = None
    """JSON-able dump of the observed spec (for update/delete)."""
    detail: str = ""

    def is_destructive(self) -> bool:
        return self.op == "delete"


class Plan(BaseModel):
    """An ordered list of mutations. Diff result; no side effects."""

    model_config = ConfigDict(extra="forbid")

    actions: tuple[Action, ...] = Field(default_factory=tuple)

    @property
    def is_empty(self) -> bool:
        return not self.actions

    @property
    def has_destructive(self) -> bool:
        return any(a.is_destructive() for a in self.actions)

    def summary(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for action in self.actions:
            counts[f"{action.op}_{action.kind}"] = counts.get(f"{action.op}_{action.kind}", 0) + 1
        return counts

    def pretty(self) -> str:
        if self.is_empty:
            return "(no changes)"
        glyph = {"create": "+", "update": "~", "delete": "-"}
        lines = []
        for action in self.actions:
            label = f"{action.kind}:{action.target}"
            if action.parent:
                label = f"{action.kind}:{action.parent}/{action.target}"
            line = f"  {glyph[action.op]} {action.op:6s} {label}"
            if action.detail:
                line = f"{line}    ({action.detail})"
            lines.append(line)
        return "\n".join(lines)


# ──────────────────────────────────────────────────────────────────────────
# Diffing
# ──────────────────────────────────────────────────────────────────────────


def _index_by_name(items: tuple) -> dict[str, object]:
    return {item.name: item for item in items}


def _inherit_solution(desired, observed):
    """Solution semantics for updates: a manifest that omits `solution` on an
    existing object means "keep its current solution" — without this, every
    agent-written partial manifest would silently stage moves into the default
    solution for objects living in custom solutions."""
    if getattr(desired, "solution", None) is None and getattr(observed, "solution", None):
        return desired.model_copy(update={"solution": observed.solution})
    return desired


def _index_by_key(items: tuple[RelationshipSpec, ...]) -> dict[str, RelationshipSpec]:
    return {item.key: item for item in items}


def _index_permissions(
    items: tuple[PermissionSpec, ...],
) -> dict[tuple[str, str, str], PermissionSpec]:
    return {(p.target_entity_name, p.principal_type, p.principal): p for p in items}


def _diff_reference_lists(
    desired: tuple[ReferenceListSpec, ...],
    observed: tuple[ReferenceListSpec, ...],
) -> list[Action]:
    out: list[Action] = []
    d = _index_by_name(desired)
    o = _index_by_name(observed)
    for name in sorted(d):
        if name not in o:
            out.append(
                Action(
                    op="create",
                    kind="reference_list",
                    target=name,
                    desired=d[name].model_dump(mode="json"),  # type: ignore[union-attr]
                )
            )
        else:
            desired_item = _inherit_solution(d[name], o[name])
            if desired_item != o[name]:
                out.append(
                    Action(
                        op="update",
                        kind="reference_list",
                        target=name,
                        desired=desired_item.model_dump(mode="json"),  # type: ignore[union-attr]
                        observed=o[name].model_dump(mode="json"),  # type: ignore[union-attr]
                    )
                )
    return out


def _diff_reference_list_deletes(
    desired: tuple[ReferenceListSpec, ...],
    observed: tuple[ReferenceListSpec, ...],
) -> list[Action]:
    d_names = {x.name for x in desired}
    return [
        Action(
            op="delete",
            kind="reference_list",
            target=ref.name,
            observed=ref.model_dump(mode="json"),
        )
        for ref in observed
        if ref.name not in d_names
    ]


def _diff_entities(
    desired: tuple[EntitySpec, ...],
    observed: tuple[EntitySpec, ...],
) -> tuple[list[Action], list[Action], list[Action], list[Action]]:
    """Returns (entity_create_updates, child_create_updates, child_deletes, entity_deletes)."""
    d = _index_by_name(desired)
    o = _index_by_name(observed)

    entity_create_updates: list[Action] = []
    child_create_updates: list[Action] = []
    child_deletes: list[Action] = []
    entity_deletes: list[Action] = []

    for name in sorted(d):
        desired_entity = d[name]
        if name not in o:
            entity_create_updates.append(
                Action(
                    op="create",
                    kind="entity",
                    target=name,
                    desired=_entity_without_children(desired_entity),  # type: ignore[arg-type]
                )
            )
            for child in desired_entity.children:  # type: ignore[union-attr]
                child_create_updates.append(
                    Action(
                        op="create",
                        kind="child_entity",
                        target=child.name,
                        parent=name,
                        desired=child.model_dump(mode="json"),
                    )
                )
            continue

        observed_entity = o[name]
        desired_entity = _inherit_solution(desired_entity, observed_entity)
        if _entity_without_children(desired_entity) != _entity_without_children(observed_entity):  # type: ignore[arg-type]
            entity_create_updates.append(
                Action(
                    op="update",
                    kind="entity",
                    target=name,
                    desired=_entity_without_children(desired_entity),  # type: ignore[arg-type]
                    observed=_entity_without_children(observed_entity),  # type: ignore[arg-type]
                    detail=_field_diff_detail(desired_entity, observed_entity),  # type: ignore[arg-type]
                )
            )

        # Diff children for this entity.
        cd = {c.name: c for c in desired_entity.children}  # type: ignore[union-attr]
        co = {c.name: c for c in observed_entity.children}  # type: ignore[union-attr]
        for child_name in sorted(cd):
            if child_name not in co:
                child_create_updates.append(
                    Action(
                        op="create",
                        kind="child_entity",
                        target=child_name,
                        parent=name,
                        desired=cd[child_name].model_dump(mode="json"),
                    )
                )
            else:
                desired_child = _inherit_solution(cd[child_name], co[child_name])
                if desired_child != co[child_name]:
                    child_create_updates.append(
                        Action(
                            op="update",
                            kind="child_entity",
                            target=child_name,
                            parent=name,
                            desired=desired_child.model_dump(mode="json"),
                            observed=co[child_name].model_dump(mode="json"),
                        )
                    )
        for child_name in sorted(co):
            if child_name not in cd:
                child_deletes.append(
                    Action(
                        op="delete",
                        kind="child_entity",
                        target=child_name,
                        parent=name,
                        observed=co[child_name].model_dump(mode="json"),
                    )
                )

    # Entities in observed but not desired -> delete (with all their children first).
    for name in sorted(o):
        if name not in d:
            observed_entity = o[name]
            for child in observed_entity.children:  # type: ignore[union-attr]
                child_deletes.append(
                    Action(
                        op="delete",
                        kind="child_entity",
                        target=child.name,
                        parent=name,
                        observed=child.model_dump(mode="json"),
                    )
                )
            entity_deletes.append(
                Action(
                    op="delete",
                    kind="entity",
                    target=name,
                    observed=_entity_without_children(observed_entity),  # type: ignore[arg-type]
                )
            )

    return entity_create_updates, child_create_updates, child_deletes, entity_deletes


def _entity_without_children(spec: EntitySpec | ChildEntitySpec) -> dict:
    """Dump an entity skipping nested children (compared separately)."""
    dump = spec.model_dump(mode="json")
    dump.pop("children", None)
    return dump


def _field_diff_detail(desired: EntitySpec, observed: EntitySpec) -> str:
    desired_fields = {f.name for f in desired.fields}
    observed_fields = {f.name for f in observed.fields}
    added = desired_fields - observed_fields
    removed = observed_fields - desired_fields
    common = desired_fields & observed_fields
    desired_by_name = {f.name: f for f in desired.fields}
    observed_by_name = {f.name: f for f in observed.fields}
    changed = {n for n in common if desired_by_name[n] != observed_by_name[n]}
    parts = []
    if added:
        parts.append(f"+fields={sorted(added)}")
    if removed:
        parts.append(f"-fields={sorted(removed)}")
    if changed:
        parts.append(f"~fields={sorted(changed)}")
    return ", ".join(parts)


def _diff_relationships(
    desired: tuple[RelationshipSpec, ...],
    observed: tuple[RelationshipSpec, ...],
) -> tuple[list[Action], list[Action]]:
    d = _index_by_key(desired)
    o = _index_by_key(observed)
    creates_updates: list[Action] = []
    deletes: list[Action] = []
    for key in sorted(d):
        if key not in o:
            creates_updates.append(
                Action(
                    op="create",
                    kind="relationship",
                    target=key,
                    desired=d[key].model_dump(mode="json"),
                )
            )
        else:
            desired_rel = _inherit_solution(d[key], o[key])
            if desired_rel != o[key]:
                creates_updates.append(
                    Action(
                        op="update",
                        kind="relationship",
                        target=key,
                        desired=desired_rel.model_dump(mode="json"),
                        observed=o[key].model_dump(mode="json"),
                    )
                )
    for key in sorted(o):
        if key not in d:
            deletes.append(
                Action(
                    op="delete",
                    kind="relationship",
                    target=key,
                    observed=o[key].model_dump(mode="json"),
                )
            )
    return creates_updates, deletes


def _diff_permissions(
    desired: tuple[PermissionSpec, ...],
    observed: tuple[PermissionSpec, ...],
) -> tuple[list[Action], list[Action]]:
    d = _index_permissions(desired)
    o = _index_permissions(observed)
    creates_updates: list[Action] = []
    deletes: list[Action] = []
    for key in sorted(d):
        target_str = f"{key[0]}:{key[1]}:{key[2]}"
        if key not in o:
            creates_updates.append(
                Action(
                    op="create",
                    kind="permission",
                    target=target_str,
                    desired=d[key].model_dump(mode="json"),
                )
            )
        elif d[key] != o[key]:
            creates_updates.append(
                Action(
                    op="update",
                    kind="permission",
                    target=target_str,
                    desired=d[key].model_dump(mode="json"),
                    observed=o[key].model_dump(mode="json"),
                )
            )
    for key in sorted(o):
        if key not in d:
            target_str = f"{key[0]}:{key[1]}:{key[2]}"
            deletes.append(
                Action(
                    op="delete",
                    kind="permission",
                    target=target_str,
                    observed=o[key].model_dump(mode="json"),
                )
            )
    return creates_updates, deletes


def diff(desired: TenantManifest, observed: TenantManifest) -> Plan:
    """Build an ordered Plan to transform `observed` into `desired`."""
    ref_actions = _diff_reference_lists(desired.reference_lists, observed.reference_lists)
    ref_deletes = _diff_reference_list_deletes(desired.reference_lists, observed.reference_lists)

    ent_actions, child_actions, child_deletes, ent_deletes = _diff_entities(
        desired.entities, observed.entities
    )
    rel_actions, rel_deletes = _diff_relationships(desired.relationships, observed.relationships)
    perm_actions, perm_deletes = _diff_permissions(desired.permissions, observed.permissions)

    # Dependency order: create/update bottom-up, delete top-down.
    ordered: list[Action] = []
    ordered.extend(ref_actions)
    ordered.extend(ent_actions)
    ordered.extend(child_actions)
    ordered.extend(rel_actions)
    ordered.extend(perm_actions)
    ordered.extend(perm_deletes)
    ordered.extend(rel_deletes)
    ordered.extend(child_deletes)
    ordered.extend(ent_deletes)
    ordered.extend(ref_deletes)
    return Plan(actions=tuple(ordered))


__all__ = ["Action", "ActionKind", "ActionOp", "Plan", "diff"]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Apply a `Plan` to a live tenant, dispatching each Action to admin/* wrappers."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from sasvi import SVIClient
from tests.live_fixtures._provision.admin import entities as admin_entities
from tests.live_fixtures._provision.admin import permissions as admin_perms
from tests.live_fixtures._provision.admin import reference_lists as admin_ref
from tests.live_fixtures._provision.admin import relationships as admin_rel
from tests.live_fixtures._provision.planner import Action, Plan
from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, EntitySpec
from tests.live_fixtures._provision.specs.permission import PermissionSpec
from tests.live_fixtures._provision.specs.reference_list import ReferenceListSpec
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec

ResultStatus = Literal["ok", "dry_run", "skipped", "failed", "refused"]


class ActionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Action
    status: ResultStatus
    detail: str = ""


class ApplyResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dry_run: bool
    results: list[ActionResult] = Field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(r.status in {"ok", "dry_run", "skipped"} for r in self.results)

    @property
    def first_failure(self) -> ActionResult | None:
        for r in self.results:
            if r.status == "failed":
                return r
        return None

    def summary(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for r in self.results:
            counts[r.status] = counts.get(r.status, 0) + 1
        return counts


def _dispatch(client: SVIClient, action: Action) -> str:
    """Execute one action. Return a human-readable detail string."""
    op = action.op
    kind = action.kind

    if kind == "reference_list":
        if op == "create":
            spec = ReferenceListSpec.model_validate(action.desired)
            admin_ref.create_reference_list(client, spec)
            return f"created reference_list {spec.name}"
        if op == "update":
            spec = ReferenceListSpec.model_validate(action.desired)
            admin_ref.update_metadata(
                client,
                name=spec.name,
                label=spec.label or None,
                description=spec.description or None,
                archived=spec.archived,
            )
            admin_ref.replace_items(client, name=spec.name, items=spec.items)
            return f"updated reference_list {spec.name}"
        if op == "delete":
            admin_ref.archive(client, name=action.target)
            return f"archived reference_list {action.target}"

    if kind == "entity":
        if op == "create":
            spec = EntitySpec.model_validate(action.desired)
            admin_entities.create_entity(client, spec)
            return f"created entity {spec.name}"
        if op == "update":
            spec = EntitySpec.model_validate(action.desired)
            admin_entities.replace_entity(client, spec)
            return f"replaced entity {spec.name}"
        if op == "delete":
            admin_entities.delete_entity(client, name=action.target)
            return f"deleted entity {action.target}"

    if kind == "child_entity":
        if op == "create":
            spec = ChildEntitySpec.model_validate(action.desired)
            if not action.parent:
                raise ValueError(f"child_entity.create requires parent: {action!r}")
            admin_entities.create_child_entity(client, action.parent, spec)
            return f"created child_entity {action.parent}/{spec.name}"
        if op == "update":
            spec = ChildEntitySpec.model_validate(action.desired)
            if not action.parent:
                raise ValueError(f"child_entity.update requires parent: {action!r}")
            # VENDOR-PATCH(svi-sdk): replace via the child-aware path — a plain
            # replace_entity rebuilds the payload without the parent-FK column
            # and embedded DIRECT_CHILD relationship and would silently detach
            # the child from its parent. Listed in _provision/__init__.
            admin_entities.replace_child_entity(client, action.parent, spec)
            return f"replaced child_entity {action.parent}/{spec.name}"
        if op == "delete":
            admin_entities.delete_entity(client, name=action.target)
            return f"deleted child_entity {action.target}"

    if kind == "relationship":
        if op == "create":
            spec = RelationshipSpec.model_validate(action.desired)
            admin_rel.create_relationship(client, spec)
            return f"created relationship {spec.relationship_name}"
        if op == "delete":
            admin_rel.delete_relationship(client, name=action.target)
            return f"deleted relationship {action.target}"
        if op == "update":
            # Wire schema doesn't support in-place relationship edits (bridge table
            # is immutable). Re-create: drop + add.
            spec = RelationshipSpec.model_validate(action.desired)
            admin_rel.delete_relationship(client, name=spec.relationship_name)
            admin_rel.create_relationship(client, spec)
            return f"recreated relationship {spec.relationship_name}"

    if kind == "permission":
        if op == "create" or op == "update":
            spec = PermissionSpec.model_validate(action.desired)
            admin_perms.grant(client, entity_name=spec.target_entity_name, permission=spec)
            return (
                f"{'created' if op == 'create' else 'updated'} permission "
                f"{spec.target_entity_name}:{spec.principal}"
            )
        if op == "delete":
            spec = PermissionSpec.model_validate(action.observed)
            admin_perms.revoke(
                client,
                entity_name=spec.target_entity_name,
                principal=spec.principal,
            )
            return f"revoked permission {spec.target_entity_name}:{spec.principal}"

    raise NotImplementedError(f"No handler for action {kind!r}/{op!r}")


def apply_plan(
    client: SVIClient,
    plan: Plan,
    *,
    dry_run: bool = False,
    allow_destructive: bool = False,
    continue_on_error: bool = False,
) -> ApplyResult:
    """Walk a plan in order and apply each action.

    `dry_run=True` records every action as `dry_run` without calling the tenant.
    `allow_destructive=False` (the default) makes destructive (DELETE) actions
    `refused`. CREATE/UPDATE still run.
    `continue_on_error=False` (the default) stops after the first failure;
    remaining actions are recorded as `skipped`.
    """
    results: list[ActionResult] = []
    aborted = False

    for action in plan.actions:
        if aborted:
            results.append(ActionResult(action=action, status="skipped", detail="aborted earlier"))
            continue

        if action.is_destructive() and not allow_destructive:
            results.append(
                ActionResult(
                    action=action,
                    status="refused",
                    detail=(
                        "destructive operation refused; pass allow_destructive=True or "
                        "set SVI_ADMIN_ALLOW_DESTRUCTIVE=true"
                    ),
                )
            )
            continue

        if dry_run:
            results.append(
                ActionResult(action=action, status="dry_run", detail=f"would {action.op}")
            )
            continue

        try:
            detail = _dispatch(client, action)
            results.append(ActionResult(action=action, status="ok", detail=detail))
        except Exception as exc:  # noqa: BLE001
            results.append(
                ActionResult(
                    action=action,
                    status="failed",
                    detail=f"{type(exc).__name__}: {exc}",
                )
            )
            if not continue_on_error:
                aborted = True

    return ApplyResult(dry_run=dry_run, results=results)


__all__ = ["ActionResult", "ApplyResult", "ResultStatus", "apply_plan"]


# Silence "Any imported but unused" if the type checker insists.
_ = Any

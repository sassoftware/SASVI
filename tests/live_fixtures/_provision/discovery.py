# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Snapshot a live tenant into a `TenantManifest`.

Walks entities (+ children), relationships, and reference lists. Permission
discovery is a Phase-4 deliverable.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import cast

from sasvi import SVIClient
from tests.live_fixtures._provision.admin import entities as admin_entities
from tests.live_fixtures._provision.admin import permissions as admin_perms
from tests.live_fixtures._provision.admin import reference_lists as admin_ref
from tests.live_fixtures._provision.admin import relationships as admin_rel
from tests.live_fixtures._provision.admin._wire import child_entity_from_wire, entity_from_wire
from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, EntitySpec
from tests.live_fixtures._provision.specs.manifest import TenantManifest


def _entities_with_children(client: SVIClient, *, max_workers: int = 8) -> tuple[EntitySpec, ...]:
    summaries = admin_entities.list_summaries(client)
    # One GET per entity, in parallel (sequential sweeps take minutes on a
    # real tenant — see graph_data.build_graph_data).
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        fulls = list(
            pool.map(
                lambda s: admin_entities.fetch_full_by_id(
                    client, entity_id=s["id"], context=cast(str, s.get("name", ""))
                ),
                summaries,
            )
        )
    children_by_parent: dict[str, list[ChildEntitySpec]] = {}
    parents: list[dict] = []
    for summary, full in zip(summaries, fulls, strict=True):
        if full is None:
            continue
        parent_name = summary.get("parentName")
        if parent_name:
            children_by_parent.setdefault(cast(str, parent_name), []).append(
                child_entity_from_wire(full)
            )
        else:
            parents.append(full)

    entities: list[EntitySpec] = []
    for full in parents:
        spec = entity_from_wire(full)
        children = tuple(children_by_parent.get(spec.name, ()))
        if children:
            spec = spec.model_copy(update={"children": children})
        entities.append(spec)
    return tuple(entities)


def snapshot(client: SVIClient) -> TenantManifest:
    """Build a `TenantManifest` from the live tenant.

    Permissions are pulled via `/svi-datahub/access` (one call across all entities).
    """
    entities = _entities_with_children(client)
    relationships = tuple(admin_rel.list_relationships(client))
    reference_lists = tuple(admin_ref.list_reference_lists(client))
    permissions = tuple(admin_perms.list_all(client))
    return TenantManifest(
        entities=entities,
        relationships=relationships,
        reference_lists=reference_lists,
        permissions=permissions,
    )


__all__ = ["snapshot"]

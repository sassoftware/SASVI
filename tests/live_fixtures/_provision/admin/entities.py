# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Entity-type CRUD against `/svi-datahub/admin/storedObjects`.

The route dialect comes from veritas's bootstrap scripts; we keep this module
narrow (no idempotency, no business logic) so the planner can compose it.
"""

from __future__ import annotations

from typing import Any, cast
from urllib.parse import quote

from sasvi import SVIClient
from sasvi.errors import SVIError
from tests.live_fixtures._provision.admin._wire import (
    child_entity_from_wire,
    entity_from_wire,
)
from tests.live_fixtures._provision.admin.constants import (
    APP_NAME_HEADER,
    DEFAULT_ACCESS_GROUP,
    DEFAULT_ACCESS_GROUP_LABEL,
    SAND_HEADERS,
)
from tests.live_fixtures._provision.admin.payloads import (
    embed_parent_linkage,
    permission_rules_payload,
    search_type_payload,
    stored_object_payload,
)
from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, EntitySpec
from tests.live_fixtures._provision.specs.permission import PermissionSet, PermissionSpec
from tests.live_fixtures._provision.specs.visual import EntityVisualConfig


def _raise(resp: Any, context: str) -> None:
    try:
        resp.raise_for_status()
    except Exception as exc:  # pragma: no cover - bubble up with body
        body = getattr(resp, "text", "").strip()
        if body:
            raise RuntimeError(f"{context}: {body}") from exc
        raise


# ──────────────────────────────────────────────────────────────────────────
# Reads
# ──────────────────────────────────────────────────────────────────────────


def list_summaries(client: SVIClient) -> list[dict[str, Any]]:
    """List all entity-type summaries (no fields). Cheap; used for discovery."""
    resp = client.custom.get(
        "/svi-datahub/admin/storedObjects/listAll",
        headers=APP_NAME_HEADER,
    )
    _raise(resp, "Failed to list entity types")
    payload = resp.json()
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def find_summary(client: SVIClient, name: str, *, strict: bool = False) -> dict[str, Any] | None:
    """Resolve an entity's listAll summary.

    The lenient lookup (the default, for read helpers) matches ``name``,
    ``label`` or ``tableName`` case-insensitively. With ``strict=True`` only
    an exact ``name`` match counts: every delete and replace resolves its
    target this way, so a foreign entity whose label or table happens to spell
    an ``sdt_`` name can never be the one that is written or removed.
    """
    # ``delete_entity`` resolved its target through the lenient lookup
    # after the namespace guard had already passed on the plan's target name,
    # so a tenant entity labelled ``SDT_PERSON`` listed ahead of the real one
    # would have had its stored object deleted.
    if strict:
        for item in list_summaries(client):
            if item.get("name") == name:
                return item
        return None
    target = name.casefold()
    for item in list_summaries(client):
        if any(
            str(item.get(key, "")).casefold() == target for key in ("name", "label", "tableName")
        ):
            return item
    return None


def fetch_full(client: SVIClient, *, name: str, strict: bool = False) -> dict[str, Any] | None:
    """Fetch the full entity payload (with fields) by name.

    ``strict`` is forwarded to :func:`find_summary`; the replace paths pass it
    so a write never lands on an entity matched by label or table name.
    """
    summary = find_summary(client, name, strict=strict)
    if summary is None:
        return None
    return fetch_full_by_id(client, entity_id=summary["id"], context=name)


def fetch_full_by_id(
    client: SVIClient, *, entity_id: Any, context: str = ""
) -> dict[str, Any] | None:
    """Fetch the full entity payload by stored-object id (one GET, no listAll).

    Use when summaries are already in hand — `fetch_full` re-lists the whole
    tenant per call, which makes full sweeps O(n^2) requests.
    """
    resp = client.custom.get(
        f"/svi-datahub/admin/storedObjects/{entity_id}",
        headers=APP_NAME_HEADER,
    )
    _raise(resp, f"Failed to fetch entity {context or entity_id}")
    payload = resp.json()
    if not isinstance(payload, dict):
        return None
    return payload


def get_entity(client: SVIClient, *, name: str) -> EntitySpec | None:
    payload = fetch_full(client, name=name)
    if payload is None:
        return None
    return entity_from_wire(payload)


def get_child_entity(client: SVIClient, *, name: str) -> ChildEntitySpec | None:
    payload = fetch_full(client, name=name)
    if payload is None:
        return None
    return child_entity_from_wire(payload)


def list_entities(client: SVIClient) -> list[EntitySpec]:
    """List all *top-level* entities (no parent), without their children attached.

    For a full snapshot (entities + children + relationships + ref lists), use
    `tests.live_fixtures._provision.discovery.snapshot()` instead.
    """
    out: list[EntitySpec] = []
    for summary in list_summaries(client):
        if summary.get("parentName"):
            continue
        full = fetch_full(client, name=cast(str, summary["name"]))
        if full is None:
            continue
        out.append(entity_from_wire(full))
    return out


# ──────────────────────────────────────────────────────────────────────────
# Mutations
# ──────────────────────────────────────────────────────────────────────────


def create_entity(client: SVIClient, spec: EntitySpec) -> EntitySpec:
    """Create entity + search type + default access rules.

    Mirrors veritas's `ensure_entity_bundle` but without the idempotency check —
    callers should look up first if they want skip-if-exists semantics.
    """
    from tests.live_fixtures._provision.admin.solutions import resolve_label

    _, solution_label = resolve_label(client, spec.solution)
    resp = client.custom.post(
        "/svi-datahub/admin/storedObjects",
        headers=APP_NAME_HEADER,
        json=stored_object_payload(spec, solution_label=solution_label),
    )
    _raise(resp, f"Failed to create entity {spec.name}")

    # Search type registration
    search_resp = client.custom.post(
        "/svi-sand/admin/config/types",
        headers=SAND_HEADERS,
        json=search_type_payload(spec),
    )
    _raise(search_resp, f"Failed to create search type for {spec.name}")

    # Default access rules: grant the standard `sviusrs` group full CRUD.
    # URL takes entity name (Phase 4 finding; veritas used table_name which is
    # wrong when table_name != entity_name).
    default_perm = PermissionSpec(
        target_entity_name=spec.name,
        principal=DEFAULT_ACCESS_GROUP,
        principal_label=DEFAULT_ACCESS_GROUP_LABEL,
        perms=PermissionSet(create=True, read=True, update=True, delete=True),
    )
    access_resp = client.custom.post(
        f"/svi-datahub/access/{quote(spec.name, safe='')}",
        headers=APP_NAME_HEADER,
        json=permission_rules_payload(entity_name=spec.name, permissions=[default_perm]),
    )
    _raise(access_resp, f"Failed to create default access rules for {spec.name}")

    return spec


def _parent_linkage_inputs(client: SVIClient, parent_name: str, child_name: str) -> tuple[str, str]:
    """(parent_label, parent_pk_name) resolved from the live parent entity."""
    parent_payload = fetch_full(client, name=parent_name)
    if parent_payload is None:
        raise RuntimeError(
            f"Parent entity {parent_name!r} does not exist; cannot link child {child_name!r}."
        )
    parent_label = cast(str, parent_payload.get("label") or parent_name)
    parent_pk = next(
        (
            cast(str, field["name"])
            for field in parent_payload.get("fields", [])
            if field.get("primaryKeyField")
        ),
        f"{parent_name}_id",
    )
    return parent_label, parent_pk


def create_child_entity(
    client: SVIClient,
    parent_name: str,
    spec: ChildEntitySpec,
) -> ChildEntitySpec:
    """Create a child entity nested under `parent_name`.

    VENDOR-PATCH(svi-sdk): the POST only persists the parent linkage when the
    payload carries the parent-FK column and an embedded DIRECT_CHILD
    relationship (see `embed_parent_linkage`); a bare `parentName` is silently
    ignored and data-plane child creation then 500s. Listed in _provision/__init__.
    """
    from tests.live_fixtures._provision.admin.solutions import resolve_label

    solution_name, solution_label = resolve_label(client, spec.solution)
    parent_label, parent_pk = _parent_linkage_inputs(client, parent_name, spec.name)
    payload = embed_parent_linkage(
        stored_object_payload(spec, parent_name=parent_name, solution_label=solution_label),
        spec,
        parent_name=parent_name,
        parent_label=parent_label,
        parent_pk_name=parent_pk,
        solution_name=solution_name,
        solution_label=solution_label,
    )
    resp = client.custom.post(
        "/svi-datahub/admin/storedObjects",
        headers=APP_NAME_HEADER,
        json=payload,
    )
    _raise(resp, f"Failed to create child entity {spec.name} under {parent_name}")

    search_resp = client.custom.post(
        "/svi-sand/admin/config/types",
        headers=SAND_HEADERS,
        json=search_type_payload(spec),
    )
    _raise(search_resp, f"Failed to create search type for child {spec.name}")

    return spec


def replace_child_entity(
    client: SVIClient,
    parent_name: str,
    spec: ChildEntitySpec,
) -> ChildEntitySpec:
    """PUT the entire child payload, preserving id/version/etag AND the parent
    linkage (FK column + embedded DIRECT_CHILD relationship).

    VENDOR-PATCH(svi-sdk): routing a child update through `replace_entity`
    would rebuild the payload without the linkage and silently detach the
    child from its parent. Prefer the live object's own `relationshipsTo`
    when present so the server-assigned relationship id is kept.
    Listed in _provision/__init__.
    """
    existing = fetch_full(client, name=spec.name, strict=True)
    if existing is None:
        raise RuntimeError(f"Child entity {spec.name} not found; cannot replace.")
    from tests.live_fixtures._provision.admin.solutions import resolve_label

    solution_name, solution_label = resolve_label(client, spec.solution)
    parent_label, parent_pk = _parent_linkage_inputs(client, parent_name, spec.name)
    updated = embed_parent_linkage(
        stored_object_payload(spec, parent_name=parent_name, solution_label=solution_label),
        spec,
        parent_name=parent_name,
        parent_label=parent_label,
        parent_pk_name=parent_pk,
        solution_name=solution_name,
        solution_label=solution_label,
    )
    existing_links = existing.get("relationshipsTo")
    if existing_links:
        updated["relationshipsTo"] = existing_links
    existing_fk = next((f for f in existing.get("fields", []) if f.get("name") == parent_pk), None)
    if existing_fk is not None:
        # Keep the live FK column (with its server-assigned field id).
        updated["fields"] = [existing_fk, *updated["fields"][1:]]
    if spec.solution is None and existing.get("solutionName"):
        updated["solutionName"] = existing["solutionName"]
        updated["solutionLabel"] = existing.get("solutionLabel")
    updated["id"] = existing.get("id", 0)
    if existing.get("version") is not None:
        updated["version"] = existing["version"]
    # The identity carry was applied to top-level entities only, so
    # every child update answered 428 DH1220 ("version" cannot be null) for the
    # fields and labels the server already stores.
    _carry_nested_identity(updated, existing)
    headers = dict(APP_NAME_HEADER)
    etag = existing.get("etag")
    if etag:
        headers["If-Match"] = etag
    resp = client.custom.put(
        f"/svi-datahub/admin/storedObjects/{existing['id']}",
        headers=headers,
        json=updated,
    )
    _raise(resp, f"Failed to replace child entity {spec.name} under {parent_name}")
    return spec


def delete_entity(client: SVIClient, *, name: str) -> bool:
    """Hard-delete an entity type and its companions. Returns False if it
    didn't exist.

    `create_entity` provisions three things — the datahub storedObject, the
    SAND search type, and the default access rules — so a delete must remove
    all three. Leaving the access rules or search type behind makes re-creating
    an entity of the same name fail later (``rules.already.exist`` / a stale
    search type). A 404 on a companion means it was already absent.

    Raises:
        CompanionCleanupError: When a companion delete fails. Every companion
            is still attempted first, and the error says whether the stored
            object itself was deleted.
    """
    summary = find_summary(client, name, strict=True)
    existed = False
    if summary is not None:
        resp = client.custom.delete(
            f"/svi-datahub/admin/storedObjects/{summary['id']}",
            headers=APP_NAME_HEADER,
        )
        if resp.status_code != 404:
            _raise(resp, f"Failed to delete entity {name}")
            existed = True

    # Companion cleanup runs even when the stored object is already gone: a
    # test that deleted the type through the SDK leaves the access rules and
    # search type behind, and an orphan rule then blocks the next session's
    # non-destructive provisioning (live, blank tenant 2026-09-13). Best-effort
    # — a 404 just means the companion was already absent.
    #
    # These deletes ignored their status and swallowed every exception,
    # so a 403 or 500 left the rules or search type behind while the caller was
    # told the entity was gone.
    failures: list[str] = []
    for path, hdrs in (
        (f"/svi-datahub/access/{quote(name, safe='')}", APP_NAME_HEADER),
        (f"/svi-sand/admin/config/types/{quote(name, safe='')}", SAND_HEADERS),
    ):
        try:
            resp = client.custom.delete(path, headers=hdrs)
        except SVIError as exc:
            failures.append(f"DELETE {path}: {type(exc).__name__}: {exc}")
            continue
        if resp.status_code not in (200, 202, 204, 404):
            failures.append(f"DELETE {path}: HTTP {resp.status_code} {resp.text.strip()[:200]}")
    if failures:
        raise CompanionCleanupError(name, entity_deleted=existed, failures=failures)
    return existed


class CompanionCleanupError(RuntimeError):
    """An entity's access rules or search type could not be removed."""

    def __init__(self, name: str, *, entity_deleted: bool, failures: list[str]) -> None:
        state = "was deleted" if entity_deleted else "was already absent"
        super().__init__(
            f"Entity {name} {state}, but its companions remain:\n" + "\n".join(failures)
        )
        self.entity_deleted = entity_deleted
        self.failures = failures


def _carry_identity(new_items: Any, old_items: Any, key: str) -> None:
    """Copy the server's ``id`` and ``version`` onto items it already stores."""
    if not isinstance(new_items, list) or not isinstance(old_items, list):
        return
    stored = {item.get(key): item for item in old_items if isinstance(item, dict)}
    for item in new_items:
        old = stored.get(item.get(key)) if isinstance(item, dict) else None
        if old is None:
            continue
        for attribute in ("id", "version"):
            if old.get(attribute) is not None:
                item[attribute] = old[attribute]


def _carry_nested_identity(updated: dict[str, Any], existing: dict[str, Any]) -> None:
    """Carry ids and versions onto the localized labels and fields the server stores."""
    _carry_identity(updated.get("localizedLabels"), existing.get("localizedLabels"), "localeCd")
    _carry_identity(updated.get("fields"), existing.get("fields"), "name")
    old_fields = {f.get("name"): f for f in existing.get("fields") or [] if isinstance(f, dict)}
    for field in updated.get("fields") or []:
        old_field = old_fields.get(field.get("name"))
        if old_field is not None:
            _carry_identity(
                field.get("localizedLabels"), old_field.get("localizedLabels"), "localeCd"
            )


def replace_entity(client: SVIClient, spec: EntitySpec) -> EntitySpec:
    """PUT the entire entity payload, preserving the wire `id` and etag."""
    existing = fetch_full(client, name=spec.name, strict=True)
    if existing is None:
        raise RuntimeError(f"Entity {spec.name} not found; cannot replace.")
    from tests.live_fixtures._provision.admin.solutions import resolve_label

    _, solution_label = resolve_label(client, spec.solution)
    updated = stored_object_payload(spec, solution_label=solution_label)
    if spec.solution is None and existing.get("solutionName"):
        # Unspecified solution never moves an existing object out of its
        # current solution.
        updated["solutionName"] = existing["solutionName"]
        updated["solutionLabel"] = existing.get("solutionLabel")
    updated["id"] = existing.get("id", 0)
    # VENDOR-PATCH(svi-sdk): newer VI builds reject a PUT whose body lacks the
    # current object version with 428 DH1220 ("version" cannot be null); carry
    # it over from the fetched payload like `id`. Listed in _provision/__init__.
    if existing.get("version") is not None:
        updated["version"] = existing["version"]
    # The same 428 applies to every nested item the server already
    # stores (fields and localized labels), and the rebuilt payload had none of
    # their ids or versions, so no entity update had ever succeeded live. The
    # payload also dropped the live relationship lists, which a full PUT would
    # have detached.
    _carry_nested_identity(updated, existing)
    for links in ("relationshipsFrom", "relationshipsTo"):
        if existing.get(links):
            updated[links] = existing[links]
    headers = dict(APP_NAME_HEADER)
    etag = existing.get("etag")
    if etag:
        headers["If-Match"] = etag

    resp = client.custom.put(
        f"/svi-datahub/admin/storedObjects/{existing['id']}",
        headers=headers,
        json=updated,
    )
    _raise(resp, f"Failed to replace entity {spec.name}")
    return spec


def set_visual(
    client: SVIClient,
    *,
    name: str,
    visual: EntityVisualConfig | None,
) -> EntitySpec:
    """Update only the visual config on an existing entity.

    Reads the full entity, mutates the visual-related fields on the wire payload
    in place (so we don't disturb display indexes, search type, or fields), and
    PUTs it back. Passing `visual=None` resets to SVI defaults.
    """
    payload = fetch_full(client, name=name)
    if payload is None:
        raise RuntimeError(f"Entity {name} not found.")
    payload = dict(payload)
    label = visual.label if visual and visual.label else name
    from tests.live_fixtures._provision.specs.visual import (
        DEFAULT_BORDER_COLOR,
        DEFAULT_BORDER_WIDTH,
        DEFAULT_MARKER_COLOR,
        DEFAULT_NODE_COLOR,
        DEFAULT_NODE_SHAPE,
        DEFAULT_SCALE,
    )

    payload["label"] = label
    payload["localizedLabels"] = [{"localeCd": "en-US", "label": label}]
    payload["nodeShape"] = visual.node_shape if visual and visual.node_shape else DEFAULT_NODE_SHAPE
    payload["nodeColor"] = visual.node_color if visual and visual.node_color else DEFAULT_NODE_COLOR
    payload["markerColor"] = (
        visual.marker_color if visual and visual.marker_color else DEFAULT_MARKER_COLOR
    )
    payload["borderColor"] = (
        visual.border_color if visual and visual.border_color else DEFAULT_BORDER_COLOR
    )
    bw = visual.border_width if visual and visual.border_width is not None else DEFAULT_BORDER_WIDTH
    sc = visual.scale if visual and visual.scale is not None else DEFAULT_SCALE
    payload["borderWidth"] = int(bw) if isinstance(bw, float) and bw.is_integer() else bw
    payload["scale"] = int(sc) if isinstance(sc, float) and sc.is_integer() else sc
    payload["defaultRegularIcon"] = (
        {"name": visual.icon_name} if visual and visual.icon_name else None
    )

    headers = dict(APP_NAME_HEADER)
    etag = payload.get("etag")
    if etag:
        headers["If-Match"] = etag
    resp = client.custom.put(
        f"/svi-datahub/admin/storedObjects/{payload['id']}",
        headers=headers,
        json=payload,
    )
    _raise(resp, f"Failed to set visual config for {name}")
    fresh = get_entity(client, name=name)
    if fresh is None:
        raise RuntimeError(f"Entity {name} not visible after visual update.")
    return fresh


def set_settings(client: SVIClient, *, name: str, settings: Any) -> EntitySpec:
    """Patch high-value entity settings in place (PUT), leaving fields, visual,
    search type, and access rules untouched.

    `settings` is an `EntitySettings`; each `None` attribute is left unchanged.
    Mirrors `set_visual`'s read-modify-PUT so display indexes don't move.
    """
    payload = fetch_full(client, name=name)
    if payload is None:
        raise RuntimeError(f"Entity {name} not found.")
    payload = dict(payload)

    if settings.description is not None:
        payload["localizedDescriptions"] = (
            [{"localeCd": "en-US", "description": settings.description}]
            if settings.description
            else []
        )
    if settings.history_enabled is not None:
        payload["historyEnabled"] = settings.history_enabled
    if settings.archived is not None:
        payload["archived"] = settings.archived
    if settings.read_only is not None:
        payload["readOnly"] = settings.read_only
    if settings.indexed_for_search is not None:
        payload["indexedForSearch"] = settings.indexed_for_search

    headers = dict(APP_NAME_HEADER)
    etag = payload.get("etag")
    if etag:
        headers["If-Match"] = etag
    resp = client.custom.put(
        f"/svi-datahub/admin/storedObjects/{payload['id']}",
        headers=headers,
        json=payload,
    )
    _raise(resp, f"Failed to update settings for {name}")
    fresh = get_entity(client, name=name)
    if fresh is None:
        raise RuntimeError(f"Entity {name} not visible after settings update.")
    return fresh


__all__ = [
    "create_child_entity",
    "create_entity",
    "delete_entity",
    "fetch_full",
    "find_summary",
    "get_child_entity",
    "get_entity",
    "list_entities",
    "list_summaries",
    "replace_entity",
    "set_settings",
    "set_visual",
]

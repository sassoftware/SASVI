# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Relationship-type CRUD against `/svi-datahub/admin/relationships`."""

from __future__ import annotations

import re
from typing import Any, cast

from sasvi import SVIClient
from tests.live_fixtures._provision.admin._wire import relationship_from_wire
from tests.live_fixtures._provision.admin.constants import APP_NAME_HEADER
from tests.live_fixtures._provision.admin.entities import fetch_full as fetch_entity_full
from tests.live_fixtures._provision.admin.payloads import relationship_payload
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec


def _raise(resp: Any, context: str) -> None:
    try:
        resp.raise_for_status()
    except Exception as exc:  # pragma: no cover
        body = getattr(resp, "text", "").strip()
        if body:
            raise RuntimeError(f"{context}: {body}") from exc
        raise


def list_summaries(client: SVIClient) -> list[dict[str, Any]]:
    resp = client.custom.get(
        "/svi-datahub/admin/relationships",
        headers=APP_NAME_HEADER,
    )
    _raise(resp, "Failed to list relationships")
    payload = resp.json()
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        return [payload]
    return []


def list_relationships(client: SVIClient) -> list[RelationshipSpec]:
    return [relationship_from_wire(item) for item in list_summaries(client)]


def find_summary_by_name(client: SVIClient, name: str) -> dict[str, Any] | None:
    target = name.casefold()
    for item in list_summaries(client):
        if any(
            str(item.get(key, "")).casefold() == target
            for key in ("name", "qualifiedName", "tableName")
        ):
            return item
    return None


def get_relationship(client: SVIClient, *, name: str) -> RelationshipSpec | None:
    summary = find_summary_by_name(client, name)
    if summary is None:
        return None
    return relationship_from_wire(summary)


def _resolve_entity(client: SVIClient, name: str) -> dict[str, Any]:
    payload = fetch_entity_full(client, name=name)
    if payload is None:
        raise RuntimeError(f"Relationship target entity {name!r} does not exist.")
    return payload


def _derive_reverse_name(spec: RelationshipSpec) -> str:
    """The API rejects a blank reverse name (DH3700). Derive one from the
    reverse label, else the forward name, capped at the wire limit."""
    from tests.live_fixtures._provision.specs.relationship import REVERSE_NAME_MAX_LEN

    source = spec.reverse_label or f"{spec.relationship_name}_rev"
    slug = re.sub(r"[^a-z0-9]+", "_", source.lower()).strip("_")
    return (slug or "reverse")[:REVERSE_NAME_MAX_LEN]


def create_relationship(client: SVIClient, spec: RelationshipSpec) -> RelationshipSpec:
    # Reverse name is mandatory on the wire; synthesize one if the caller
    # (e.g. an agent that only set labels) left it blank.
    if not spec.reverse_name:
        spec = spec.model_copy(update={"reverse_name": _derive_reverse_name(spec)})

    from_payload = _resolve_entity(client, spec.from_entity)
    from_actual_name = cast(str, from_payload.get("name") or spec.from_entity)
    # Recover the primary key field name from the wire payload.
    from_pk = _find_primary_key_name(from_payload)

    to_payload: dict[str, Any] | None = None
    to_actual_name: str | None = None
    to_pk: str | None = None
    if not spec.dynamic_target:
        if spec.to_entity is None:
            raise ValueError(
                f"Relationship {spec.relationship_name} is non-dynamic but has no to_entity."
            )
        to_payload = _resolve_entity(client, spec.to_entity)
        to_actual_name = cast(str, to_payload.get("name") or spec.to_entity)
        to_pk = _find_primary_key_name(to_payload)

    from tests.live_fixtures._provision.admin.solutions import resolve_label

    _, solution_label = resolve_label(client, spec.solution)
    body = relationship_payload(
        spec,
        from_entity_payload=from_payload,
        from_actual_name=from_actual_name,
        from_pk_field_name=from_pk,
        to_entity_payload=to_payload,
        to_actual_name=to_actual_name,
        to_pk_field_name=to_pk,
        solution_label=solution_label,
    )
    resp = client.custom.post(
        "/svi-datahub/admin/relationships",
        headers=APP_NAME_HEADER,
        json=body,
    )
    _raise(resp, f"Failed to create relationship {spec.relationship_name}")
    return spec


def fetch_full_by_id(client: SVIClient, rel_id: Any) -> dict[str, Any] | None:
    """Fetch one relationship's full payload by id (fields + joinConditions)."""
    resp = client.custom.get(
        f"/svi-datahub/admin/relationships/{rel_id}",
        headers=APP_NAME_HEADER,
    )
    if resp.status_code == 404:
        return None
    _raise(resp, f"Failed to fetch relationship {rel_id}")
    payload = resp.json()
    return payload if isinstance(payload, dict) else None


def set_style(
    client: SVIClient,
    *,
    name: str,
    color: str | None = None,
    width: float | None = None,
    dash_type: str | None = None,
    symmetric: bool | None = None,
) -> RelationshipSpec:
    """Patch a relationship's network-view styling in place (PUT), preserving
    the bridge table — the cosmetic counterpart to the executor's destructive
    drop+recreate. Each `None` argument is left unchanged."""
    summary = find_summary_by_name(client, name)
    if summary is None:
        raise RuntimeError(f"Relationship {name!r} not found.")
    payload = fetch_full_by_id(client, summary["id"]) or dict(summary)
    payload = dict(payload)

    if color is not None:
        payload["color"] = color
    if width is not None:
        w: float | int = int(width) if float(width).is_integer() else width
        payload["width"] = w
    if dash_type is not None:
        payload["dashType"] = dash_type
    if symmetric is not None:
        payload["symmetric"] = symmetric

    headers = dict(APP_NAME_HEADER)
    etag = payload.get("etag")
    if etag:
        headers["If-Match"] = etag
    resp = client.custom.put(
        f"/svi-datahub/admin/relationships/{summary['id']}",
        headers=headers,
        json=payload,
    )
    _raise(resp, f"Failed to update style for relationship {name}")
    fresh = get_relationship(client, name=name)
    if fresh is None:
        raise RuntimeError(f"Relationship {name} not visible after style update.")
    return fresh


def delete_relationship(client: SVIClient, *, name: str) -> bool:
    summary = find_summary_by_name(client, name)
    if summary is None:
        return False
    resp = client.custom.delete(
        f"/svi-datahub/admin/relationships/{summary['id']}",
        headers=APP_NAME_HEADER,
    )
    if resp.status_code == 404:
        return False
    _raise(resp, f"Failed to delete relationship {name}")
    return True


def _find_primary_key_name(payload: dict[str, Any]) -> str:
    for field in payload.get("fields", []):
        if isinstance(field, dict) and field.get("primaryKeyField"):
            return cast(str, field["name"])
    raise RuntimeError(f"Entity payload {payload.get('name')!r} has no primary key field.")


__all__ = [
    "create_relationship",
    "delete_relationship",
    "fetch_full_by_id",
    "find_summary_by_name",
    "get_relationship",
    "list_relationships",
    "list_summaries",
    "set_style",
]

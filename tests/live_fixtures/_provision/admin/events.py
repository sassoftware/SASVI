# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Timeline (date) / map (location) event items on the SAND search-type config.

Events live under `config.events[]` of `/svi-sand/admin/config/types/{type}`,
separate from the datahub storedObject. The mutation pattern mirrors the rest
of the admin layer: GET the full type config, splice `config.events`, PUT it
back with `If-Match` (the SAND version from the GET's ETag).
"""

from __future__ import annotations

import uuid
from typing import Any
from urllib.parse import quote

from sasvi import SVIClient
from tests.live_fixtures._provision.admin.constants import SAND_HEADERS
from tests.live_fixtures._provision.specs.event import EventItemSpec, event_from_wire, event_to_wire


def _raise(resp: Any, context: str) -> None:
    try:
        resp.raise_for_status()
    except Exception as exc:  # pragma: no cover - bubble up with body
        body = getattr(resp, "text", "").strip()
        if body:
            raise RuntimeError(f"{context}: {body}") from exc
        raise


def _type_path(name: str) -> str:
    return f"/svi-sand/admin/config/types/{quote(name, safe='')}"


def get_type_config(client: SVIClient, name: str) -> tuple[dict[str, Any], str | None]:
    """Return (full type-config payload, version/ETag). Raises if absent."""
    resp = client.custom.get(_type_path(name), headers=SAND_HEADERS)
    _raise(resp, f"Failed to fetch search-type config for {name}")
    payload = resp.json()
    if not isinstance(payload, dict):
        raise RuntimeError(f"Unexpected search-type config for {name}: {payload!r}")
    etag = resp.headers.get("ETag") or resp.headers.get("etag")
    return payload, etag


def list_events(client: SVIClient, name: str) -> list[EventItemSpec]:
    """All timeline/map event items configured on an entity (empty if none)."""
    payload, _ = get_type_config(client, name)
    config = payload.get("config") or {}
    out: list[EventItemSpec] = []
    for entry in config.get("events") or []:
        if isinstance(entry, dict):
            spec = event_from_wire(entry)
            if spec is not None:
                out.append(spec)
    return out


def _put_config(
    client: SVIClient, name: str, payload: dict[str, Any], etag: str | None, context: str
) -> None:
    headers = dict(SAND_HEADERS)
    if etag:
        headers["If-Match"] = etag
    resp = client.custom.put(_type_path(name), headers=headers, json=payload)
    _raise(resp, context)


def set_events(client: SVIClient, name: str, events: list[EventItemSpec]) -> list[EventItemSpec]:
    """Replace the entity's entire event list (each event gets a stable id)."""
    payload, etag = get_type_config(client, name)
    stamped = [e if e.id else e.model_copy(update={"id": uuid.uuid4().hex}) for e in events]
    payload.setdefault("config", {})["events"] = [event_to_wire(e) for e in stamped]
    _put_config(client, name, payload, etag, f"Failed to set event items on {name}")
    return stamped


def add_event(client: SVIClient, name: str, event: EventItemSpec) -> EventItemSpec:
    """Append one event item, preserving the others. Returns it with its id."""
    payload, etag = get_type_config(client, name)
    stamped = event if event.id else event.model_copy(update={"id": uuid.uuid4().hex})
    config = payload.setdefault("config", {})
    existing = list(config.get("events") or [])
    existing.append(event_to_wire(stamped))
    config["events"] = existing
    _put_config(client, name, payload, etag, f"Failed to add event item to {name}")
    return stamped


def remove_event(client: SVIClient, name: str, event_id: str) -> bool:
    """Drop one event by id. Returns False if no event had that id."""
    payload, etag = get_type_config(client, name)
    config = payload.setdefault("config", {})
    existing = list(config.get("events") or [])
    kept = [e for e in existing if not (isinstance(e, dict) and e.get("id") == event_id)]
    if len(kept) == len(existing):
        return False
    config["events"] = kept
    _put_config(client, name, payload, etag, f"Failed to remove event item from {name}")
    return True


__all__ = ["add_event", "get_type_config", "list_events", "remove_event", "set_events"]

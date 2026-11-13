# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Per-session live-test identity and the manifest-derived fixture map.

`new_run_id` / `run_token` produce namespaced, timestamped identifiers for
data-plane records so the janitor (`tools/live_janitor.py`) can parse their age
and sweep leftovers. `build_fixture_map` turns the declarative manifest (plus
an optional `VerifyResult`) into the read-only `FixtureMap` tests consume —
offline-safe: it needs no client and accepts `verify=None`.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import uuid4

from tests.live_fixtures._provision.specs import (
    ChildEntitySpec,
    EntitySpec,
    EventItemSpec,
    FieldKind,
    FieldSpec,
    ReferenceListSpec,
    RelationshipSpec,
    TenantManifest,
)

if TYPE_CHECKING:
    from tests.live_fixtures.provision import VerifyResult


#: Token prefixes the live and perf suites mint disposable records under.
#: ``run_token``/``unique_token`` default to the first; the perf suite's
#: ``unique_token("perf-...")`` labels start with the second. The janitor sweeps
#: exactly these, and residual discovery skips alerts that carry them.
MANAGED_TOKEN_PREFIXES: tuple[str, ...] = ("sdk-live", "perf")


def is_managed_token(name: str | None, prefixes: tuple[str, ...] = MANAGED_TOKEN_PREFIXES) -> bool:
    """Return whether `name` starts with ``{prefix}-`` for one of the managed prefixes."""
    return bool(name) and str(name).startswith(tuple(f"{prefix}-" for prefix in prefixes))


def alert_trigger(alert: object) -> str | None:
    """The trigger text of `alert`, whichever name the object carries it under.

    An alert read through ``client.alerts`` is a Data Hub document, whose
    column is ``alert_trigger_txt``; the alerting-event models name it
    ``alert_trigger_text``.
    """
    # Residual discovery and the janitor read ``alert_trigger_text``,
    # which an alert document does not have, so every alert looked unmanaged:
    # the suites' own leftovers were handed to the next session as the
    # "existing" alert and the janitor never matched one.
    # A document exposes its columns only through ``fields``; attribute access
    # raises, so ``getattr(alert, "alert_trigger_txt", None)`` read None for
    # every alert and the leftover filter matched nothing.
    fields = getattr(alert, "fields", None)
    candidates = [fields.get("alert_trigger_txt")] if isinstance(fields, Mapping) else []
    candidates.append(getattr(alert, "alert_trigger_text", None))
    for value in candidates:
        if isinstance(value, str) and value:
            return value
    return None


def new_run_id() -> str:
    """A per-session run id: UTC ``%Y%m%d%H%M%S`` timestamp plus 6 hex chars."""
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"{stamp}-{uuid4().hex[:6]}"


def run_token(run_id: str, prefix: str = "sdk-live") -> str:
    """A unique data-plane token: ``{prefix}-{run_id}-{hex6}``.

    Because `run_id` starts with the UTC ``%Y%m%d%H%M%S`` timestamp, the
    timestamp sits at the same hyphen-delimited position as in
    `tests.live.support.unique_token` (``{prefix}-{timestamp}-{hex}``), so the
    janitor's timestamp parser handles both formats identically.
    """
    return f"{prefix}-{run_id}-{uuid4().hex[:6]}"


@dataclass(frozen=True)
class EntityFixture:
    """One provisioned entity (or child entity) as tests see it."""

    name: str
    table_name: str
    primary_key: str
    display_field: str
    fields: tuple[FieldSpec, ...]
    events: tuple[EventItemSpec, ...]
    verified: bool

    def fields_of_kind(self, kind: FieldKind) -> tuple[FieldSpec, ...]:
        return tuple(field for field in self.fields if field.kind == kind)


@dataclass(frozen=True)
class ChildFixture:
    """A child entity plus the parent entity name it nests under."""

    parent: str
    child: EntityFixture


@dataclass(frozen=True)
class RelationshipFixture:
    spec: RelationshipSpec
    verified: bool


@dataclass(frozen=True)
class FixtureMap:
    """Everything a live test needs to know about the provisioned namespace."""

    tier: int
    run_id: str
    entities: Mapping[str, EntityFixture]
    children: Mapping[str, ChildFixture]
    relationships: Mapping[str, RelationshipFixture]
    reference_lists: Mapping[str, ReferenceListSpec]
    verified: bool


def _is_verified(verify: VerifyResult | None, key: str) -> bool:
    return verify is not None and verify.objects.get(key) == "verified"


def _entity_fixture(
    spec: EntitySpec | ChildEntitySpec,
    *,
    verified: bool,
) -> EntityFixture:
    return EntityFixture(
        name=spec.name,
        table_name=spec.table_name,
        primary_key=spec.primary_key_name,
        display_field=spec.display_field_name,
        fields=spec.fields,
        events=spec.events,
        verified=verified,
    )


def build_fixture_map(
    manifest: TenantManifest,
    verify: VerifyResult | None,
    *,
    tier: int,
    run_id: str,
) -> FixtureMap:
    """Derive the `FixtureMap` from the manifest and an optional verify result.

    Offline-safe: needs no client. With ``verify=None`` every ``verified`` flag
    (including the map's own) is False; with a `VerifyResult` each object's
    flag reflects its ``objects`` entry (``"entity:<name>"``,
    ``"child_entity:<parent>/<child>"``, ``"relationship:<key>"``) and the
    map-level flag is ``verify.ok``.
    """
    entities: dict[str, EntityFixture] = {}
    children: dict[str, ChildFixture] = {}
    for entity in manifest.entities:
        entities[entity.name] = _entity_fixture(
            entity, verified=_is_verified(verify, f"entity:{entity.name}")
        )
        for child in entity.children:
            child_key = f"{entity.name}/{child.name}"
            children[child_key] = ChildFixture(
                parent=entity.name,
                child=_entity_fixture(
                    child, verified=_is_verified(verify, f"child_entity:{child_key}")
                ),
            )

    relationships = {
        rel.key: RelationshipFixture(
            spec=rel, verified=_is_verified(verify, f"relationship:{rel.key}")
        )
        for rel in manifest.relationships
    }
    reference_lists = {ref.name: ref for ref in manifest.reference_lists}

    return FixtureMap(
        tier=tier,
        run_id=run_id,
        entities=entities,
        children=children,
        relationships=relationships,
        reference_lists=reference_lists,
        verified=bool(verify is not None and verify.ok),
    )


__all__ = [
    "MANAGED_TOKEN_PREFIXES",
    "ChildFixture",
    "EntityFixture",
    "FixtureMap",
    "RelationshipFixture",
    "alert_trigger",
    "build_fixture_map",
    "is_managed_token",
    "new_run_id",
    "run_token",
]

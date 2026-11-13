# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Permission specs.

Discovered via live probing in Phase 4: the SVI entity-level security model is
groups-only (no separate user/role tier here — those live in svi-iam). Each grant
maps one group to a CRUD permission set on one entity type, with optional
field-level conditions.

Wire endpoints (`docs/permissions_endpoints.md` has the full reference):
    GET    /svi-datahub/access                       — all rules across all entities
    GET    /svi-datahub/access/{entityName}          — rules for one entity
    POST   /svi-datahub/access/{entityName}          — set rules for one entity (full replace)
    DELETE /svi-datahub/access/{entityName}          — drop all rules for one entity
    DELETE /svi-datahub/access/groups/{groupId}      — drop a group from every entity
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

# Forward-compat: the wire schema is groups-only today, but the spec allows
# annotating the principal type so future iam-level integration is non-breaking.
PrincipalType = Literal["group", "user", "role"]


class PermissionSet(BaseModel):
    """CRUD bitmask.

    Wire shape: `{"create": bool, "read": bool, "update": bool, "delete": bool}`.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    create: bool = False
    read: bool = False
    update: bool = False
    delete: bool = False


class PermissionCondition(BaseModel):
    """Optional field-level constraint on a rule.

    Wire shape: `{"type": "equals|not_equals|...", "field": "<column>", "value": "<...>"}`.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    type: str
    field: str
    value: str


class PermissionSpec(BaseModel):
    """One grant: principal X has perms Y on entity Z (with optional conditions)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    target_entity_name: str
    """The entity *name* (e.g. `alerts`), not its `tableName`. Confirmed live."""
    principal_type: PrincipalType = "group"
    principal: str
    """Group identifier as VI knows it (e.g. `sviusrs`)."""
    principal_label: str | None = None
    """Display label for the rule. Wire field name: `conditionName`."""
    perms: PermissionSet
    conditions: tuple[PermissionCondition, ...] = ()


__all__ = [
    "PermissionCondition",
    "PermissionSet",
    "PermissionSpec",
    "PrincipalType",
]

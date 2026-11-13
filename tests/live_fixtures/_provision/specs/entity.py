# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Entity-level specs.

An `EntitySpec` describes one top-level entity type. Child entities are modeled
nested inside their parent (`EntitySpec.children`) — when serialized to the SVI
wire format, each child is sent with `parentName = <parent entity_name>`.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from tests.live_fixtures._provision.specs.event import EventItemSpec
from tests.live_fixtures._provision.specs.field import FieldSpec
from tests.live_fixtures._provision.specs.visual import EntityVisualConfig

# High-value entity settings (`description`, `history_enabled`, `archived`,
# `read_only`, `indexed_for_search`) are inlined on both specs below — NOT
# inherited — so `name` stays first in serialized YAML. Their defaults match the
# wire defaults the payload builder emitted before they were configurable, so an
# unset value serializes byte-identically and a round-trip stays an empty plan.


class FileCategorySpec(BaseModel):
    """One image (file) category on an entity type.

    VENDOR-PATCH(svi-sdk): stored on the Data Hub storedObject as
    ``fileCategories: [{name, displayName, required, allowMultiple}]``. The
    server adds ``documentLockRequired: false`` and refuses a category with no
    ``displayName`` (DH5203). Listed in _provision/__init__.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    label: str
    required: bool = False
    allow_multiple: bool = False


class ChildEntitySpec(BaseModel):
    """A nested entity that lives under a parent entity type.

    Same wire shape as a top-level entity; the only difference is `parent_name`
    is set on the wire payload. Modeled as a nested type so the manifest reads
    naturally and so the planner can topologically order parent-before-child.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    table_name: str
    primary_key_name: str
    display_field_name: str
    fields: tuple[FieldSpec, ...] = ()
    visual: EntityVisualConfig | None = None
    solution: str | None = None
    """VI solution this entity belongs to. None = the tenant default solution.
    In a diff, None on an existing object means "keep its current solution"."""
    description: str | None = None
    history_enabled: bool = False
    archived: bool = False
    """NOTE: not honored by current VI servers (archival is a reference-list
    concept, not an entity-type one). Kept for forward/manifest compat."""
    read_only: bool = False
    """NOTE: not honored by current VI servers — ignored on update. Kept for
    forward/manifest compat."""
    indexed_for_search: bool = True
    events: tuple[EventItemSpec, ...] = ()
    """Timeline (date) and map (location) items, stored in the SAND search-type
    config. Populated at create time; managed incrementally via the event tools."""
    file_categories: tuple[FileCategorySpec, ...] = ()
    """Image categories (VENDOR-PATCH(svi-sdk)); empty means none."""


class EntitySpec(BaseModel):
    """A top-level entity type."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    table_name: str
    primary_key_name: str
    display_field_name: str
    fields: tuple[FieldSpec, ...] = ()
    children: tuple[ChildEntitySpec, ...] = ()
    visual: EntityVisualConfig | None = None
    solution: str | None = None
    """VI solution this entity belongs to. None = the tenant default solution.
    In a diff, None on an existing object means "keep its current solution"."""
    description: str | None = None
    history_enabled: bool = False
    archived: bool = False
    """NOTE: not honored by current VI servers (archival is a reference-list
    concept, not an entity-type one). Kept for forward/manifest compat."""
    read_only: bool = False
    """NOTE: not honored by current VI servers — ignored on update. Kept for
    forward/manifest compat."""
    indexed_for_search: bool = True
    events: tuple[EventItemSpec, ...] = ()
    """Timeline (date) and map (location) items, stored in the SAND search-type
    config. Populated at create time; managed incrementally via the event tools."""
    file_categories: tuple[FileCategorySpec, ...] = ()
    """Image categories (VENDOR-PATCH(svi-sdk)); empty means none."""


class EntitySettings(BaseModel):
    """Partial entity-settings patch for `entity_set_settings`. Every field is
    optional; `None` means "leave unchanged". An empty `description` clears it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    description: str | None = None
    history_enabled: bool | None = None
    archived: bool | None = None
    read_only: bool | None = None
    indexed_for_search: bool | None = None


__all__ = ["ChildEntitySpec", "EntitySettings", "EntitySpec", "FileCategorySpec"]

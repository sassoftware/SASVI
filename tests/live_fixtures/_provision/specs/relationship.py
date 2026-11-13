# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Relationship-level specs."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Cardinality = Literal["ONE_TO_ONE", "ONE_TO_MANY", "MANY_TO_ONE", "MANY_TO_MANY"]
RelationshipType = Literal["LINK", "DIRECT_CHILD"]
DashType = Literal[
    "solid",
    "dotted",
    "dashed",
    "shortDash",
    "dashDot",
    "longDash",
    "longDashDot",
    "longDashDotDot",
]

# Wire-enforced limit (HTTP 400 `size_constraint_violation_body` if exceeded).
# Discovered empirically against the dev tenant — not declared in the OpenAPI
# but enforced server-side. Catching it client-side gives a much clearer error.
RELATIONSHIP_NAME_MAX_LEN = 25
REVERSE_NAME_MAX_LEN = 25


class RelationshipSpec(BaseModel):
    """One relationship (LINK) type connecting two entities.

    `from_entity` and `to_entity` are entity *names* (as the user typed them
    into the EntitySpec). Resolution to the VI-internal name + the actual
    primary-key field happens at payload-build time against a live snapshot.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    key: str
    """Stable identifier for the relationship across runs."""
    relationship_name: str = Field(max_length=RELATIONSHIP_NAME_MAX_LEN)
    label: str
    reverse_name: str | None = Field(default=None, max_length=REVERSE_NAME_MAX_LEN)
    reverse_label: str
    table_name: str
    from_entity: str
    to_entity: str | None = None
    cardinality: Cardinality = "ONE_TO_MANY"
    relationship_type: RelationshipType = "LINK"
    """LINK = a many-to-many bridge; DIRECT_CHILD = a parent-owned child link."""

    # Edge styling on the SVI network view. All optional; None means "use the
    # SVI default" (grey #c3c3c3 / width 1 / solid) — default-stripped on
    # read-back so an unstyled edge round-trips to an empty plan.
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    width: float | None = Field(default=None, ge=0)
    dash_type: DashType | None = None
    symmetric: bool = False
    """The relationship is its own reverse (no distinct direction)."""
    required: bool = False
    """At least one link of this type is required on the from-side record."""

    dynamic_target: bool = False
    """If true, `to_entity` is unconstrained (polymorphic). Requires
    `to_object_type_field_name` and `join_key_field_name`."""
    to_object_type_field_name: str | None = None
    join_key_field_name: str | None = None

    solution: str | None = None
    """VI solution this relationship belongs to. None = the tenant default
    solution; on an existing object it means "keep its current solution"."""


__all__ = [
    "Cardinality",
    "DashType",
    "RELATIONSHIP_NAME_MAX_LEN",
    "REVERSE_NAME_MAX_LEN",
    "RelationshipSpec",
    "RelationshipType",
]

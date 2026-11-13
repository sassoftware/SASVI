# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tenant manifest — the root object the planner / executor speaks."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from tests.live_fixtures._provision.specs.entity import EntitySpec
from tests.live_fixtures._provision.specs.permission import PermissionSpec
from tests.live_fixtures._provision.specs.reference_list import ReferenceListSpec
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec


class TenantManifest(BaseModel):
    """Declarative description of a tenant configuration.

    Topological order for `apply`: reference_lists -> entities (with children) ->
    relationships -> permissions.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    version: int = 1
    reference_lists: tuple[ReferenceListSpec, ...] = ()
    entities: tuple[EntitySpec, ...] = ()
    relationships: tuple[RelationshipSpec, ...] = ()
    permissions: tuple[PermissionSpec, ...] = ()


__all__ = ["TenantManifest"]

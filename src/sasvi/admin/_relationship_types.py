# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Relationship-type configuration records and their admin service.

The definitions are in ``sasvi._relationship_types``, below this package, because
the documents layer reads relationship types too. They stay importable from
here.
"""
# The documents layer imported ``sasvi.admin`` inside a function to reach these names.

from __future__ import annotations

from .._relationship_types import (
    RelationshipTypeFieldRecord,
    RelationshipTypeRecord,
    RelationshipTypesService,
)

__all__ = [
    "RelationshipTypeFieldRecord",
    "RelationshipTypeRecord",
    "RelationshipTypesService",
]

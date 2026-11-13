# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public surface for the entities feature layer.

Re-exports :class:`BaseVIEntity`, the shared Pydantic base for VI entity
models, and :class:`EntityMetadataFacade`, the read handle for entity-type
metadata, so callers can import them from ``sasvi.entities``.
"""

from .base import BaseVIEntity
from .metadata import EntityMetadataFacade

__all__ = [
    "BaseVIEntity",
    "EntityMetadataFacade",
]

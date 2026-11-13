# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared Pydantic base for handwritten Visual Investigator entity models."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from pydantic import BaseModel, ConfigDict

from .._typing import JsonObject

EntityModelT = TypeVar("EntityModelT", bound="BaseVIEntity")


class BaseVIEntity(BaseModel):
    """Base model for handwritten Visual Investigator payload helpers.

    The handwritten layer uses these models to give common VI JSON payloads a
    stable Python shape with validation and alias-aware serialization.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @classmethod
    def from_vi_dict(
        cls: type[EntityModelT],
        payload: Mapping[str, Any] | BaseVIEntity,
    ) -> EntityModelT:
        """Validate and coerce a Visual Investigator-style payload.

        Args:
            payload: Mapping or model instance using VI field names or aliases.

        Returns:
            A validated instance of ``cls``.
        """
        return cls.model_validate(payload)

    def to_vi_dict(self) -> JsonObject:
        """Serialize the model using Visual Investigator field aliases."""
        return self.model_dump(by_alias=True)

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The styling-condition records, below the document runtime and ``sasvi.admin``."""
# These two dataclasses lived in ``sasvi.admin._conditions``. The document runtime builds
# them, and ``sasvi.admin._implementation`` imports the document runtime through
# ``sasvi.workflows``, so the runtime could name them only inside a function. Hoisting either
# import made ``import sasvi`` fail. They depend on nothing above ``sasvi._typing``, so they sit
# here and ``sasvi.admin`` re-exports them.

from __future__ import annotations

from dataclasses import dataclass

from ._typing import JsonObject

__all__ = ["ConfiguredConditionRecord", "DocumentConditionEvaluationResult"]


@dataclass(frozen=True)
class ConfiguredConditionRecord:
    """A styling condition configured on an entity type's visual style."""

    condition_id: str
    style_id: str | None = None
    evaluation_order: int | None = None
    source: str = "entity_style"

    def to_dict(self) -> JsonObject:
        """Return the configured condition as a JSON-serializable dict."""
        return {
            "condition_id": self.condition_id,
            "style_id": self.style_id,
            "evaluation_order": self.evaluation_order,
            "source": self.source,
        }


@dataclass(frozen=True)
class DocumentConditionEvaluationResult:
    """Outcome of evaluating one condition against a specific object."""

    condition_id: str
    result: bool | None = None
    error_code: str | None = None
    error_message: str | None = None
    requested_object_type: str | None = None
    requested_object_id: str | None = None

    def to_dict(self) -> JsonObject:
        """Return the evaluation result as a JSON-serializable dict."""
        return {
            "condition_id": self.condition_id,
            "result": self.result,
            "error_code": self.error_code,
            "error_message": self.error_message,
            "requested_object_type": self.requested_object_type,
            "requested_object_id": self.requested_object_id,
        }

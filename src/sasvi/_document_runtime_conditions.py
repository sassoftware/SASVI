# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Styling conditions of a bound document's entity type.

Lists the conditions the document's entity type styles itself with and asks
the Data Hub to evaluate them against the document. Reading the conditions
from the entity type and reading the evaluation results are plain functions.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, cast

# One top-level import. The records used to live in sasvi.admin, which imports
# the document runtime, so two functions imported them on first call and hoisting
# either one made ``import sasvi`` fail.
from ._condition_records import ConfiguredConditionRecord, DocumentConditionEvaluationResult
from ._document_runtime_state import DocumentRuntimeState
from ._generated.datahub.models.bulk_condition_evaluation_request import (
    BulkConditionEvaluationRequest,
)
from ._generated.datahub.models.condition_evaluation_request import (
    ConditionEvaluationRequest,
)
from ._generated.datahub.models.entity_type import EntityType
from .errors import ensure_datahub_success
from .handles import raw_bool, raw_get, raw_int, raw_str


def _configured_conditions(entity_type: EntityType) -> list[ConfiguredConditionRecord]:
    """Read the styling conditions an entity type configures.

    Args:
        entity_type: The entity-type definition.

    Returns:
        One record per style that names a condition, in style order.
    """
    styles = raw_get(entity_type, "styles", default=[])
    if not isinstance(styles, list):
        return []
    conditions: list[ConfiguredConditionRecord] = []
    for style in styles:
        condition_id = raw_str(style, "condition_id", "conditionId")
        if not condition_id:
            continue
        conditions.append(
            ConfiguredConditionRecord(
                condition_id=condition_id,
                style_id=raw_str(style, "id"),
                evaluation_order=raw_int(style, "evaluation_order", "evaluationOrder"),
                source="entity_style",
            )
        )
    return conditions


def _condition_results(response: Any) -> list[DocumentConditionEvaluationResult]:
    """Read the results of a bulk condition evaluation.

    Args:
        response: The bulk-evaluation response payload.

    Returns:
        One result per evaluation the response reports, in its order.
    """
    raw_responses = raw_get(response, "responses", default=[])
    if not isinstance(raw_responses, list):
        return []
    results: list[DocumentConditionEvaluationResult] = []
    for item in raw_responses:
        requested = raw_get(item, "requested", default={})
        results.append(
            DocumentConditionEvaluationResult(
                condition_id=raw_str(requested, "condition_id", "conditionId", default=""),
                result=raw_bool(item, "result", default=None),
                error_code=raw_str(item, "error_code", "errorCode"),
                error_message=raw_str(item, "error_message", "errorMessage"),
                requested_object_type=raw_str(requested, "object_type_name", "objectTypeName"),
                requested_object_id=raw_str(requested, "object_id", "objectId"),
            )
        )
    return results


def _selected_conditions(
    configured: list[ConfiguredConditionRecord], condition_ids: Sequence[str] | None
) -> list[ConfiguredConditionRecord]:
    """Keep the configured conditions a caller asked to evaluate.

    Args:
        configured: The conditions the entity type configures.
        condition_ids: The ids to keep, or ``None`` for every condition.

    Returns:
        The selected conditions, in configured order.
    """
    if condition_ids is None:
        return configured
    allowed = {condition_id for condition_id in condition_ids if condition_id}
    return [condition for condition in configured if condition.condition_id in allowed]


def _evaluation_request(
    selected: list[ConfiguredConditionRecord], document_type: str, document_id: str
) -> BulkConditionEvaluationRequest:
    """Build the bulk request that evaluates ``selected`` against one document.

    Args:
        selected: The conditions to evaluate.
        document_type: Entity type name of the document.
        document_id: Identifier of the document.

    Returns:
        The generated bulk-evaluation request.
    """
    return BulkConditionEvaluationRequest(
        requests=[
            ConditionEvaluationRequest(
                condition_id=cast(str, condition.condition_id),
                object_type_name=document_type,
                object_id=document_id,
            )
            for condition in selected
        ]
    )


class DocumentConditionOperations(DocumentRuntimeState):
    """Styling-condition operations of a bound top-level document."""

    def configured_conditions(self) -> list[ConfiguredConditionRecord]:
        """List the styling conditions configured on this document's entity type.

        Returns:
            One ``ConfiguredConditionRecord`` per entity-style condition, or an
            empty list when the entity type or its styles are unavailable.
        """
        entity_type = self.entity_type()
        if entity_type is None:
            return []
        return _configured_conditions(entity_type)

    async def configured_conditions_async(self) -> list[ConfiguredConditionRecord]:
        """Asynchronously list the styling conditions of this document's entity type.

        Returns:
            One ``ConfiguredConditionRecord`` per entity-style condition, or an
            empty list when the entity type or its styles are unavailable.
        """
        entity_type = await self.entity_type_async()
        if entity_type is None:
            return []
        return _configured_conditions(entity_type)

    def evaluate_configured_conditions(
        self,
        *,
        condition_ids: Sequence[str] | None = None,
    ) -> list[DocumentConditionEvaluationResult]:
        """Evaluate this document against its configured styling conditions.

        Args:
            condition_ids: Optional subset of condition ids to evaluate. When
                omitted, all configured conditions are evaluated.

        Returns:
            One ``DocumentConditionEvaluationResult`` per evaluated condition, or
            an empty list when no matching conditions are configured.
        """
        selected = _selected_conditions(self.configured_conditions(), condition_ids)
        if not selected:
            return []
        response = ensure_datahub_success(
            self.datahub_api.create_condition_evaluations(
                body=_evaluation_request(selected, self.document_type, self.document_id)
            )
        )
        return cast(list[Any], _condition_results(response))

    async def evaluate_configured_conditions_async(
        self,
        *,
        condition_ids: Sequence[str] | None = None,
    ) -> list[DocumentConditionEvaluationResult]:
        """Asynchronously evaluate this document against its styling conditions.

        Args:
            condition_ids: Optional subset of condition ids to evaluate. When
                omitted, all configured conditions are evaluated.

        Returns:
            One ``DocumentConditionEvaluationResult`` per evaluated condition, or
            an empty list when no matching conditions are configured.
        """
        selected = _selected_conditions(await self.configured_conditions_async(), condition_ids)
        if not selected:
            return []
        response = ensure_datahub_success(
            await self.datahub_api.create_condition_evaluations_async(
                body=_evaluation_request(selected, self.document_type, self.document_id)
            )
        )
        return cast(list[Any], _condition_results(response))

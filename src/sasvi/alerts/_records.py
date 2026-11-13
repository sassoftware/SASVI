# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Records the Alerts service returns about a scenario-fired event.

Holds the productivity options (:class:`ProductivityRatingOption`,
:class:`ScenarioProductivityOption`) and the detail record
(:class:`ScenarioFiredEventDetail`).
"""

# The normalizers for the service's scenario-fired-event payloads live here
# too. The handle, scorecard, disposition and alerting-event modules all read
# them, and this module sits below each of those.

from __future__ import annotations

import builtins
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, cast

from .._generated.alerts.models.extended_scenario_fired_event_rep import (
    ExtendedScenarioFiredEventRep,
)
from .._generated.alerts.models.scenario_fired_event_flat_rep import ScenarioFiredEventFlatRep
from .._generated.alerts.types import UNSET
from .._typing import JsonObject, JsonValue
from ..errors import (
    AlertOperationError,
)
from ..handles import (
    RawBackedHandle,
    raw_bool,
    raw_get,
    raw_int,
    raw_list,
    raw_str,
)
from ..reference_lists.service import ReferenceListItemRecord, ReferenceListsService
from ._inputs import ObjectRef

if TYPE_CHECKING:
    pass


@dataclass(frozen=True, slots=True)
class ProductivityRatingOption:
    """One productivity rating choice exposed for a scenario-fired event."""

    code: str
    label: str
    prompt_for_reason: bool = False
    reason_reference_list_name: str | None = None
    reason_productivity_mapping: dict[str, Any] | None = None
    _reference_lists: ReferenceListsService | None = field(default=None, repr=False, compare=False)

    @property
    def resolution_code(self) -> str:
        """The resolution code sent to VI for this productivity rating."""
        return self.code

    def reasons(self) -> builtins.list[ReferenceListItemRecord]:
        """Return parsed reason choices for this productivity option.

        When the domain provides a reason/productivity mapping, the returned
        items are filtered to the reasons applicable to this option's
        resolution code. Otherwise the full reference-list item collection is
        returned. Archived items are always left out.

        Returns:
            The reason items; empty when the domain names no reason list or the
            list does not exist.

        Raises:
            DocumentOperationError: If the Data Hub service rejects the
                reference-list read.
        """
        if not self.reason_reference_list_name or self._reference_lists is None:
            return []
        reference_list = self._reference_lists.get(name=self.reason_reference_list_name)
        if reference_list is None:
            return []
        items = [item for item in reference_list.items.list() if not item.archived]
        if not isinstance(self.reason_productivity_mapping, Mapping):
            return items
        allowed_codes = self._allowed_reason_codes()
        return [item for item in items if item.code in allowed_codes]

    async def reasons_async(self) -> builtins.list[ReferenceListItemRecord]:
        """Asynchronously return parsed reason choices for this productivity option.

        Filters the reasons as :meth:`reasons` does.

        Returns:
            The reason items; empty when the domain names no reason list or the
            list does not exist.

        Raises:
            DocumentOperationError: If the Data Hub service rejects the
                reference-list read.
        """
        if not self.reason_reference_list_name or self._reference_lists is None:
            return []
        reference_list = await self._reference_lists.get_async(name=self.reason_reference_list_name)
        if reference_list is None:
            return []
        items = [item for item in await reference_list.items.list_async() if not item.archived]
        if not isinstance(self.reason_productivity_mapping, Mapping):
            return items
        allowed_codes = self._allowed_reason_codes()
        return [item for item in items if item.code in allowed_codes]

    def _allowed_reason_codes(self) -> set[str]:
        mapping = self.reason_productivity_mapping
        if not isinstance(mapping, Mapping):
            return set()
        allowed: set[str] = set()
        for reason_code, productivity_code in mapping.items():
            if productivity_code == self.code and isinstance(reason_code, str):
                allowed.add(reason_code)
        return allowed

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the productivity option."""
        return {
            "code": self.code,
            "label": self.label,
            "resolution_code": self.resolution_code,
            "prompt_for_reason": self.prompt_for_reason,
            "reason_reference_list_name": self.reason_reference_list_name,
            "reason_productivity_mapping": self.reason_productivity_mapping,
        }


class ScenarioProductivityOption(RawBackedHandle):
    """Curated scenario-disposition option for one scenario-fired event.

    Args:
        raw: Raw disposition-option payload returned by the Alerts service.
    """

    _raw_attr = "_raw"

    def __init__(self, raw: Any) -> None:
        """Wrap a raw scenario-disposition-option payload.

        Args:
            raw: Raw disposition-option payload returned by the Alerts service.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a concise representation keyed on the resolution code."""
        parts = [f"resolution_code={self.resolution_code!r}"]
        if self.disposition_id:
            parts.append(f"disposition_id={self.disposition_id!r}")
        if self.scenario_name:
            parts.append(f"scenario_name={self.scenario_name!r}")
        return f"ScenarioProductivityOption({', '.join(parts)})"

    @property
    def id(self) -> str | None:
        """The scenario disposition's identifier (alias of ``disposition_id``)."""
        return self.disposition_id

    @property
    def disposition_id(self) -> str | None:
        """The scenario disposition's identifier."""
        return raw_str(self.raw, "disposition_id", "dispositionId")

    @property
    def disposition_definition_id(self) -> str | None:
        """The identifier of the disposition definition this option derives from."""
        return raw_str(self.raw, "disposition_definition_id", "dispositionDefinitionId")

    @property
    def scenario_id(self) -> str | None:
        """The identifier of the scenario this disposition option applies to."""
        return raw_str(self.raw, "scenario_id", "scenarioId")

    @property
    def scenario_name(self) -> str | None:
        """The display name of the scenario this disposition option applies to."""
        return raw_str(self.raw, "scenario_name", "scenarioName")

    @property
    def resolution_code(self) -> str | None:
        """The disposition resolution code selected when applying this option."""
        return raw_str(self.raw, "disposition_resolution", "dispositionResolution")

    @property
    def display_order(self) -> int | None:
        """The relative ordering position VI uses when presenting this option."""
        return raw_int(self.raw, "display_order", "displayOrder")

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the scenario productivity option."""
        return {
            "id": self.id,
            "disposition_id": self.disposition_id,
            "disposition_definition_id": self.disposition_definition_id,
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "resolution_code": self.resolution_code,
            "display_order": self.display_order,
        }


def _collection_items(result: Any) -> list[Any]:
    items = raw_get(result, "items")
    if isinstance(items, list):
        return items
    additional_properties = getattr(result, "additional_properties", None)
    if isinstance(additional_properties, Mapping):
        raw_items = additional_properties.get("items")
        if isinstance(raw_items, list):
            return raw_items
    if isinstance(result, list):
        return result
    return []


def _normalize_sfe_value(snapshot: Any) -> Any:
    for key in ("value_boolean", "valueBoolean"):
        value = raw_get(snapshot, key)
        if isinstance(value, bool):
            return value
    for key in ("value_numeric", "valueNumeric"):
        value = raw_get(snapshot, key)
        if isinstance(value, int | float):
            return value
    for key in ("value_text", "valueText", "value_time_stamp", "valueTimeStamp"):
        value = raw_get(snapshot, key)
        if isinstance(value, str) and value:
            return value
    value = raw_get(snapshot, "value")
    if hasattr(value, "to_dict"):
        return cast(Any, value).to_dict()
    if isinstance(value, Mapping):
        return dict(value)
    if value is not None and value is not UNSET:
        return value
    return None


def _as_extended_scenario_fired_event(
    value: Any,
    *,
    alert_id: str | None = None,
) -> ExtendedScenarioFiredEventRep:
    if isinstance(value, ExtendedScenarioFiredEventRep):
        snapshot = value
    elif hasattr(value, "to_dict"):
        snapshot = ExtendedScenarioFiredEventRep.from_dict(cast(Any, value).to_dict())
    elif isinstance(value, Mapping):
        snapshot = ExtendedScenarioFiredEventRep.from_dict(dict(value))
    else:
        raise AlertOperationError("Unsupported scenario-fired-event payload in alerting event")
    if alert_id and getattr(snapshot, "alert_id", UNSET) is UNSET:
        snapshot.alert_id = alert_id
    return snapshot


class ScenarioFiredEventDetail(RawBackedHandle):
    """Full detail of one scenario-fired event from the by-id endpoint.

    Unlike the alert-scoped :class:`ScenarioFiredEvent` snapshot, this record
    carries the scenario description and origin, score statistics, message
    template, context window, replication settings, and contributing-object
    references. It is read-only.

    Args:
        raw: Generated ``ScenarioFiredEventFlatRep`` payload or an equivalent mapping.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links"})

    def __init__(self, raw: ScenarioFiredEventFlatRep | Mapping[str, Any]) -> None:
        """Wrap one extended scenario-fired event payload.

        Args:
            raw: Generated ``ScenarioFiredEventFlatRep`` payload or an equivalent
                mapping.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a concise representation keyed on id, scenario, and score."""
        return (
            "ScenarioFiredEventDetail("
            f"id={self.id!r}, "
            f"scenario_name={self.scenario_name!r}, "
            f"score={self.score!r})"
        )

    @property
    def id(self) -> str | None:
        """The scenario-fired event's unique identifier."""
        return raw_str(self.raw, "scenario_fired_event_id", "scenarioFiredEventId")

    @property
    def alerting_event_id(self) -> str | None:
        """The identifier of the alerting event the event belongs to."""
        return raw_str(self.raw, "alerting_event_id", "alertingEventId")

    @property
    def alert_id(self) -> str | None:
        """The identifier of the alert the event belongs to, when reported."""
        return raw_str(self.raw, "alert_id", "alertId")

    @property
    def scenario_id(self) -> str | None:
        """The identifier of the scenario that fired."""
        return raw_str(self.raw, "scenario_id", "scenarioId")

    @property
    def scenario_name(self) -> str | None:
        """The name of the scenario that fired."""
        return raw_str(self.raw, "scenario_name", "scenarioName")

    @property
    def scenario_description(self) -> str | None:
        """The description of the scenario that fired."""
        return raw_str(self.raw, "scenario_description", "scenarioDescription")

    @property
    def scenario_origin_code(self) -> str | None:
        """The origin code of the scenario, for example an external system marker."""
        return raw_str(self.raw, "scenario_origin_code", "scenarioOriginCode")

    @property
    def rule_id(self) -> str | None:
        """The identifier of the rule that produced the event."""
        return raw_str(self.raw, "rule_id", "ruleId")

    @property
    def deployment_id(self) -> str | None:
        """The identifier of the scenario deployment that produced the event."""
        return raw_str(self.raw, "deployment_id", "deploymentId")

    @property
    def score(self) -> int | None:
        """The score the event contributed."""
        return raw_int(self.raw, "score")

    @property
    def minimum_score(self) -> int | None:
        """The minimum score the scenario can contribute."""
        return raw_int(self.raw, "minimum_score", "minimumScore")

    @property
    def maximum_score(self) -> int | None:
        """The maximum score the scenario can contribute."""
        return raw_int(self.raw, "maximum_score", "maximumScore")

    @property
    def mean_score(self) -> int | None:
        """The mean score the scenario contributes."""
        return raw_int(self.raw, "mean_score", "meanScore")

    @property
    def weight(self) -> int | None:
        """The weight applied to the event's score."""
        return raw_int(self.raw, "weight")

    @property
    def message_template_text(self) -> str | None:
        """The message template the scenario renders for analysts."""
        return raw_str(self.raw, "message_template_text", "messageTemplateText")

    @property
    def message_values(self) -> dict[str, object] | None:
        """The values substituted into the message template, when reported."""
        value = raw_get(self.raw, "message_values_json", "messageValuesJson")
        if value is None:
            return None
        if hasattr(value, "to_dict"):
            return cast(dict[str, object], cast(Any, value).to_dict())
        if isinstance(value, Mapping):
            return dict(value)
        return None

    @property
    def recommended_queue_id(self) -> str | None:
        """The identifier of the queue the scenario recommends."""
        return raw_str(self.raw, "recommended_queue_id", "recommendedQueueId")

    @property
    def recommended_queue_name(self) -> str | None:
        """The name of the queue the scenario recommends."""
        return raw_str(self.raw, "recommended_queue_name", "recommendedQueueName")

    @property
    def context_relationship_name(self) -> str | None:
        """The relationship the scenario evaluated for context."""
        return raw_str(self.raw, "context_relationship_name", "contextRelationshipName")

    @property
    def context_start_time_stamp(self) -> str | None:
        """The start of the context window the scenario evaluated."""
        return raw_str(self.raw, "context_start_time_stamp", "contextStartTimeStamp")

    @property
    def context_end_time_stamp(self) -> str | None:
        """The end of the context window the scenario evaluated."""
        return raw_str(self.raw, "context_end_time_stamp", "contextEndTimeStamp")

    @property
    def replicate_flag(self) -> bool | None:
        """Whether the scenario replicates the fired-on entity into the alert."""
        return raw_bool(self.raw, "replicate_flag", "replicateFlag")

    @property
    def replication_policy(self) -> str | None:
        """The replication policy code applied to the event."""
        return raw_str(self.raw, "replication_policy", "replicationPolicy")

    @property
    def scenario_fired_entity_type(self) -> str | None:
        """The entity type the scenario fired on."""
        return raw_str(self.raw, "scenario_fired_entity_type", "scenarioFiredEntityType")

    @property
    def scenario_fired_entity_id(self) -> str | None:
        """The document id of the entity the scenario fired on."""
        return raw_str(self.raw, "scenario_fired_entity_id", "scenarioFiredEntityId")

    @property
    def scenario_fired_entity_label(self) -> str | None:
        """The display label of the entity the scenario fired on."""
        return raw_str(self.raw, "scenario_fired_entity_label", "scenarioFiredEntityLabel")

    @property
    def value(self) -> object | None:
        """The typed value the scenario reported, normalised across value fields."""
        return cast(object | None, _normalize_sfe_value(self.raw))

    @property
    def value_type(self) -> str | None:
        """The declared type of :attr:`value`, for example ``"NUMERIC"``."""
        return raw_str(self.raw, "value_type", "valueType")

    @property
    def current_disposition_resolution_code(self) -> str | None:
        """The resolution code of the event's current disposition."""
        return raw_str(
            self.raw,
            "current_disposition_resolution_code",
            "currentDispositionResolutionCode",
        )

    @property
    def current_disposition_resolution_label(self) -> str | None:
        """The resolution label of the event's current disposition."""
        return raw_str(
            self.raw,
            "current_disposition_resolution_label",
            "currentDispositionResolutionLabel",
        )

    @property
    def current_disposition_comment(self) -> str | None:
        """The comment recorded with the event's current disposition."""
        return raw_str(self.raw, "current_disposition_comment", "currentDispositionComment")

    @property
    def display_flag(self) -> bool | None:
        """Whether VI shows this event on the alert, so a rater should judge it."""
        return raw_bool(self.raw, "display_flag", "displayFlag")

    @property
    def duplicated_flag(self) -> bool | None:
        """Whether the event was flagged as a duplicate of an earlier event."""
        return raw_bool(self.raw, "duplicated_flag", "duplicatedFlag")

    @property
    def duplicated_from_id(self) -> str | None:
        """The identifier of the event this one duplicates, when flagged."""
        return raw_str(self.raw, "duplicated_from_id", "duplicatedFromId")

    @property
    def creation_time_stamp(self) -> str | None:
        """The timestamp the event was created at."""
        return raw_str(self.raw, "creation_time_stamp", "creationTimeStamp")

    @property
    def modified_time_stamp(self) -> str | None:
        """The timestamp the event was last modified at."""
        return raw_str(self.raw, "modified_time_stamp", "modifiedTimeStamp")

    @property
    def created_by(self) -> str | None:
        """The user or process that created the event."""
        return raw_str(self.raw, "created_by", "createdBy")

    @property
    def modified_by(self) -> str | None:
        """The user or process that last modified the event."""
        return raw_str(self.raw, "modified_by", "modifiedBy")

    @property
    def contributing_object_refs(self) -> builtins.list[ObjectRef]:
        """References to the objects that contributed to the event."""
        items = raw_list(self.raw, "contributing_objects", "contributingObjects") or []
        refs: list[ObjectRef] = []
        for item in items:
            entity_type_name = raw_str(item, "contributing_object_type", "contributingObjectType")
            document_id = raw_str(item, "contributing_object_id", "contributingObjectId")
            if entity_type_name and document_id:
                refs.append(ObjectRef(entity_type_name=entity_type_name, document_id=document_id))
        return refs

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the event detail."""
        return {
            "id": self.id,
            "alerting_event_id": self.alerting_event_id,
            "alert_id": self.alert_id,
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "scenario_description": self.scenario_description,
            "scenario_origin_code": self.scenario_origin_code,
            "rule_id": self.rule_id,
            "deployment_id": self.deployment_id,
            "score": self.score,
            "minimum_score": self.minimum_score,
            "maximum_score": self.maximum_score,
            "mean_score": self.mean_score,
            "weight": self.weight,
            "message_template_text": self.message_template_text,
            "message_values": cast(JsonValue, self.message_values),
            "recommended_queue_id": self.recommended_queue_id,
            "recommended_queue_name": self.recommended_queue_name,
            "context_relationship_name": self.context_relationship_name,
            "context_start_time_stamp": self.context_start_time_stamp,
            "context_end_time_stamp": self.context_end_time_stamp,
            "replicate_flag": self.replicate_flag,
            "replication_policy": self.replication_policy,
            "scenario_fired_entity_type": self.scenario_fired_entity_type,
            "scenario_fired_entity_id": self.scenario_fired_entity_id,
            "scenario_fired_entity_label": self.scenario_fired_entity_label,
            "value": cast(JsonValue, self.value),
            "value_type": self.value_type,
            "current_disposition_resolution_code": self.current_disposition_resolution_code,
            "current_disposition_resolution_label": self.current_disposition_resolution_label,
            "current_disposition_comment": self.current_disposition_comment,
            "display_flag": self.display_flag,
            "duplicated_flag": self.duplicated_flag,
            "duplicated_from_id": self.duplicated_from_id,
            "creation_time_stamp": self.creation_time_stamp,
            "modified_time_stamp": self.modified_time_stamp,
            "created_by": self.created_by,
            "modified_by": self.modified_by,
            "contributing_object_refs": cast(
                JsonValue, [ref.to_dict() for ref in self.contributing_object_refs]
            ),
        }

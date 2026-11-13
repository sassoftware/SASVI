# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Inputs a caller builds to ingest or create alerts.

Holds :class:`ObjectRef`, :class:`ScenarioFiredEventInput` and
:class:`ContributingObjectInput`, and the checks that turn them, or a mapping
with the wire keys, into the request the Alerts service takes. Nothing here
sends a request.
"""

# This module also owns the two request-shape checks the alert actions share:
# the published action-type list (`_check_action_type`) and the mapping-to-model
# conversion (`_request_model`).

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import TYPE_CHECKING, Any, Literal, TypeVar, cast
from uuid import uuid4

from .._generated.alerts.models.alerting_data_flat_rep import AlertingDataFlatRep
from .._generated.alerts.models.alerting_data_nested_rep import AlertingDataNestedRep
from .._generated.alerts.models.contributing_object_rep import ContributingObjectRep
from .._generated.alerts.models.create_perform_action_action_type import (
    CREATE_PERFORM_ACTION_ACTION_TYPE_VALUES,
)
from .._generated.alerts.models.scenario_fired_event_rep import ScenarioFiredEventRep
from .._generated.alerts.models.scenario_fired_event_rep_value_type import (
    ScenarioFiredEventRepValueType,
)
from .._generated.alerts.types import UNSET
from .._typing import JsonObject
from ..documents import Document
from ..errors import (
    AlertOperationError,
)
from ..handles import (
    raw_to_python,
)

if TYPE_CHECKING:
    pass

ModelT = TypeVar("ModelT")


@dataclass(frozen=True, slots=True)
class ObjectRef:
    """Reference to a Visual Investigator object by type and document id."""

    entity_type_name: str
    document_id: str

    @classmethod
    def from_document(cls, document: Document) -> ObjectRef:
        """Create an ``ObjectRef`` from a bound document.

        Args:
            document: Bound document whose type and id should be captured.

        Returns:
            A lightweight object reference for alert payloads.
        """
        return cls(entity_type_name=document.document_type, document_id=document.document_id)

    def to_dict(self) -> dict[str, str]:
        """Return the lightweight reference payload used by alert helpers."""
        return {
            "entity_type_name": self.entity_type_name,
            "document_id": self.document_id,
        }


@dataclass(frozen=True, slots=True)
class ScenarioFiredEventInput:
    """Input model for creating scenario-fired events during alert creation."""

    scenario_id: str
    scenario_name: str | None = None
    scenario_fired_entity: Document | ObjectRef | tuple[str, str] | None = None
    score: int | None = None
    minimum_score: int = 0
    maximum_score: int = 100
    value: str | int | float | bool | date | datetime | None = None
    value_type: ScenarioFiredEventRepValueType | str | None = None
    message: str | None = None
    recommended_queue_id: str | None = None
    scenario_fired_event_id: str | None = None
    contributing_objects: Iterable[
        ContributingObjectInput | Document | ObjectRef | tuple[str, str]
    ] = ()

    def __post_init__(self) -> None:
        """Hold the contributors as a tuple, so the input can be read more than once."""
        # A generator passed here was consumed by the first to_dict(),
        # preview or raw_dict(), and the alert created afterwards silently had
        # no contributors.
        object.__setattr__(self, "contributing_objects", tuple(self.contributing_objects))

    @classmethod
    def for_entity(
        cls,
        *,
        scenario_id: str,
        entity: Document | ObjectRef | tuple[str, str],
        scenario_name: str | None = None,
        score: int | None = None,
        minimum_score: int = 0,
        maximum_score: int = 100,
        value: str | int | float | bool | date | datetime | None = None,
        value_type: ScenarioFiredEventRepValueType | str | None = None,
        message: str | None = None,
        recommended_queue_id: str | None = None,
        scenario_fired_event_id: str | None = None,
        contributing_objects: Iterable[
            ContributingObjectInput | Document | ObjectRef | tuple[str, str]
        ] = (),
    ) -> ScenarioFiredEventInput:
        """Build a scenario-fired-event input tied to a specific entity.

        Args:
            scenario_id: Scenario identifier.
            entity: Bound document, ``ObjectRef``, or ``(type, id)`` tuple for
                the fired entity.
            scenario_name: Optional display name for the scenario.
            score: Optional scenario score.
            minimum_score: Minimum possible score.
            maximum_score: Maximum possible score.
            value: Optional scenario value payload.
            value_type: Optional explicit value type.
            message: Optional message/trigger text.
            recommended_queue_id: Optional recommended queue id.
            scenario_fired_event_id: Optional explicit scenario-fired-event id.
            contributing_objects: Optional contributing-object inputs.

        Returns:
            A normalized scenario-fired-event input model.
        """
        return cls(
            scenario_id=scenario_id,
            scenario_name=scenario_name,
            scenario_fired_entity=entity,
            score=score,
            minimum_score=minimum_score,
            maximum_score=maximum_score,
            value=value,
            value_type=value_type,
            message=message,
            recommended_queue_id=recommended_queue_id,
            scenario_fired_event_id=scenario_fired_event_id,
            contributing_objects=tuple(contributing_objects),
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the input helper."""
        scenario_fired_entity = self.scenario_fired_entity
        if scenario_fired_entity is None:
            entity_value = None
        else:
            entity_value = _object_ref_snapshot(
                _normalize_object_ref(
                    scenario_fired_entity,
                    parameter_name="scenario_fired_entity",
                )
            )
        return {
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "scenario_fired_entity": entity_value,
            "score": self.score,
            "minimum_score": self.minimum_score,
            "maximum_score": self.maximum_score,
            "value": self.value,
            "value_type": self.value_type,
            "message": self.message,
            "recommended_queue_id": self.recommended_queue_id,
            "scenario_fired_event_id": self.scenario_fired_event_id,
            "contributing_objects": [
                _contributing_object_snapshot(
                    _normalize_contributing_object_input(
                        item,
                        parameter_name="contributing_objects",
                    )
                )
                for item in self.contributing_objects
            ],
        }

    def raw_dict(self) -> JsonObject:
        """Return the generated payload shape sent to the Alerts service."""
        payload: dict[str, Any] = {
            "scenarioId": self.scenario_id,
            "scenarioDescription": self.scenario_name or self.scenario_id,
            "scenarioOriginCode": "DEFAULT",
            "minimumScore": self.minimum_score,
            "maximumScore": self.maximum_score,
            "displayFlag": True,
            "displayTypeCode": "TEXT",
            "messageTemplateText": self.message or self.scenario_name or self.scenario_id,
        }
        if self.scenario_name is not None:
            payload["scenarioName"] = self.scenario_name
        if self.score is not None:
            payload["score"] = self.score
        if self.recommended_queue_id is not None:
            payload["recommendedQueueId"] = self.recommended_queue_id
        if self.scenario_fired_event_id is not None:
            payload["scenarioFiredEventId"] = self.scenario_fired_event_id
        if self.scenario_fired_entity is not None:
            entity_ref = _normalize_object_ref(
                self.scenario_fired_entity,
                parameter_name="scenario_fired_entity",
            )
            payload["scenarioFiredEntityType"] = entity_ref.entity_type_name
            payload["scenarioFiredEntityId"] = entity_ref.document_id
        payload.update(_wire_value_fields(self.value, self.value_type))
        if self.contributing_objects:
            payload["contributingObjects"] = [
                _build_contributing_object(
                    _normalize_contributing_object_input(
                        item,
                        parameter_name="contributing_objects",
                    )
                ).to_dict()
                for item in self.contributing_objects
            ]
        return cast(JsonObject, raw_to_python(payload))


@dataclass(frozen=True, slots=True)
class ContributingObjectInput:
    """Input model for attaching a contributing object to a new scenario-fired event."""

    object_ref: ObjectRef
    workspace: bool = True
    triggering: bool = False

    @classmethod
    def from_document(
        cls,
        document: Document,
        *,
        workspace: bool = True,
        triggering: bool = False,
    ) -> ContributingObjectInput:
        """Create a contributing-object input from a bound document.

        Args:
            document: Bound document to reference.
            workspace: Whether the object should appear in workspace context.
            triggering: Whether the object should be marked as the triggering
                contributor.

        Returns:
            A normalized contributing-object input model.
        """
        return cls(
            object_ref=ObjectRef.from_document(document),
            workspace=workspace,
            triggering=triggering,
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the contributing-object input."""
        return _contributing_object_snapshot(self)

    def raw_dict(self) -> JsonObject:
        """Return the generated payload shape sent to the Alerts service."""
        return cast(JsonObject, raw_to_python(_build_contributing_object(self).to_dict()))


def _normalize_alerting_data(
    *,
    layout: Literal["flat", "nested"],
    body: AlertingDataFlatRep | AlertingDataNestedRep | Mapping[str, Any],
) -> AlertingDataFlatRep | AlertingDataNestedRep:
    if layout == "flat":
        if isinstance(body, AlertingDataNestedRep):
            raise AlertOperationError("layout='flat' does not accept AlertingDataNestedRep")
        if isinstance(body, AlertingDataFlatRep):
            return body
        payload = dict(body)
        json_layout = payload.get("jsonLayout")
        if json_layout is not None and json_layout != "flat":
            raise AlertOperationError("layout='flat' does not accept body.jsonLayout != 'flat'")
        return AlertingDataFlatRep.from_dict(payload)

    if layout == "nested":
        if isinstance(body, AlertingDataFlatRep):
            raise AlertOperationError("layout='nested' does not accept AlertingDataFlatRep")
        if isinstance(body, AlertingDataNestedRep):
            return body
        payload = dict(body)
        json_layout = payload.get("jsonLayout")
        if json_layout is not None and json_layout != "nested":
            raise AlertOperationError("layout='nested' does not accept body.jsonLayout != 'nested'")
        return AlertingDataNestedRep.from_dict(payload)

    raise AlertOperationError("layout must be 'flat' or 'nested'")


def _check_action_type(action_type: str) -> None:
    # The code went out unchecked and the service's 4xx was the first
    # validation; the guides even named codes the published spec does not
    # define. A code outside the spec is refused before anything is sent.
    if action_type not in CREATE_PERFORM_ACTION_ACTION_TYPE_VALUES:
        published = ", ".join(sorted(CREATE_PERFORM_ACTION_ACTION_TYPE_VALUES))
        raise AlertOperationError(
            f"Unknown alert action {action_type!r}; the Alerts API defines {published}. "
            "Nothing was sent."
        )


def _request_model(body: Any, model: type[ModelT], noun: str) -> ModelT:
    """Return ``body`` as the generated request ``model``, converting a mapping.

    Args:
        body: A generated model instance or a mapping with the wire keys.
        model: The generated request class the endpoint takes.
        noun: Names the request in error messages.

    Returns:
        The request model to send.

    Raises:
        AlertOperationError: When ``body`` is neither the model nor a mapping the
            model accepts. Nothing has been sent.
    """
    # The generated builder sends a body only when it is an instance of
    # the model. A mapping left as a bodyless POST, and on a disposition it also
    # skipped every override and prompt check below.
    if isinstance(body, model):
        return body
    if isinstance(body, Mapping):
        try:
            return cast(ModelT, cast(Any, model).from_dict(dict(body)))
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise AlertOperationError(
                f"The {noun} body is not a valid {model.__name__}: {exc}. Nothing was sent."
            ) from exc
    raise AlertOperationError(
        f"The {noun} body must be a {model.__name__} or a mapping, not {type(body).__name__}. "
        "Nothing was sent."
    )


def _object_ref_snapshot(value: ObjectRef) -> dict[str, str]:
    return value.to_dict()


def _contributing_object_snapshot(value: ContributingObjectInput) -> dict[str, Any]:
    return {
        "object_ref": _object_ref_snapshot(value.object_ref),
        "workspace": value.workspace,
        "triggering": value.triggering,
    }


def _wire_value_fields(
    value: str | int | float | bool | date | datetime | None,
    value_type: ScenarioFiredEventRepValueType | str | None,
) -> dict[str, Any]:
    resolved = _resolve_sfe_value_fields(value, value_type)
    payload: dict[str, Any] = {"valueType": resolved["value_type"]}
    if resolved["value_text"] is not UNSET:
        payload["valueText"] = resolved["value_text"]
    if resolved["value_numeric"] is not UNSET:
        payload["valueNumeric"] = resolved["value_numeric"]
    if resolved["value_time_stamp"] is not UNSET:
        payload["valueTimeStamp"] = resolved["value_time_stamp"]
    if resolved["value_boolean"] is not UNSET:
        payload["valueBoolean"] = resolved["value_boolean"]
    return payload


def _normalize_object_ref(
    value: Document | ObjectRef | tuple[str, str],
    *,
    parameter_name: str,
) -> ObjectRef:
    if isinstance(value, ObjectRef):
        ref = value
    elif isinstance(value, Document):
        ref = ObjectRef.from_document(value)
    elif (
        isinstance(value, tuple)
        and len(value) == 2
        and isinstance(value[0], str)
        and isinstance(value[1], str)
    ):
        ref = ObjectRef(entity_type_name=value[0], document_id=value[1])
    else:
        raise AlertOperationError(
            f"{parameter_name} must be a Document, ObjectRef, or (entity_type_name, document_id)"
        )

    if not ref.entity_type_name or not ref.document_id:
        raise AlertOperationError(
            f"{parameter_name} must include a non-empty entity_type_name and document_id"
        )
    return ref


def _normalize_contributing_object_input(
    value: ContributingObjectInput | Document | ObjectRef | tuple[str, str],
    *,
    parameter_name: str,
) -> ContributingObjectInput:
    if isinstance(value, ContributingObjectInput):
        return value
    return ContributingObjectInput(
        object_ref=_normalize_object_ref(value, parameter_name=parameter_name)
    )


def _normalize_contributing_object_inputs(
    values: Iterable[ContributingObjectInput | Document | ObjectRef | tuple[str, str]],
    *,
    parameter_prefix: str,
) -> list[ContributingObjectInput]:
    return [
        _normalize_contributing_object_input(
            value,
            parameter_name=f"{parameter_prefix}[{index}]",
        )
        for index, value in enumerate(values)
    ]


def _build_scenario_fired_event(
    value: ScenarioFiredEventInput,
    *,
    actionable_entity: ObjectRef,
    generate_ids: bool,
    recommended_queue_id: str | None = None,
    alert_trigger_text: str | None = None,
) -> ScenarioFiredEventRep:
    if not value.scenario_id:
        raise AlertOperationError("ScenarioFiredEventInput.scenario_id is required")
    entity_ref = (
        actionable_entity
        if value.scenario_fired_entity is None
        else _normalize_object_ref(
            value.scenario_fired_entity,
            parameter_name=f"scenario_fired_events[{value.scenario_id!r}].scenario_fired_entity",
        )
    )
    scenario_fired_event_id = value.scenario_fired_event_id
    if scenario_fired_event_id is None and generate_ids:
        scenario_fired_event_id = _generated_alerting_id("sfe")
    resolved_value_fields = _resolve_sfe_value_fields(value.value, value.value_type)
    return ScenarioFiredEventRep(
        scenario_fired_event_id=scenario_fired_event_id
        if scenario_fired_event_id is not None
        else UNSET,
        scenario_fired_entity_type=entity_ref.entity_type_name,
        scenario_fired_entity_id=entity_ref.document_id,
        scenario_id=value.scenario_id,
        scenario_name=value.scenario_name if value.scenario_name is not None else UNSET,
        scenario_description=(
            value.scenario_name if value.scenario_name is not None else value.scenario_id
        ),
        scenario_origin_code="DEFAULT",
        score=value.score if value.score is not None else UNSET,
        minimum_score=value.minimum_score,
        maximum_score=value.maximum_score,
        display_flag=True,
        display_type_code="TEXT",
        value_text=resolved_value_fields["value_text"],
        value_numeric=resolved_value_fields["value_numeric"],
        value_time_stamp=resolved_value_fields["value_time_stamp"],
        value_boolean=resolved_value_fields["value_boolean"],
        value_type=resolved_value_fields["value_type"],
        message_template_text=(
            value.message
            if value.message is not None
            else alert_trigger_text or value.scenario_name or value.scenario_id
        ),
        recommended_queue_id=(
            value.recommended_queue_id
            if value.recommended_queue_id is not None
            else recommended_queue_id
            if recommended_queue_id is not None
            else UNSET
        ),
    )


def _build_contributing_object(value: ContributingObjectInput) -> ContributingObjectRep:
    return ContributingObjectRep(
        contributing_object_type=value.object_ref.entity_type_name,
        contributing_object_id=value.object_ref.document_id,
        workspace_flag=value.workspace,
        triggering_flag=value.triggering,
    )


def _generated_alerting_id(prefix: str) -> str:
    return f"{prefix[:1]}{uuid4().hex[:16]}"


def _resolve_sfe_value_fields(
    value: str | int | float | bool | date | datetime | None,
    value_type: ScenarioFiredEventRepValueType | str | None,
) -> dict[str, Any]:
    if value is None:
        if value_type is not None:
            raise AlertOperationError("ScenarioFiredEventInput.value_type requires value")
        return {
            "value_text": "True",
            "value_numeric": UNSET,
            "value_time_stamp": UNSET,
            "value_boolean": UNSET,
            "value_type": "TEXT",
        }

    normalized_type = value_type.upper() if isinstance(value_type, str) else value_type
    if normalized_type is None:
        if isinstance(value, bool):
            normalized_type = "BOOLEAN"
        elif isinstance(value, int | float) and not isinstance(value, bool):
            normalized_type = "NUMERIC"
        elif isinstance(value, datetime | date):
            normalized_type = "TIMESTAMP"
        elif isinstance(value, str):
            normalized_type = "TEXT"
        else:
            raise AlertOperationError(
                "ScenarioFiredEventInput.value must be a str, number, bool, date, or datetime"
            )

    if normalized_type == "TEXT":
        return {
            "value_text": value if isinstance(value, str) else str(value),
            "value_numeric": UNSET,
            "value_time_stamp": UNSET,
            "value_boolean": UNSET,
            "value_type": "TEXT",
        }
    if normalized_type == "NUMERIC":
        if not isinstance(value, int | float) or isinstance(value, bool):
            raise AlertOperationError(
                "ScenarioFiredEventInput.value_type='NUMERIC' requires an int or float value"
            )
        return {
            "value_text": UNSET,
            "value_numeric": float(value),
            "value_time_stamp": UNSET,
            "value_boolean": UNSET,
            "value_type": "NUMERIC",
        }
    if normalized_type == "BOOLEAN":
        if not isinstance(value, bool):
            raise AlertOperationError(
                "ScenarioFiredEventInput.value_type='BOOLEAN' requires a bool value"
            )
        return {
            "value_text": UNSET,
            "value_numeric": UNSET,
            "value_time_stamp": UNSET,
            "value_boolean": value,
            "value_type": "BOOLEAN",
        }
    if normalized_type == "TIMESTAMP":
        if isinstance(value, str):
            timestamp_value = value
        elif isinstance(value, datetime | date):
            timestamp_value = value.isoformat()
        else:
            raise AlertOperationError(
                "ScenarioFiredEventInput.value_type='TIMESTAMP' requires "
                "a str, date, or datetime value"
            )
        return {
            "value_text": UNSET,
            "value_numeric": UNSET,
            "value_time_stamp": timestamp_value,
            "value_boolean": UNSET,
            "value_type": "TIMESTAMP",
        }

    raise AlertOperationError(
        "ScenarioFiredEventInput.value_type must be one of TEXT, NUMERIC, BOOLEAN, TIMESTAMP"
    )


def _legacy_create_contributing_objects_error() -> AlertOperationError:
    return AlertOperationError(
        "alerts.create() and alerts.create_async() no longer accept top-level "
        "contributing_objects; "
        "move contributors onto each ScenarioFiredEventInput(contributing_objects=[...])"
    )


def _check_legacy_create_kwargs(legacy_kwargs: Mapping[str, Any]) -> None:
    if "contributing_objects" in legacy_kwargs:
        raise _legacy_create_contributing_objects_error()
    if legacy_kwargs:
        unexpected = ", ".join(sorted(legacy_kwargs))
        raise TypeError(f"Unexpected keyword argument(s): {unexpected}")

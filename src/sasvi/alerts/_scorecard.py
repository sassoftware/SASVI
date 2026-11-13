# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alert scores and scorecards.

Holds :class:`AlertingScore`, and :class:`AlertScorecard` with its per-entity
:class:`EntityScenarioScore`. Both :class:`Alert` and :class:`AlertingEvent`
return them.
"""

from __future__ import annotations

import builtins
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, cast

from .._generated.alerts.models.entity_scenarios_rep import EntityScenariosRep
from .._generated.alerts.models.score_card_rep import ScoreCardRep
from .._generated.alerts.models.score_rep import ScoreRep
from .._typing import JsonObject, JsonValue
from ..api import AlertsAPI
from ..documents import DocumentCollection
from ..handles import (
    RawBackedHandle,
    raw_bool,
    raw_int,
    raw_list,
    raw_str,
)
from ._records import _as_extended_scenario_fired_event
from ._scenario_events import ScenarioFiredEvent

if TYPE_CHECKING:
    pass


class AlertingScore(RawBackedHandle):
    """One score calculation recorded for an alerting event.

    Args:
        raw: Generated ``ScoreRep`` payload or an equivalent mapping.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links"})

    def __init__(self, raw: ScoreRep | Mapping[str, Any]) -> None:
        """Wrap one score payload.

        Args:
            raw: Generated ``ScoreRep`` payload or an equivalent mapping.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a concise representation keyed on id, event, and score."""
        return (
            "AlertingScore("
            f"id={self.id!r}, "
            f"alerting_event_id={self.alerting_event_id!r}, "
            f"score={self.score!r})"
        )

    @property
    def id(self) -> str | None:
        """The score record's identifier."""
        return raw_str(self.raw, "score_id", "scoreId")

    @property
    def alerting_event_id(self) -> str | None:
        """The identifier of the alerting event the score belongs to."""
        return raw_str(self.raw, "alerting_event_id", "alertingEventId")

    @property
    def score(self) -> int | None:
        """The calculated score."""
        return raw_int(self.raw, "score")

    @property
    def scenario_fired_event_ids(self) -> builtins.list[str]:
        """Identifiers of the scenario-fired events that contributed to the score."""
        items = raw_list(self.raw, "scenario_fired_event_ids", "scenarioFiredEventIds") or []
        return [item for item in items if isinstance(item, str)]

    @property
    def suppressed_scenario_fired_event_ids(self) -> builtins.list[str]:
        """Identifiers of the scenario-fired events suppressed from the score."""
        items = (
            raw_list(
                self.raw,
                "suppressed_scenario_fired_event_ids",
                "suppressedScenarioFiredEventIds",
            )
            or []
        )
        return [item for item in items if isinstance(item, str)]

    @property
    def calculated(self) -> bool | None:
        """Whether the score was calculated by the service rather than received."""
        return raw_bool(self.raw, "score_calculated_flag", "scoreCalculatedFlag")

    @property
    def created_at(self) -> str | None:
        """The timestamp the score was recorded at."""
        return raw_str(self.raw, "creation_time_stamp", "creationTimeStamp")

    @property
    def created_by(self) -> str | None:
        """The user or process that recorded the score."""
        return raw_str(self.raw, "created_by", "createdBy")

    @property
    def updated_at(self) -> str | None:
        """The timestamp the score was last modified at."""
        return raw_str(self.raw, "modified_time_stamp", "modifiedTimeStamp")

    @property
    def updated_by(self) -> str | None:
        """The user or process that last modified the score."""
        return raw_str(self.raw, "modified_by", "modifiedBy")

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the score."""
        return {
            "id": self.id,
            "alerting_event_id": self.alerting_event_id,
            "score": self.score,
            "scenario_fired_event_ids": cast(JsonValue, self.scenario_fired_event_ids),
            "suppressed_scenario_fired_event_ids": cast(
                JsonValue, self.suppressed_scenario_fired_event_ids
            ),
            "calculated": self.calculated,
            "created_at": self.created_at,
            "created_by": self.created_by,
            "updated_at": self.updated_at,
            "updated_by": self.updated_by,
        }


class EntityScenarioScore(RawBackedHandle):
    """Scorecard block for one entity: the scenario-fired events that scored it.

    Args:
        raw: Generated ``EntityScenariosRep`` payload or an equivalent mapping.
        alerts_api: Generated Alerts API namespace used to bind the events.
        documents: Bound document collection used for hydration helpers.
        alert_id: Identifier of the alert the scorecard belongs to, when known.
        alerting_event_id: Identifier of the scored alerting event, when known.
        domain_id: Domain identifier used for productivity metadata lookups.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links"})

    def __init__(
        self,
        *,
        raw: EntityScenariosRep | Mapping[str, Any],
        alerts_api: AlertsAPI,
        documents: DocumentCollection,
        alert_id: str | None,
        alerting_event_id: str | None,
        domain_id: str | None,
    ) -> None:
        """Bind one entity block of a scorecard.

        Args:
            raw: Generated ``EntityScenariosRep`` payload or an equivalent mapping.
            alerts_api: Generated Alerts API namespace used to bind the events.
            documents: Bound document collection used for hydration helpers.
            alert_id: Identifier of the alert the scorecard belongs to, when known.
            alerting_event_id: Identifier of the scored alerting event, when known.
            domain_id: Domain identifier used for productivity metadata lookups.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_alerts_api", alerts_api)
        object.__setattr__(self, "_documents", documents)
        object.__setattr__(self, "_alert_id", alert_id)
        object.__setattr__(self, "_alerting_event_id", alerting_event_id)
        object.__setattr__(self, "_domain_id", domain_id)

    def __repr__(self) -> str:
        """Return a concise representation keyed on the entity."""
        return (
            "EntityScenarioScore("
            f"entity_type={self.entity_type!r}, "
            f"entity_id={self.entity_id!r}, "
            f"entity_label={self.entity_label!r})"
        )

    @property
    def entity_id(self) -> str | None:
        """The document id of the scored entity."""
        return raw_str(self.raw, "entity_id", "entityId")

    @property
    def entity_label(self) -> str | None:
        """The display label of the scored entity."""
        return raw_str(self.raw, "entity_label", "entityLabel")

    @property
    def entity_type(self) -> str | None:
        """The entity type of the scored entity."""
        return raw_str(self.raw, "entity_type", "entityType")

    @property
    def scenarios(self) -> builtins.list[ScenarioFiredEvent]:
        """The scenario-fired events that scored this entity, as bound events."""
        alert_id = cast(str | None, object.__getattribute__(self, "_alert_id"))
        items = raw_list(self.raw, "scenarios") or []
        return [
            ScenarioFiredEvent(
                alerts_api=cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")),
                documents=cast(DocumentCollection, object.__getattribute__(self, "_documents")),
                alert_id=alert_id,
                alerting_event_id=cast(
                    str | None, object.__getattribute__(self, "_alerting_event_id")
                ),
                domain_id=cast(str | None, object.__getattribute__(self, "_domain_id")),
                snapshot=_as_extended_scenario_fired_event(item, alert_id=alert_id),
            )
            for item in items
        ]

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the entity block."""
        return {
            "entity_id": self.entity_id,
            "entity_label": self.entity_label,
            "entity_type": self.entity_type,
            "scenarios": [event.to_dict() for event in self.scenarios],
        }


class AlertScorecard(RawBackedHandle):
    """Explanation of an alert score: range, description, and per-entity scenarios.

    Args:
        raw: Generated ``ScoreCardRep`` payload or an equivalent mapping.
        alerts_api: Generated Alerts API namespace used to bind the events.
        documents: Bound document collection used for hydration helpers.
        alert_id: Identifier of the alert the scorecard belongs to, when known.
        alerting_event_id: Identifier of the scored alerting event, when known.
        domain_id: Domain identifier used for productivity metadata lookups.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links"})

    def __init__(
        self,
        *,
        raw: ScoreCardRep | Mapping[str, Any],
        alerts_api: AlertsAPI,
        documents: DocumentCollection,
        alert_id: str | None,
        alerting_event_id: str | None,
        domain_id: str | None,
    ) -> None:
        """Bind a scorecard payload.

        Args:
            raw: Generated ``ScoreCardRep`` payload or an equivalent mapping.
            alerts_api: Generated Alerts API namespace used to bind the events.
            documents: Bound document collection used for hydration helpers.
            alert_id: Identifier of the alert the scorecard belongs to, when known.
            alerting_event_id: Identifier of the scored alerting event, when known.
            domain_id: Domain identifier used for productivity metadata lookups.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_alerts_api", alerts_api)
        object.__setattr__(self, "_documents", documents)
        object.__setattr__(self, "_alert_id", alert_id)
        object.__setattr__(self, "_alerting_event_id", alerting_event_id)
        object.__setattr__(self, "_domain_id", domain_id)

    def __repr__(self) -> str:
        """Return a concise representation keyed on score and range."""
        return (
            "AlertScorecard("
            f"score={self.score!r}, "
            f"range_low={self.range_low!r}, "
            f"range_high={self.range_high!r})"
        )

    @property
    def score(self) -> int | None:
        """The overall score the card explains."""
        return raw_int(self.raw, "score")

    @property
    def range_low(self) -> int | None:
        """The lower bound of the score range."""
        return raw_int(self.raw, "score_range_low", "scoreRangeLow")

    @property
    def range_high(self) -> int | None:
        """The upper bound of the score range."""
        return raw_int(self.raw, "score_range_high", "scoreRangeHigh")

    @property
    def description(self) -> str | None:
        """The service's textual description of the score."""
        return raw_str(self.raw, "score_description", "scoreDescription")

    @property
    def entity_scenarios(self) -> builtins.list[EntityScenarioScore]:
        """Per-entity blocks listing the scenario-fired events that scored each entity."""
        items = raw_list(self.raw, "entity_scenarios", "entityScenarios") or []
        return [
            EntityScenarioScore(
                raw=cast(Any, item),
                alerts_api=cast(AlertsAPI, object.__getattribute__(self, "_alerts_api")),
                documents=cast(DocumentCollection, object.__getattribute__(self, "_documents")),
                alert_id=cast(str | None, object.__getattribute__(self, "_alert_id")),
                alerting_event_id=cast(
                    str | None, object.__getattribute__(self, "_alerting_event_id")
                ),
                domain_id=cast(str | None, object.__getattribute__(self, "_domain_id")),
            )
            for item in items
        ]

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the scorecard."""
        return {
            "score": self.score,
            "range_low": self.range_low,
            "range_high": self.range_high,
            "description": self.description,
            "entity_scenarios": [block.to_dict() for block in self.entity_scenarios],
        }

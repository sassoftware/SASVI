# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public alerts surface.

Re-exports the curated public types from the private ``sasvi.alerts``
submodules that define them. Everything that should appear in user code lives
here and in ``sasvi.alerts.__init__``.
"""

from ..errors import AlertNotFoundError, AlertOperationError
from ._alert import Alert, AlertingEvent
from ._audit import (
    AlertAuditManager,
    AlertHistoryAction,
    AlertHistoryActionDetail,
    AlertHistoryActionType,
    AlertVersionSummary,
)
from ._dispositions import (
    AlertDispositionResult,
    AlertScenarioDispositionInput,
    DispositionResponseRecord,
)
from ._inputs import ContributingObjectInput, ObjectRef, ScenarioFiredEventInput
from ._records import ProductivityRatingOption, ScenarioFiredEventDetail, ScenarioProductivityOption
from ._scenario_events import ScenarioFiredEvent, ScenarioFiredEventsManager
from ._scorecard import AlertingScore, AlertScorecard, EntityScenarioScore
from ._services import AlertingEventsService, AlertsService

__all__ = [
    "Alert",
    "AlertAuditManager",
    "AlertDispositionResult",
    "AlertHistoryAction",
    "AlertHistoryActionDetail",
    "AlertHistoryActionType",
    "AlertNotFoundError",
    "AlertOperationError",
    "AlertScenarioDispositionInput",
    "AlertScorecard",
    "AlertVersionSummary",
    "AlertingEvent",
    "AlertingEventsService",
    "AlertingScore",
    "AlertsService",
    "ContributingObjectInput",
    "DispositionResponseRecord",
    "EntityScenarioScore",
    "ObjectRef",
    "ProductivityRatingOption",
    "ScenarioFiredEvent",
    "ScenarioFiredEventDetail",
    "ScenarioFiredEventInput",
    "ScenarioFiredEventsManager",
    "ScenarioProductivityOption",
]

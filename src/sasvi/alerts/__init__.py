# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public surface for the alerts feature layer.

Re-exports the alert and alerting-event models, the scenario-fired event and
disposition input/result types, the audit-trail and scorecard records, and
the :class:`AlertsService` / :class:`AlertingEventsService` handles so callers
can import them from ``sasvi.alerts`` without reaching into private submodules.
"""

from .service import (
    Alert,
    AlertAuditManager,
    AlertDispositionResult,
    AlertHistoryAction,
    AlertHistoryActionDetail,
    AlertHistoryActionType,
    AlertingEvent,
    AlertingEventsService,
    AlertingScore,
    AlertNotFoundError,
    AlertOperationError,
    AlertScenarioDispositionInput,
    AlertScorecard,
    AlertsService,
    AlertVersionSummary,
    ContributingObjectInput,
    DispositionResponseRecord,
    EntityScenarioScore,
    ObjectRef,
    ProductivityRatingOption,
    ScenarioFiredEvent,
    ScenarioFiredEventDetail,
    ScenarioFiredEventInput,
    ScenarioFiredEventsManager,
    ScenarioProductivityOption,
)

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

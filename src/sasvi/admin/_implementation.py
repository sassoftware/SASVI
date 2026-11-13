# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Handwritten admin/config service layer for SAS Visual Investigator.

Curated record wrappers, configuration bundle handling, and the per-object
admin services (entities, relationships, queues, domains, strategies, alert
dispositions, and related SAND/alerts configuration) that sit over the
generated datahub, SAND, and alerts clients.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from ..reference_lists import ReferenceListsService
from ..workflows.service import WorkflowDefinitionsService

if TYPE_CHECKING:
    from ..documents import DocumentCollection
from ._alert_metadata import (
    AlertActionsService,
    AlertingEventMetadataService,
    AlertMetadataService,
    ScenariosService,
    ScenarioTagsService,
)
from ._catalog import IconsService, SearchTypesService, SolutionsService
from ._conditions import (
    ConditionsService,
    ConfiguredConditionRecord,
    DocumentConditionEvaluationResult,
)
from ._config import ConfigService
from ._configuration import (
    AlertsConfigurationPackage,
    AlertsPackageService,
    ConfigurationBundle,
    ConfigurationComponentImportResult,
    ConfigurationImportResult,
    SandConfigurationPackage,
)
from ._data_stores import (
    DataStoresService,
    EnrichmentFieldInput,
    EnrichmentFieldsService,
    RoutingRuleInput,
    RoutingRulesService,
    TransactionTypesService,
    TriageDefinitionInput,
    TriageDefinitionsService,
)
from ._dispositions import (
    AlertDispositionDocumentFieldRequirement,
    AlertDispositionInput,
    AlertDispositionOption,
    AlertDispositionRequirements,
    AlertDispositionsService,
)
from ._domains import DomainInput, DomainRecord, DomainsService
from ._entity_types import (
    EntityEventFieldSources,
    EntityEventItem,
    EntityFieldCatalog,
    EntityTypeFieldRecord,
    EntityTypeRecord,
    EntityTypesService,
    EntityTypeSummaryRecord,
)
from ._event_metadata import EntityEventMetadataProvider
from ._indexing import (
    IndexFormatVersion,
    IndexingJob,
    IndexingRequest,
    IndexingService,
    IndexingTaskStatus,
    IndexOperationResult,
    RelationshipIndexTarget,
    SearchIndex,
    TypeIndexStatus,
)
from ._logic_expressions import (
    LogicExpressionInput,
    LogicExpressionRecord,
    LogicExpressionsService,
)
from ._queues import QueueInput, QueueRecord, QueuesService
from ._relationship_types import (
    RelationshipTypeFieldRecord,
    RelationshipTypeRecord,
    RelationshipTypesService,
)
from ._shapes import ShapesService
from ._strategies import (
    QueueMetricsRecord,
    ScenarioRecord,
    StrategiesService,
    StrategyInput,
    StrategyRecord,
)
from ._suppressed_scenarios import (
    SuppressedScenarioInput,
    SuppressedScenarioRecord,
    SuppressedScenariosService,
)
from ._synonyms import SynonymsService
from ._transport import TransportArchive, TransportImportResult, TransportService

logger = logging.getLogger(__name__)


class ConfigDomain:
    """Grouped access to configuration and admin-oriented services.

    The config domain collects reference lists, metadata APIs, and several direct service-shaped
    admin helpers under `client.admin`.

    Args:
        datahub_api: Generated Data Hub namespace.
        sand_api: Generated SAND namespace.
        alerts_api: Generated alerts namespace.
        workflows_api: Generated workflows namespace.
        transport_api: Generated transport namespace, if available.
    """

    reference_lists: ReferenceListsService
    entity_types: EntityTypesService
    relationship_types: RelationshipTypesService
    search_types: SearchTypesService
    conditions: ConditionsService
    data_stores: DataStoresService
    icons: IconsService
    solutions: SolutionsService
    transaction_types: TransactionTypesService
    queues: QueuesService
    domains: DomainsService
    strategies: StrategiesService
    scenarios: ScenariosService
    scenario_tags: ScenarioTagsService
    triage_definitions: TriageDefinitionsService
    routing_rules: RoutingRulesService
    enrichment_fields: EnrichmentFieldsService
    alert_actions: AlertActionsService
    alert_dispositions: AlertDispositionsService
    alert_metadata: AlertMetadataService
    alerting_event_metadata: AlertingEventMetadataService
    alerts_package: AlertsPackageService
    workflows: WorkflowDefinitionsService
    shapes: ShapesService
    synonyms: SynonymsService
    transport: TransportService
    config: ConfigService
    indexing: IndexingService
    suppressed_scenarios: SuppressedScenariosService
    logic_expressions: LogicExpressionsService

    def __init__(
        self,
        *,
        datahub_api: Any,
        sand_api: Any,
        alerts_api: Any,
        workflows_api: Any,
        transport_api: Any | None = None,
        documents: DocumentCollection | None = None,
    ) -> None:
        """Construct the admin domain and its per-object sub-managers.

        Args:
            datahub_api: Generated Data Hub API namespace.
            sand_api: Generated SAND API namespace.
            alerts_api: Generated Alerts API namespace.
            workflows_api: Generated Workflows API namespace.
            transport_api: Generated Transport API namespace. Optional so the
                domain can be built without it; ``transport`` calls then raise
                ``AdminOperationError``.
            documents: Bound document collection handed to workflow
                definitions, so processes started from ``workflows`` can write
                document fields from their tasks. Optional; without it those
                task updates raise ``WorkflowOperationError``.
        """
        self.reference_lists = ReferenceListsService(datahub_api=datahub_api)
        self.search_types = SearchTypesService(sand_api=sand_api)
        self.entity_types = EntityTypesService(
            datahub_api=datahub_api,
            reference_lists_service=self.reference_lists,
            search_types_service=self.search_types,
        )
        self.relationship_types = RelationshipTypesService(datahub_api=datahub_api)

        self.conditions = ConditionsService(datahub_api=datahub_api)
        self.data_stores = DataStoresService(api=datahub_api)
        self.icons = IconsService(datahub_api=datahub_api)
        self.solutions = SolutionsService(datahub_api=datahub_api)
        self.transaction_types = TransactionTypesService(api=datahub_api)

        self.queues = QueuesService(api=alerts_api)
        self.domains = DomainsService(api=alerts_api)
        self.strategies = StrategiesService(api=alerts_api)
        self.scenarios = ScenariosService(alerts_api=alerts_api)
        self.scenario_tags = ScenarioTagsService(api=alerts_api)
        self.triage_definitions = TriageDefinitionsService(api=alerts_api)
        self.routing_rules = RoutingRulesService(api=alerts_api)
        self.enrichment_fields = EnrichmentFieldsService(api=alerts_api)
        self.alert_actions = AlertActionsService(alerts_api=alerts_api)
        self.alert_dispositions = AlertDispositionsService(
            api=alerts_api,
            reference_lists_service=self.reference_lists,
            entity_types_service=self.entity_types,
        )
        self.alert_metadata = AlertMetadataService(alerts_api=alerts_api)
        self.alerting_event_metadata = AlertingEventMetadataService(alerts_api=alerts_api)
        self.alerts_package = AlertsPackageService(alerts_api=alerts_api)
        # Without the documents collection, definitions reached through
        # client.admin.workflows started processes whose tasks could not write
        # document fields, unlike the same definition via client.workflows.
        self.workflows = WorkflowDefinitionsService(
            workflows_api=workflows_api, documents=documents
        )
        self.shapes = ShapesService(sand_api=sand_api)
        self.synonyms = SynonymsService(sand_api=sand_api)
        self.transport = TransportService(transport_api=transport_api)
        self.config = ConfigService(
            sand_api=sand_api, alerts_api=alerts_api, transport=self.transport
        )
        self.indexing = IndexingService(datahub_api=datahub_api, sand_api=sand_api)
        self.suppressed_scenarios = SuppressedScenariosService(api=alerts_api)
        self.logic_expressions = LogicExpressionsService(api=alerts_api)

    _MANAGERS: tuple[str, ...] = (
        "reference_lists",
        "entity_types",
        "relationship_types",
        "search_types",
        "conditions",
        "data_stores",
        "icons",
        "solutions",
        "transaction_types",
        "queues",
        "domains",
        "strategies",
        "scenarios",
        "scenario_tags",
        "triage_definitions",
        "routing_rules",
        "enrichment_fields",
        "alert_actions",
        "alert_dispositions",
        "alert_metadata",
        "alerting_event_metadata",
        "alerts_package",
        "workflows",
        "shapes",
        "synonyms",
        "transport",
        "config",
        "indexing",
        "suppressed_scenarios",
        "logic_expressions",
    )

    def __repr__(self) -> str:
        """Return a debug representation."""
        return f"ConfigDomain(managers={len(self._MANAGERS)})"

    def managers(self) -> list[str]:
        """Return the names of every sub-manager exposed on this domain.

        Useful when exploring the admin surface in a REPL: every name here is a
        directly-accessible attribute (e.g. ``client.admin.entity_types``).
        """
        return list(self._MANAGERS)


__all__ = [
    "AlertActionsService",
    "AlertDispositionDocumentFieldRequirement",
    "AlertDispositionInput",
    "AlertDispositionOption",
    "AlertDispositionRequirements",
    "AlertDispositionsService",
    "AlertMetadataService",
    "AlertingEventMetadataService",
    "AlertsConfigurationPackage",
    "AlertsPackageService",
    "ConditionsService",
    "ConfigDomain",
    "ConfigService",
    "ConfigurationBundle",
    "ConfigurationComponentImportResult",
    "ConfigurationImportResult",
    "ConfiguredConditionRecord",
    "DataStoresService",
    "DocumentConditionEvaluationResult",
    "DomainInput",
    "DomainRecord",
    "DomainsService",
    "EnrichmentFieldInput",
    "EnrichmentFieldsService",
    "EntityEventFieldSources",
    "EntityEventItem",
    "EntityEventMetadataProvider",
    "EntityFieldCatalog",
    "EntityTypeFieldRecord",
    "EntityTypeRecord",
    "EntityTypeSummaryRecord",
    "EntityTypesService",
    "IconsService",
    "IndexFormatVersion",
    "IndexOperationResult",
    "TypeIndexStatus",
    "IndexingJob",
    "IndexingRequest",
    "IndexingService",
    "IndexingTaskStatus",
    "LogicExpressionInput",
    "LogicExpressionRecord",
    "LogicExpressionsService",
    "QueueInput",
    "QueueMetricsRecord",
    "QueueRecord",
    "QueuesService",
    "RelationshipIndexTarget",
    "RelationshipTypeFieldRecord",
    "RelationshipTypeRecord",
    "RelationshipTypesService",
    "RoutingRuleInput",
    "RoutingRulesService",
    "SandConfigurationPackage",
    "ScenarioRecord",
    "ScenarioTagsService",
    "ScenariosService",
    "SearchIndex",
    "SearchTypesService",
    "SolutionsService",
    "StrategiesService",
    "StrategyInput",
    "StrategyRecord",
    "SuppressedScenarioInput",
    "SuppressedScenarioRecord",
    "SuppressedScenariosService",
    "TransactionTypesService",
    "TransportArchive",
    "TransportImportResult",
    "TransportService",
    "TriageDefinitionInput",
    "TriageDefinitionsService",
]

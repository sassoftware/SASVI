# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Contains all the data models used in inputs/outputs"""

# This file is rewritten by tools/generate_sdk (write_lazy_models_init). A model
# is imported the first time it is named, not when the package is.

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .action_request import ActionRequest
    from .action_request_action_type import ActionRequestActionType
    from .action_request_collection_rep import ActionRequestCollectionRep
    from .action_request_rep import ActionRequestRep
    from .action_response_rep import ActionResponseRep
    from .active_scenario_fired_event_collection_rep import ActiveScenarioFiredEventCollectionRep
    from .active_scenario_fired_event_rep import ActiveScenarioFiredEventRep
    from .active_scenario_fired_event_rep_message_values_json import ActiveScenarioFiredEventRepMessageValuesJson
    from .active_scenario_fired_event_rep_replication_policy import ActiveScenarioFiredEventRepReplicationPolicy
    from .alert_collection_rep import AlertCollectionRep
    from .alert_disposition_rep import AlertDispositionRep
    from .alert_rep import AlertRep
    from .alert_rep_disposition_data_json import AlertRepDispositionDataJson
    from .alert_rep_enrichment_json import AlertRepEnrichmentJson
    from .alert_rescore_request_rep import AlertRescoreRequestRep
    from .alert_rescore_result import AlertRescoreResult
    from .alert_rescore_result_collection_rep import AlertRescoreResultCollectionRep
    from .alert_version_summary_collection_rep import AlertVersionSummaryCollectionRep
    from .alert_version_summary_rep import AlertVersionSummaryRep
    from .alerting_data_flat_rep import AlertingDataFlatRep
    from .alerting_data_flat_rep_enrichment_item import AlertingDataFlatRepEnrichmentItem
    from .alerting_data_nested_rep import AlertingDataNestedRep
    from .alerting_event_collection_rep import AlertingEventCollectionRep
    from .alerting_event_field_description_collection_rep import AlertingEventFieldDescriptionCollectionRep
    from .alerting_event_field_description_rep import AlertingEventFieldDescriptionRep
    from .alerting_event_in_flat_alerting_data_rep import AlertingEventInFlatAlertingDataRep
    from .alerting_event_in_flat_alerting_data_rep_enrichment import AlertingEventInFlatAlertingDataRepEnrichment
    from .alerting_event_in_nested_alerting_data_rep import AlertingEventInNestedAlertingDataRep
    from .alerting_event_in_nested_alerting_data_rep_enrichment import AlertingEventInNestedAlertingDataRepEnrichment
    from .alerting_event_nested_collection_rep import AlertingEventNestedCollectionRep
    from .alerting_event_nested_rep import AlertingEventNestedRep
    from .alerting_event_nested_rep_enrichment import AlertingEventNestedRepEnrichment
    from .alerting_event_rep import AlertingEventRep
    from .alerting_event_rep_enrichment import AlertingEventRepEnrichment
    from .base_collection_2 import BaseCollection2
    from .contributing_object_flat_rep import ContributingObjectFlatRep
    from .contributing_object_rep import ContributingObjectRep
    from .create_alerting_events_from_flat_and_nested_accept_item import CreateAlertingEventsFromFlatAndNestedAcceptItem
    from .create_domains_accept_item import CreateDomainsAcceptItem
    from .create_logic_expression_accept_item import CreateLogicExpressionAcceptItem
    from .create_perform_action_action_type import CreatePerformActionActionType
    from .create_perform_actions_action_type import CreatePerformActionsActionType
    from .create_queue_accept_item import CreateQueueAcceptItem
    from .create_rescore_alerts_accept import CreateRescoreAlertsAccept
    from .create_rescore_alerts_content_type import CreateRescoreAlertsContentType
    from .create_routing_rules_accept_item import CreateRoutingRulesAcceptItem
    from .create_scenario_tags_accept_item import CreateScenarioTagsAcceptItem
    from .create_strategy_accept_item import CreateStrategyAcceptItem
    from .create_triage_definitions_accept_item import CreateTriageDefinitionsAcceptItem
    from .data_field import DataField
    from .detailed_history_action import DetailedHistoryAction
    from .detailed_history_action_type import DetailedHistoryActionType
    from .disposition_request import DispositionRequest
    from .disposition_request_document_fields import DispositionRequestDocumentFields
    from .disposition_request_document_labels_ids import DispositionRequestDocumentLabelsIds
    from .disposition_request_relationships_labels_name import DispositionRequestRelationshipsLabelsName
    from .disposition_request_rest_fields import DispositionRequestRestFields
    from .disposition_response_collection_rep import DispositionResponseCollectionRep
    from .disposition_response_rep import DispositionResponseRep
    from .dispositionqueue_rep import DispositionqueueRep
    from .domain_collection_rep import DomainCollectionRep
    from .domain_node import DomainNode
    from .domain_node_collection_rep import DomainNodeCollectionRep
    from .domain_rep import DomainRep
    from .domain_rep_sfe_disposition_reason_productivity_mapping_json import DomainRepSfeDispositionReasonProductivityMappingJson
    from .enriched_document import EnrichedDocument
    from .enriched_document_collection_rep import EnrichedDocumentCollectionRep
    from .enriched_document_wrapper import EnrichedDocumentWrapper
    from .enrichment_field_collection_rep import EnrichmentFieldCollectionRep
    from .enrichment_field_rep import EnrichmentFieldRep
    from .entity_handle import EntityHandle
    from .entity_scenarios_rep import EntityScenariosRep
    from .entity_style_dto import EntityStyleDTO
    from .error_2 import Error2
    from .extended_scenario_fired_event_collection_rep import ExtendedScenarioFiredEventCollectionRep
    from .extended_scenario_fired_event_rep import ExtendedScenarioFiredEventRep
    from .extended_scenario_fired_event_rep_message_values_json import ExtendedScenarioFiredEventRepMessageValuesJson
    from .extended_scenario_fired_event_rep_replication_policy import ExtendedScenarioFiredEventRepReplicationPolicy
    from .extended_scenario_fired_event_rep_value import ExtendedScenarioFiredEventRepValue
    from .failed_disposition_rep import FailedDispositionRep
    from .field_description_collection_rep import FieldDescriptionCollectionRep
    from .field_description_rep import FieldDescriptionRep
    from .field_values import FieldValues
    from .file_category import FileCategory
    from .filtered_for_user_query_rep import FilteredForUserQueryRep
    from .get_alert_metrics_response_200_item import GetAlertMetricsResponse200Item
    from .get_all_replicated_objects_accept_item import GetAllReplicatedObjectsAcceptItem
    from .get_all_scenario_dispositions_accept_item import GetAllScenarioDispositionsAcceptItem
    from .get_all_strategies_accept_item import GetAllStrategiesAcceptItem
    from .get_assignment_details_report_accept_item import GetAssignmentDetailsReportAcceptItem
    from .get_assignment_summary_report_accept_item import GetAssignmentSummaryReportAcceptItem
    from .get_assignment_users_report_accept_item import GetAssignmentUsersReportAcceptItem
    from .get_base_history_action_types_accept_item import GetBaseHistoryActionTypesAcceptItem
    from .get_base_summarized_history_actions_accept_item import GetBaseSummarizedHistoryActionsAcceptItem
    from .get_collection_accept_item import GetCollectionAcceptItem
    from .get_collection_routing_rules_accept_item import GetCollectionRoutingRulesAcceptItem
    from .get_disposition_history_details_report_accept_item import GetDispositionHistoryDetailsReportAcceptItem
    from .get_disposition_history_summary_report_accept_item import GetDispositionHistorySummaryReportAcceptItem
    from .get_disposition_history_users_report_accept_item import GetDispositionHistoryUsersReportAcceptItem
    from .get_dispositions_all_accept_item import GetDispositionsAllAcceptItem
    from .get_dispositions_for_alert_accept_item import GetDispositionsForAlertAcceptItem
    from .get_dispositions_for_strategy_accept_item import GetDispositionsForStrategyAcceptItem
    from .get_domain_queues_accept_item import GetDomainQueuesAcceptItem
    from .get_domains_accept_item import GetDomainsAcceptItem
    from .get_enrichment_fields_accept_item import GetEnrichmentFieldsAcceptItem
    from .get_executions_accept_item import GetExecutionsAcceptItem
    from .get_extended_scenario_fired_events_accept_item import GetExtendedScenarioFiredEventsAcceptItem
    from .get_filtered_alert_metrics_response_200_item import GetFilteredAlertMetricsResponse200Item
    from .get_personal_metrics_by_strategy_response_200_item import GetPersonalMetricsByStrategyResponse200Item
    from .get_personal_metrics_response_200_item import GetPersonalMetricsResponse200Item
    from .get_queues_accept_item import GetQueuesAcceptItem
    from .get_scenario_tags_accept_item import GetScenarioTagsAcceptItem
    from .get_strategies_by_domain_accept_item import GetStrategiesByDomainAcceptItem
    from .get_strategy_metrics_by_domain_response_200_item import GetStrategyMetricsByDomainResponse200Item
    from .get_summary_hierarchy_accept_item import GetSummaryHierarchyAcceptItem
    from .get_tags_accept_item import GetTagsAcceptItem
    from .get_triage_definitions_accept_item import GetTriageDefinitionsAcceptItem
    from .get_user_assignment_hierarchy_accept_item import GetUserAssignmentHierarchyAcceptItem
    from .get_user_disposition_hierarchy_accept_item import GetUserDispositionHierarchyAcceptItem
    from .group_user_assignment_report import GroupUserAssignmentReport
    from .group_user_report import GroupUserReport
    from .headers_for_all_scenario_dispositions_accept_item import HeadersForAllScenarioDispositionsAcceptItem
    from .headers_for_assignment_details_report_accept_item import HeadersForAssignmentDetailsReportAcceptItem
    from .headers_for_assignment_summary_report_accept_item import HeadersForAssignmentSummaryReportAcceptItem
    from .headers_for_assignment_users_report_accept_item import HeadersForAssignmentUsersReportAcceptItem
    from .headers_for_base_history_action_types_accept_item import HeadersForBaseHistoryActionTypesAcceptItem
    from .headers_for_base_summarized_history_actions_accept_item import HeadersForBaseSummarizedHistoryActionsAcceptItem
    from .headers_for_disposition_history_details_report_accept_item import HeadersForDispositionHistoryDetailsReportAcceptItem
    from .headers_for_disposition_history_summary_report_accept_item import HeadersForDispositionHistorySummaryReportAcceptItem
    from .headers_for_disposition_history_users_report_accept_item import HeadersForDispositionHistoryUsersReportAcceptItem
    from .headers_for_dispositions_all_accept_item import HeadersForDispositionsAllAcceptItem
    from .headers_for_dispositions_for_alert_accept_item import HeadersForDispositionsForAlertAcceptItem
    from .headers_for_dispositions_for_strategy_accept_item import HeadersForDispositionsForStrategyAcceptItem
    from .headers_for_domain_queues_accept_item import HeadersForDomainQueuesAcceptItem
    from .headers_for_extended_scenario_fired_events_accept_item import HeadersForExtendedScenarioFiredEventsAcceptItem
    from .headers_for_scenario_tags_accept_item import HeadersForScenarioTagsAcceptItem
    from .headers_for_strategies_by_domain_accept_item import HeadersForStrategiesByDomainAcceptItem
    from .headers_for_summary_hierarchy_accept_item import HeadersForSummaryHierarchyAcceptItem
    from .headers_for_user_assignment_hierarchy_accept_item import HeadersForUserAssignmentHierarchyAcceptItem
    from .headers_for_user_disposition_hierarchy_accept_item import HeadersForUserDispositionHierarchyAcceptItem
    from .history_action_details import HistoryActionDetails
    from .history_action_type import HistoryActionType
    from .history_action_type_collection_rep import HistoryActionTypeCollectionRep
    from .job_id_rep import JobIdRep
    from .link import Link
    from .localized_description import LocalizedDescription
    from .localized_label import LocalizedLabel
    from .logic_expression_collection_rep import LogicExpressionCollectionRep
    from .logic_expression_rep import LogicExpressionRep
    from .queue_collection_rep import QueueCollectionRep
    from .queue_metrics_rep import QueueMetricsRep
    from .queue_node import QueueNode
    from .queue_rep import QueueRep
    from .relationship import Relationship
    from .replicated_object_collection_rep import ReplicatedObjectCollectionRep
    from .replicated_object_rep import ReplicatedObjectRep
    from .replicated_object_rep_replicated_object_json_doc import ReplicatedObjectRepReplicatedObjectJsonDoc
    from .report_user_date_query_rep import ReportUserDateQueryRep
    from .report_user_details_date_query_rep import ReportUserDetailsDateQueryRep
    from .report_user_details_query_rep import ReportUserDetailsQueryRep
    from .report_user_query_collection_rep import ReportUserQueryCollectionRep
    from .report_user_query_rep import ReportUserQueryRep
    from .response_entity import ResponseEntity
    from .response_entity_status import ResponseEntityStatus
    from .routing_rule_collection_rep import RoutingRuleCollectionRep
    from .routing_rule_rep import RoutingRuleRep
    from .scenario_collection_rep import ScenarioCollectionRep
    from .scenario_disposition_collection_rep import ScenarioDispositionCollectionRep
    from .scenario_disposition_rep import ScenarioDispositionRep
    from .scenario_disposition_summary_rep import ScenarioDispositionSummaryRep
    from .scenario_disposition_summary_request_rep import ScenarioDispositionSummaryRequestRep
    from .scenario_fired_event_bulk_disposition_rep import ScenarioFiredEventBulkDispositionRep
    from .scenario_fired_event_disposition_collection_rep import ScenarioFiredEventDispositionCollectionRep
    from .scenario_fired_event_disposition_rep import ScenarioFiredEventDispositionRep
    from .scenario_fired_event_field_description_rep import ScenarioFiredEventFieldDescriptionRep
    from .scenario_fired_event_flat_rep import ScenarioFiredEventFlatRep
    from .scenario_fired_event_rep import ScenarioFiredEventRep
    from .scenario_fired_event_rep_display_type_code import ScenarioFiredEventRepDisplayTypeCode
    from .scenario_fired_event_rep_message_values_json import ScenarioFiredEventRepMessageValuesJson
    from .scenario_fired_event_rep_replication_policy import ScenarioFiredEventRepReplicationPolicy
    from .scenario_fired_event_rep_value import ScenarioFiredEventRepValue
    from .scenario_fired_event_rep_value_type import ScenarioFiredEventRepValueType
    from .scenario_rep import ScenarioRep
    from .scenario_tag_collection_rep import ScenarioTagCollectionRep
    from .scenario_tag_rep import ScenarioTagRep
    from .scenarios_fired_event_field_description_collection_rep import ScenariosFiredEventFieldDescriptionCollectionRep
    from .score_card_rep import ScoreCardRep
    from .score_collection_rep import ScoreCollectionRep
    from .score_rep import ScoreRep
    from .sortable_name_reference import SortableNameReference
    from .stored_object_rep import StoredObjectRep
    from .stored_object_rep_default_map_icon import StoredObjectRepDefaultMapIcon
    from .stored_object_rep_default_regular_icon import StoredObjectRepDefaultRegularIcon
    from .stored_object_rep_node_decoration import StoredObjectRepNodeDecoration
    from .strategy_collection_rep import StrategyCollectionRep
    from .strategy_node import StrategyNode
    from .strategy_rep import StrategyRep
    from .summarized_history_action import SummarizedHistoryAction
    from .suppressed_scenario_collection_rep import SuppressedScenarioCollectionRep
    from .suppressed_scenario_rep import SuppressedScenarioRep
    from .task_execution_history_collection_rep import TaskExecutionHistoryCollectionRep
    from .task_execution_history_rep import TaskExecutionHistoryRep
    from .triage_definition_collection_rep import TriageDefinitionCollectionRep
    from .triage_definition_rep import TriageDefinitionRep
    from .triage_definition_rep_column_definitions_json_item import TriageDefinitionRepColumnDefinitionsJsonItem
    from .user_assignment_detail_report import UserAssignmentDetailReport
    from .user_assignment_detail_report_collection_rep import UserAssignmentDetailReportCollectionRep
    from .user_detail_report import UserDetailReport
    from .user_detail_report_collection_rep import UserDetailReportCollectionRep
    from .validation_failure import ValidationFailure
    from .validation_failure_item import ValidationFailureItem
    from .workspace_flat_rep import WorkspaceFlatRep
    from .workspace_member_flat_rep import WorkspaceMemberFlatRep
    from .workspace_nested_rep import WorkspaceNestedRep
    from .workspace_nested_rep_visualization_type import WorkspaceNestedRepVisualizationType

_LAZY: dict[str, str] = {
    "ActionRequest": "action_request",
    "ActionRequestActionType": "action_request_action_type",
    "ActionRequestCollectionRep": "action_request_collection_rep",
    "ActionRequestRep": "action_request_rep",
    "ActionResponseRep": "action_response_rep",
    "ActiveScenarioFiredEventCollectionRep": "active_scenario_fired_event_collection_rep",
    "ActiveScenarioFiredEventRep": "active_scenario_fired_event_rep",
    "ActiveScenarioFiredEventRepMessageValuesJson": "active_scenario_fired_event_rep_message_values_json",
    "ActiveScenarioFiredEventRepReplicationPolicy": "active_scenario_fired_event_rep_replication_policy",
    "AlertCollectionRep": "alert_collection_rep",
    "AlertDispositionRep": "alert_disposition_rep",
    "AlertRep": "alert_rep",
    "AlertRepDispositionDataJson": "alert_rep_disposition_data_json",
    "AlertRepEnrichmentJson": "alert_rep_enrichment_json",
    "AlertRescoreRequestRep": "alert_rescore_request_rep",
    "AlertRescoreResult": "alert_rescore_result",
    "AlertRescoreResultCollectionRep": "alert_rescore_result_collection_rep",
    "AlertVersionSummaryCollectionRep": "alert_version_summary_collection_rep",
    "AlertVersionSummaryRep": "alert_version_summary_rep",
    "AlertingDataFlatRep": "alerting_data_flat_rep",
    "AlertingDataFlatRepEnrichmentItem": "alerting_data_flat_rep_enrichment_item",
    "AlertingDataNestedRep": "alerting_data_nested_rep",
    "AlertingEventCollectionRep": "alerting_event_collection_rep",
    "AlertingEventFieldDescriptionCollectionRep": "alerting_event_field_description_collection_rep",
    "AlertingEventFieldDescriptionRep": "alerting_event_field_description_rep",
    "AlertingEventInFlatAlertingDataRep": "alerting_event_in_flat_alerting_data_rep",
    "AlertingEventInFlatAlertingDataRepEnrichment": "alerting_event_in_flat_alerting_data_rep_enrichment",
    "AlertingEventInNestedAlertingDataRep": "alerting_event_in_nested_alerting_data_rep",
    "AlertingEventInNestedAlertingDataRepEnrichment": "alerting_event_in_nested_alerting_data_rep_enrichment",
    "AlertingEventNestedCollectionRep": "alerting_event_nested_collection_rep",
    "AlertingEventNestedRep": "alerting_event_nested_rep",
    "AlertingEventNestedRepEnrichment": "alerting_event_nested_rep_enrichment",
    "AlertingEventRep": "alerting_event_rep",
    "AlertingEventRepEnrichment": "alerting_event_rep_enrichment",
    "BaseCollection2": "base_collection_2",
    "ContributingObjectFlatRep": "contributing_object_flat_rep",
    "ContributingObjectRep": "contributing_object_rep",
    "CreateAlertingEventsFromFlatAndNestedAcceptItem": "create_alerting_events_from_flat_and_nested_accept_item",
    "CreateDomainsAcceptItem": "create_domains_accept_item",
    "CreateLogicExpressionAcceptItem": "create_logic_expression_accept_item",
    "CreatePerformActionActionType": "create_perform_action_action_type",
    "CreatePerformActionsActionType": "create_perform_actions_action_type",
    "CreateQueueAcceptItem": "create_queue_accept_item",
    "CreateRescoreAlertsAccept": "create_rescore_alerts_accept",
    "CreateRescoreAlertsContentType": "create_rescore_alerts_content_type",
    "CreateRoutingRulesAcceptItem": "create_routing_rules_accept_item",
    "CreateScenarioTagsAcceptItem": "create_scenario_tags_accept_item",
    "CreateStrategyAcceptItem": "create_strategy_accept_item",
    "CreateTriageDefinitionsAcceptItem": "create_triage_definitions_accept_item",
    "DataField": "data_field",
    "DetailedHistoryAction": "detailed_history_action",
    "DetailedHistoryActionType": "detailed_history_action_type",
    "DispositionRequest": "disposition_request",
    "DispositionRequestDocumentFields": "disposition_request_document_fields",
    "DispositionRequestDocumentLabelsIds": "disposition_request_document_labels_ids",
    "DispositionRequestRelationshipsLabelsName": "disposition_request_relationships_labels_name",
    "DispositionRequestRestFields": "disposition_request_rest_fields",
    "DispositionResponseCollectionRep": "disposition_response_collection_rep",
    "DispositionResponseRep": "disposition_response_rep",
    "DispositionqueueRep": "dispositionqueue_rep",
    "DomainCollectionRep": "domain_collection_rep",
    "DomainNode": "domain_node",
    "DomainNodeCollectionRep": "domain_node_collection_rep",
    "DomainRep": "domain_rep",
    "DomainRepSfeDispositionReasonProductivityMappingJson": "domain_rep_sfe_disposition_reason_productivity_mapping_json",
    "EnrichedDocument": "enriched_document",
    "EnrichedDocumentCollectionRep": "enriched_document_collection_rep",
    "EnrichedDocumentWrapper": "enriched_document_wrapper",
    "EnrichmentFieldCollectionRep": "enrichment_field_collection_rep",
    "EnrichmentFieldRep": "enrichment_field_rep",
    "EntityHandle": "entity_handle",
    "EntityScenariosRep": "entity_scenarios_rep",
    "EntityStyleDTO": "entity_style_dto",
    "Error2": "error_2",
    "ExtendedScenarioFiredEventCollectionRep": "extended_scenario_fired_event_collection_rep",
    "ExtendedScenarioFiredEventRep": "extended_scenario_fired_event_rep",
    "ExtendedScenarioFiredEventRepMessageValuesJson": "extended_scenario_fired_event_rep_message_values_json",
    "ExtendedScenarioFiredEventRepReplicationPolicy": "extended_scenario_fired_event_rep_replication_policy",
    "ExtendedScenarioFiredEventRepValue": "extended_scenario_fired_event_rep_value",
    "FailedDispositionRep": "failed_disposition_rep",
    "FieldDescriptionCollectionRep": "field_description_collection_rep",
    "FieldDescriptionRep": "field_description_rep",
    "FieldValues": "field_values",
    "FileCategory": "file_category",
    "FilteredForUserQueryRep": "filtered_for_user_query_rep",
    "GetAlertMetricsResponse200Item": "get_alert_metrics_response_200_item",
    "GetAllReplicatedObjectsAcceptItem": "get_all_replicated_objects_accept_item",
    "GetAllScenarioDispositionsAcceptItem": "get_all_scenario_dispositions_accept_item",
    "GetAllStrategiesAcceptItem": "get_all_strategies_accept_item",
    "GetAssignmentDetailsReportAcceptItem": "get_assignment_details_report_accept_item",
    "GetAssignmentSummaryReportAcceptItem": "get_assignment_summary_report_accept_item",
    "GetAssignmentUsersReportAcceptItem": "get_assignment_users_report_accept_item",
    "GetBaseHistoryActionTypesAcceptItem": "get_base_history_action_types_accept_item",
    "GetBaseSummarizedHistoryActionsAcceptItem": "get_base_summarized_history_actions_accept_item",
    "GetCollectionAcceptItem": "get_collection_accept_item",
    "GetCollectionRoutingRulesAcceptItem": "get_collection_routing_rules_accept_item",
    "GetDispositionHistoryDetailsReportAcceptItem": "get_disposition_history_details_report_accept_item",
    "GetDispositionHistorySummaryReportAcceptItem": "get_disposition_history_summary_report_accept_item",
    "GetDispositionHistoryUsersReportAcceptItem": "get_disposition_history_users_report_accept_item",
    "GetDispositionsAllAcceptItem": "get_dispositions_all_accept_item",
    "GetDispositionsForAlertAcceptItem": "get_dispositions_for_alert_accept_item",
    "GetDispositionsForStrategyAcceptItem": "get_dispositions_for_strategy_accept_item",
    "GetDomainQueuesAcceptItem": "get_domain_queues_accept_item",
    "GetDomainsAcceptItem": "get_domains_accept_item",
    "GetEnrichmentFieldsAcceptItem": "get_enrichment_fields_accept_item",
    "GetExecutionsAcceptItem": "get_executions_accept_item",
    "GetExtendedScenarioFiredEventsAcceptItem": "get_extended_scenario_fired_events_accept_item",
    "GetFilteredAlertMetricsResponse200Item": "get_filtered_alert_metrics_response_200_item",
    "GetPersonalMetricsByStrategyResponse200Item": "get_personal_metrics_by_strategy_response_200_item",
    "GetPersonalMetricsResponse200Item": "get_personal_metrics_response_200_item",
    "GetQueuesAcceptItem": "get_queues_accept_item",
    "GetScenarioTagsAcceptItem": "get_scenario_tags_accept_item",
    "GetStrategiesByDomainAcceptItem": "get_strategies_by_domain_accept_item",
    "GetStrategyMetricsByDomainResponse200Item": "get_strategy_metrics_by_domain_response_200_item",
    "GetSummaryHierarchyAcceptItem": "get_summary_hierarchy_accept_item",
    "GetTagsAcceptItem": "get_tags_accept_item",
    "GetTriageDefinitionsAcceptItem": "get_triage_definitions_accept_item",
    "GetUserAssignmentHierarchyAcceptItem": "get_user_assignment_hierarchy_accept_item",
    "GetUserDispositionHierarchyAcceptItem": "get_user_disposition_hierarchy_accept_item",
    "GroupUserAssignmentReport": "group_user_assignment_report",
    "GroupUserReport": "group_user_report",
    "HeadersForAllScenarioDispositionsAcceptItem": "headers_for_all_scenario_dispositions_accept_item",
    "HeadersForAssignmentDetailsReportAcceptItem": "headers_for_assignment_details_report_accept_item",
    "HeadersForAssignmentSummaryReportAcceptItem": "headers_for_assignment_summary_report_accept_item",
    "HeadersForAssignmentUsersReportAcceptItem": "headers_for_assignment_users_report_accept_item",
    "HeadersForBaseHistoryActionTypesAcceptItem": "headers_for_base_history_action_types_accept_item",
    "HeadersForBaseSummarizedHistoryActionsAcceptItem": "headers_for_base_summarized_history_actions_accept_item",
    "HeadersForDispositionHistoryDetailsReportAcceptItem": "headers_for_disposition_history_details_report_accept_item",
    "HeadersForDispositionHistorySummaryReportAcceptItem": "headers_for_disposition_history_summary_report_accept_item",
    "HeadersForDispositionHistoryUsersReportAcceptItem": "headers_for_disposition_history_users_report_accept_item",
    "HeadersForDispositionsAllAcceptItem": "headers_for_dispositions_all_accept_item",
    "HeadersForDispositionsForAlertAcceptItem": "headers_for_dispositions_for_alert_accept_item",
    "HeadersForDispositionsForStrategyAcceptItem": "headers_for_dispositions_for_strategy_accept_item",
    "HeadersForDomainQueuesAcceptItem": "headers_for_domain_queues_accept_item",
    "HeadersForExtendedScenarioFiredEventsAcceptItem": "headers_for_extended_scenario_fired_events_accept_item",
    "HeadersForScenarioTagsAcceptItem": "headers_for_scenario_tags_accept_item",
    "HeadersForStrategiesByDomainAcceptItem": "headers_for_strategies_by_domain_accept_item",
    "HeadersForSummaryHierarchyAcceptItem": "headers_for_summary_hierarchy_accept_item",
    "HeadersForUserAssignmentHierarchyAcceptItem": "headers_for_user_assignment_hierarchy_accept_item",
    "HeadersForUserDispositionHierarchyAcceptItem": "headers_for_user_disposition_hierarchy_accept_item",
    "HistoryActionDetails": "history_action_details",
    "HistoryActionType": "history_action_type",
    "HistoryActionTypeCollectionRep": "history_action_type_collection_rep",
    "JobIdRep": "job_id_rep",
    "Link": "link",
    "LocalizedDescription": "localized_description",
    "LocalizedLabel": "localized_label",
    "LogicExpressionCollectionRep": "logic_expression_collection_rep",
    "LogicExpressionRep": "logic_expression_rep",
    "QueueCollectionRep": "queue_collection_rep",
    "QueueMetricsRep": "queue_metrics_rep",
    "QueueNode": "queue_node",
    "QueueRep": "queue_rep",
    "Relationship": "relationship",
    "ReplicatedObjectCollectionRep": "replicated_object_collection_rep",
    "ReplicatedObjectRep": "replicated_object_rep",
    "ReplicatedObjectRepReplicatedObjectJsonDoc": "replicated_object_rep_replicated_object_json_doc",
    "ReportUserDateQueryRep": "report_user_date_query_rep",
    "ReportUserDetailsDateQueryRep": "report_user_details_date_query_rep",
    "ReportUserDetailsQueryRep": "report_user_details_query_rep",
    "ReportUserQueryCollectionRep": "report_user_query_collection_rep",
    "ReportUserQueryRep": "report_user_query_rep",
    "ResponseEntity": "response_entity",
    "ResponseEntityStatus": "response_entity_status",
    "RoutingRuleCollectionRep": "routing_rule_collection_rep",
    "RoutingRuleRep": "routing_rule_rep",
    "ScenarioCollectionRep": "scenario_collection_rep",
    "ScenarioDispositionCollectionRep": "scenario_disposition_collection_rep",
    "ScenarioDispositionRep": "scenario_disposition_rep",
    "ScenarioDispositionSummaryRep": "scenario_disposition_summary_rep",
    "ScenarioDispositionSummaryRequestRep": "scenario_disposition_summary_request_rep",
    "ScenarioFiredEventBulkDispositionRep": "scenario_fired_event_bulk_disposition_rep",
    "ScenarioFiredEventDispositionCollectionRep": "scenario_fired_event_disposition_collection_rep",
    "ScenarioFiredEventDispositionRep": "scenario_fired_event_disposition_rep",
    "ScenarioFiredEventFieldDescriptionRep": "scenario_fired_event_field_description_rep",
    "ScenarioFiredEventFlatRep": "scenario_fired_event_flat_rep",
    "ScenarioFiredEventRep": "scenario_fired_event_rep",
    "ScenarioFiredEventRepDisplayTypeCode": "scenario_fired_event_rep_display_type_code",
    "ScenarioFiredEventRepMessageValuesJson": "scenario_fired_event_rep_message_values_json",
    "ScenarioFiredEventRepReplicationPolicy": "scenario_fired_event_rep_replication_policy",
    "ScenarioFiredEventRepValue": "scenario_fired_event_rep_value",
    "ScenarioFiredEventRepValueType": "scenario_fired_event_rep_value_type",
    "ScenarioRep": "scenario_rep",
    "ScenarioTagCollectionRep": "scenario_tag_collection_rep",
    "ScenarioTagRep": "scenario_tag_rep",
    "ScenariosFiredEventFieldDescriptionCollectionRep": "scenarios_fired_event_field_description_collection_rep",
    "ScoreCardRep": "score_card_rep",
    "ScoreCollectionRep": "score_collection_rep",
    "ScoreRep": "score_rep",
    "SortableNameReference": "sortable_name_reference",
    "StoredObjectRep": "stored_object_rep",
    "StoredObjectRepDefaultMapIcon": "stored_object_rep_default_map_icon",
    "StoredObjectRepDefaultRegularIcon": "stored_object_rep_default_regular_icon",
    "StoredObjectRepNodeDecoration": "stored_object_rep_node_decoration",
    "StrategyCollectionRep": "strategy_collection_rep",
    "StrategyNode": "strategy_node",
    "StrategyRep": "strategy_rep",
    "SummarizedHistoryAction": "summarized_history_action",
    "SuppressedScenarioCollectionRep": "suppressed_scenario_collection_rep",
    "SuppressedScenarioRep": "suppressed_scenario_rep",
    "TaskExecutionHistoryCollectionRep": "task_execution_history_collection_rep",
    "TaskExecutionHistoryRep": "task_execution_history_rep",
    "TriageDefinitionCollectionRep": "triage_definition_collection_rep",
    "TriageDefinitionRep": "triage_definition_rep",
    "TriageDefinitionRepColumnDefinitionsJsonItem": "triage_definition_rep_column_definitions_json_item",
    "UserAssignmentDetailReport": "user_assignment_detail_report",
    "UserAssignmentDetailReportCollectionRep": "user_assignment_detail_report_collection_rep",
    "UserDetailReport": "user_detail_report",
    "UserDetailReportCollectionRep": "user_detail_report_collection_rep",
    "ValidationFailure": "validation_failure",
    "ValidationFailureItem": "validation_failure_item",
    "WorkspaceFlatRep": "workspace_flat_rep",
    "WorkspaceMemberFlatRep": "workspace_member_flat_rep",
    "WorkspaceNestedRep": "workspace_nested_rep",
    "WorkspaceNestedRepVisualizationType": "workspace_nested_rep_visualization_type",
}

__all__ = (
    "ActionRequest",
    "ActionRequestActionType",
    "ActionRequestCollectionRep",
    "ActionRequestRep",
    "ActionResponseRep",
    "ActiveScenarioFiredEventCollectionRep",
    "ActiveScenarioFiredEventRep",
    "ActiveScenarioFiredEventRepMessageValuesJson",
    "ActiveScenarioFiredEventRepReplicationPolicy",
    "AlertCollectionRep",
    "AlertDispositionRep",
    "AlertRep",
    "AlertRepDispositionDataJson",
    "AlertRepEnrichmentJson",
    "AlertRescoreRequestRep",
    "AlertRescoreResult",
    "AlertRescoreResultCollectionRep",
    "AlertVersionSummaryCollectionRep",
    "AlertVersionSummaryRep",
    "AlertingDataFlatRep",
    "AlertingDataFlatRepEnrichmentItem",
    "AlertingDataNestedRep",
    "AlertingEventCollectionRep",
    "AlertingEventFieldDescriptionCollectionRep",
    "AlertingEventFieldDescriptionRep",
    "AlertingEventInFlatAlertingDataRep",
    "AlertingEventInFlatAlertingDataRepEnrichment",
    "AlertingEventInNestedAlertingDataRep",
    "AlertingEventInNestedAlertingDataRepEnrichment",
    "AlertingEventNestedCollectionRep",
    "AlertingEventNestedRep",
    "AlertingEventNestedRepEnrichment",
    "AlertingEventRep",
    "AlertingEventRepEnrichment",
    "BaseCollection2",
    "ContributingObjectFlatRep",
    "ContributingObjectRep",
    "CreateAlertingEventsFromFlatAndNestedAcceptItem",
    "CreateDomainsAcceptItem",
    "CreateLogicExpressionAcceptItem",
    "CreatePerformActionActionType",
    "CreatePerformActionsActionType",
    "CreateQueueAcceptItem",
    "CreateRescoreAlertsAccept",
    "CreateRescoreAlertsContentType",
    "CreateRoutingRulesAcceptItem",
    "CreateScenarioTagsAcceptItem",
    "CreateStrategyAcceptItem",
    "CreateTriageDefinitionsAcceptItem",
    "DataField",
    "DetailedHistoryAction",
    "DetailedHistoryActionType",
    "DispositionRequest",
    "DispositionRequestDocumentFields",
    "DispositionRequestDocumentLabelsIds",
    "DispositionRequestRelationshipsLabelsName",
    "DispositionRequestRestFields",
    "DispositionResponseCollectionRep",
    "DispositionResponseRep",
    "DispositionqueueRep",
    "DomainCollectionRep",
    "DomainNode",
    "DomainNodeCollectionRep",
    "DomainRep",
    "DomainRepSfeDispositionReasonProductivityMappingJson",
    "EnrichedDocument",
    "EnrichedDocumentCollectionRep",
    "EnrichedDocumentWrapper",
    "EnrichmentFieldCollectionRep",
    "EnrichmentFieldRep",
    "EntityHandle",
    "EntityScenariosRep",
    "EntityStyleDTO",
    "Error2",
    "ExtendedScenarioFiredEventCollectionRep",
    "ExtendedScenarioFiredEventRep",
    "ExtendedScenarioFiredEventRepMessageValuesJson",
    "ExtendedScenarioFiredEventRepReplicationPolicy",
    "ExtendedScenarioFiredEventRepValue",
    "FailedDispositionRep",
    "FieldDescriptionCollectionRep",
    "FieldDescriptionRep",
    "FieldValues",
    "FileCategory",
    "FilteredForUserQueryRep",
    "GetAlertMetricsResponse200Item",
    "GetAllReplicatedObjectsAcceptItem",
    "GetAllScenarioDispositionsAcceptItem",
    "GetAllStrategiesAcceptItem",
    "GetAssignmentDetailsReportAcceptItem",
    "GetAssignmentSummaryReportAcceptItem",
    "GetAssignmentUsersReportAcceptItem",
    "GetBaseHistoryActionTypesAcceptItem",
    "GetBaseSummarizedHistoryActionsAcceptItem",
    "GetCollectionAcceptItem",
    "GetCollectionRoutingRulesAcceptItem",
    "GetDispositionHistoryDetailsReportAcceptItem",
    "GetDispositionHistorySummaryReportAcceptItem",
    "GetDispositionHistoryUsersReportAcceptItem",
    "GetDispositionsAllAcceptItem",
    "GetDispositionsForAlertAcceptItem",
    "GetDispositionsForStrategyAcceptItem",
    "GetDomainQueuesAcceptItem",
    "GetDomainsAcceptItem",
    "GetEnrichmentFieldsAcceptItem",
    "GetExecutionsAcceptItem",
    "GetExtendedScenarioFiredEventsAcceptItem",
    "GetFilteredAlertMetricsResponse200Item",
    "GetPersonalMetricsByStrategyResponse200Item",
    "GetPersonalMetricsResponse200Item",
    "GetQueuesAcceptItem",
    "GetScenarioTagsAcceptItem",
    "GetStrategiesByDomainAcceptItem",
    "GetStrategyMetricsByDomainResponse200Item",
    "GetSummaryHierarchyAcceptItem",
    "GetTagsAcceptItem",
    "GetTriageDefinitionsAcceptItem",
    "GetUserAssignmentHierarchyAcceptItem",
    "GetUserDispositionHierarchyAcceptItem",
    "GroupUserAssignmentReport",
    "GroupUserReport",
    "HeadersForAllScenarioDispositionsAcceptItem",
    "HeadersForAssignmentDetailsReportAcceptItem",
    "HeadersForAssignmentSummaryReportAcceptItem",
    "HeadersForAssignmentUsersReportAcceptItem",
    "HeadersForBaseHistoryActionTypesAcceptItem",
    "HeadersForBaseSummarizedHistoryActionsAcceptItem",
    "HeadersForDispositionHistoryDetailsReportAcceptItem",
    "HeadersForDispositionHistorySummaryReportAcceptItem",
    "HeadersForDispositionHistoryUsersReportAcceptItem",
    "HeadersForDispositionsAllAcceptItem",
    "HeadersForDispositionsForAlertAcceptItem",
    "HeadersForDispositionsForStrategyAcceptItem",
    "HeadersForDomainQueuesAcceptItem",
    "HeadersForExtendedScenarioFiredEventsAcceptItem",
    "HeadersForScenarioTagsAcceptItem",
    "HeadersForStrategiesByDomainAcceptItem",
    "HeadersForSummaryHierarchyAcceptItem",
    "HeadersForUserAssignmentHierarchyAcceptItem",
    "HeadersForUserDispositionHierarchyAcceptItem",
    "HistoryActionDetails",
    "HistoryActionType",
    "HistoryActionTypeCollectionRep",
    "JobIdRep",
    "Link",
    "LocalizedDescription",
    "LocalizedLabel",
    "LogicExpressionCollectionRep",
    "LogicExpressionRep",
    "QueueCollectionRep",
    "QueueMetricsRep",
    "QueueNode",
    "QueueRep",
    "Relationship",
    "ReplicatedObjectCollectionRep",
    "ReplicatedObjectRep",
    "ReplicatedObjectRepReplicatedObjectJsonDoc",
    "ReportUserDateQueryRep",
    "ReportUserDetailsDateQueryRep",
    "ReportUserDetailsQueryRep",
    "ReportUserQueryCollectionRep",
    "ReportUserQueryRep",
    "ResponseEntity",
    "ResponseEntityStatus",
    "RoutingRuleCollectionRep",
    "RoutingRuleRep",
    "ScenarioCollectionRep",
    "ScenarioDispositionCollectionRep",
    "ScenarioDispositionRep",
    "ScenarioDispositionSummaryRep",
    "ScenarioDispositionSummaryRequestRep",
    "ScenarioFiredEventBulkDispositionRep",
    "ScenarioFiredEventDispositionCollectionRep",
    "ScenarioFiredEventDispositionRep",
    "ScenarioFiredEventFieldDescriptionRep",
    "ScenarioFiredEventFlatRep",
    "ScenarioFiredEventRep",
    "ScenarioFiredEventRepDisplayTypeCode",
    "ScenarioFiredEventRepMessageValuesJson",
    "ScenarioFiredEventRepReplicationPolicy",
    "ScenarioFiredEventRepValue",
    "ScenarioFiredEventRepValueType",
    "ScenarioRep",
    "ScenarioTagCollectionRep",
    "ScenarioTagRep",
    "ScenariosFiredEventFieldDescriptionCollectionRep",
    "ScoreCardRep",
    "ScoreCollectionRep",
    "ScoreRep",
    "SortableNameReference",
    "StoredObjectRep",
    "StoredObjectRepDefaultMapIcon",
    "StoredObjectRepDefaultRegularIcon",
    "StoredObjectRepNodeDecoration",
    "StrategyCollectionRep",
    "StrategyNode",
    "StrategyRep",
    "SummarizedHistoryAction",
    "SuppressedScenarioCollectionRep",
    "SuppressedScenarioRep",
    "TaskExecutionHistoryCollectionRep",
    "TaskExecutionHistoryRep",
    "TriageDefinitionCollectionRep",
    "TriageDefinitionRep",
    "TriageDefinitionRepColumnDefinitionsJsonItem",
    "UserAssignmentDetailReport",
    "UserAssignmentDetailReportCollectionRep",
    "UserDetailReport",
    "UserDetailReportCollectionRep",
    "ValidationFailure",
    "ValidationFailureItem",
    "WorkspaceFlatRep",
    "WorkspaceMemberFlatRep",
    "WorkspaceNestedRep",
    "WorkspaceNestedRepVisualizationType",
)


def __getattr__(name: str) -> Any:
    try:
        submodule = _LAZY[name]
    except KeyError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None
    value = getattr(importlib.import_module(f".{submodule}", __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})

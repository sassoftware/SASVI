# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Contains all the data models used in inputs/outputs"""

# This file is rewritten by tools/generate_sdk (write_lazy_models_init). A model
# is imported the first time it is named, not when the package is.

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .action import Action
    from .action_items_item import ActionItemsItem
    from .action_summary import ActionSummary
    from .action_summary_action_type import ActionSummaryActionType
    from .action_summary_collection import ActionSummaryCollection
    from .action_table_value import ActionTableValue
    from .action_table_value_type import ActionTableValueType
    from .action_table_value_value import ActionTableValueValue
    from .action_type import ActionType
    from .action_type_collection import ActionTypeCollection
    from .auditable_object import AuditableObject
    from .bulk_condition_evaluation_request import BulkConditionEvaluationRequest
    from .bulk_condition_evaluation_response import BulkConditionEvaluationResponse
    from .bulk_document_patch_item import BulkDocumentPatchItem
    from .bulk_document_patch_item_collection import BulkDocumentPatchItemCollection
    from .bulk_operation_result import BulkOperationResult
    from .bulk_operation_result_collection import BulkOperationResultCollection
    from .bulk_operation_result_operation import BulkOperationResultOperation
    from .bulk_upload_internal_documents_content_item_type import BulkUploadInternalDocumentsContentItemType
    from .can_delete_stored_object_field_response_200_item import CanDeleteStoredObjectFieldResponse200Item
    from .child_version import ChildVersion
    from .child_version_summary import ChildVersionSummary
    from .child_version_summary_collection import ChildVersionSummaryCollection
    from .client_field_properties_field_name_map import ClientFieldPropertiesFieldNameMap
    from .client_field_properties_object_map import ClientFieldPropertiesObjectMap
    from .column_data_type import ColumnDataType
    from .column_metadata import ColumnMetadata
    from .comment import Comment
    from .comment_category_summary import CommentCategorySummary
    from .comment_collection import CommentCollection
    from .comment_user import CommentUser
    from .condition_evaluation_request import ConditionEvaluationRequest
    from .condition_evaluation_response import ConditionEvaluationResponse
    from .count_links_result import CountLinksResult
    from .count_links_result_collection import CountLinksResultCollection
    from .create_new_internal_document_operation import CreateNewInternalDocumentOperation
    from .data_field import DataField
    from .data_field_data_type import DataFieldDataType
    from .data_field_logical_data_type import DataFieldLogicalDataType
    from .data_field_user_selection_strategy import DataFieldUserSelectionStrategy
    from .data_object import DataObject
    from .data_store import DataStore
    from .data_store_connection_type import DataStoreConnectionType
    from .data_store_credentials import DataStoreCredentials
    from .data_store_supported_type import DataStoreSupportedType
    from .data_store_supported_type_default_additional_fields import DataStoreSupportedTypeDefaultAdditionalFields
    from .data_store_supported_type_default_additional_fields_additional_property import DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty
    from .data_store_type import DataStoreType
    from .description_localized import DescriptionLocalized
    from .document import Document
    from .document_and_link import DocumentAndLink
    from .document_field_values import DocumentFieldValues
    from .document_filter_request import DocumentFilterRequest
    from .document_id_request import DocumentIdRequest
    from .enriched_bulk_operation_result import EnrichedBulkOperationResult
    from .enriched_bulk_operation_result_collection import EnrichedBulkOperationResultCollection
    from .enriched_bulk_operation_result_operation import EnrichedBulkOperationResultOperation
    from .enriched_document import EnrichedDocument
    from .enriched_document_collection import EnrichedDocumentCollection
    from .entity_style import EntityStyle
    from .entity_type import EntityType
    from .entity_type_expression import EntityTypeExpression
    from .entity_type_expression_arithmetic import EntityTypeExpressionArithmetic
    from .entity_type_expression_arithmetic_operator import EntityTypeExpressionArithmeticOperator
    from .entity_type_expression_conditional import EntityTypeExpressionConditional
    from .entity_type_expression_conditional_operator import EntityTypeExpressionConditionalOperator
    from .entity_type_expression_field_reference import EntityTypeExpressionFieldReference
    from .entity_type_expression_function_call import EntityTypeExpressionFunctionCall
    from .entity_type_expression_function_call_function_name import EntityTypeExpressionFunctionCallFunctionName
    from .entity_type_expression_literal import EntityTypeExpressionLiteral
    from .entity_type_expression_literal_value import EntityTypeExpressionLiteralValue
    from .entity_type_expression_logical import EntityTypeExpressionLogical
    from .entity_type_expression_logical_operator import EntityTypeExpressionLogicalOperator
    from .entity_type_expression_named_parameter import EntityTypeExpressionNamedParameter
    from .entity_type_expression_string import EntityTypeExpressionString
    from .entity_type_expression_string_operator import EntityTypeExpressionStringOperator
    from .entity_type_expression_type import EntityTypeExpressionType
    from .entity_type_field import EntityTypeField
    from .entity_type_node_shape import EntityTypeNodeShape
    from .entity_type_publish_code import EntityTypePublishCode
    from .entity_type_summary import EntityTypeSummary
    from .entity_type_summary_type import EntityTypeSummaryType
    from .entity_type_type import EntityTypeType
    from .entity_type_urn_type import EntityTypeUrnType
    from .field_deletion_error import FieldDeletionError
    from .field_deletion_error_version import FieldDeletionErrorVersion
    from .field_deletion_reference import FieldDeletionReference
    from .field_deletion_reference_owner_type_0 import FieldDeletionReferenceOwnerType0
    from .field_deletion_reference_owner_type_0_storage import FieldDeletionReferenceOwnerType0Storage
    from .field_deletion_reference_owner_type_0_type import FieldDeletionReferenceOwnerType0Type
    from .field_deletion_reference_parameters import FieldDeletionReferenceParameters
    from .field_masking_configuration import FieldMaskingConfiguration
    from .field_restriction import FieldRestriction
    from .field_restriction_field_data_type import FieldRestrictionFieldDataType
    from .field_restriction_user_selection_strategy import FieldRestrictionUserSelectionStrategy
    from .field_restrictions import FieldRestrictions
    from .field_value import FieldValue
    from .field_value_collection import FieldValueCollection
    from .file import File
    from .file_collection import FileCollection
    from .file_properties import FileProperties
    from .get_action_history_summary_document_response_200 import GetActionHistorySummaryDocumentResponse200
    from .get_action_history_summary_link_response_200 import GetActionHistorySummaryLinkResponse200
    from .get_count_links_accept_item import GetCountLinksAcceptItem
    from .get_documents_accept_item import GetDocumentsAcceptItem
    from .get_filtered_document_collection_accept_item import GetFilteredDocumentCollectionAcceptItem
    from .get_related_documents_accept_item import GetRelatedDocumentsAcceptItem
    from .get_relationship_link_or_links_accept_item import GetRelationshipLinkOrLinksAcceptItem
    from .get_relationship_types_type import GetRelationshipTypesType
    from .headers_for_documents_accept_item import HeadersForDocumentsAcceptItem
    from .headers_for_related_documents_accept_item import HeadersForRelatedDocumentsAcceptItem
    from .historyinfo import Historyinfo
    from .historyinfo_collection import HistoryinfoCollection
    from .icon import Icon
    from .icon_image_type import IconImageType
    from .job import Job
    from .job_parameters import JobParameters
    from .job_status import JobStatus
    from .json_patch_add_operation import JsonPatchAddOperation
    from .json_patch_copy_operation import JsonPatchCopyOperation
    from .json_patch_move_operation import JsonPatchMoveOperation
    from .json_patch_remove_operation import JsonPatchRemoveOperation
    from .json_patch_replace_operation import JsonPatchReplaceOperation
    from .json_patch_test_operation import JsonPatchTestOperation
    from .label_action_item import LabelActionItem
    from .label_action_item_label_type import LabelActionItemLabelType
    from .label_action_item_type import LabelActionItemType
    from .label_localized import LabelLocalized
    from .link_bulk_operation_result import LinkBulkOperationResult
    from .link_bulk_operation_result_collection import LinkBulkOperationResultCollection
    from .link_bulk_operation_result_operation import LinkBulkOperationResultOperation
    from .linkable_object import LinkableObject
    from .localizable_object import LocalizableObject
    from .masked_document_and_link import MaskedDocumentAndLink
    from .masked_document_collection import MaskedDocumentCollection
    from .masked_enriched_document_collection import MaskedEnrichedDocumentCollection
    from .masked_relationship_link_collection import MaskedRelationshipLinkCollection
    from .minimally_masked_document_collection import MinimallyMaskedDocumentCollection
    from .minimally_masked_relationship_link_collection import MinimallyMaskedRelationshipLinkCollection
    from .node_decoration import NodeDecoration
    from .number_field_properties import NumberFieldProperties
    from .patch_bulk_documents_accept_item import PatchBulkDocumentsAcceptItem
    from .patch_bulk_documents_content_item_type import PatchBulkDocumentsContentItemType
    from .plain_document_collection import PlainDocumentCollection
    from .reference_list import ReferenceList
    from .reference_list_item import ReferenceListItem
    from .reference_list_summary import ReferenceListSummary
    from .reference_list_summary_collection import ReferenceListSummaryCollection
    from .relationship_link import RelationshipLink
    from .relationship_link_collection import RelationshipLinkCollection
    from .relationship_link_field_values import RelationshipLinkFieldValues
    from .relationship_style import RelationshipStyle
    from .relationship_style_dash_type import RelationshipStyleDashType
    from .relationship_type import RelationshipType
    from .relationship_type_cardinality import RelationshipTypeCardinality
    from .relationship_type_dash_type import RelationshipTypeDashType
    from .relationship_type_field import RelationshipTypeField
    from .relationship_type_type import RelationshipTypeType
    from .restricted_fields import RestrictedFields
    from .sas_collection import SasCollection
    from .sas_error import SasError
    from .sas_error_errors_item import SasErrorErrorsItem
    from .sas_link import SasLink
    from .sas_properties import SasProperties
    from .sas_properties_links_item import SasPropertiesLinksItem
    from .sas_property import SasProperty
    from .sheet import Sheet
    from .sheet_cell import SheetCell
    from .sheet_cell_type import SheetCellType
    from .sheet_copy_selection import SheetCopySelection
    from .sheet_type import SheetType
    from .solution_publish_result import SolutionPublishResult
    from .solution_publish_result_error import SolutionPublishResultError
    from .solution_publish_result_item import SolutionPublishResultItem
    from .solution_publish_result_item_type import SolutionPublishResultItemType
    from .sort_criteria import SortCriteria
    from .sort_criteria_sort_order import SortCriteriaSortOrder
    from .sortable_name_reference import SortableNameReference
    from .style_common_properties import StyleCommonProperties
    from .sub_action_item import SubActionItem
    from .sub_action_item_type import SubActionItemType
    from .table_action_item import TableActionItem
    from .table_action_item_type import TableActionItemType
    from .table_metadata import TableMetadata
    from .task import Task
    from .task_parameters import TaskParameters
    from .task_status import TaskStatus
    from .transaction_type import TransactionType
    from .transaction_type_field import TransactionTypeField
    from .transaction_type_line_color_function_type import TransactionTypeLineColorFunctionType
    from .transaction_type_line_width_function_type import TransactionTypeLineWidthFunctionType
    from .update_internal_document_accept import UpdateInternalDocumentAccept
    from .update_relationship_link_by_id_accept import UpdateRelationshipLinkByIdAccept
    from .user_group_chooser_selection import UserGroupChooserSelection
    from .user_group_chooser_selection_type import UserGroupChooserSelectionType
    from .version import Version
    from .version_summary import VersionSummary
    from .version_summary_collection import VersionSummaryCollection
    from .version_value import VersionValue

_LAZY: dict[str, str] = {
    "Action": "action",
    "ActionItemsItem": "action_items_item",
    "ActionSummary": "action_summary",
    "ActionSummaryActionType": "action_summary_action_type",
    "ActionSummaryCollection": "action_summary_collection",
    "ActionTableValue": "action_table_value",
    "ActionTableValueType": "action_table_value_type",
    "ActionTableValueValue": "action_table_value_value",
    "ActionType": "action_type",
    "ActionTypeCollection": "action_type_collection",
    "AuditableObject": "auditable_object",
    "BulkConditionEvaluationRequest": "bulk_condition_evaluation_request",
    "BulkConditionEvaluationResponse": "bulk_condition_evaluation_response",
    "BulkDocumentPatchItem": "bulk_document_patch_item",
    "BulkDocumentPatchItemCollection": "bulk_document_patch_item_collection",
    "BulkOperationResult": "bulk_operation_result",
    "BulkOperationResultCollection": "bulk_operation_result_collection",
    "BulkOperationResultOperation": "bulk_operation_result_operation",
    "BulkUploadInternalDocumentsContentItemType": "bulk_upload_internal_documents_content_item_type",
    "CanDeleteStoredObjectFieldResponse200Item": "can_delete_stored_object_field_response_200_item",
    "ChildVersion": "child_version",
    "ChildVersionSummary": "child_version_summary",
    "ChildVersionSummaryCollection": "child_version_summary_collection",
    "ClientFieldPropertiesFieldNameMap": "client_field_properties_field_name_map",
    "ClientFieldPropertiesObjectMap": "client_field_properties_object_map",
    "ColumnDataType": "column_data_type",
    "ColumnMetadata": "column_metadata",
    "Comment": "comment",
    "CommentCategorySummary": "comment_category_summary",
    "CommentCollection": "comment_collection",
    "CommentUser": "comment_user",
    "ConditionEvaluationRequest": "condition_evaluation_request",
    "ConditionEvaluationResponse": "condition_evaluation_response",
    "CountLinksResult": "count_links_result",
    "CountLinksResultCollection": "count_links_result_collection",
    "CreateNewInternalDocumentOperation": "create_new_internal_document_operation",
    "DataField": "data_field",
    "DataFieldDataType": "data_field_data_type",
    "DataFieldLogicalDataType": "data_field_logical_data_type",
    "DataFieldUserSelectionStrategy": "data_field_user_selection_strategy",
    "DataObject": "data_object",
    "DataStore": "data_store",
    "DataStoreConnectionType": "data_store_connection_type",
    "DataStoreCredentials": "data_store_credentials",
    "DataStoreSupportedType": "data_store_supported_type",
    "DataStoreSupportedTypeDefaultAdditionalFields": "data_store_supported_type_default_additional_fields",
    "DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty": "data_store_supported_type_default_additional_fields_additional_property",
    "DataStoreType": "data_store_type",
    "DescriptionLocalized": "description_localized",
    "Document": "document",
    "DocumentAndLink": "document_and_link",
    "DocumentFieldValues": "document_field_values",
    "DocumentFilterRequest": "document_filter_request",
    "DocumentIdRequest": "document_id_request",
    "EnrichedBulkOperationResult": "enriched_bulk_operation_result",
    "EnrichedBulkOperationResultCollection": "enriched_bulk_operation_result_collection",
    "EnrichedBulkOperationResultOperation": "enriched_bulk_operation_result_operation",
    "EnrichedDocument": "enriched_document",
    "EnrichedDocumentCollection": "enriched_document_collection",
    "EntityStyle": "entity_style",
    "EntityType": "entity_type",
    "EntityTypeExpression": "entity_type_expression",
    "EntityTypeExpressionArithmetic": "entity_type_expression_arithmetic",
    "EntityTypeExpressionArithmeticOperator": "entity_type_expression_arithmetic_operator",
    "EntityTypeExpressionConditional": "entity_type_expression_conditional",
    "EntityTypeExpressionConditionalOperator": "entity_type_expression_conditional_operator",
    "EntityTypeExpressionFieldReference": "entity_type_expression_field_reference",
    "EntityTypeExpressionFunctionCall": "entity_type_expression_function_call",
    "EntityTypeExpressionFunctionCallFunctionName": "entity_type_expression_function_call_function_name",
    "EntityTypeExpressionLiteral": "entity_type_expression_literal",
    "EntityTypeExpressionLiteralValue": "entity_type_expression_literal_value",
    "EntityTypeExpressionLogical": "entity_type_expression_logical",
    "EntityTypeExpressionLogicalOperator": "entity_type_expression_logical_operator",
    "EntityTypeExpressionNamedParameter": "entity_type_expression_named_parameter",
    "EntityTypeExpressionString": "entity_type_expression_string",
    "EntityTypeExpressionStringOperator": "entity_type_expression_string_operator",
    "EntityTypeExpressionType": "entity_type_expression_type",
    "EntityTypeField": "entity_type_field",
    "EntityTypeNodeShape": "entity_type_node_shape",
    "EntityTypePublishCode": "entity_type_publish_code",
    "EntityTypeSummary": "entity_type_summary",
    "EntityTypeSummaryType": "entity_type_summary_type",
    "EntityTypeType": "entity_type_type",
    "EntityTypeUrnType": "entity_type_urn_type",
    "FieldDeletionError": "field_deletion_error",
    "FieldDeletionErrorVersion": "field_deletion_error_version",
    "FieldDeletionReference": "field_deletion_reference",
    "FieldDeletionReferenceOwnerType0": "field_deletion_reference_owner_type_0",
    "FieldDeletionReferenceOwnerType0Storage": "field_deletion_reference_owner_type_0_storage",
    "FieldDeletionReferenceOwnerType0Type": "field_deletion_reference_owner_type_0_type",
    "FieldDeletionReferenceParameters": "field_deletion_reference_parameters",
    "FieldMaskingConfiguration": "field_masking_configuration",
    "FieldRestriction": "field_restriction",
    "FieldRestrictionFieldDataType": "field_restriction_field_data_type",
    "FieldRestrictionUserSelectionStrategy": "field_restriction_user_selection_strategy",
    "FieldRestrictions": "field_restrictions",
    "FieldValue": "field_value",
    "FieldValueCollection": "field_value_collection",
    "File": "file",
    "FileCollection": "file_collection",
    "FileProperties": "file_properties",
    "GetActionHistorySummaryDocumentResponse200": "get_action_history_summary_document_response_200",
    "GetActionHistorySummaryLinkResponse200": "get_action_history_summary_link_response_200",
    "GetCountLinksAcceptItem": "get_count_links_accept_item",
    "GetDocumentsAcceptItem": "get_documents_accept_item",
    "GetFilteredDocumentCollectionAcceptItem": "get_filtered_document_collection_accept_item",
    "GetRelatedDocumentsAcceptItem": "get_related_documents_accept_item",
    "GetRelationshipLinkOrLinksAcceptItem": "get_relationship_link_or_links_accept_item",
    "GetRelationshipTypesType": "get_relationship_types_type",
    "HeadersForDocumentsAcceptItem": "headers_for_documents_accept_item",
    "HeadersForRelatedDocumentsAcceptItem": "headers_for_related_documents_accept_item",
    "Historyinfo": "historyinfo",
    "HistoryinfoCollection": "historyinfo_collection",
    "Icon": "icon",
    "IconImageType": "icon_image_type",
    "Job": "job",
    "JobParameters": "job_parameters",
    "JobStatus": "job_status",
    "JsonPatchAddOperation": "json_patch_add_operation",
    "JsonPatchCopyOperation": "json_patch_copy_operation",
    "JsonPatchMoveOperation": "json_patch_move_operation",
    "JsonPatchRemoveOperation": "json_patch_remove_operation",
    "JsonPatchReplaceOperation": "json_patch_replace_operation",
    "JsonPatchTestOperation": "json_patch_test_operation",
    "LabelActionItem": "label_action_item",
    "LabelActionItemLabelType": "label_action_item_label_type",
    "LabelActionItemType": "label_action_item_type",
    "LabelLocalized": "label_localized",
    "LinkBulkOperationResult": "link_bulk_operation_result",
    "LinkBulkOperationResultCollection": "link_bulk_operation_result_collection",
    "LinkBulkOperationResultOperation": "link_bulk_operation_result_operation",
    "LinkableObject": "linkable_object",
    "LocalizableObject": "localizable_object",
    "MaskedDocumentAndLink": "masked_document_and_link",
    "MaskedDocumentCollection": "masked_document_collection",
    "MaskedEnrichedDocumentCollection": "masked_enriched_document_collection",
    "MaskedRelationshipLinkCollection": "masked_relationship_link_collection",
    "MinimallyMaskedDocumentCollection": "minimally_masked_document_collection",
    "MinimallyMaskedRelationshipLinkCollection": "minimally_masked_relationship_link_collection",
    "NodeDecoration": "node_decoration",
    "NumberFieldProperties": "number_field_properties",
    "PatchBulkDocumentsAcceptItem": "patch_bulk_documents_accept_item",
    "PatchBulkDocumentsContentItemType": "patch_bulk_documents_content_item_type",
    "PlainDocumentCollection": "plain_document_collection",
    "ReferenceList": "reference_list",
    "ReferenceListItem": "reference_list_item",
    "ReferenceListSummary": "reference_list_summary",
    "ReferenceListSummaryCollection": "reference_list_summary_collection",
    "RelationshipLink": "relationship_link",
    "RelationshipLinkCollection": "relationship_link_collection",
    "RelationshipLinkFieldValues": "relationship_link_field_values",
    "RelationshipStyle": "relationship_style",
    "RelationshipStyleDashType": "relationship_style_dash_type",
    "RelationshipType": "relationship_type",
    "RelationshipTypeCardinality": "relationship_type_cardinality",
    "RelationshipTypeDashType": "relationship_type_dash_type",
    "RelationshipTypeField": "relationship_type_field",
    "RelationshipTypeType": "relationship_type_type",
    "RestrictedFields": "restricted_fields",
    "SasCollection": "sas_collection",
    "SasError": "sas_error",
    "SasErrorErrorsItem": "sas_error_errors_item",
    "SasLink": "sas_link",
    "SasProperties": "sas_properties",
    "SasPropertiesLinksItem": "sas_properties_links_item",
    "SasProperty": "sas_property",
    "Sheet": "sheet",
    "SheetCell": "sheet_cell",
    "SheetCellType": "sheet_cell_type",
    "SheetCopySelection": "sheet_copy_selection",
    "SheetType": "sheet_type",
    "SolutionPublishResult": "solution_publish_result",
    "SolutionPublishResultError": "solution_publish_result_error",
    "SolutionPublishResultItem": "solution_publish_result_item",
    "SolutionPublishResultItemType": "solution_publish_result_item_type",
    "SortCriteria": "sort_criteria",
    "SortCriteriaSortOrder": "sort_criteria_sort_order",
    "SortableNameReference": "sortable_name_reference",
    "StyleCommonProperties": "style_common_properties",
    "SubActionItem": "sub_action_item",
    "SubActionItemType": "sub_action_item_type",
    "TableActionItem": "table_action_item",
    "TableActionItemType": "table_action_item_type",
    "TableMetadata": "table_metadata",
    "Task": "task",
    "TaskParameters": "task_parameters",
    "TaskStatus": "task_status",
    "TransactionType": "transaction_type",
    "TransactionTypeField": "transaction_type_field",
    "TransactionTypeLineColorFunctionType": "transaction_type_line_color_function_type",
    "TransactionTypeLineWidthFunctionType": "transaction_type_line_width_function_type",
    "UpdateInternalDocumentAccept": "update_internal_document_accept",
    "UpdateRelationshipLinkByIdAccept": "update_relationship_link_by_id_accept",
    "UserGroupChooserSelection": "user_group_chooser_selection",
    "UserGroupChooserSelectionType": "user_group_chooser_selection_type",
    "Version": "version",
    "VersionSummary": "version_summary",
    "VersionSummaryCollection": "version_summary_collection",
    "VersionValue": "version_value",
}

__all__ = (
    "Action",
    "ActionItemsItem",
    "ActionSummary",
    "ActionSummaryActionType",
    "ActionSummaryCollection",
    "ActionTableValue",
    "ActionTableValueType",
    "ActionTableValueValue",
    "ActionType",
    "ActionTypeCollection",
    "AuditableObject",
    "BulkConditionEvaluationRequest",
    "BulkConditionEvaluationResponse",
    "BulkDocumentPatchItem",
    "BulkDocumentPatchItemCollection",
    "BulkOperationResult",
    "BulkOperationResultCollection",
    "BulkOperationResultOperation",
    "BulkUploadInternalDocumentsContentItemType",
    "CanDeleteStoredObjectFieldResponse200Item",
    "ChildVersion",
    "ChildVersionSummary",
    "ChildVersionSummaryCollection",
    "ClientFieldPropertiesFieldNameMap",
    "ClientFieldPropertiesObjectMap",
    "ColumnDataType",
    "ColumnMetadata",
    "Comment",
    "CommentCategorySummary",
    "CommentCollection",
    "CommentUser",
    "ConditionEvaluationRequest",
    "ConditionEvaluationResponse",
    "CountLinksResult",
    "CountLinksResultCollection",
    "CreateNewInternalDocumentOperation",
    "DataField",
    "DataFieldDataType",
    "DataFieldLogicalDataType",
    "DataFieldUserSelectionStrategy",
    "DataObject",
    "DataStore",
    "DataStoreConnectionType",
    "DataStoreCredentials",
    "DataStoreSupportedType",
    "DataStoreSupportedTypeDefaultAdditionalFields",
    "DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty",
    "DataStoreType",
    "DescriptionLocalized",
    "Document",
    "DocumentAndLink",
    "DocumentFieldValues",
    "DocumentFilterRequest",
    "DocumentIdRequest",
    "EnrichedBulkOperationResult",
    "EnrichedBulkOperationResultCollection",
    "EnrichedBulkOperationResultOperation",
    "EnrichedDocument",
    "EnrichedDocumentCollection",
    "EntityStyle",
    "EntityType",
    "EntityTypeExpression",
    "EntityTypeExpressionArithmetic",
    "EntityTypeExpressionArithmeticOperator",
    "EntityTypeExpressionConditional",
    "EntityTypeExpressionConditionalOperator",
    "EntityTypeExpressionFieldReference",
    "EntityTypeExpressionFunctionCall",
    "EntityTypeExpressionFunctionCallFunctionName",
    "EntityTypeExpressionLiteral",
    "EntityTypeExpressionLiteralValue",
    "EntityTypeExpressionLogical",
    "EntityTypeExpressionLogicalOperator",
    "EntityTypeExpressionNamedParameter",
    "EntityTypeExpressionString",
    "EntityTypeExpressionStringOperator",
    "EntityTypeExpressionType",
    "EntityTypeField",
    "EntityTypeNodeShape",
    "EntityTypePublishCode",
    "EntityTypeSummary",
    "EntityTypeSummaryType",
    "EntityTypeType",
    "EntityTypeUrnType",
    "FieldDeletionError",
    "FieldDeletionErrorVersion",
    "FieldDeletionReference",
    "FieldDeletionReferenceOwnerType0",
    "FieldDeletionReferenceOwnerType0Storage",
    "FieldDeletionReferenceOwnerType0Type",
    "FieldDeletionReferenceParameters",
    "FieldMaskingConfiguration",
    "FieldRestriction",
    "FieldRestrictionFieldDataType",
    "FieldRestrictionUserSelectionStrategy",
    "FieldRestrictions",
    "FieldValue",
    "FieldValueCollection",
    "File",
    "FileCollection",
    "FileProperties",
    "GetActionHistorySummaryDocumentResponse200",
    "GetActionHistorySummaryLinkResponse200",
    "GetCountLinksAcceptItem",
    "GetDocumentsAcceptItem",
    "GetFilteredDocumentCollectionAcceptItem",
    "GetRelatedDocumentsAcceptItem",
    "GetRelationshipLinkOrLinksAcceptItem",
    "GetRelationshipTypesType",
    "HeadersForDocumentsAcceptItem",
    "HeadersForRelatedDocumentsAcceptItem",
    "Historyinfo",
    "HistoryinfoCollection",
    "Icon",
    "IconImageType",
    "Job",
    "JobParameters",
    "JobStatus",
    "JsonPatchAddOperation",
    "JsonPatchCopyOperation",
    "JsonPatchMoveOperation",
    "JsonPatchRemoveOperation",
    "JsonPatchReplaceOperation",
    "JsonPatchTestOperation",
    "LabelActionItem",
    "LabelActionItemLabelType",
    "LabelActionItemType",
    "LabelLocalized",
    "LinkBulkOperationResult",
    "LinkBulkOperationResultCollection",
    "LinkBulkOperationResultOperation",
    "LinkableObject",
    "LocalizableObject",
    "MaskedDocumentAndLink",
    "MaskedDocumentCollection",
    "MaskedEnrichedDocumentCollection",
    "MaskedRelationshipLinkCollection",
    "MinimallyMaskedDocumentCollection",
    "MinimallyMaskedRelationshipLinkCollection",
    "NodeDecoration",
    "NumberFieldProperties",
    "PatchBulkDocumentsAcceptItem",
    "PatchBulkDocumentsContentItemType",
    "PlainDocumentCollection",
    "ReferenceList",
    "ReferenceListItem",
    "ReferenceListSummary",
    "ReferenceListSummaryCollection",
    "RelationshipLink",
    "RelationshipLinkCollection",
    "RelationshipLinkFieldValues",
    "RelationshipStyle",
    "RelationshipStyleDashType",
    "RelationshipType",
    "RelationshipTypeCardinality",
    "RelationshipTypeDashType",
    "RelationshipTypeField",
    "RelationshipTypeType",
    "RestrictedFields",
    "SasCollection",
    "SasError",
    "SasErrorErrorsItem",
    "SasLink",
    "SasProperties",
    "SasPropertiesLinksItem",
    "SasProperty",
    "Sheet",
    "SheetCell",
    "SheetCellType",
    "SheetCopySelection",
    "SheetType",
    "SolutionPublishResult",
    "SolutionPublishResultError",
    "SolutionPublishResultItem",
    "SolutionPublishResultItemType",
    "SortCriteria",
    "SortCriteriaSortOrder",
    "SortableNameReference",
    "StyleCommonProperties",
    "SubActionItem",
    "SubActionItemType",
    "TableActionItem",
    "TableActionItemType",
    "TableMetadata",
    "Task",
    "TaskParameters",
    "TaskStatus",
    "TransactionType",
    "TransactionTypeField",
    "TransactionTypeLineColorFunctionType",
    "TransactionTypeLineWidthFunctionType",
    "UpdateInternalDocumentAccept",
    "UpdateRelationshipLinkByIdAccept",
    "UserGroupChooserSelection",
    "UserGroupChooserSelectionType",
    "Version",
    "VersionSummary",
    "VersionSummaryCollection",
    "VersionValue",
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

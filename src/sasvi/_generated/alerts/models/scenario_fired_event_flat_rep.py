# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.scenario_fired_event_rep_display_type_code import (
    ScenarioFiredEventRepDisplayTypeCode,
    check_scenario_fired_event_rep_display_type_code,
)
from ..models.scenario_fired_event_rep_replication_policy import (
    ScenarioFiredEventRepReplicationPolicy,
    check_scenario_fired_event_rep_replication_policy,
)
from ..models.scenario_fired_event_rep_value_type import (
    ScenarioFiredEventRepValueType,
    check_scenario_fired_event_rep_value_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.contributing_object_rep import ContributingObjectRep
    from ..models.link import Link
    from ..models.scenario_fired_event_rep_message_values_json import (
        ScenarioFiredEventRepMessageValuesJson,
    )
    from ..models.scenario_fired_event_rep_value import ScenarioFiredEventRepValue


T = TypeVar("T", bound="ScenarioFiredEventFlatRep")


@_attrs_define
class ScenarioFiredEventFlatRep:
    """A scenario-fired event representation in the flat format.

    Attributes:
        version (int | Unset):
        scenario_fired_event_id (str | Unset):
        scenario_fired_entity_type (str | Unset):
        scenario_fired_entity_label (str | Unset): Populated only if the `includeScenarioFiredEventLabels=true` query
            parameter is provided.
        scenario_fired_entity_id (str | Unset):
        scenario_id (str | Unset):
        scenario_name (str | Unset):
        scenario_description (str | Unset):
        scenario_origin_code (str | Unset):
        rule_id (str | Unset):
        deployment_id (str | Unset):
        origin_data_text (str | Unset):
        score (int | Unset):
        minimum_score (int | Unset):
        maximum_score (int | Unset):
        mean_score (int | Unset):
        display_flag (bool | Unset):
        display_type_code (ScenarioFiredEventRepDisplayTypeCode | Unset):
        display_format (str | Unset):
        message_template_text (str | Unset):
        message_values_json (ScenarioFiredEventRepMessageValuesJson | Unset):
        message_values_json_as_text (str | Unset):
        weight (int | Unset):
        recommended_queue_id (str | Unset):
        recommended_queue_name (str | Unset): Populated only if the `includeScenarioFiredEventLabels=true` query
            parameter is provided.
        context_relationship_name (str | Unset):
        context_time_stamp_field_name (str | Unset):
        context_time_stamp_field_label (str | Unset): Populated only if the `includeScenarioFiredEventLabels=true` query
            parameter is provided.
        context_start_time_stamp (str | Unset):
        context_end_time_stamp (str | Unset):
        replicate_flag (bool | Unset):
        replication_policy (ScenarioFiredEventRepReplicationPolicy | Unset):
        external_replication_entity_name (str | Unset):
        external_replication_entity_label (str | Unset): Populated only if the `includeScenarioFiredEventLabels=true`
            query parameter is provided.
        external_replication_entity_sfe_id_field_name (str | Unset):
        external_replication_entity_sfe_id_field_label (str | Unset): Populated only if the
            `includeScenarioFiredEventLabels=true` query parameter is provided.
        triggering_flag_name (str | Unset):
        contributing_objects (list[ContributingObjectRep] | Unset):
        current_disposition_resolution_code (str | Unset):
        current_disposition_resolution_label (str | Unset): Populated only if the `includeScenarioFiredEventLabels=true`
            query parameter is provided.
        current_productive_user_id (str | Unset):
        current_productive_user_name (str | Unset): Populated only if the `includeScenarioFiredEventLabels=true` query
            parameter is provided.
        current_productive_time_stamp (str | Unset):
        current_disposition_comment (str | Unset):
        received_scenario_fired_entity_type (str | Unset):
        received_scenario_fired_entity_id (str | Unset):
        received_scenario_fired_entity_label (str | Unset): Populated only if the `includeScenarioFiredEventLabels=true`
            query parameter is provided.
        value_text (str | Unset):
        value_numeric (float | Unset):
        value_time_stamp (str | Unset):
        value_boolean (bool | Unset):
        value (ScenarioFiredEventRepValue | Unset):
        value_type (ScenarioFiredEventRepValueType | Unset):
        duplicated_flag (bool | Unset):
        duplicated_from_id (str | Unset):
        run_start_time_stamp (str | Unset):
        segment_group_id (str | Unset):
        entity_segment_code (str | Unset):
        applied_segment_code (str | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        created_by_name (str | Unset): Populated only if the `includeScenarioFiredEventLabels=true` query parameter is
            provided.
        modified_by (str | Unset):
        modified_by_name (str | Unset): Populated only if the `includeScenarioFiredEventLabels=true` query parameter is
            provided.
        links (list[Link] | Unset):
        alerting_event_id (str | Unset):
        alertingEventId (str | Unset):
    """

    version: int | Unset = UNSET
    scenario_fired_event_id: str | Unset = UNSET
    scenario_fired_entity_type: str | Unset = UNSET
    scenario_fired_entity_label: str | Unset = UNSET
    scenario_fired_entity_id: str | Unset = UNSET
    scenario_id: str | Unset = UNSET
    scenario_name: str | Unset = UNSET
    scenario_description: str | Unset = UNSET
    scenario_origin_code: str | Unset = UNSET
    rule_id: str | Unset = UNSET
    deployment_id: str | Unset = UNSET
    origin_data_text: str | Unset = UNSET
    score: int | Unset = UNSET
    minimum_score: int | Unset = UNSET
    maximum_score: int | Unset = UNSET
    mean_score: int | Unset = UNSET
    display_flag: bool | Unset = UNSET
    display_type_code: ScenarioFiredEventRepDisplayTypeCode | Unset = UNSET
    display_format: str | Unset = UNSET
    message_template_text: str | Unset = UNSET
    message_values_json: ScenarioFiredEventRepMessageValuesJson | Unset = UNSET
    message_values_json_as_text: str | Unset = UNSET
    weight: int | Unset = UNSET
    recommended_queue_id: str | Unset = UNSET
    recommended_queue_name: str | Unset = UNSET
    context_relationship_name: str | Unset = UNSET
    context_time_stamp_field_name: str | Unset = UNSET
    context_time_stamp_field_label: str | Unset = UNSET
    context_start_time_stamp: str | Unset = UNSET
    context_end_time_stamp: str | Unset = UNSET
    replicate_flag: bool | Unset = UNSET
    replication_policy: ScenarioFiredEventRepReplicationPolicy | Unset = UNSET
    external_replication_entity_name: str | Unset = UNSET
    external_replication_entity_label: str | Unset = UNSET
    external_replication_entity_sfe_id_field_name: str | Unset = UNSET
    external_replication_entity_sfe_id_field_label: str | Unset = UNSET
    triggering_flag_name: str | Unset = UNSET
    contributing_objects: list[ContributingObjectRep] | Unset = UNSET
    current_disposition_resolution_code: str | Unset = UNSET
    current_disposition_resolution_label: str | Unset = UNSET
    current_productive_user_id: str | Unset = UNSET
    current_productive_user_name: str | Unset = UNSET
    current_productive_time_stamp: str | Unset = UNSET
    current_disposition_comment: str | Unset = UNSET
    received_scenario_fired_entity_type: str | Unset = UNSET
    received_scenario_fired_entity_id: str | Unset = UNSET
    received_scenario_fired_entity_label: str | Unset = UNSET
    value_text: str | Unset = UNSET
    value_numeric: float | Unset = UNSET
    value_time_stamp: str | Unset = UNSET
    value_boolean: bool | Unset = UNSET
    value: ScenarioFiredEventRepValue | Unset = UNSET
    value_type: ScenarioFiredEventRepValueType | Unset = UNSET
    duplicated_flag: bool | Unset = UNSET
    duplicated_from_id: str | Unset = UNSET
    run_start_time_stamp: str | Unset = UNSET
    segment_group_id: str | Unset = UNSET
    entity_segment_code: str | Unset = UNSET
    applied_segment_code: str | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    created_by_name: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    modified_by_name: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    alerting_event_id: str | Unset = UNSET
    alertingEventId: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        scenario_fired_event_id = self.scenario_fired_event_id

        scenario_fired_entity_type = self.scenario_fired_entity_type

        scenario_fired_entity_label = self.scenario_fired_entity_label

        scenario_fired_entity_id = self.scenario_fired_entity_id

        scenario_id = self.scenario_id

        scenario_name = self.scenario_name

        scenario_description = self.scenario_description

        scenario_origin_code = self.scenario_origin_code

        rule_id = self.rule_id

        deployment_id = self.deployment_id

        origin_data_text = self.origin_data_text

        score = self.score

        minimum_score = self.minimum_score

        maximum_score = self.maximum_score

        mean_score = self.mean_score

        display_flag = self.display_flag

        display_type_code: str | Unset = UNSET
        if not isinstance(self.display_type_code, Unset):
            display_type_code = self.display_type_code

        display_format = self.display_format

        message_template_text = self.message_template_text

        message_values_json: dict[str, Any] | Unset = UNSET
        if not isinstance(self.message_values_json, Unset):
            message_values_json = self.message_values_json.to_dict()

        message_values_json_as_text = self.message_values_json_as_text

        weight = self.weight

        recommended_queue_id = self.recommended_queue_id

        recommended_queue_name = self.recommended_queue_name

        context_relationship_name = self.context_relationship_name

        context_time_stamp_field_name = self.context_time_stamp_field_name

        context_time_stamp_field_label = self.context_time_stamp_field_label

        context_start_time_stamp = self.context_start_time_stamp

        context_end_time_stamp = self.context_end_time_stamp

        replicate_flag = self.replicate_flag

        replication_policy: str | Unset = UNSET
        if not isinstance(self.replication_policy, Unset):
            replication_policy = self.replication_policy

        external_replication_entity_name = self.external_replication_entity_name

        external_replication_entity_label = self.external_replication_entity_label

        external_replication_entity_sfe_id_field_name = (
            self.external_replication_entity_sfe_id_field_name
        )

        external_replication_entity_sfe_id_field_label = (
            self.external_replication_entity_sfe_id_field_label
        )

        triggering_flag_name = self.triggering_flag_name

        contributing_objects: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.contributing_objects, Unset):
            contributing_objects = []
            for contributing_objects_item_data in self.contributing_objects:
                contributing_objects_item = contributing_objects_item_data.to_dict()
                contributing_objects.append(contributing_objects_item)

        current_disposition_resolution_code = self.current_disposition_resolution_code

        current_disposition_resolution_label = self.current_disposition_resolution_label

        current_productive_user_id = self.current_productive_user_id

        current_productive_user_name = self.current_productive_user_name

        current_productive_time_stamp = self.current_productive_time_stamp

        current_disposition_comment = self.current_disposition_comment

        received_scenario_fired_entity_type = self.received_scenario_fired_entity_type

        received_scenario_fired_entity_id = self.received_scenario_fired_entity_id

        received_scenario_fired_entity_label = self.received_scenario_fired_entity_label

        value_text = self.value_text

        value_numeric = self.value_numeric

        value_time_stamp = self.value_time_stamp

        value_boolean = self.value_boolean

        value: dict[str, Any] | Any | Unset = UNSET
        if not isinstance(self.value, Unset):
            if hasattr(self.value, "to_dict"):
                value = self.value.to_dict()
            elif isinstance(self.value, Mapping):
                value = dict(self.value)
            else:
                value = self.value

        value_type: str | Unset = UNSET
        if not isinstance(self.value_type, Unset):
            value_type = self.value_type

        duplicated_flag = self.duplicated_flag

        duplicated_from_id = self.duplicated_from_id

        run_start_time_stamp = self.run_start_time_stamp

        segment_group_id = self.segment_group_id

        entity_segment_code = self.entity_segment_code

        applied_segment_code = self.applied_segment_code

        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        created_by = self.created_by

        created_by_name = self.created_by_name

        modified_by = self.modified_by

        modified_by_name = self.modified_by_name

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        alerting_event_id = self.alerting_event_id

        alertingEventId = self.alertingEventId

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if scenario_fired_event_id is not UNSET:
            field_dict["scenarioFiredEventId"] = scenario_fired_event_id
        if scenario_fired_entity_type is not UNSET:
            field_dict["scenarioFiredEntityType"] = scenario_fired_entity_type
        if scenario_fired_entity_label is not UNSET:
            field_dict["scenarioFiredEntityLabel"] = scenario_fired_entity_label
        if scenario_fired_entity_id is not UNSET:
            field_dict["scenarioFiredEntityId"] = scenario_fired_entity_id
        if scenario_id is not UNSET:
            field_dict["scenarioId"] = scenario_id
        if scenario_name is not UNSET:
            field_dict["scenarioName"] = scenario_name
        if scenario_description is not UNSET:
            field_dict["scenarioDescription"] = scenario_description
        if scenario_origin_code is not UNSET:
            field_dict["scenarioOriginCode"] = scenario_origin_code
        if rule_id is not UNSET:
            field_dict["ruleId"] = rule_id
        if deployment_id is not UNSET:
            field_dict["deploymentId"] = deployment_id
        if origin_data_text is not UNSET:
            field_dict["originDataText"] = origin_data_text
        if score is not UNSET:
            field_dict["score"] = score
        if minimum_score is not UNSET:
            field_dict["minimumScore"] = minimum_score
        if maximum_score is not UNSET:
            field_dict["maximumScore"] = maximum_score
        if mean_score is not UNSET:
            field_dict["meanScore"] = mean_score
        if display_flag is not UNSET:
            field_dict["displayFlag"] = display_flag
        if display_type_code is not UNSET:
            field_dict["displayTypeCode"] = display_type_code
        if display_format is not UNSET:
            field_dict["displayFormat"] = display_format
        if message_template_text is not UNSET:
            field_dict["messageTemplateText"] = message_template_text
        if message_values_json is not UNSET:
            field_dict["messageValuesJson"] = message_values_json
        if message_values_json_as_text is not UNSET:
            field_dict["messageValuesJsonAsText"] = message_values_json_as_text
        if weight is not UNSET:
            field_dict["weight"] = weight
        if recommended_queue_id is not UNSET:
            field_dict["recommendedQueueId"] = recommended_queue_id
        if recommended_queue_name is not UNSET:
            field_dict["recommendedQueueName"] = recommended_queue_name
        if context_relationship_name is not UNSET:
            field_dict["contextRelationshipName"] = context_relationship_name
        if context_time_stamp_field_name is not UNSET:
            field_dict["contextTimeStampFieldName"] = context_time_stamp_field_name
        if context_time_stamp_field_label is not UNSET:
            field_dict["contextTimeStampFieldLabel"] = context_time_stamp_field_label
        if context_start_time_stamp is not UNSET:
            field_dict["contextStartTimeStamp"] = context_start_time_stamp
        if context_end_time_stamp is not UNSET:
            field_dict["contextEndTimeStamp"] = context_end_time_stamp
        if replicate_flag is not UNSET:
            field_dict["replicateFlag"] = replicate_flag
        if replication_policy is not UNSET:
            field_dict["replicationPolicy"] = replication_policy
        if external_replication_entity_name is not UNSET:
            field_dict["externalReplicationEntityName"] = external_replication_entity_name
        if external_replication_entity_label is not UNSET:
            field_dict["externalReplicationEntityLabel"] = external_replication_entity_label
        if external_replication_entity_sfe_id_field_name is not UNSET:
            field_dict["externalReplicationEntitySFEIdFieldName"] = (
                external_replication_entity_sfe_id_field_name
            )
        if external_replication_entity_sfe_id_field_label is not UNSET:
            field_dict["externalReplicationEntitySFEIdFieldLabel"] = (
                external_replication_entity_sfe_id_field_label
            )
        if triggering_flag_name is not UNSET:
            field_dict["triggeringFlagName"] = triggering_flag_name
        if contributing_objects is not UNSET:
            field_dict["contributingObjects"] = contributing_objects
        if current_disposition_resolution_code is not UNSET:
            field_dict["currentDispositionResolutionCode"] = current_disposition_resolution_code
        if current_disposition_resolution_label is not UNSET:
            field_dict["currentDispositionResolutionLabel"] = current_disposition_resolution_label
        if current_productive_user_id is not UNSET:
            field_dict["currentProductiveUserId"] = current_productive_user_id
        if current_productive_user_name is not UNSET:
            field_dict["currentProductiveUserName"] = current_productive_user_name
        if current_productive_time_stamp is not UNSET:
            field_dict["currentProductiveTimeStamp"] = current_productive_time_stamp
        if current_disposition_comment is not UNSET:
            field_dict["currentDispositionComment"] = current_disposition_comment
        if received_scenario_fired_entity_type is not UNSET:
            field_dict["receivedScenarioFiredEntityType"] = received_scenario_fired_entity_type
        if received_scenario_fired_entity_id is not UNSET:
            field_dict["receivedScenarioFiredEntityId"] = received_scenario_fired_entity_id
        if received_scenario_fired_entity_label is not UNSET:
            field_dict["receivedScenarioFiredEntityLabel"] = received_scenario_fired_entity_label
        if value_text is not UNSET:
            field_dict["valueText"] = value_text
        if value_numeric is not UNSET:
            field_dict["valueNumeric"] = value_numeric
        if value_time_stamp is not UNSET:
            field_dict["valueTimeStamp"] = value_time_stamp
        if value_boolean is not UNSET:
            field_dict["valueBoolean"] = value_boolean
        if value is not UNSET:
            field_dict["value"] = value
        if value_type is not UNSET:
            field_dict["valueType"] = value_type
        if duplicated_flag is not UNSET:
            field_dict["duplicatedFlag"] = duplicated_flag
        if duplicated_from_id is not UNSET:
            field_dict["duplicatedFromId"] = duplicated_from_id
        if run_start_time_stamp is not UNSET:
            field_dict["runStartTimeStamp"] = run_start_time_stamp
        if segment_group_id is not UNSET:
            field_dict["segmentGroupId"] = segment_group_id
        if entity_segment_code is not UNSET:
            field_dict["entitySegmentCode"] = entity_segment_code
        if applied_segment_code is not UNSET:
            field_dict["appliedSegmentCode"] = applied_segment_code
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if created_by_name is not UNSET:
            field_dict["createdByName"] = created_by_name
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if modified_by_name is not UNSET:
            field_dict["modifiedByName"] = modified_by_name
        if links is not UNSET:
            field_dict["links"] = links
        if alerting_event_id is not UNSET:
            field_dict["alerting_event_id"] = alerting_event_id
        if alertingEventId is not UNSET:
            field_dict["alertingEventId"] = alertingEventId

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.contributing_object_rep import ContributingObjectRep  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415
        from ..models.scenario_fired_event_rep_message_values_json import (
            ScenarioFiredEventRepMessageValuesJson,  # noqa: PLC0415
        )
        from ..models.scenario_fired_event_rep_value import (
            ScenarioFiredEventRepValue,  # noqa: PLC0415
        )

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        scenario_fired_event_id = d.pop("scenarioFiredEventId", UNSET)

        scenario_fired_entity_type = d.pop("scenarioFiredEntityType", UNSET)

        scenario_fired_entity_label = d.pop("scenarioFiredEntityLabel", UNSET)

        scenario_fired_entity_id = d.pop("scenarioFiredEntityId", UNSET)

        scenario_id = d.pop("scenarioId", UNSET)

        scenario_name = d.pop("scenarioName", UNSET)

        scenario_description = d.pop("scenarioDescription", UNSET)

        scenario_origin_code = d.pop("scenarioOriginCode", UNSET)

        rule_id = d.pop("ruleId", UNSET)

        deployment_id = d.pop("deploymentId", UNSET)

        origin_data_text = d.pop("originDataText", UNSET)

        score = d.pop("score", UNSET)

        minimum_score = d.pop("minimumScore", UNSET)

        maximum_score = d.pop("maximumScore", UNSET)

        mean_score = d.pop("meanScore", UNSET)

        display_flag = d.pop("displayFlag", UNSET)

        _display_type_code = d.pop("displayTypeCode", UNSET)
        if _display_type_code is None:
            _display_type_code = null_as_unset(cls.__name__, "displayTypeCode")
        display_type_code: ScenarioFiredEventRepDisplayTypeCode | Unset
        if isinstance(_display_type_code, Unset):
            display_type_code = UNSET
        else:
            display_type_code = check_scenario_fired_event_rep_display_type_code(_display_type_code)

        display_format = d.pop("displayFormat", UNSET)

        message_template_text = d.pop("messageTemplateText", UNSET)

        _message_values_json = d.pop("messageValuesJson", UNSET)
        if _message_values_json is None:
            _message_values_json = null_as_unset(cls.__name__, "messageValuesJson")
        message_values_json: ScenarioFiredEventRepMessageValuesJson | Unset
        if isinstance(_message_values_json, Unset):
            message_values_json = UNSET
        else:
            message_values_json = ScenarioFiredEventRepMessageValuesJson.from_dict(
                _message_values_json
            )

        message_values_json_as_text = d.pop("messageValuesJsonAsText", UNSET)

        weight = d.pop("weight", UNSET)

        recommended_queue_id = d.pop("recommendedQueueId", UNSET)

        recommended_queue_name = d.pop("recommendedQueueName", UNSET)

        context_relationship_name = d.pop("contextRelationshipName", UNSET)

        context_time_stamp_field_name = d.pop("contextTimeStampFieldName", UNSET)

        context_time_stamp_field_label = d.pop("contextTimeStampFieldLabel", UNSET)

        context_start_time_stamp = d.pop("contextStartTimeStamp", UNSET)

        context_end_time_stamp = d.pop("contextEndTimeStamp", UNSET)

        replicate_flag = d.pop("replicateFlag", UNSET)

        _replication_policy = d.pop("replicationPolicy", UNSET)
        if _replication_policy is None:
            _replication_policy = null_as_unset(cls.__name__, "replicationPolicy")
        replication_policy: ScenarioFiredEventRepReplicationPolicy | Unset
        if isinstance(_replication_policy, Unset):
            replication_policy = UNSET
        else:
            replication_policy = check_scenario_fired_event_rep_replication_policy(
                _replication_policy
            )

        external_replication_entity_name = d.pop("externalReplicationEntityName", UNSET)

        external_replication_entity_label = d.pop("externalReplicationEntityLabel", UNSET)

        external_replication_entity_sfe_id_field_name = d.pop(
            "externalReplicationEntitySFEIdFieldName", UNSET
        )

        external_replication_entity_sfe_id_field_label = d.pop(
            "externalReplicationEntitySFEIdFieldLabel", UNSET
        )

        triggering_flag_name = d.pop("triggeringFlagName", UNSET)

        _contributing_objects = d.pop("contributingObjects", UNSET)
        if _contributing_objects is None:
            _contributing_objects = null_as_unset(cls.__name__, "contributingObjects")
        contributing_objects: list[ContributingObjectRep] | Unset = UNSET
        if _contributing_objects is not UNSET:
            contributing_objects = []
            for contributing_objects_item_data in _contributing_objects:
                contributing_objects_item = ContributingObjectRep.from_dict(
                    contributing_objects_item_data
                )

                contributing_objects.append(contributing_objects_item)

        current_disposition_resolution_code = d.pop("currentDispositionResolutionCode", UNSET)

        current_disposition_resolution_label = d.pop("currentDispositionResolutionLabel", UNSET)

        current_productive_user_id = d.pop("currentProductiveUserId", UNSET)

        current_productive_user_name = d.pop("currentProductiveUserName", UNSET)

        current_productive_time_stamp = d.pop("currentProductiveTimeStamp", UNSET)

        current_disposition_comment = d.pop("currentDispositionComment", UNSET)

        received_scenario_fired_entity_type = d.pop("receivedScenarioFiredEntityType", UNSET)

        received_scenario_fired_entity_id = d.pop("receivedScenarioFiredEntityId", UNSET)

        received_scenario_fired_entity_label = d.pop("receivedScenarioFiredEntityLabel", UNSET)

        value_text = d.pop("valueText", UNSET)

        value_numeric = d.pop("valueNumeric", UNSET)

        value_time_stamp = d.pop("valueTimeStamp", UNSET)

        value_boolean = d.pop("valueBoolean", UNSET)

        _value = d.pop("value", UNSET)
        value: ScenarioFiredEventRepValue | Any | Unset
        if isinstance(_value, Unset):
            value = UNSET
        elif isinstance(_value, dict):
            value = ScenarioFiredEventRepValue.from_dict(_value)
        else:
            value = _value

        _value_type = d.pop("valueType", UNSET)
        if _value_type is None:
            _value_type = null_as_unset(cls.__name__, "valueType")
        value_type: ScenarioFiredEventRepValueType | Unset
        if isinstance(_value_type, Unset):
            value_type = UNSET
        else:
            value_type = check_scenario_fired_event_rep_value_type(_value_type)

        duplicated_flag = d.pop("duplicatedFlag", UNSET)

        duplicated_from_id = d.pop("duplicatedFromId", UNSET)

        run_start_time_stamp = d.pop("runStartTimeStamp", UNSET)

        segment_group_id = d.pop("segmentGroupId", UNSET)

        entity_segment_code = d.pop("entitySegmentCode", UNSET)

        applied_segment_code = d.pop("appliedSegmentCode", UNSET)

        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        created_by = d.pop("createdBy", UNSET)

        created_by_name = d.pop("createdByName", UNSET)

        modified_by = d.pop("modifiedBy", UNSET)

        modified_by_name = d.pop("modifiedByName", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        alerting_event_id = d.pop("alerting_event_id", UNSET)

        alertingEventId = d.pop("alertingEventId", UNSET)

        scenario_fired_event_flat_rep = cls(
            version=version,
            scenario_fired_event_id=scenario_fired_event_id,
            scenario_fired_entity_type=scenario_fired_entity_type,
            scenario_fired_entity_label=scenario_fired_entity_label,
            scenario_fired_entity_id=scenario_fired_entity_id,
            scenario_id=scenario_id,
            scenario_name=scenario_name,
            scenario_description=scenario_description,
            scenario_origin_code=scenario_origin_code,
            rule_id=rule_id,
            deployment_id=deployment_id,
            origin_data_text=origin_data_text,
            score=score,
            minimum_score=minimum_score,
            maximum_score=maximum_score,
            mean_score=mean_score,
            display_flag=display_flag,
            display_type_code=display_type_code,
            display_format=display_format,
            message_template_text=message_template_text,
            message_values_json=message_values_json,
            message_values_json_as_text=message_values_json_as_text,
            weight=weight,
            recommended_queue_id=recommended_queue_id,
            recommended_queue_name=recommended_queue_name,
            context_relationship_name=context_relationship_name,
            context_time_stamp_field_name=context_time_stamp_field_name,
            context_time_stamp_field_label=context_time_stamp_field_label,
            context_start_time_stamp=context_start_time_stamp,
            context_end_time_stamp=context_end_time_stamp,
            replicate_flag=replicate_flag,
            replication_policy=replication_policy,
            external_replication_entity_name=external_replication_entity_name,
            external_replication_entity_label=external_replication_entity_label,
            external_replication_entity_sfe_id_field_name=external_replication_entity_sfe_id_field_name,
            external_replication_entity_sfe_id_field_label=external_replication_entity_sfe_id_field_label,
            triggering_flag_name=triggering_flag_name,
            contributing_objects=contributing_objects,
            current_disposition_resolution_code=current_disposition_resolution_code,
            current_disposition_resolution_label=current_disposition_resolution_label,
            current_productive_user_id=current_productive_user_id,
            current_productive_user_name=current_productive_user_name,
            current_productive_time_stamp=current_productive_time_stamp,
            current_disposition_comment=current_disposition_comment,
            received_scenario_fired_entity_type=received_scenario_fired_entity_type,
            received_scenario_fired_entity_id=received_scenario_fired_entity_id,
            received_scenario_fired_entity_label=received_scenario_fired_entity_label,
            value_text=value_text,
            value_numeric=value_numeric,
            value_time_stamp=value_time_stamp,
            value_boolean=value_boolean,
            value=value,
            value_type=value_type,
            duplicated_flag=duplicated_flag,
            duplicated_from_id=duplicated_from_id,
            run_start_time_stamp=run_start_time_stamp,
            segment_group_id=segment_group_id,
            entity_segment_code=entity_segment_code,
            applied_segment_code=applied_segment_code,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            created_by_name=created_by_name,
            modified_by=modified_by,
            modified_by_name=modified_by_name,
            links=links,
            alerting_event_id=alerting_event_id,
            alertingEventId=alertingEventId,
        )

        scenario_fired_event_flat_rep.additional_properties = d
        return scenario_fired_event_flat_rep

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

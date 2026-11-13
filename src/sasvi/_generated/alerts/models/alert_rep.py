# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.alert_rep_disposition_data_json import AlertRepDispositionDataJson
    from ..models.alert_rep_enrichment_json import AlertRepEnrichmentJson
    from ..models.link import Link


T = TypeVar("T", bound="AlertRep")


@_attrs_define
class AlertRep:
    """A full alert representation.

    Attributes:
        links (list[Link] | Unset):
        domain_id (str | Unset):
        alert_id (str | Unset):
        alert_version (int | Unset):
        alert_version_time_stamp (str | Unset):
        actionable_entity_type (str | Unset):
        actionable_entity_id (str | Unset):
        actionable_entity_label (str | Unset):
        initial_score (int | Unset):
        current_score (int | Unset):
        high_score (int | Unset):
        alert_origin_code (str | Unset):
        alert_type_code (str | Unset):
        alert_trigger_text (str | Unset):
        model_name (str | Unset):
        status_time_stamp (str | Unset):
        enrichment_json (AlertRepEnrichmentJson | Unset):
        alert_disposition_code (str | Unset):
        disposition_time_stamp (str | Unset):
        disposition_reason_code (str | Unset):
        disposition_note (str | Unset):
        suppress_flag (bool | Unset):
        suppress_duration (int | Unset):
        suppression_end_time_stamp (str | Unset):
        hold_flag (bool | Unset):
        hold_duration (int | Unset):
        hold_end_time_stamp (str | Unset):
        hold_reason_code (str | Unset):
        route_flag (bool | Unset):
        queue_entry_time_stamp (str | Unset):
        assigned_user_id (str | Unset):
        assignment_time_stamp (str | Unset):
        checkout_user_id (str | Unset):
        checkout_time_stamp (str | Unset):
        alert_productive_flag (bool | Unset):
        alert_service_count (int | Unset):
        user_service_time_stamp (str | Unset):
        system_service_time_stamp (str | Unset):
        disposition_data_json (AlertRepDispositionDataJson | Unset):
        alert_status_id (str | Unset):
        initial_alerting_event_id (str | Unset):
        current_alerting_event_id (str | Unset):
        high_alerting_event_id (str | Unset):
        queue_id (str | Unset):
        last_update_number (int | Unset):
        logical_delete_flag (bool | Unset):
        alert_disposition_id (str | Unset):
        alert_disposition_resolution_code (str | Unset):
        auto_close_time_stamp (str | Unset):
        auto_activate_time_stamp (str | Unset):
        auto_activate_score (int | Unset):
        strategy_range_low (int | Unset):
        strategy_range_high (int | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
    """

    links: list[Link] | Unset = UNSET
    domain_id: str | Unset = UNSET
    alert_id: str | Unset = UNSET
    alert_version: int | Unset = UNSET
    alert_version_time_stamp: str | Unset = UNSET
    actionable_entity_type: str | Unset = UNSET
    actionable_entity_id: str | Unset = UNSET
    actionable_entity_label: str | Unset = UNSET
    initial_score: int | Unset = UNSET
    current_score: int | Unset = UNSET
    high_score: int | Unset = UNSET
    alert_origin_code: str | Unset = UNSET
    alert_type_code: str | Unset = UNSET
    alert_trigger_text: str | Unset = UNSET
    model_name: str | Unset = UNSET
    status_time_stamp: str | Unset = UNSET
    enrichment_json: AlertRepEnrichmentJson | Unset = UNSET
    alert_disposition_code: str | Unset = UNSET
    disposition_time_stamp: str | Unset = UNSET
    disposition_reason_code: str | Unset = UNSET
    disposition_note: str | Unset = UNSET
    suppress_flag: bool | Unset = UNSET
    suppress_duration: int | Unset = UNSET
    suppression_end_time_stamp: str | Unset = UNSET
    hold_flag: bool | Unset = UNSET
    hold_duration: int | Unset = UNSET
    hold_end_time_stamp: str | Unset = UNSET
    hold_reason_code: str | Unset = UNSET
    route_flag: bool | Unset = UNSET
    queue_entry_time_stamp: str | Unset = UNSET
    assigned_user_id: str | Unset = UNSET
    assignment_time_stamp: str | Unset = UNSET
    checkout_user_id: str | Unset = UNSET
    checkout_time_stamp: str | Unset = UNSET
    alert_productive_flag: bool | Unset = UNSET
    alert_service_count: int | Unset = UNSET
    user_service_time_stamp: str | Unset = UNSET
    system_service_time_stamp: str | Unset = UNSET
    disposition_data_json: AlertRepDispositionDataJson | Unset = UNSET
    alert_status_id: str | Unset = UNSET
    initial_alerting_event_id: str | Unset = UNSET
    current_alerting_event_id: str | Unset = UNSET
    high_alerting_event_id: str | Unset = UNSET
    queue_id: str | Unset = UNSET
    last_update_number: int | Unset = UNSET
    logical_delete_flag: bool | Unset = UNSET
    alert_disposition_id: str | Unset = UNSET
    alert_disposition_resolution_code: str | Unset = UNSET
    auto_close_time_stamp: str | Unset = UNSET
    auto_activate_time_stamp: str | Unset = UNSET
    auto_activate_score: int | Unset = UNSET
    strategy_range_low: int | Unset = UNSET
    strategy_range_high: int | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        domain_id = self.domain_id

        alert_id = self.alert_id

        alert_version = self.alert_version

        alert_version_time_stamp = self.alert_version_time_stamp

        actionable_entity_type = self.actionable_entity_type

        actionable_entity_id = self.actionable_entity_id

        actionable_entity_label = self.actionable_entity_label

        initial_score = self.initial_score

        current_score = self.current_score

        high_score = self.high_score

        alert_origin_code = self.alert_origin_code

        alert_type_code = self.alert_type_code

        alert_trigger_text = self.alert_trigger_text

        model_name = self.model_name

        status_time_stamp = self.status_time_stamp

        enrichment_json: dict[str, Any] | Unset = UNSET
        if not isinstance(self.enrichment_json, Unset):
            enrichment_json = self.enrichment_json.to_dict()

        alert_disposition_code = self.alert_disposition_code

        disposition_time_stamp = self.disposition_time_stamp

        disposition_reason_code = self.disposition_reason_code

        disposition_note = self.disposition_note

        suppress_flag = self.suppress_flag

        suppress_duration = self.suppress_duration

        suppression_end_time_stamp = self.suppression_end_time_stamp

        hold_flag = self.hold_flag

        hold_duration = self.hold_duration

        hold_end_time_stamp = self.hold_end_time_stamp

        hold_reason_code = self.hold_reason_code

        route_flag = self.route_flag

        queue_entry_time_stamp = self.queue_entry_time_stamp

        assigned_user_id = self.assigned_user_id

        assignment_time_stamp = self.assignment_time_stamp

        checkout_user_id = self.checkout_user_id

        checkout_time_stamp = self.checkout_time_stamp

        alert_productive_flag = self.alert_productive_flag

        alert_service_count = self.alert_service_count

        user_service_time_stamp = self.user_service_time_stamp

        system_service_time_stamp = self.system_service_time_stamp

        disposition_data_json: dict[str, Any] | Unset = UNSET
        if not isinstance(self.disposition_data_json, Unset):
            disposition_data_json = self.disposition_data_json.to_dict()

        alert_status_id = self.alert_status_id

        initial_alerting_event_id = self.initial_alerting_event_id

        current_alerting_event_id = self.current_alerting_event_id

        high_alerting_event_id = self.high_alerting_event_id

        queue_id = self.queue_id

        last_update_number = self.last_update_number

        logical_delete_flag = self.logical_delete_flag

        alert_disposition_id = self.alert_disposition_id

        alert_disposition_resolution_code = self.alert_disposition_resolution_code

        auto_close_time_stamp = self.auto_close_time_stamp

        auto_activate_time_stamp = self.auto_activate_time_stamp

        auto_activate_score = self.auto_activate_score

        strategy_range_low = self.strategy_range_low

        strategy_range_high = self.strategy_range_high

        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        created_by = self.created_by

        modified_by = self.modified_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if links is not UNSET:
            field_dict["links"] = links
        if domain_id is not UNSET:
            field_dict["domainId"] = domain_id
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if alert_version is not UNSET:
            field_dict["alertVersion"] = alert_version
        if alert_version_time_stamp is not UNSET:
            field_dict["alertVersionTimeStamp"] = alert_version_time_stamp
        if actionable_entity_type is not UNSET:
            field_dict["actionableEntityType"] = actionable_entity_type
        if actionable_entity_id is not UNSET:
            field_dict["actionableEntityId"] = actionable_entity_id
        if actionable_entity_label is not UNSET:
            field_dict["actionableEntityLabel"] = actionable_entity_label
        if initial_score is not UNSET:
            field_dict["initialScore"] = initial_score
        if current_score is not UNSET:
            field_dict["currentScore"] = current_score
        if high_score is not UNSET:
            field_dict["highScore"] = high_score
        if alert_origin_code is not UNSET:
            field_dict["alertOriginCode"] = alert_origin_code
        if alert_type_code is not UNSET:
            field_dict["alertTypeCode"] = alert_type_code
        if alert_trigger_text is not UNSET:
            field_dict["alertTriggerText"] = alert_trigger_text
        if model_name is not UNSET:
            field_dict["modelName"] = model_name
        if status_time_stamp is not UNSET:
            field_dict["statusTimeStamp"] = status_time_stamp
        if enrichment_json is not UNSET:
            field_dict["enrichmentJson"] = enrichment_json
        if alert_disposition_code is not UNSET:
            field_dict["alertDispositionCode"] = alert_disposition_code
        if disposition_time_stamp is not UNSET:
            field_dict["dispositionTimeStamp"] = disposition_time_stamp
        if disposition_reason_code is not UNSET:
            field_dict["dispositionReasonCode"] = disposition_reason_code
        if disposition_note is not UNSET:
            field_dict["dispositionNote"] = disposition_note
        if suppress_flag is not UNSET:
            field_dict["suppressFlag"] = suppress_flag
        if suppress_duration is not UNSET:
            field_dict["suppressDuration"] = suppress_duration
        if suppression_end_time_stamp is not UNSET:
            field_dict["suppressionEndTimeStamp"] = suppression_end_time_stamp
        if hold_flag is not UNSET:
            field_dict["holdFlag"] = hold_flag
        if hold_duration is not UNSET:
            field_dict["holdDuration"] = hold_duration
        if hold_end_time_stamp is not UNSET:
            field_dict["holdEndTimeStamp"] = hold_end_time_stamp
        if hold_reason_code is not UNSET:
            field_dict["holdReasonCode"] = hold_reason_code
        if route_flag is not UNSET:
            field_dict["routeFlag"] = route_flag
        if queue_entry_time_stamp is not UNSET:
            field_dict["queueEntryTimeStamp"] = queue_entry_time_stamp
        if assigned_user_id is not UNSET:
            field_dict["assignedUserId"] = assigned_user_id
        if assignment_time_stamp is not UNSET:
            field_dict["assignmentTimeStamp"] = assignment_time_stamp
        if checkout_user_id is not UNSET:
            field_dict["checkoutUserId"] = checkout_user_id
        if checkout_time_stamp is not UNSET:
            field_dict["checkoutTimeStamp"] = checkout_time_stamp
        if alert_productive_flag is not UNSET:
            field_dict["alertProductiveFlag"] = alert_productive_flag
        if alert_service_count is not UNSET:
            field_dict["alertServiceCount"] = alert_service_count
        if user_service_time_stamp is not UNSET:
            field_dict["userServiceTimeStamp"] = user_service_time_stamp
        if system_service_time_stamp is not UNSET:
            field_dict["systemServiceTimeStamp"] = system_service_time_stamp
        if disposition_data_json is not UNSET:
            field_dict["dispositionDataJson"] = disposition_data_json
        if alert_status_id is not UNSET:
            field_dict["alertStatusId"] = alert_status_id
        if initial_alerting_event_id is not UNSET:
            field_dict["initialAlertingEventId"] = initial_alerting_event_id
        if current_alerting_event_id is not UNSET:
            field_dict["currentAlertingEventId"] = current_alerting_event_id
        if high_alerting_event_id is not UNSET:
            field_dict["highAlertingEventId"] = high_alerting_event_id
        if queue_id is not UNSET:
            field_dict["queueId"] = queue_id
        if last_update_number is not UNSET:
            field_dict["lastUpdateNumber"] = last_update_number
        if logical_delete_flag is not UNSET:
            field_dict["logicalDeleteFlag"] = logical_delete_flag
        if alert_disposition_id is not UNSET:
            field_dict["alertDispositionId"] = alert_disposition_id
        if alert_disposition_resolution_code is not UNSET:
            field_dict["alertDispositionResolutionCode"] = alert_disposition_resolution_code
        if auto_close_time_stamp is not UNSET:
            field_dict["autoCloseTimeStamp"] = auto_close_time_stamp
        if auto_activate_time_stamp is not UNSET:
            field_dict["autoActivateTimeStamp"] = auto_activate_time_stamp
        if auto_activate_score is not UNSET:
            field_dict["autoActivateScore"] = auto_activate_score
        if strategy_range_low is not UNSET:
            field_dict["strategyRangeLow"] = strategy_range_low
        if strategy_range_high is not UNSET:
            field_dict["strategyRangeHigh"] = strategy_range_high
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.alert_rep_disposition_data_json import (
            AlertRepDispositionDataJson,  # noqa: PLC0415
        )
        from ..models.alert_rep_enrichment_json import AlertRepEnrichmentJson  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        domain_id = d.pop("domainId", UNSET)

        alert_id = d.pop("alertId", UNSET)

        alert_version = d.pop("alertVersion", UNSET)

        alert_version_time_stamp = d.pop("alertVersionTimeStamp", UNSET)

        actionable_entity_type = d.pop("actionableEntityType", UNSET)

        actionable_entity_id = d.pop("actionableEntityId", UNSET)

        actionable_entity_label = d.pop("actionableEntityLabel", UNSET)

        initial_score = d.pop("initialScore", UNSET)

        current_score = d.pop("currentScore", UNSET)

        high_score = d.pop("highScore", UNSET)

        alert_origin_code = d.pop("alertOriginCode", UNSET)

        alert_type_code = d.pop("alertTypeCode", UNSET)

        alert_trigger_text = d.pop("alertTriggerText", UNSET)

        model_name = d.pop("modelName", UNSET)

        status_time_stamp = d.pop("statusTimeStamp", UNSET)

        _enrichment_json = d.pop("enrichmentJson", UNSET)
        if _enrichment_json is None:
            _enrichment_json = null_as_unset(cls.__name__, "enrichmentJson")
        enrichment_json: AlertRepEnrichmentJson | Unset
        if isinstance(_enrichment_json, Unset):
            enrichment_json = UNSET
        else:
            enrichment_json = AlertRepEnrichmentJson.from_dict(_enrichment_json)

        alert_disposition_code = d.pop("alertDispositionCode", UNSET)

        disposition_time_stamp = d.pop("dispositionTimeStamp", UNSET)

        disposition_reason_code = d.pop("dispositionReasonCode", UNSET)

        disposition_note = d.pop("dispositionNote", UNSET)

        suppress_flag = d.pop("suppressFlag", UNSET)

        suppress_duration = d.pop("suppressDuration", UNSET)

        suppression_end_time_stamp = d.pop("suppressionEndTimeStamp", UNSET)

        hold_flag = d.pop("holdFlag", UNSET)

        hold_duration = d.pop("holdDuration", UNSET)

        hold_end_time_stamp = d.pop("holdEndTimeStamp", UNSET)

        hold_reason_code = d.pop("holdReasonCode", UNSET)

        route_flag = d.pop("routeFlag", UNSET)

        queue_entry_time_stamp = d.pop("queueEntryTimeStamp", UNSET)

        assigned_user_id = d.pop("assignedUserId", UNSET)

        assignment_time_stamp = d.pop("assignmentTimeStamp", UNSET)

        checkout_user_id = d.pop("checkoutUserId", UNSET)

        checkout_time_stamp = d.pop("checkoutTimeStamp", UNSET)

        alert_productive_flag = d.pop("alertProductiveFlag", UNSET)

        alert_service_count = d.pop("alertServiceCount", UNSET)

        user_service_time_stamp = d.pop("userServiceTimeStamp", UNSET)

        system_service_time_stamp = d.pop("systemServiceTimeStamp", UNSET)

        _disposition_data_json = d.pop("dispositionDataJson", UNSET)
        if _disposition_data_json is None:
            _disposition_data_json = null_as_unset(cls.__name__, "dispositionDataJson")
        disposition_data_json: AlertRepDispositionDataJson | Unset
        if isinstance(_disposition_data_json, Unset):
            disposition_data_json = UNSET
        else:
            disposition_data_json = AlertRepDispositionDataJson.from_dict(_disposition_data_json)

        alert_status_id = d.pop("alertStatusId", UNSET)

        initial_alerting_event_id = d.pop("initialAlertingEventId", UNSET)

        current_alerting_event_id = d.pop("currentAlertingEventId", UNSET)

        high_alerting_event_id = d.pop("highAlertingEventId", UNSET)

        queue_id = d.pop("queueId", UNSET)

        last_update_number = d.pop("lastUpdateNumber", UNSET)

        logical_delete_flag = d.pop("logicalDeleteFlag", UNSET)

        alert_disposition_id = d.pop("alertDispositionId", UNSET)

        alert_disposition_resolution_code = d.pop("alertDispositionResolutionCode", UNSET)

        auto_close_time_stamp = d.pop("autoCloseTimeStamp", UNSET)

        auto_activate_time_stamp = d.pop("autoActivateTimeStamp", UNSET)

        auto_activate_score = d.pop("autoActivateScore", UNSET)

        strategy_range_low = d.pop("strategyRangeLow", UNSET)

        strategy_range_high = d.pop("strategyRangeHigh", UNSET)

        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        created_by = d.pop("createdBy", UNSET)

        modified_by = d.pop("modifiedBy", UNSET)

        alert_rep = cls(
            links=links,
            domain_id=domain_id,
            alert_id=alert_id,
            alert_version=alert_version,
            alert_version_time_stamp=alert_version_time_stamp,
            actionable_entity_type=actionable_entity_type,
            actionable_entity_id=actionable_entity_id,
            actionable_entity_label=actionable_entity_label,
            initial_score=initial_score,
            current_score=current_score,
            high_score=high_score,
            alert_origin_code=alert_origin_code,
            alert_type_code=alert_type_code,
            alert_trigger_text=alert_trigger_text,
            model_name=model_name,
            status_time_stamp=status_time_stamp,
            enrichment_json=enrichment_json,
            alert_disposition_code=alert_disposition_code,
            disposition_time_stamp=disposition_time_stamp,
            disposition_reason_code=disposition_reason_code,
            disposition_note=disposition_note,
            suppress_flag=suppress_flag,
            suppress_duration=suppress_duration,
            suppression_end_time_stamp=suppression_end_time_stamp,
            hold_flag=hold_flag,
            hold_duration=hold_duration,
            hold_end_time_stamp=hold_end_time_stamp,
            hold_reason_code=hold_reason_code,
            route_flag=route_flag,
            queue_entry_time_stamp=queue_entry_time_stamp,
            assigned_user_id=assigned_user_id,
            assignment_time_stamp=assignment_time_stamp,
            checkout_user_id=checkout_user_id,
            checkout_time_stamp=checkout_time_stamp,
            alert_productive_flag=alert_productive_flag,
            alert_service_count=alert_service_count,
            user_service_time_stamp=user_service_time_stamp,
            system_service_time_stamp=system_service_time_stamp,
            disposition_data_json=disposition_data_json,
            alert_status_id=alert_status_id,
            initial_alerting_event_id=initial_alerting_event_id,
            current_alerting_event_id=current_alerting_event_id,
            high_alerting_event_id=high_alerting_event_id,
            queue_id=queue_id,
            last_update_number=last_update_number,
            logical_delete_flag=logical_delete_flag,
            alert_disposition_id=alert_disposition_id,
            alert_disposition_resolution_code=alert_disposition_resolution_code,
            auto_close_time_stamp=auto_close_time_stamp,
            auto_activate_time_stamp=auto_activate_time_stamp,
            auto_activate_score=auto_activate_score,
            strategy_range_low=strategy_range_low,
            strategy_range_high=strategy_range_high,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
        )

        alert_rep.additional_properties = d
        return alert_rep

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

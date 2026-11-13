# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UserAssignmentDetailReport")


@_attrs_define
class UserAssignmentDetailReport:
    """A user assignment detail report representation.

    Attributes:
        version (int | Unset):
        alert_id (str | Unset):
        actionable_entity_type (str | Unset):
        actionable_entity_id (str | Unset):
        actionable_entity_label (str | Unset):
        alert_status_id (str | Unset):
        assignment_time_stamp (str | Unset):
        queue_id (str | Unset):
        domain_name (str | Unset):
        strategy_id (str | Unset):
        strategy_name (str | Unset):
        queue_name (str | Unset):
        assignment_age (float | Unset):
        sfe_count (int | Unset):
    """

    version: int | Unset = UNSET
    alert_id: str | Unset = UNSET
    actionable_entity_type: str | Unset = UNSET
    actionable_entity_id: str | Unset = UNSET
    actionable_entity_label: str | Unset = UNSET
    alert_status_id: str | Unset = UNSET
    assignment_time_stamp: str | Unset = UNSET
    queue_id: str | Unset = UNSET
    domain_name: str | Unset = UNSET
    strategy_id: str | Unset = UNSET
    strategy_name: str | Unset = UNSET
    queue_name: str | Unset = UNSET
    assignment_age: float | Unset = UNSET
    sfe_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        alert_id = self.alert_id

        actionable_entity_type = self.actionable_entity_type

        actionable_entity_id = self.actionable_entity_id

        actionable_entity_label = self.actionable_entity_label

        alert_status_id = self.alert_status_id

        assignment_time_stamp = self.assignment_time_stamp

        queue_id = self.queue_id

        domain_name = self.domain_name

        strategy_id = self.strategy_id

        strategy_name = self.strategy_name

        queue_name = self.queue_name

        assignment_age = self.assignment_age

        sfe_count = self.sfe_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if actionable_entity_type is not UNSET:
            field_dict["actionableEntityType"] = actionable_entity_type
        if actionable_entity_id is not UNSET:
            field_dict["actionableEntityId"] = actionable_entity_id
        if actionable_entity_label is not UNSET:
            field_dict["actionableEntityLabel"] = actionable_entity_label
        if alert_status_id is not UNSET:
            field_dict["alertStatusId"] = alert_status_id
        if assignment_time_stamp is not UNSET:
            field_dict["assignmentTimeStamp"] = assignment_time_stamp
        if queue_id is not UNSET:
            field_dict["queueId"] = queue_id
        if domain_name is not UNSET:
            field_dict["domainName"] = domain_name
        if strategy_id is not UNSET:
            field_dict["strategyId"] = strategy_id
        if strategy_name is not UNSET:
            field_dict["strategyName"] = strategy_name
        if queue_name is not UNSET:
            field_dict["queueName"] = queue_name
        if assignment_age is not UNSET:
            field_dict["assignmentAge"] = assignment_age
        if sfe_count is not UNSET:
            field_dict["sfeCount"] = sfe_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        alert_id = d.pop("alertId", UNSET)

        actionable_entity_type = d.pop("actionableEntityType", UNSET)

        actionable_entity_id = d.pop("actionableEntityId", UNSET)

        actionable_entity_label = d.pop("actionableEntityLabel", UNSET)

        alert_status_id = d.pop("alertStatusId", UNSET)

        assignment_time_stamp = d.pop("assignmentTimeStamp", UNSET)

        queue_id = d.pop("queueId", UNSET)

        domain_name = d.pop("domainName", UNSET)

        strategy_id = d.pop("strategyId", UNSET)

        strategy_name = d.pop("strategyName", UNSET)

        queue_name = d.pop("queueName", UNSET)

        assignment_age = d.pop("assignmentAge", UNSET)

        sfe_count = d.pop("sfeCount", UNSET)

        user_assignment_detail_report = cls(
            version=version,
            alert_id=alert_id,
            actionable_entity_type=actionable_entity_type,
            actionable_entity_id=actionable_entity_id,
            actionable_entity_label=actionable_entity_label,
            alert_status_id=alert_status_id,
            assignment_time_stamp=assignment_time_stamp,
            queue_id=queue_id,
            domain_name=domain_name,
            strategy_id=strategy_id,
            strategy_name=strategy_name,
            queue_name=queue_name,
            assignment_age=assignment_age,
            sfe_count=sfe_count,
        )

        user_assignment_detail_report.additional_properties = d
        return user_assignment_detail_report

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UserDetailReport")


@_attrs_define
class UserDetailReport:
    """A user detail report representation.

    Attributes:
        version (int | Unset):
        alert_disposition_id (str | Unset):
        alert_disposition_name (str | Unset):
        disposition_comment (str | Unset):
        alert_id (str | Unset):
        domain_id (str | Unset):
        domain_name (str | Unset):
        strategy_id (str | Unset):
        strategy_name (str | Unset):
        queue_id (str | Unset):
        queue_name (str | Unset):
        actionable_entity_label (str | Unset):
    """

    version: int | Unset = UNSET
    alert_disposition_id: str | Unset = UNSET
    alert_disposition_name: str | Unset = UNSET
    disposition_comment: str | Unset = UNSET
    alert_id: str | Unset = UNSET
    domain_id: str | Unset = UNSET
    domain_name: str | Unset = UNSET
    strategy_id: str | Unset = UNSET
    strategy_name: str | Unset = UNSET
    queue_id: str | Unset = UNSET
    queue_name: str | Unset = UNSET
    actionable_entity_label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        alert_disposition_id = self.alert_disposition_id

        alert_disposition_name = self.alert_disposition_name

        disposition_comment = self.disposition_comment

        alert_id = self.alert_id

        domain_id = self.domain_id

        domain_name = self.domain_name

        strategy_id = self.strategy_id

        strategy_name = self.strategy_name

        queue_id = self.queue_id

        queue_name = self.queue_name

        actionable_entity_label = self.actionable_entity_label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if alert_disposition_id is not UNSET:
            field_dict["alertDispositionId"] = alert_disposition_id
        if alert_disposition_name is not UNSET:
            field_dict["alertDispositionName"] = alert_disposition_name
        if disposition_comment is not UNSET:
            field_dict["dispositionComment"] = disposition_comment
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if domain_id is not UNSET:
            field_dict["domainId"] = domain_id
        if domain_name is not UNSET:
            field_dict["domainName"] = domain_name
        if strategy_id is not UNSET:
            field_dict["strategyId"] = strategy_id
        if strategy_name is not UNSET:
            field_dict["strategyName"] = strategy_name
        if queue_id is not UNSET:
            field_dict["queueId"] = queue_id
        if queue_name is not UNSET:
            field_dict["queueName"] = queue_name
        if actionable_entity_label is not UNSET:
            field_dict["actionableEntityLabel"] = actionable_entity_label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        alert_disposition_id = d.pop("alertDispositionId", UNSET)

        alert_disposition_name = d.pop("alertDispositionName", UNSET)

        disposition_comment = d.pop("dispositionComment", UNSET)

        alert_id = d.pop("alertId", UNSET)

        domain_id = d.pop("domainId", UNSET)

        domain_name = d.pop("domainName", UNSET)

        strategy_id = d.pop("strategyId", UNSET)

        strategy_name = d.pop("strategyName", UNSET)

        queue_id = d.pop("queueId", UNSET)

        queue_name = d.pop("queueName", UNSET)

        actionable_entity_label = d.pop("actionableEntityLabel", UNSET)

        user_detail_report = cls(
            version=version,
            alert_disposition_id=alert_disposition_id,
            alert_disposition_name=alert_disposition_name,
            disposition_comment=disposition_comment,
            alert_id=alert_id,
            domain_id=domain_id,
            domain_name=domain_name,
            strategy_id=strategy_id,
            strategy_name=strategy_name,
            queue_id=queue_id,
            queue_name=queue_name,
            actionable_entity_label=actionable_entity_label,
        )

        user_detail_report.additional_properties = d
        return user_detail_report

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FailedDispositionRep")


@_attrs_define
class FailedDispositionRep:
    """An object containing a details of a failed scenario-fired event disposition.

    Attributes:
        scenario_fired_entity_id (str | Unset):
        actionable_entity_id (str | Unset):
        alert_id (str | Unset):
        error_message (str | Unset):
    """

    scenario_fired_entity_id: str | Unset = UNSET
    actionable_entity_id: str | Unset = UNSET
    alert_id: str | Unset = UNSET
    error_message: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scenario_fired_entity_id = self.scenario_fired_entity_id

        actionable_entity_id = self.actionable_entity_id

        alert_id = self.alert_id

        error_message = self.error_message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if scenario_fired_entity_id is not UNSET:
            field_dict["scenarioFiredEntityId"] = scenario_fired_entity_id
        if actionable_entity_id is not UNSET:
            field_dict["actionableEntityId"] = actionable_entity_id
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if error_message is not UNSET:
            field_dict["errorMessage"] = error_message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scenario_fired_entity_id = d.pop("scenarioFiredEntityId", UNSET)

        actionable_entity_id = d.pop("actionableEntityId", UNSET)

        alert_id = d.pop("alertId", UNSET)

        error_message = d.pop("errorMessage", UNSET)

        failed_disposition_rep = cls(
            scenario_fired_entity_id=scenario_fired_entity_id,
            actionable_entity_id=actionable_entity_id,
            alert_id=alert_id,
            error_message=error_message,
        )

        failed_disposition_rep.additional_properties = d
        return failed_disposition_rep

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

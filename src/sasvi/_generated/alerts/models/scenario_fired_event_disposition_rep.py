# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ScenarioFiredEventDispositionRep")


@_attrs_define
class ScenarioFiredEventDispositionRep:
    """A scenario-fired event disposition representation.

    Attributes:
        version (int | Unset):
        scenario_fired_event_disposition_id (str | Unset):
        scenario_fired_event_id (str | Unset):
        alert_disposition_id (str | Unset):
        resolution_code (str | Unset):
        resolution_comment (str | Unset):
        reason_code (str | Unset):
        logical_delete_flag (str | Unset):
    """

    version: int | Unset = UNSET
    scenario_fired_event_disposition_id: str | Unset = UNSET
    scenario_fired_event_id: str | Unset = UNSET
    alert_disposition_id: str | Unset = UNSET
    resolution_code: str | Unset = UNSET
    resolution_comment: str | Unset = UNSET
    reason_code: str | Unset = UNSET
    logical_delete_flag: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        scenario_fired_event_disposition_id = self.scenario_fired_event_disposition_id

        scenario_fired_event_id = self.scenario_fired_event_id

        alert_disposition_id = self.alert_disposition_id

        resolution_code = self.resolution_code

        resolution_comment = self.resolution_comment

        reason_code = self.reason_code

        logical_delete_flag = self.logical_delete_flag

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if scenario_fired_event_disposition_id is not UNSET:
            field_dict["scenarioFiredEventDispositionId"] = scenario_fired_event_disposition_id
        if scenario_fired_event_id is not UNSET:
            field_dict["scenarioFiredEventId"] = scenario_fired_event_id
        if alert_disposition_id is not UNSET:
            field_dict["alertDispositionId"] = alert_disposition_id
        if resolution_code is not UNSET:
            field_dict["resolutionCode"] = resolution_code
        if resolution_comment is not UNSET:
            field_dict["resolutionComment"] = resolution_comment
        if reason_code is not UNSET:
            field_dict["reasonCode"] = reason_code
        if logical_delete_flag is not UNSET:
            field_dict["logicalDeleteFlag"] = logical_delete_flag

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        scenario_fired_event_disposition_id = d.pop("scenarioFiredEventDispositionId", UNSET)

        scenario_fired_event_id = d.pop("scenarioFiredEventId", UNSET)

        alert_disposition_id = d.pop("alertDispositionId", UNSET)

        resolution_code = d.pop("resolutionCode", UNSET)

        resolution_comment = d.pop("resolutionComment", UNSET)

        reason_code = d.pop("reasonCode", UNSET)

        logical_delete_flag = d.pop("logicalDeleteFlag", UNSET)

        scenario_fired_event_disposition_rep = cls(
            version=version,
            scenario_fired_event_disposition_id=scenario_fired_event_disposition_id,
            scenario_fired_event_id=scenario_fired_event_id,
            alert_disposition_id=alert_disposition_id,
            resolution_code=resolution_code,
            resolution_comment=resolution_comment,
            reason_code=reason_code,
            logical_delete_flag=logical_delete_flag,
        )

        scenario_fired_event_disposition_rep.additional_properties = d
        return scenario_fired_event_disposition_rep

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

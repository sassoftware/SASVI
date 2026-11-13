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
    from ..models.scenario_fired_event_rep import ScenarioFiredEventRep


T = TypeVar("T", bound="EntityScenariosRep")


@_attrs_define
class EntityScenariosRep:
    """An entity scenario representation.

    Attributes:
        version (int | Unset):
        entity_id (str | Unset):
        entity_label (str | Unset):
        entity_type (str | Unset):
        scenarios (list[ScenarioFiredEventRep] | Unset):
    """

    version: int | Unset = UNSET
    entity_id: str | Unset = UNSET
    entity_label: str | Unset = UNSET
    entity_type: str | Unset = UNSET
    scenarios: list[ScenarioFiredEventRep] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        entity_id = self.entity_id

        entity_label = self.entity_label

        entity_type = self.entity_type

        scenarios: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.scenarios, Unset):
            scenarios = []
            for scenarios_item_data in self.scenarios:
                scenarios_item = scenarios_item_data.to_dict()
                scenarios.append(scenarios_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if entity_id is not UNSET:
            field_dict["entityId"] = entity_id
        if entity_label is not UNSET:
            field_dict["entityLabel"] = entity_label
        if entity_type is not UNSET:
            field_dict["entityType"] = entity_type
        if scenarios is not UNSET:
            field_dict["scenarios"] = scenarios

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.scenario_fired_event_rep import ScenarioFiredEventRep  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        entity_id = d.pop("entityId", UNSET)

        entity_label = d.pop("entityLabel", UNSET)

        entity_type = d.pop("entityType", UNSET)

        _scenarios = d.pop("scenarios", UNSET)
        if _scenarios is None:
            _scenarios = null_as_unset(cls.__name__, "scenarios")
        scenarios: list[ScenarioFiredEventRep] | Unset = UNSET
        if _scenarios is not UNSET:
            scenarios = []
            for scenarios_item_data in _scenarios:
                scenarios_item = ScenarioFiredEventRep.from_dict(scenarios_item_data)

                scenarios.append(scenarios_item)

        entity_scenarios_rep = cls(
            version=version,
            entity_id=entity_id,
            entity_label=entity_label,
            entity_type=entity_type,
            scenarios=scenarios,
        )

        entity_scenarios_rep.additional_properties = d
        return entity_scenarios_rep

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

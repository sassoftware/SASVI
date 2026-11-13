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
    from ..models.failed_disposition_rep import FailedDispositionRep
    from ..models.scenario_fired_event_disposition_rep import ScenarioFiredEventDispositionRep


T = TypeVar("T", bound="ScenarioFiredEventBulkDispositionRep")


@_attrs_define
class ScenarioFiredEventBulkDispositionRep:
    """An object containing a collection of scenario-fired event disposition representations and failed scenario-fired
    event disposition representations

        Attributes:
            scenario_fired_event_disposition_reps (list[ScenarioFiredEventDispositionRep] | Unset):
            scenario_fired_event_failed_disposition_reps (list[FailedDispositionRep] | Unset):
    """

    scenario_fired_event_disposition_reps: list[ScenarioFiredEventDispositionRep] | Unset = UNSET
    scenario_fired_event_failed_disposition_reps: list[FailedDispositionRep] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scenario_fired_event_disposition_reps: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.scenario_fired_event_disposition_reps, Unset):
            scenario_fired_event_disposition_reps = []
            for (
                scenario_fired_event_disposition_reps_item_data
            ) in self.scenario_fired_event_disposition_reps:
                scenario_fired_event_disposition_reps_item = (
                    scenario_fired_event_disposition_reps_item_data.to_dict()
                )
                scenario_fired_event_disposition_reps.append(
                    scenario_fired_event_disposition_reps_item
                )

        scenario_fired_event_failed_disposition_reps: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.scenario_fired_event_failed_disposition_reps, Unset):
            scenario_fired_event_failed_disposition_reps = []
            for (
                scenario_fired_event_failed_disposition_reps_item_data
            ) in self.scenario_fired_event_failed_disposition_reps:
                scenario_fired_event_failed_disposition_reps_item = (
                    scenario_fired_event_failed_disposition_reps_item_data.to_dict()
                )
                scenario_fired_event_failed_disposition_reps.append(
                    scenario_fired_event_failed_disposition_reps_item
                )

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if scenario_fired_event_disposition_reps is not UNSET:
            field_dict["scenarioFiredEventDispositionReps"] = scenario_fired_event_disposition_reps
        if scenario_fired_event_failed_disposition_reps is not UNSET:
            field_dict["scenarioFiredEventFailedDispositionReps"] = (
                scenario_fired_event_failed_disposition_reps
            )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.failed_disposition_rep import FailedDispositionRep  # noqa: PLC0415
        from ..models.scenario_fired_event_disposition_rep import (
            ScenarioFiredEventDispositionRep,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _scenario_fired_event_disposition_reps = d.pop("scenarioFiredEventDispositionReps", UNSET)
        if _scenario_fired_event_disposition_reps is None:
            _scenario_fired_event_disposition_reps = null_as_unset(cls.__name__, "scenarioFiredEventDispositionReps")
        scenario_fired_event_disposition_reps: list[ScenarioFiredEventDispositionRep] | Unset = (
            UNSET
        )
        if _scenario_fired_event_disposition_reps is not UNSET:
            scenario_fired_event_disposition_reps = []
            for (
                scenario_fired_event_disposition_reps_item_data
            ) in _scenario_fired_event_disposition_reps:
                scenario_fired_event_disposition_reps_item = (
                    ScenarioFiredEventDispositionRep.from_dict(
                        scenario_fired_event_disposition_reps_item_data
                    )
                )

                scenario_fired_event_disposition_reps.append(
                    scenario_fired_event_disposition_reps_item
                )

        _scenario_fired_event_failed_disposition_reps = d.pop(
            "scenarioFiredEventFailedDispositionReps", UNSET
        )
        if _scenario_fired_event_failed_disposition_reps is None:
            _scenario_fired_event_failed_disposition_reps = null_as_unset(cls.__name__, "scenarioFiredEventFailedDispositionReps")
        scenario_fired_event_failed_disposition_reps: list[FailedDispositionRep] | Unset = UNSET
        if _scenario_fired_event_failed_disposition_reps is not UNSET:
            scenario_fired_event_failed_disposition_reps = []
            for (
                scenario_fired_event_failed_disposition_reps_item_data
            ) in _scenario_fired_event_failed_disposition_reps:
                scenario_fired_event_failed_disposition_reps_item = FailedDispositionRep.from_dict(
                    scenario_fired_event_failed_disposition_reps_item_data
                )

                scenario_fired_event_failed_disposition_reps.append(
                    scenario_fired_event_failed_disposition_reps_item
                )

        scenario_fired_event_bulk_disposition_rep = cls(
            scenario_fired_event_disposition_reps=scenario_fired_event_disposition_reps,
            scenario_fired_event_failed_disposition_reps=scenario_fired_event_failed_disposition_reps,
        )

        scenario_fired_event_bulk_disposition_rep.additional_properties = d
        return scenario_fired_event_bulk_disposition_rep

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

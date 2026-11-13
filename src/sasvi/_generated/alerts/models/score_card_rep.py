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
    from ..models.entity_scenarios_rep import EntityScenariosRep


T = TypeVar("T", bound="ScoreCardRep")


@_attrs_define
class ScoreCardRep:
    """A score card representation.

    Attributes:
        score (int | Unset):
        score_range_high (int | Unset):
        score_range_low (int | Unset):
        score_description (str | Unset):
        entity_scenarios (list[EntityScenariosRep] | Unset):
    """

    score: int | Unset = UNSET
    score_range_high: int | Unset = UNSET
    score_range_low: int | Unset = UNSET
    score_description: str | Unset = UNSET
    entity_scenarios: list[EntityScenariosRep] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        score = self.score

        score_range_high = self.score_range_high

        score_range_low = self.score_range_low

        score_description = self.score_description

        entity_scenarios: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.entity_scenarios, Unset):
            entity_scenarios = []
            for entity_scenarios_item_data in self.entity_scenarios:
                entity_scenarios_item = entity_scenarios_item_data.to_dict()
                entity_scenarios.append(entity_scenarios_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if score is not UNSET:
            field_dict["score"] = score
        if score_range_high is not UNSET:
            field_dict["scoreRangeHigh"] = score_range_high
        if score_range_low is not UNSET:
            field_dict["scoreRangeLow"] = score_range_low
        if score_description is not UNSET:
            field_dict["scoreDescription"] = score_description
        if entity_scenarios is not UNSET:
            field_dict["entityScenarios"] = entity_scenarios

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.entity_scenarios_rep import EntityScenariosRep  # noqa: PLC0415

        d = dict(src_dict)
        score = d.pop("score", UNSET)

        score_range_high = d.pop("scoreRangeHigh", UNSET)

        score_range_low = d.pop("scoreRangeLow", UNSET)

        score_description = d.pop("scoreDescription", UNSET)

        _entity_scenarios = d.pop("entityScenarios", UNSET)
        if _entity_scenarios is None:
            _entity_scenarios = null_as_unset(cls.__name__, "entityScenarios")
        entity_scenarios: list[EntityScenariosRep] | Unset = UNSET
        if _entity_scenarios is not UNSET:
            entity_scenarios = []
            for entity_scenarios_item_data in _entity_scenarios:
                entity_scenarios_item = EntityScenariosRep.from_dict(entity_scenarios_item_data)

                entity_scenarios.append(entity_scenarios_item)

        score_card_rep = cls(
            score=score,
            score_range_high=score_range_high,
            score_range_low=score_range_low,
            score_description=score_description,
            entity_scenarios=entity_scenarios,
        )

        score_card_rep.additional_properties = d
        return score_card_rep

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.link import Link


T = TypeVar("T", bound="ScoreRep")


@_attrs_define
class ScoreRep:
    """A score representation.

    Attributes:
        score_id (str | Unset):
        alerting_event_id (str | Unset):
        score (int | Unset):
        scenario_fired_event_ids (list[str] | Unset):
        suppressed_scenario_fired_event_ids (list[str] | Unset):
        score_calculated_flag (bool | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    score_id: str | Unset = UNSET
    alerting_event_id: str | Unset = UNSET
    score: int | Unset = UNSET
    scenario_fired_event_ids: list[str] | Unset = UNSET
    suppressed_scenario_fired_event_ids: list[str] | Unset = UNSET
    score_calculated_flag: bool | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        score_id = self.score_id

        alerting_event_id = self.alerting_event_id

        score = self.score

        scenario_fired_event_ids: list[str] | Unset = UNSET
        if not isinstance(self.scenario_fired_event_ids, Unset):
            scenario_fired_event_ids = self.scenario_fired_event_ids

        suppressed_scenario_fired_event_ids: list[str] | Unset = UNSET
        if not isinstance(self.suppressed_scenario_fired_event_ids, Unset):
            suppressed_scenario_fired_event_ids = self.suppressed_scenario_fired_event_ids

        score_calculated_flag = self.score_calculated_flag

        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        created_by = self.created_by

        modified_by = self.modified_by

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if score_id is not UNSET:
            field_dict["scoreId"] = score_id
        if alerting_event_id is not UNSET:
            field_dict["alertingEventId"] = alerting_event_id
        if score is not UNSET:
            field_dict["score"] = score
        if scenario_fired_event_ids is not UNSET:
            field_dict["scenarioFiredEventIds"] = scenario_fired_event_ids
        if suppressed_scenario_fired_event_ids is not UNSET:
            field_dict["suppressedScenarioFiredEventIds"] = suppressed_scenario_fired_event_ids
        if score_calculated_flag is not UNSET:
            field_dict["scoreCalculatedFlag"] = score_calculated_flag
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        score_id = d.pop("scoreId", UNSET)

        alerting_event_id = d.pop("alertingEventId", UNSET)

        score = d.pop("score", UNSET)

        scenario_fired_event_ids = cast(list[str], d.pop("scenarioFiredEventIds", UNSET))

        suppressed_scenario_fired_event_ids = cast(
            list[str], d.pop("suppressedScenarioFiredEventIds", UNSET)
        )

        score_calculated_flag = d.pop("scoreCalculatedFlag", UNSET)

        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        created_by = d.pop("createdBy", UNSET)

        modified_by = d.pop("modifiedBy", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        score_rep = cls(
            score_id=score_id,
            alerting_event_id=alerting_event_id,
            score=score,
            scenario_fired_event_ids=scenario_fired_event_ids,
            suppressed_scenario_fired_event_ids=suppressed_scenario_fired_event_ids,
            score_calculated_flag=score_calculated_flag,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        score_rep.additional_properties = d
        return score_rep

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

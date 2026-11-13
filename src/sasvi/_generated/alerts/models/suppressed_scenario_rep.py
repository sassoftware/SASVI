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
    from ..models.link import Link


T = TypeVar("T", bound="SuppressedScenarioRep")


@_attrs_define
class SuppressedScenarioRep:
    """A suppressed scenario representation.

    Attributes:
        version (int | Unset):
        suppressed_scenario_id (str | Unset):
        domain_id (str | Unset):
        scenario_fired_entity_id (str | Unset):
        scenario_fired_entity_type (str | Unset):
        scenario_id (str | Unset):
        alert_id (str | Unset):
        alert_version (int | Unset):
        suppression_comment (str | Unset):
        record_correlator (str | Unset):
        time_to_restore (str | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    version: int | Unset = UNSET
    suppressed_scenario_id: str | Unset = UNSET
    domain_id: str | Unset = UNSET
    scenario_fired_entity_id: str | Unset = UNSET
    scenario_fired_entity_type: str | Unset = UNSET
    scenario_id: str | Unset = UNSET
    alert_id: str | Unset = UNSET
    alert_version: int | Unset = UNSET
    suppression_comment: str | Unset = UNSET
    record_correlator: str | Unset = UNSET
    time_to_restore: str | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        suppressed_scenario_id = self.suppressed_scenario_id

        domain_id = self.domain_id

        scenario_fired_entity_id = self.scenario_fired_entity_id

        scenario_fired_entity_type = self.scenario_fired_entity_type

        scenario_id = self.scenario_id

        alert_id = self.alert_id

        alert_version = self.alert_version

        suppression_comment = self.suppression_comment

        record_correlator = self.record_correlator

        time_to_restore = self.time_to_restore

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
        if version is not UNSET:
            field_dict["version"] = version
        if suppressed_scenario_id is not UNSET:
            field_dict["suppressedScenarioId"] = suppressed_scenario_id
        if domain_id is not UNSET:
            field_dict["domainId"] = domain_id
        if scenario_fired_entity_id is not UNSET:
            field_dict["scenarioFiredEntityId"] = scenario_fired_entity_id
        if scenario_fired_entity_type is not UNSET:
            field_dict["scenarioFiredEntityType"] = scenario_fired_entity_type
        if scenario_id is not UNSET:
            field_dict["scenarioId"] = scenario_id
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if alert_version is not UNSET:
            field_dict["alertVersion"] = alert_version
        if suppression_comment is not UNSET:
            field_dict["suppressionComment"] = suppression_comment
        if record_correlator is not UNSET:
            field_dict["recordCorrelator"] = record_correlator
        if time_to_restore is not UNSET:
            field_dict["timeToRestore"] = time_to_restore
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
        version = d.pop("version", UNSET)

        suppressed_scenario_id = d.pop("suppressedScenarioId", UNSET)

        domain_id = d.pop("domainId", UNSET)

        scenario_fired_entity_id = d.pop("scenarioFiredEntityId", UNSET)

        scenario_fired_entity_type = d.pop("scenarioFiredEntityType", UNSET)

        scenario_id = d.pop("scenarioId", UNSET)

        alert_id = d.pop("alertId", UNSET)

        alert_version = d.pop("alertVersion", UNSET)

        suppression_comment = d.pop("suppressionComment", UNSET)

        record_correlator = d.pop("recordCorrelator", UNSET)

        time_to_restore = d.pop("timeToRestore", UNSET)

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

        suppressed_scenario_rep = cls(
            version=version,
            suppressed_scenario_id=suppressed_scenario_id,
            domain_id=domain_id,
            scenario_fired_entity_id=scenario_fired_entity_id,
            scenario_fired_entity_type=scenario_fired_entity_type,
            scenario_id=scenario_id,
            alert_id=alert_id,
            alert_version=alert_version,
            suppression_comment=suppression_comment,
            record_correlator=record_correlator,
            time_to_restore=time_to_restore,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        suppressed_scenario_rep.additional_properties = d
        return suppressed_scenario_rep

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

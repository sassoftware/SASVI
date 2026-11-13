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
    from ..models.replicated_object_rep_replicated_object_json_doc import (
        ReplicatedObjectRepReplicatedObjectJsonDoc,
    )


T = TypeVar("T", bound="ReplicatedObjectRep")


@_attrs_define
class ReplicatedObjectRep:
    """A replicated object representation.

    Attributes:
        version (int | Unset):
        replicated_object_id (str | Unset):
        replicated_object_entity_type_name (str | Unset):
        replicated_object_entity_id (str | Unset):
        replicated_object_entity_label (str | Unset):
        replicated_object_json_doc (ReplicatedObjectRepReplicatedObjectJsonDoc | Unset):
        replicated_object_valid_time_stamp (str | Unset):
        scenario_fired_event_id (str | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    version: int | Unset = UNSET
    replicated_object_id: str | Unset = UNSET
    replicated_object_entity_type_name: str | Unset = UNSET
    replicated_object_entity_id: str | Unset = UNSET
    replicated_object_entity_label: str | Unset = UNSET
    replicated_object_json_doc: ReplicatedObjectRepReplicatedObjectJsonDoc | Unset = UNSET
    replicated_object_valid_time_stamp: str | Unset = UNSET
    scenario_fired_event_id: str | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        replicated_object_id = self.replicated_object_id

        replicated_object_entity_type_name = self.replicated_object_entity_type_name

        replicated_object_entity_id = self.replicated_object_entity_id

        replicated_object_entity_label = self.replicated_object_entity_label

        replicated_object_json_doc: dict[str, Any] | Unset = UNSET
        if not isinstance(self.replicated_object_json_doc, Unset):
            replicated_object_json_doc = self.replicated_object_json_doc.to_dict()

        replicated_object_valid_time_stamp = self.replicated_object_valid_time_stamp

        scenario_fired_event_id = self.scenario_fired_event_id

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
        if replicated_object_id is not UNSET:
            field_dict["replicatedObjectId"] = replicated_object_id
        if replicated_object_entity_type_name is not UNSET:
            field_dict["replicatedObjectEntityTypeName"] = replicated_object_entity_type_name
        if replicated_object_entity_id is not UNSET:
            field_dict["replicatedObjectEntityId"] = replicated_object_entity_id
        if replicated_object_entity_label is not UNSET:
            field_dict["replicatedObjectEntityLabel"] = replicated_object_entity_label
        if replicated_object_json_doc is not UNSET:
            field_dict["replicatedObjectJsonDoc"] = replicated_object_json_doc
        if replicated_object_valid_time_stamp is not UNSET:
            field_dict["replicatedObjectValidTimeStamp"] = replicated_object_valid_time_stamp
        if scenario_fired_event_id is not UNSET:
            field_dict["scenarioFiredEventId"] = scenario_fired_event_id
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
        from ..models.replicated_object_rep_replicated_object_json_doc import (
            ReplicatedObjectRepReplicatedObjectJsonDoc,  # noqa: PLC0415
        )

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        replicated_object_id = d.pop("replicatedObjectId", UNSET)

        replicated_object_entity_type_name = d.pop("replicatedObjectEntityTypeName", UNSET)

        replicated_object_entity_id = d.pop("replicatedObjectEntityId", UNSET)

        replicated_object_entity_label = d.pop("replicatedObjectEntityLabel", UNSET)

        _replicated_object_json_doc = d.pop("replicatedObjectJsonDoc", UNSET)
        if _replicated_object_json_doc is None:
            _replicated_object_json_doc = null_as_unset(cls.__name__, "replicatedObjectJsonDoc")
        replicated_object_json_doc: ReplicatedObjectRepReplicatedObjectJsonDoc | Unset
        if isinstance(_replicated_object_json_doc, Unset):
            replicated_object_json_doc = UNSET
        else:
            replicated_object_json_doc = ReplicatedObjectRepReplicatedObjectJsonDoc.from_dict(
                _replicated_object_json_doc
            )

        replicated_object_valid_time_stamp = d.pop("replicatedObjectValidTimeStamp", UNSET)

        scenario_fired_event_id = d.pop("scenarioFiredEventId", UNSET)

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

        replicated_object_rep = cls(
            version=version,
            replicated_object_id=replicated_object_id,
            replicated_object_entity_type_name=replicated_object_entity_type_name,
            replicated_object_entity_id=replicated_object_entity_id,
            replicated_object_entity_label=replicated_object_entity_label,
            replicated_object_json_doc=replicated_object_json_doc,
            replicated_object_valid_time_stamp=replicated_object_valid_time_stamp,
            scenario_fired_event_id=scenario_fired_event_id,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        replicated_object_rep.additional_properties = d
        return replicated_object_rep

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

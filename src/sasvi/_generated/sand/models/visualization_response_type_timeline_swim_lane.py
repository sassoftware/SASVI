# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationResponseTypeTimelineSwimLane")


@_attrs_define
class VisualizationResponseTypeTimelineSwimLane:
    """A single swim lane in the context of the Time Line visualization.

    Attributes:
        id (str | Unset): The unique identifier for the swim lane.
        object_id (str | Unset): The identifier for the object.
        object_type (str | Unset): The name of the object type.
        object_type_label (str | Unset): The localized display name for the object type.
        label (str | Unset): The summary label for the object.
        description (str | Unset): The summary description.
        attachments_count (int | Unset): The number of attachments.
        selected (bool | Unset): True if the object matches the selection criteria in the search request.
    """

    id: str | Unset = UNSET
    object_id: str | Unset = UNSET
    object_type: str | Unset = UNSET
    object_type_label: str | Unset = UNSET
    label: str | Unset = UNSET
    description: str | Unset = UNSET
    attachments_count: int | Unset = UNSET
    selected: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        object_id = self.object_id

        object_type = self.object_type

        object_type_label = self.object_type_label

        label = self.label

        description = self.description

        attachments_count = self.attachments_count

        selected = self.selected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if object_id is not UNSET:
            field_dict["objectId"] = object_id
        if object_type is not UNSET:
            field_dict["objectType"] = object_type
        if object_type_label is not UNSET:
            field_dict["objectTypeLabel"] = object_type_label
        if label is not UNSET:
            field_dict["label"] = label
        if description is not UNSET:
            field_dict["description"] = description
        if attachments_count is not UNSET:
            field_dict["attachmentsCount"] = attachments_count
        if selected is not UNSET:
            field_dict["selected"] = selected

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        object_id = d.pop("objectId", UNSET)

        object_type = d.pop("objectType", UNSET)

        object_type_label = d.pop("objectTypeLabel", UNSET)

        label = d.pop("label", UNSET)

        description = d.pop("description", UNSET)

        attachments_count = d.pop("attachmentsCount", UNSET)

        selected = d.pop("selected", UNSET)

        visualization_response_type_timeline_swim_lane = cls(
            id=id,
            object_id=object_id,
            object_type=object_type,
            object_type_label=object_type_label,
            label=label,
            description=description,
            attachments_count=attachments_count,
            selected=selected,
        )

        visualization_response_type_timeline_swim_lane.additional_properties = d
        return visualization_response_type_timeline_swim_lane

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

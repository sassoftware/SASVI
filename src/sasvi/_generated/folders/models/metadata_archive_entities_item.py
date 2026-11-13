# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MetadataArchiveEntitiesItem")


@_attrs_define
class MetadataArchiveEntitiesItem:
    """
    Attributes:
        creation_time_stamp (str | Unset): The timestamp when the resource was created.
        modified_time_stamp (str | Unset): The timestamp when the resource was last updated.
        instance_id (str | Unset): The unique identifier of the resource.
        name (str | Unset): The name of the resource.
        type_ (str | Unset): The type of the resource.
        uri (str | Unset): The resource URI of the resource being cataloged.
    """

    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    instance_id: str | Unset = UNSET
    name: str | Unset = UNSET
    type_: str | Unset = UNSET
    uri: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        instance_id = self.instance_id

        name = self.name

        type_ = self.type_

        uri = self.uri

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if instance_id is not UNSET:
            field_dict["instanceId"] = instance_id
        if name is not UNSET:
            field_dict["name"] = name
        if type_ is not UNSET:
            field_dict["type"] = type_
        if uri is not UNSET:
            field_dict["uri"] = uri

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        instance_id = d.pop("instanceId", UNSET)

        name = d.pop("name", UNSET)

        type_ = d.pop("type", UNSET)

        uri = d.pop("uri", UNSET)

        metadata_archive_entities_item = cls(
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            instance_id=instance_id,
            name=name,
            type_=type_,
            uri=uri,
        )

        metadata_archive_entities_item.additional_properties = d
        return metadata_archive_entities_item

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

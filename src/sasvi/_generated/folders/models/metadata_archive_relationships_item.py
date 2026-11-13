# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MetadataArchiveRelationshipsItem")


@_attrs_define
class MetadataArchiveRelationshipsItem:
    """
    Attributes:
        creation_time_stamp (str | Unset): The timestamp when the resource was created.
        modified_time_stamp (str | Unset): The timestamp when the resource was last modified.
        type_ (str | Unset): The type of relationship between the resources.
        endpoint_1_uri (str | Unset): The resource URI of the first object in the relationship.
        endpoint_2_uri (str | Unset): The resource URI of the second object in the relationship.
    """

    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    type_: str | Unset = UNSET
    endpoint_1_uri: str | Unset = UNSET
    endpoint_2_uri: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        type_ = self.type_

        endpoint_1_uri = self.endpoint_1_uri

        endpoint_2_uri = self.endpoint_2_uri

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if type_ is not UNSET:
            field_dict["type"] = type_
        if endpoint_1_uri is not UNSET:
            field_dict["endpoint1Uri"] = endpoint_1_uri
        if endpoint_2_uri is not UNSET:
            field_dict["endpoint2Uri"] = endpoint_2_uri

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        type_ = d.pop("type", UNSET)

        endpoint_1_uri = d.pop("endpoint1Uri", UNSET)

        endpoint_2_uri = d.pop("endpoint2Uri", UNSET)

        metadata_archive_relationships_item = cls(
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            type_=type_,
            endpoint_1_uri=endpoint_1_uri,
            endpoint_2_uri=endpoint_2_uri,
        )

        metadata_archive_relationships_item.additional_properties = d
        return metadata_archive_relationships_item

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

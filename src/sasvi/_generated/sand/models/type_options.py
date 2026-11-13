# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TypeOptions")


@_attrs_define
class TypeOptions:
    """Any options relating to this type. The boolean option indexed_for_search specifies whether objects of this type can
    be indexed (defaults to true). The integer option number_of_shards specifies the number of sections that the indexed
    data is divided into. These sections are distributed across the underlying search engine's data nodes. The
    acceptable range of values is from 1 to 1024. The default value is 1. The value should be set to ensure that each
    shard is no bigger than 50GB but ideally somewhere between 10GB and 30GB. As a rough guide, use a value equal to the
    total size of the indexed data divided by 20GB. The integer option number_of_replicas specifies the number of
    replica shards (that is, copies) per primary shard. These copies are distributed across the underlying search
    engine's data nodes to ensure high availability. The acceptable range of values is from 0 to 1024. The default value
    is 1. A value of 0 disables high availability since there are no replica shards; but, this is useful during the
    initial data load. The maximum usable value equates to the number of data nodes minus one (since a maximum of one
    copy of each shard can exist on each data node and one of them is the primary copy). As a rough guide, use a value
    between 1 and 3. The integer option refresh_interval specifies the frequency (in seconds) by which changes to the
    indexed data become searchable. The default value is 1. A value of -1 disables the refresh and is therefore useful
    when performing large bulk operations; otherwise a positive value is expected. Warnings: 1. modifying the
    number_of_shards, number_of_replicas or refresh_interval options can adversely affect the performance and stability
    of the application and as such they should be set only by advanced users. 2. changing the indexed_for_search option
    to false causes all indexed data for this type to be deleted, which cannot be undone without first making a backup.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_options = cls()

        type_options.additional_properties = d
        return type_options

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

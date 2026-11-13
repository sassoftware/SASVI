# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AnalyticsIdentityAlias")


@_attrs_define
class AnalyticsIdentityAlias:
    """An alias for a person, organization, or location entity that was resolved by the text analytics job.

    Attributes:
        name (str | Unset): The alias name.
        frequency_count (int | Unset): The total number of occurrences of this alias.
    """

    name: str | Unset = UNSET
    frequency_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        frequency_count = self.frequency_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if frequency_count is not UNSET:
            field_dict["frequencyCount"] = frequency_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        frequency_count = d.pop("frequencyCount", UNSET)

        analytics_identity_alias = cls(
            name=name,
            frequency_count=frequency_count,
        )

        analytics_identity_alias.additional_properties = d
        return analytics_identity_alias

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NumberFieldProperties")


@_attrs_define
class NumberFieldProperties:
    """A representation of the set of client field properties that have been set for the given number field.

    Attributes:
        disable_thousands_separator (bool | Unset): When enabled, the value of the field appears without the thousands
            separator grouping.
    """

    disable_thousands_separator: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        disable_thousands_separator = self.disable_thousands_separator

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if disable_thousands_separator is not UNSET:
            field_dict["disableThousandsSeparator"] = disable_thousands_separator

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        disable_thousands_separator = d.pop("disableThousandsSeparator", UNSET)

        number_field_properties = cls(
            disable_thousands_separator=disable_thousands_separator,
        )

        number_field_properties.additional_properties = d
        return number_field_properties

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

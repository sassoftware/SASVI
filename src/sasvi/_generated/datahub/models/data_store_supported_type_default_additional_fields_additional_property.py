# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty")


@_attrs_define
class DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty:
    """
    Attributes:
        field_key (str | Unset):
        field_value (str | Unset):
    """

    field_key: str | Unset = UNSET
    field_value: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field_key = self.field_key

        field_value = self.field_value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if field_key is not UNSET:
            field_dict["fieldKey"] = field_key
        if field_value is not UNSET:
            field_dict["fieldValue"] = field_value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field_key = d.pop("fieldKey", UNSET)

        field_value = d.pop("fieldValue", UNSET)

        data_store_supported_type_default_additional_fields_additional_property = cls(
            field_key=field_key,
            field_value=field_value,
        )

        data_store_supported_type_default_additional_fields_additional_property.additional_properties = d
        return data_store_supported_type_default_additional_fields_additional_property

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

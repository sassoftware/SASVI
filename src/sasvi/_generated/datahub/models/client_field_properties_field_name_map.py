# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.number_field_properties import NumberFieldProperties


T = TypeVar("T", bound="ClientFieldPropertiesFieldNameMap")


@_attrs_define
class ClientFieldPropertiesFieldNameMap:
    """Represents all of the client field properties of a data type as a map of the field name to its corresponding
    extended field properties object. The keys of this map are strings representing field names. The value mapped by
    each key is an Extended Field Properties object containing all the client field properties for the field with that
    name corresponding to the field's data type (if applicable).

    """

    additional_properties: dict[str, NumberFieldProperties] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.number_field_properties import NumberFieldProperties  # noqa: PLC0415

        d = dict(src_dict)
        client_field_properties_field_name_map = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = NumberFieldProperties.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        client_field_properties_field_name_map.additional_properties = additional_properties
        return client_field_properties_field_name_map

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> NumberFieldProperties:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: NumberFieldProperties) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

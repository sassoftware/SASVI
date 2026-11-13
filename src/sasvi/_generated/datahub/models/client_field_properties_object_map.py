# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.client_field_properties_field_name_map import ClientFieldPropertiesFieldNameMap


T = TypeVar("T", bound="ClientFieldPropertiesObjectMap")


@_attrs_define
class ClientFieldPropertiesObjectMap:
    """Represents a bundle of client field properties for related data object types, as a map of object type name to a
    Field Properties Map object. The keys of this map are strings representing object type names. The value mapped by
    each key is the Field Properties Field-Name Map object  for that data object type.

    """

    additional_properties: dict[str, ClientFieldPropertiesFieldNameMap] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_field_properties_field_name_map import (
            ClientFieldPropertiesFieldNameMap,  # noqa: PLC0415
        )

        d = dict(src_dict)
        client_field_properties_object_map = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = ClientFieldPropertiesFieldNameMap.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        client_field_properties_object_map.additional_properties = additional_properties
        return client_field_properties_object_map

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> ClientFieldPropertiesFieldNameMap:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: ClientFieldPropertiesFieldNameMap) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

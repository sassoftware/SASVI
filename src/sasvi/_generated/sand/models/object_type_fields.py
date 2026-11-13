# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ObjectTypeFields")


@_attrs_define
class ObjectTypeFields:
    """Describes the fields to retrieve for a given object type.

    Attributes:
        entity_name (str | Unset): The name of the object type to retrieve fields for.
        field_names (list[str] | Unset): The set of fields to retrieve.
    """

    entity_name: str | Unset = UNSET
    field_names: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entity_name = self.entity_name

        field_names: list[str] | Unset = UNSET
        if not isinstance(self.field_names, Unset):
            field_names = self.field_names

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if entity_name is not UNSET:
            field_dict["entityName"] = entity_name
        if field_names is not UNSET:
            field_dict["fieldNames"] = field_names

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        entity_name = d.pop("entityName", UNSET)

        field_names = cast(list[str], d.pop("fieldNames", UNSET))

        object_type_fields = cls(
            entity_name=entity_name,
            field_names=field_names,
        )

        object_type_fields.additional_properties = d
        return object_type_fields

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

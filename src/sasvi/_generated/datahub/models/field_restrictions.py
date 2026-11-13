# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.restricted_fields import RestrictedFields


T = TypeVar("T", bound="FieldRestrictions")


@_attrs_define
class FieldRestrictions:
    """Represents a bundle of field restrictions for related data object types, as a map of object type name to Restricted
    Fields Map object. The keys of this map are strings representing object type names. The value mapped by each key is
    the Restricted Fields Map object for that data object type. The purpose of this representation is to allow the field
    restrictions for a top-level entity type to be bundled with the field restrictions for all of its child entity
    types, in one map. In this case, the top-level entity name and the child entity names will all be sibling keys in
    the Field Restrictions Bundle map.

    """

    additional_properties: dict[str, RestrictedFields] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.restricted_fields import RestrictedFields  # noqa: PLC0415

        d = dict(src_dict)
        field_restrictions = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = RestrictedFields.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        field_restrictions.additional_properties = additional_properties
        return field_restrictions

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> RestrictedFields:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: RestrictedFields) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

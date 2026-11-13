# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.field_restriction import FieldRestriction


T = TypeVar("T", bound="RestrictedFields")


@_attrs_define
class RestrictedFields:
    """Represents all of the field restrictions of a data type as a map of field name to field restriction object. The keys
    of this map are strings representing field names. The value mapped by each key is the Field Restriction object
    containing all the field restrictions for the field with that name.

    """

    additional_properties: dict[str, FieldRestriction] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.field_restriction import FieldRestriction  # noqa: PLC0415

        d = dict(src_dict)
        restricted_fields = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = FieldRestriction.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        restricted_fields.additional_properties = additional_properties
        return restricted_fields

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> FieldRestriction:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: FieldRestriction) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

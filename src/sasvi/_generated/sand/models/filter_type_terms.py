# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FilterTypeTerms")


@_attrs_define
class FilterTypeTerms:
    """Filters objects by values in text fields. Only objects containing an exact match for one of the specified terms in
    the specified field are included in the search results.

        Attributes:
            field (str | Unset): The name of the field to filter on.
            object_type (str | Unset): The name of the type containing the field.
            terms (list[str] | Unset): One or more terms to filter on.
    """

    field: str | Unset = UNSET
    object_type: str | Unset = UNSET
    terms: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field = self.field

        object_type = self.object_type

        terms: list[str] | Unset = UNSET
        if not isinstance(self.terms, Unset):
            terms = self.terms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if field is not UNSET:
            field_dict["field"] = field
        if object_type is not UNSET:
            field_dict["objectType"] = object_type
        if terms is not UNSET:
            field_dict["terms"] = terms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field = d.pop("field", UNSET)

        object_type = d.pop("objectType", UNSET)

        terms = cast(list[str], d.pop("terms", UNSET))

        filter_type_terms = cls(
            field=field,
            object_type=object_type,
            terms=terms,
        )

        filter_type_terms.additional_properties = d
        return filter_type_terms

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

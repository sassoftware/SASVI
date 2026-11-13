# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="QueryTypeCompound")


@_attrs_define
class QueryTypeCompound:
    """This query allows resolved objects to be searched by their compound values (globally unique text fragments based on
    the values extracted from the contributing objects). Resolved objects containing one or more matching compounds are
    included in the search results. These values are not expected to be known by users and clients but rather they can
    be extracted from the results of an earlier free-text or geospatial search.

        Attributes:
            compound_values (list[str] | Unset): The compound values for the resolved objects to be included in the search
                results.
    """

    compound_values: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        compound_values: list[str] | Unset = UNSET
        if not isinstance(self.compound_values, Unset):
            compound_values = self.compound_values

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if compound_values is not UNSET:
            field_dict["compoundValues"] = compound_values

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        compound_values = cast(list[str], d.pop("compoundValues", UNSET))

        query_type_compound = cls(
            compound_values=compound_values,
        )

        query_type_compound.additional_properties = d
        return query_type_compound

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

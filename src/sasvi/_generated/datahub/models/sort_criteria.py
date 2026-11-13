# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sort_criteria_sort_order import SortCriteriaSortOrder, check_sort_criteria_sort_order
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="SortCriteria")


@_attrs_define
class SortCriteria:
    """The criteria that specify how to sort a collection.

    Attributes:
        field_name (str | Unset): The name of the field.
        sort_order (SortCriteriaSortOrder | Unset): The order in which to sort the field.
    """

    field_name: str | Unset = UNSET
    sort_order: SortCriteriaSortOrder | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field_name = self.field_name

        sort_order: str | Unset = UNSET
        if not isinstance(self.sort_order, Unset):
            sort_order = self.sort_order

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if field_name is not UNSET:
            field_dict["fieldName"] = field_name
        if sort_order is not UNSET:
            field_dict["sortOrder"] = sort_order

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field_name = d.pop("fieldName", UNSET)

        _sort_order = d.pop("sortOrder", UNSET)
        if _sort_order is None:
            _sort_order = null_as_unset(cls.__name__, "sortOrder")
        sort_order: SortCriteriaSortOrder | Unset
        if isinstance(_sort_order, Unset):
            sort_order = UNSET
        else:
            sort_order = check_sort_criteria_sort_order(_sort_order)

        sort_criteria = cls(
            field_name=field_name,
            sort_order=sort_order,
        )

        sort_criteria.additional_properties = d
        return sort_criteria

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

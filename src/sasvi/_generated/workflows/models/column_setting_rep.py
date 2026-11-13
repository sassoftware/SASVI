# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.column_preference_rep import ColumnPreferenceRep
    from ..models.sort_preference_rep import SortPreferenceRep


T = TypeVar("T", bound="ColumnSettingRep")


@_attrs_define
class ColumnSettingRep:
    """A collection of settings for displaying grid columns.

    Attributes:
        default_columns (list[ColumnPreferenceRep] | Unset): The default columns for the grid.
        default_sort (list[SortPreferenceRep] | Unset): The default sorting of the columns.
    """

    default_columns: list[ColumnPreferenceRep] | Unset = UNSET
    default_sort: list[SortPreferenceRep] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        default_columns: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.default_columns, Unset):
            default_columns = []
            for default_columns_item_data in self.default_columns:
                default_columns_item = default_columns_item_data.to_dict()
                default_columns.append(default_columns_item)

        default_sort: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.default_sort, Unset):
            default_sort = []
            for default_sort_item_data in self.default_sort:
                default_sort_item = default_sort_item_data.to_dict()
                default_sort.append(default_sort_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if default_columns is not UNSET:
            field_dict["defaultColumns"] = default_columns
        if default_sort is not UNSET:
            field_dict["defaultSort"] = default_sort

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.column_preference_rep import ColumnPreferenceRep  # noqa: PLC0415
        from ..models.sort_preference_rep import SortPreferenceRep  # noqa: PLC0415

        d = dict(src_dict)
        _default_columns = d.pop("defaultColumns", UNSET)
        if _default_columns is None:
            _default_columns = null_as_unset(cls.__name__, "defaultColumns")
        default_columns: list[ColumnPreferenceRep] | Unset = UNSET
        if _default_columns is not UNSET:
            default_columns = []
            for default_columns_item_data in _default_columns:
                default_columns_item = ColumnPreferenceRep.from_dict(default_columns_item_data)

                default_columns.append(default_columns_item)

        _default_sort = d.pop("defaultSort", UNSET)
        if _default_sort is None:
            _default_sort = null_as_unset(cls.__name__, "defaultSort")
        default_sort: list[SortPreferenceRep] | Unset = UNSET
        if _default_sort is not UNSET:
            default_sort = []
            for default_sort_item_data in _default_sort:
                default_sort_item = SortPreferenceRep.from_dict(default_sort_item_data)

                default_sort.append(default_sort_item)

        column_setting_rep = cls(
            default_columns=default_columns,
            default_sort=default_sort,
        )

        column_setting_rep.additional_properties = d
        return column_setting_rep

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

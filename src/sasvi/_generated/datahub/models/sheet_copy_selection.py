# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SheetCopySelection")


@_attrs_define
class SheetCopySelection:
    """A selection of sheets to copy.

    Attributes:
        sheet_ids (list[int] | Unset): The values that uniquely identify the sheets to copy.
        object_type_name (str | Unset): The object type name of the object to which the sheets are attached.
        object_id (str | Unset): The ID of the object to which the sheets are attached.
    """

    sheet_ids: list[int] | Unset = UNSET
    object_type_name: str | Unset = UNSET
    object_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sheet_ids: list[int] | Unset = UNSET
        if not isinstance(self.sheet_ids, Unset):
            sheet_ids = self.sheet_ids

        object_type_name = self.object_type_name

        object_id = self.object_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if sheet_ids is not UNSET:
            field_dict["sheetIds"] = sheet_ids
        if object_type_name is not UNSET:
            field_dict["objectTypeName"] = object_type_name
        if object_id is not UNSET:
            field_dict["objectId"] = object_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sheet_ids = cast(list[int], d.pop("sheetIds", UNSET))

        object_type_name = d.pop("objectTypeName", UNSET)

        object_id = d.pop("objectId", UNSET)

        sheet_copy_selection = cls(
            sheet_ids=sheet_ids,
            object_type_name=object_type_name,
            object_id=object_id,
        )

        sheet_copy_selection.additional_properties = d
        return sheet_copy_selection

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

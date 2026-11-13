# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sheet_cell_type import SheetCellType, check_sheet_cell_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="SheetCell")


@_attrs_define
class SheetCell:
    """An individual cell on a workspace or an insight.

    Attributes:
        id (int | Unset): A value that uniquely identifies the cell.
        row (int | Unset): The row of the worksight or insight in which the cell exists.
        position (int | Unset): The position of the cell in the row.
        type_ (SheetCellType | Unset): The type of the cell: <ul>
              <li>`LIVE` - live visualization</li>
              <li>`STATIC` - static visualization or network</li>
              <li>`IMAGE` - Base64 encoded image and annotations</li>
              <li>`TEXT` - simple text cell for HTML</li>
            </ul>
        height (int | Unset): The height of the cell.
        width (int | Unset): The width of the cell.
        last_modified (datetime.datetime | Unset): The timestamp that indicates when this cell was last modified.
    """

    id: int | Unset = UNSET
    row: int | Unset = UNSET
    position: int | Unset = UNSET
    type_: SheetCellType | Unset = UNSET
    height: int | Unset = UNSET
    width: int | Unset = UNSET
    last_modified: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        row = self.row

        position = self.position

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        height = self.height

        width = self.width

        last_modified: str | Unset = UNSET
        if not isinstance(self.last_modified, Unset):
            last_modified = self.last_modified.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if row is not UNSET:
            field_dict["row"] = row
        if position is not UNSET:
            field_dict["position"] = position
        if type_ is not UNSET:
            field_dict["type"] = type_
        if height is not UNSET:
            field_dict["height"] = height
        if width is not UNSET:
            field_dict["width"] = width
        if last_modified is not UNSET:
            field_dict["lastModified"] = last_modified

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        row = d.pop("row", UNSET)

        position = d.pop("position", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: SheetCellType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_sheet_cell_type(_type_)

        height = d.pop("height", UNSET)

        width = d.pop("width", UNSET)

        _last_modified = d.pop("lastModified", UNSET)
        if _last_modified is None:
            _last_modified = null_as_unset(cls.__name__, "lastModified")
        last_modified: datetime.datetime | Unset
        if isinstance(_last_modified, Unset):
            last_modified = UNSET
        else:
            last_modified = datetime.datetime.fromisoformat(_last_modified)

        sheet_cell = cls(
            id=id,
            row=row,
            position=position,
            type_=type_,
            height=height,
            width=width,
            last_modified=last_modified,
        )

        sheet_cell.additional_properties = d
        return sheet_cell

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

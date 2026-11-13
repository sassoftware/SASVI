# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sheet_type import SheetType, check_sheet_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.sheet_cell import SheetCell


T = TypeVar("T", bound="Sheet")


@_attrs_define
class Sheet:
    """An instance of an insight or workspace.

    Attributes:
        id (int | Unset): A value that uniquely identifies the insight or workspace.
        name (str | Unset): The name of the insight or workspace.
        tab_order (int | Unset): The tab order for the insight or workspace.
        type_ (SheetType | Unset): Indicates the type of "sheet", either a workspace or an insight: <ul>
              <li>`WORKSHEET` - a workspace</li>
              <li>`NOTESHEET` - an insight</li>
            </ul>
        cells (list[SheetCell] | Unset): The individual cells on the sheet.
        last_modified (datetime.datetime | Unset): The timestamp that indicates when this cell was last modified.
    """

    id: int | Unset = UNSET
    name: str | Unset = UNSET
    tab_order: int | Unset = UNSET
    type_: SheetType | Unset = UNSET
    cells: list[SheetCell] | Unset = UNSET
    last_modified: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        tab_order = self.tab_order

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        cells: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.cells, Unset):
            cells = []
            for cells_item_data in self.cells:
                cells_item = cells_item_data.to_dict()
                cells.append(cells_item)

        last_modified: str | Unset = UNSET
        if not isinstance(self.last_modified, Unset):
            last_modified = self.last_modified.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if name is not UNSET:
            field_dict["name"] = name
        if tab_order is not UNSET:
            field_dict["tabOrder"] = tab_order
        if type_ is not UNSET:
            field_dict["type"] = type_
        if cells is not UNSET:
            field_dict["cells"] = cells
        if last_modified is not UNSET:
            field_dict["lastModified"] = last_modified

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sheet_cell import SheetCell  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        name = d.pop("name", UNSET)

        tab_order = d.pop("tabOrder", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: SheetType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_sheet_type(_type_)

        _cells = d.pop("cells", UNSET)
        if _cells is None:
            _cells = null_as_unset(cls.__name__, "cells")
        cells: list[SheetCell] | Unset = UNSET
        if _cells is not UNSET:
            cells = []
            for cells_item_data in _cells:
                cells_item = SheetCell.from_dict(cells_item_data)

                cells.append(cells_item)

        _last_modified = d.pop("lastModified", UNSET)
        if _last_modified is None:
            _last_modified = null_as_unset(cls.__name__, "lastModified")
        last_modified: datetime.datetime | Unset
        if isinstance(_last_modified, Unset):
            last_modified = UNSET
        else:
            last_modified = datetime.datetime.fromisoformat(_last_modified)

        sheet = cls(
            id=id,
            name=name,
            tab_order=tab_order,
            type_=type_,
            cells=cells,
            last_modified=last_modified,
        )

        sheet.additional_properties = d
        return sheet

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

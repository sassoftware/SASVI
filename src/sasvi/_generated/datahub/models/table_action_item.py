# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.table_action_item_type import TableActionItemType, check_table_action_item_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.action_table_value import ActionTableValue


T = TypeVar("T", bound="TableActionItem")


@_attrs_define
class TableActionItem:
    """An action item representation that can be used to present a table to the user.

    Attributes:
        type_ (TableActionItemType | Unset): A constant value for this action item that allows clients to display the
            table action item correctly.
        action (str | Unset): A localized message that represents this table action item.
        headings (list[str] | Unset): The localized headers for the table.
        rows (list[list[ActionTableValue]] | Unset): A list of table rows. Each row contains a list of action table
            values.
    """

    type_: TableActionItemType | Unset = UNSET
    action: str | Unset = UNSET
    headings: list[str] | Unset = UNSET
    rows: list[list[ActionTableValue]] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        action = self.action

        headings: list[str] | Unset = UNSET
        if not isinstance(self.headings, Unset):
            headings = self.headings

        rows: list[list[dict[str, Any]]] | Unset = UNSET
        if not isinstance(self.rows, Unset):
            rows = []
            for rows_item_data in self.rows:
                rows_item = []
                for rows_item_item_data in rows_item_data:
                    rows_item_item = rows_item_item_data.to_dict()
                    rows_item.append(rows_item_item)

                rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if action is not UNSET:
            field_dict["action"] = action
        if headings is not UNSET:
            field_dict["headings"] = headings
        if rows is not UNSET:
            field_dict["rows"] = rows

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.action_table_value import ActionTableValue  # noqa: PLC0415

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: TableActionItemType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_table_action_item_type(_type_)

        action = d.pop("action", UNSET)

        headings = cast(list[str], d.pop("headings", UNSET))

        _rows = d.pop("rows", UNSET)
        if _rows is None:
            _rows = null_as_unset(cls.__name__, "rows")
        rows: list[list[ActionTableValue]] | Unset = UNSET
        if _rows is not UNSET:
            rows = []
            for rows_item_data in _rows:
                rows_item = []
                _rows_item = rows_item_data
                for rows_item_item_data in _rows_item:
                    rows_item_item = ActionTableValue.from_dict(rows_item_item_data)

                    rows_item.append(rows_item_item)

                rows.append(rows_item)

        table_action_item = cls(
            type_=type_,
            action=action,
            headings=headings,
            rows=rows,
        )

        table_action_item.additional_properties = d
        return table_action_item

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

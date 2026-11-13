# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.label_action_item_label_type import (
    LabelActionItemLabelType,
    check_label_action_item_label_type,
)
from ..models.label_action_item_type import LabelActionItemType, check_label_action_item_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.sub_action_item import SubActionItem
    from ..models.table_action_item import TableActionItem


T = TypeVar("T", bound="LabelActionItem")


@_attrs_define
class LabelActionItem:
    """An action item representation that can be used to display a message to the user.

    Attributes:
        type_ (LabelActionItemType | Unset): A constant value for this action item that allows clients to display the
            label action item correctly.
        label (str | Unset): The message that is displayed to the user.
        label_type (LabelActionItemLabelType | Unset): Indicates the type of the label to the client for formatting and
            display purposes.
        items (list[LabelActionItem | SubActionItem | TableActionItem] | Unset): A list of action items under this label
            action item. This array can contain: <ul>
              <li>Sub-Action Items</li>
              <li>Label Action Items</li>
              <li>Table Action Items</li>
            </ul>
    """

    type_: LabelActionItemType | Unset = UNSET
    label: str | Unset = UNSET
    label_type: LabelActionItemLabelType | Unset = UNSET
    items: list[LabelActionItem | SubActionItem | TableActionItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.sub_action_item import SubActionItem  # noqa: PLC0415

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        label = self.label

        label_type: str | Unset = UNSET
        if not isinstance(self.label_type, Unset):
            label_type = self.label_type

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item: dict[str, Any]
                if isinstance(items_item_data, SubActionItem):
                    items_item = items_item_data.to_dict()
                elif isinstance(items_item_data, LabelActionItem):
                    items_item = items_item_data.to_dict()
                else:
                    items_item = items_item_data.to_dict()

                items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if label is not UNSET:
            field_dict["label"] = label
        if label_type is not UNSET:
            field_dict["labelType"] = label_type
        if items is not UNSET:
            field_dict["items"] = items

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sub_action_item import SubActionItem  # noqa: PLC0415
        from ..models.table_action_item import TableActionItem  # noqa: PLC0415

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: LabelActionItemType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_label_action_item_type(_type_)

        label = d.pop("label", UNSET)

        _label_type = d.pop("labelType", UNSET)
        if _label_type is None:
            _label_type = null_as_unset(cls.__name__, "labelType")
        label_type: LabelActionItemLabelType | Unset
        if isinstance(_label_type, Unset):
            label_type = UNSET
        else:
            label_type = check_label_action_item_label_type(_label_type)

        _items = d.pop("items", UNSET)
        if _items is None:
            _items = null_as_unset(cls.__name__, "items")
        items: list[LabelActionItem | SubActionItem | TableActionItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:

                def _parse_items_item(
                    data: object,
                ) -> LabelActionItem | SubActionItem | TableActionItem:
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        items_item_type_0 = SubActionItem.from_dict(data)

                        return items_item_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        items_item_type_1 = LabelActionItem.from_dict(data)

                        return items_item_type_1
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    items_item_type_2 = TableActionItem.from_dict(data)

                    return items_item_type_2

                items_item = _parse_items_item(items_item_data)

                items.append(items_item)

        label_action_item = cls(
            type_=type_,
            label=label,
            label_type=label_type,
            items=items,
        )

        label_action_item.additional_properties = d
        return label_action_item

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

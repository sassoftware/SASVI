# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NodeDecoration")


@_attrs_define
class NodeDecoration:
    """The information that describes a node decoration.

    Attributes:
        label (str | Unset): The label for the icon decoration.
        icons (list[Any] | Unset): The collection of icon decorations associated with this node.
    """

    label: str | Unset = UNSET
    icons: list[Any] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        icons: list[Any] | Unset = UNSET
        if not isinstance(self.icons, Unset):
            icons = self.icons

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if label is not UNSET:
            field_dict["label"] = label
        if icons is not UNSET:
            field_dict["icons"] = icons

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label", UNSET)

        icons = cast(list[Any], d.pop("icons", UNSET))

        node_decoration = cls(
            label=label,
            icons=icons,
        )

        node_decoration.additional_properties = d
        return node_decoration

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

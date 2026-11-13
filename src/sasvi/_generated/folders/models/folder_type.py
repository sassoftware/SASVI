# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FolderType")


@_attrs_define
class FolderType:
    """A representation of a folder type.

    Attributes:
        name (str | Unset): The name of the folder type. This is the value that goes in the type field of a folder.
        label (str | Unset): The localizable label that can be presented to a user.
        user_assignable (bool | Unset): True if the type is acceptable to use in a folder being created by a client.
        version (int | Unset): This media type's schema version number. This representation is version 1.
    """

    name: str | Unset = UNSET
    label: str | Unset = UNSET
    user_assignable: bool | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        label = self.label

        user_assignable = self.user_assignable

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if label is not UNSET:
            field_dict["label"] = label
        if user_assignable is not UNSET:
            field_dict["userAssignable"] = user_assignable
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        label = d.pop("label", UNSET)

        user_assignable = d.pop("userAssignable", UNSET)

        version = d.pop("version", UNSET)

        folder_type = cls(
            name=name,
            label=label,
            user_assignable=user_assignable,
            version=version,
        )

        folder_type.additional_properties = d
        return folder_type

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

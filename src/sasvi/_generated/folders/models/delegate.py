# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Delegate")


@_attrs_define
class Delegate:
    """A representation of a delegate identifier that is recognized by the Folders API.

    Attributes:
        name (str | Unset): The delegate name, always starting with '@'.
        folder_name (str | Unset): The folder name of the delegate, for example, for @myFolder, My Folder.
        folder_type (str | Unset): The value of the type field for this delegate. For example, for @myFolder, myFolder.
        version (int | Unset): This media type's schema version number. This representation is version 1.
    """

    name: str | Unset = UNSET
    folder_name: str | Unset = UNSET
    folder_type: str | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        folder_name = self.folder_name

        folder_type = self.folder_type

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if folder_name is not UNSET:
            field_dict["folderName"] = folder_name
        if folder_type is not UNSET:
            field_dict["folderType"] = folder_type
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        folder_name = d.pop("folderName", UNSET)

        folder_type = d.pop("folderType", UNSET)

        version = d.pop("version", UNSET)

        delegate = cls(
            name=name,
            folder_name=folder_name,
            folder_type=folder_type,
            version=version,
        )

        delegate.additional_properties = d
        return delegate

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

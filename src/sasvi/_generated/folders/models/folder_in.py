# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FolderIn")


@_attrs_define
class FolderIn:
    """The schema for creating a new folder.

    Attributes:
        name (str): Localizable folder name.
        description (str | Unset): Localizable folder description.
        type_ (str | Unset): Specialized subtype for this folder. The default value is 'folder'. It is not a security or
            authorization control. Default: 'folder'.
        parent_folder_uri (str | Unset): The URI of this folder's parent folder. This is writable by the client. In
            order to perform a move, PUT this folder with an updated parentFolderUri pointing to the new parent. It is valid
            for this field to be null, which indicates a root folder.
        version (int | Unset): This media type's schema version number. This representation is version 1.
    """

    name: str
    description: str | Unset = UNSET
    type_: str | Unset = "folder"
    parent_folder_uri: str | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        description = self.description

        type_ = self.type_

        parent_folder_uri = self.parent_folder_uri

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
        })
        if description is not UNSET:
            field_dict["description"] = description
        if type_ is not UNSET:
            field_dict["type"] = type_
        if parent_folder_uri is not UNSET:
            field_dict["parentFolderUri"] = parent_folder_uri
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        description = d.pop("description", UNSET)

        type_ = d.pop("type", UNSET)

        parent_folder_uri = d.pop("parentFolderUri", UNSET)

        version = d.pop("version", UNSET)

        folder_in = cls(
            name=name,
            description=description,
            type_=type_,
            parent_folder_uri=parent_folder_uri,
            version=version,
        )

        folder_in.additional_properties = d
        return folder_in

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

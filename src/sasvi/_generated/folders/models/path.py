# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Path")


@_attrs_define
class Path:
    """A representation of a path request.

    Attributes:
        items (list[str]): An ordered list of parent folder names, with the desired object's name at the end of the
            list. Required.
        content_type (str): The content type of the object to return. Must match the persisted content type of the
            Member entry. This is usually not a media type. Use "folder" when requesting root or subfolders. Required.
        type_def_name (str | Unset): The type definition name of the member being requested. Must match the persisted
            type definition name (if any) of the Member entry. Omit for folders and members that do not have a type
            definition name.
        version (int | Unset): This media type's schema version number. This representation is version 1.
    """

    items: list[str]
    content_type: str
    type_def_name: str | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = self.items

        content_type = self.content_type

        type_def_name = self.type_def_name

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "items": items,
            "contentType": content_type,
        })
        if type_def_name is not UNSET:
            field_dict["typeDefName"] = type_def_name
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        items = cast(list[str], d.pop("items"))

        content_type = d.pop("contentType")

        type_def_name = d.pop("typeDefName", UNSET)

        version = d.pop("version", UNSET)

        path = cls(
            items=items,
            content_type=content_type,
            type_def_name=type_def_name,
            version=version,
        )

        path.additional_properties = d
        return path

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

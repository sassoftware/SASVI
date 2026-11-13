# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AttributesMap")


@_attrs_define
class AttributesMap:
    """The configuration settings for this service.

    Attributes:
        blocked_types (list[str] | Unset): The comma seperated list of blocked media type.
        max_file_size_mb (int | Unset): The max files size which can be uploaded in the file service.
        allowed_file_name_characters_regex (str | Unset): A regular expression used to validate allowed characters in
            filename.
    """

    blocked_types: list[str] | Unset = UNSET
    max_file_size_mb: int | Unset = UNSET
    allowed_file_name_characters_regex: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        blocked_types: list[str] | Unset = UNSET
        if not isinstance(self.blocked_types, Unset):
            blocked_types = self.blocked_types

        max_file_size_mb = self.max_file_size_mb

        allowed_file_name_characters_regex = self.allowed_file_name_characters_regex

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if blocked_types is not UNSET:
            field_dict["blockedTypes"] = blocked_types
        if max_file_size_mb is not UNSET:
            field_dict["maxFileSizeMB"] = max_file_size_mb
        if allowed_file_name_characters_regex is not UNSET:
            field_dict["allowedFileNameCharactersRegex"] = allowed_file_name_characters_regex

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blocked_types = cast(list[str], d.pop("blockedTypes", UNSET))

        max_file_size_mb = d.pop("maxFileSizeMB", UNSET)

        allowed_file_name_characters_regex = d.pop("allowedFileNameCharactersRegex", UNSET)

        attributes_map = cls(
            blocked_types=blocked_types,
            max_file_size_mb=max_file_size_mb,
            allowed_file_name_characters_regex=allowed_file_name_characters_regex,
        )

        attributes_map.additional_properties = d
        return attributes_map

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AnalyticsLocale")


@_attrs_define
class AnalyticsLocale:
    """A locale that is supported for text analytics. It is returned in a collection from /analytics/locales.

    Attributes:
        version (int | Unset): The representation version (1).
        name (str | Unset): The ISO language name.
        native_name (str | Unset): The native language name (for display purposes).
        tag (str | Unset): The BCP-47 language tag.
    """

    version: int | Unset = UNSET
    name: str | Unset = UNSET
    native_name: str | Unset = UNSET
    tag: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        name = self.name

        native_name = self.native_name

        tag = self.tag

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if name is not UNSET:
            field_dict["name"] = name
        if native_name is not UNSET:
            field_dict["nativeName"] = native_name
        if tag is not UNSET:
            field_dict["tag"] = tag

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        name = d.pop("name", UNSET)

        native_name = d.pop("nativeName", UNSET)

        tag = d.pop("tag", UNSET)

        analytics_locale = cls(
            version=version,
            name=name,
            native_name=native_name,
            tag=tag,
        )

        analytics_locale.additional_properties = d
        return analytics_locale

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

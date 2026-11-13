# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="IndexFormatUpgradeResponse")


@_attrs_define
class IndexFormatUpgradeResponse:
    """The response from /admin/indices/version requesting the index format version this service supports.

    Attributes:
        upgrade_required (bool | Unset): a boolean flag that indicates if an upgrade is required
        index_format_version (int | Unset): the supported index format version
    """

    upgrade_required: bool | Unset = UNSET
    index_format_version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        upgrade_required = self.upgrade_required

        index_format_version = self.index_format_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if upgrade_required is not UNSET:
            field_dict["upgradeRequired"] = upgrade_required
        if index_format_version is not UNSET:
            field_dict["indexFormatVersion"] = index_format_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        upgrade_required = d.pop("upgradeRequired", UNSET)

        index_format_version = d.pop("indexFormatVersion", UNSET)

        index_format_upgrade_response = cls(
            upgrade_required=upgrade_required,
            index_format_version=index_format_version,
        )

        index_format_upgrade_response.additional_properties = d
        return index_format_upgrade_response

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

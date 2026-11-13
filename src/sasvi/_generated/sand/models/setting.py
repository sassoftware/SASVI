# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.error_2 import Error2
    from ..models.setting_value import SettingValue


T = TypeVar("T", bound="Setting")


@_attrs_define
class Setting:
    """An application setting.

    Attributes:
        version (int | Unset): The representation version (1).
        name (str | Unset): The name of the application setting.
        value (SettingValue | Unset): The value of the application setting.
        errors (list[Error2] | Unset): Any messages related to updating the setting.
    """

    version: int | Unset = UNSET
    name: str | Unset = UNSET
    value: SettingValue | Unset = UNSET
    errors: list[Error2] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        name = self.name

        value: dict[str, Any] | Unset = UNSET
        if not isinstance(self.value, Unset):
            value = self.value.to_dict()

        errors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = []
            for errors_item_data in self.errors:
                errors_item = errors_item_data.to_dict()
                errors.append(errors_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if name is not UNSET:
            field_dict["name"] = name
        if value is not UNSET:
            field_dict["value"] = value
        if errors is not UNSET:
            field_dict["errors"] = errors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.error_2 import Error2  # noqa: PLC0415
        from ..models.setting_value import SettingValue  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        name = d.pop("name", UNSET)

        _value = d.pop("value", UNSET)
        if _value is None:
            _value = null_as_unset(cls.__name__, "value")
        value: SettingValue | Unset
        if isinstance(_value, Unset):
            value = UNSET
        else:
            value = SettingValue.from_dict(_value)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[Error2] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = Error2.from_dict(errors_item_data)

                errors.append(errors_item)

        setting = cls(
            version=version,
            name=name,
            value=value,
            errors=errors,
        )

        setting.additional_properties = d
        return setting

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

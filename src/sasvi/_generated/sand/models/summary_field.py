# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.summary_field_type import SummaryFieldType, check_summary_field_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.masked_field_configuration import MaskedFieldConfiguration


T = TypeVar("T", bound="SummaryField")


@_attrs_define
class SummaryField:
    """The content of a single field.

    Attributes:
        name (str | Unset): The display name of the field.
        field_name (str | Unset): The name of the field.
        type_ (SummaryFieldType | Unset): The type of data the field contains.
        value (bool | float | str | Unset): The value of the field.
        masked (MaskedFieldConfiguration | Unset): The configuration for a masked field.
    """

    name: str | Unset = UNSET
    field_name: str | Unset = UNSET
    type_: SummaryFieldType | Unset = UNSET
    value: bool | float | str | Unset = UNSET
    masked: MaskedFieldConfiguration | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        field_name = self.field_name

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        value: bool | float | str | Unset
        if isinstance(self.value, Unset):
            value = UNSET
        else:
            value = self.value

        masked: dict[str, Any] | Unset = UNSET
        if not isinstance(self.masked, Unset):
            masked = self.masked.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if field_name is not UNSET:
            field_dict["fieldName"] = field_name
        if type_ is not UNSET:
            field_dict["type"] = type_
        if value is not UNSET:
            field_dict["value"] = value
        if masked is not UNSET:
            field_dict["masked"] = masked

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.masked_field_configuration import MaskedFieldConfiguration  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        field_name = d.pop("fieldName", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: SummaryFieldType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_summary_field_type(_type_)

        def _parse_value(data: object) -> bool | float | str | Unset:
            if isinstance(data, Unset):
                return data
            return cast(bool | float | str | Unset, data)

        value = _parse_value(d.pop("value", UNSET))

        _masked = d.pop("masked", UNSET)
        if _masked is None:
            _masked = null_as_unset(cls.__name__, "masked")
        masked: MaskedFieldConfiguration | Unset
        if isinstance(_masked, Unset):
            masked = UNSET
        else:
            masked = MaskedFieldConfiguration.from_dict(_masked)

        summary_field = cls(
            name=name,
            field_name=field_name,
            type_=type_,
            value=value,
            masked=masked,
        )

        summary_field.additional_properties = d
        return summary_field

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

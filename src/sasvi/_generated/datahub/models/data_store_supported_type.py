# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.data_store_supported_type_default_additional_fields import (
        DataStoreSupportedTypeDefaultAdditionalFields,
    )


T = TypeVar("T", bound="DataStoreSupportedType")


@_attrs_define
class DataStoreSupportedType:
    """A supported database for a data store.

    Attributes:
        type_ (str | Unset): The type of database.
        required_fields (list[str] | Unset): The required fields for the data store with the database type.
        default_additional_fields (DataStoreSupportedTypeDefaultAdditionalFields | Unset): A map of additional default
            fields for the data store with the database type.
    """

    type_: str | Unset = UNSET
    required_fields: list[str] | Unset = UNSET
    default_additional_fields: DataStoreSupportedTypeDefaultAdditionalFields | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        required_fields: list[str] | Unset = UNSET
        if not isinstance(self.required_fields, Unset):
            required_fields = self.required_fields

        default_additional_fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.default_additional_fields, Unset):
            default_additional_fields = self.default_additional_fields.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if required_fields is not UNSET:
            field_dict["requiredFields"] = required_fields
        if default_additional_fields is not UNSET:
            field_dict["defaultAdditionalFields"] = default_additional_fields

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.data_store_supported_type_default_additional_fields import (
            DataStoreSupportedTypeDefaultAdditionalFields,  # noqa: PLC0415
        )

        d = dict(src_dict)
        type_ = d.pop("type", UNSET)

        required_fields = cast(list[str], d.pop("requiredFields", UNSET))

        _default_additional_fields = d.pop("defaultAdditionalFields", UNSET)
        if _default_additional_fields is None:
            _default_additional_fields = null_as_unset(cls.__name__, "defaultAdditionalFields")
        default_additional_fields: DataStoreSupportedTypeDefaultAdditionalFields | Unset
        if isinstance(_default_additional_fields, Unset):
            default_additional_fields = UNSET
        else:
            default_additional_fields = DataStoreSupportedTypeDefaultAdditionalFields.from_dict(
                _default_additional_fields
            )

        data_store_supported_type = cls(
            type_=type_,
            required_fields=required_fields,
            default_additional_fields=default_additional_fields,
        )

        data_store_supported_type.additional_properties = d
        return data_store_supported_type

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.data_store_supported_type_default_additional_fields_additional_property import (
        DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty,
    )


T = TypeVar("T", bound="DataStoreSupportedTypeDefaultAdditionalFields")


@_attrs_define
class DataStoreSupportedTypeDefaultAdditionalFields:
    """A map of additional default fields for the data store with the database type."""

    additional_properties: dict[
        str, DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty
    ] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.data_store_supported_type_default_additional_fields_additional_property import (
            DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        data_store_supported_type_default_additional_fields = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = (
                DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty.from_dict(prop_dict)
            )

            additional_properties[prop_name] = additional_property

        data_store_supported_type_default_additional_fields.additional_properties = (
            additional_properties
        )
        return data_store_supported_type_default_additional_fields

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(
        self, key: str
    ) -> DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(
        self, key: str, value: DataStoreSupportedTypeDefaultAdditionalFieldsAdditionalProperty
    ) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

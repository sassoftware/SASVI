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
    from ..models.indexable_data_element import IndexableDataElement


T = TypeVar("T", bound="FileResourceIndex")


@_attrs_define
class FileResourceIndex:
    """Collection of indexable representation of the files.

    Attributes:
        version (int | Unset): The version of the representation.
        properties (list[IndexableDataElement] | Unset):
        resource_uri (str | Unset): The URI of the representation.
        sas_type (str | Unset): The sasType of the representation.
    """

    version: int | Unset = UNSET
    properties: list[IndexableDataElement] | Unset = UNSET
    resource_uri: str | Unset = UNSET
    sas_type: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        properties: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = []
            for properties_item_data in self.properties:
                properties_item = properties_item_data.to_dict()
                properties.append(properties_item)

        resource_uri = self.resource_uri

        sas_type = self.sas_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if properties is not UNSET:
            field_dict["properties"] = properties
        if resource_uri is not UNSET:
            field_dict["resourceUri"] = resource_uri
        if sas_type is not UNSET:
            field_dict["sasType"] = sas_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.indexable_data_element import IndexableDataElement  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        _properties = d.pop("properties", UNSET)
        if _properties is None:
            _properties = null_as_unset(cls.__name__, "properties")
        properties: list[IndexableDataElement] | Unset = UNSET
        if _properties is not UNSET:
            properties = []
            for properties_item_data in _properties:
                properties_item = IndexableDataElement.from_dict(properties_item_data)

                properties.append(properties_item)

        resource_uri = d.pop("resourceUri", UNSET)

        sas_type = d.pop("sasType", UNSET)

        file_resource_index = cls(
            version=version,
            properties=properties,
            resource_uri=resource_uri,
            sas_type=sas_type,
        )

        file_resource_index.additional_properties = d
        return file_resource_index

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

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
    from ..models.sas_properties_links_item import SasPropertiesLinksItem
    from ..models.sas_property import SasProperty


T = TypeVar("T", bound="SasProperties")


@_attrs_define
class SasProperties:
    """Contains a set of properties, each of which is a pair that consists of a string name and a string value. This schema
    is based on http://{SAS API Portal}/reference/schema/application/vnd.sas.properties/v1/properties.json.

        Attributes:
            version (int | Unset): The version number of the API representation. This is version 1.
            properties (list[SasProperty] | Unset): A list of name/value pairs.
            links (list[SasPropertiesLinksItem] | Unset): Links to associated resources and operations. APIs might provide
                links for the link relations `self', `update` (to replace the attributes), `patch` (to update some attributes),
                or others.
    """

    version: int | Unset = UNSET
    properties: list[SasProperty] | Unset = UNSET
    links: list[SasPropertiesLinksItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        properties: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = []
            for properties_item_data in self.properties:
                properties_item = properties_item_data.to_dict()
                properties.append(properties_item)

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if properties is not UNSET:
            field_dict["properties"] = properties
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sas_properties_links_item import SasPropertiesLinksItem  # noqa: PLC0415
        from ..models.sas_property import SasProperty  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        _properties = d.pop("properties", UNSET)
        if _properties is None:
            _properties = null_as_unset(cls.__name__, "properties")
        properties: list[SasProperty] | Unset = UNSET
        if _properties is not UNSET:
            properties = []
            for properties_item_data in _properties:
                properties_item = SasProperty.from_dict(properties_item_data)

                properties.append(properties_item)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[SasPropertiesLinksItem] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = SasPropertiesLinksItem.from_dict(links_item_data)

                links.append(links_item)

        sas_properties = cls(
            version=version,
            properties=properties,
            links=links,
        )

        sas_properties.additional_properties = d
        return sas_properties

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

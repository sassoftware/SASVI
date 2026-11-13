# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.attributes_map import AttributesMap
    from ..models.link import Link


T = TypeVar("T", bound="Settings")


@_attrs_define
class Settings:
    """The configuration settings exposed for commons usage.

    Attributes:
        version (int): Version information for this attribute list.
        links (list[Link]): The navigable links relative to this media type.
        attributes (AttributesMap): The configuration settings for this service.
    """

    version: int
    links: list[Link]
    attributes: AttributesMap
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        links = []
        for links_item_data in self.links:
            links_item = links_item_data.to_dict()
            links.append(links_item)

        attributes = self.attributes.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "version": version,
            "links": links,
            "attributes": attributes,
        })

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.attributes_map import AttributesMap  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        links = []
        _links = d.pop("links") or []
        for links_item_data in _links:
            links_item = Link.from_dict(links_item_data)

            links.append(links_item)

        attributes = AttributesMap.from_dict(d.pop("attributes"))

        settings = cls(
            version=version,
            links=links,
            attributes=attributes,
        )

        settings.additional_properties = d
        return settings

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

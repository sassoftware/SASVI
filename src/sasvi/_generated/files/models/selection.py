# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.selection_type import SelectionType, check_selection_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.link import Link


T = TypeVar("T", bound="Selection")


@_attrs_define
class Selection:
    """Multiple parentUri values that are specified as an array of string values.

    Attributes:
        links (list[Link] | Unset): An array of links to related resources and actions.
        resources (list[str] | Unset): An array of resource IDs or URIs
        template (str | Unset): A URI template in which the {id} parameter can be replaced with a value from the
            "resources" array in order to yield the URI of the identified resource.
        type_ (SelectionType | Unset): Specifies whether the resources array contains IDs, URIs, or both.
            <dl>
            <dt>"id"</dt><dd>the array contains resource identifiers only. This is the default if "type" is omitted.</dd>
            <dt>"uri"</dt><dd>the array contains resource URIs</dd>
            <dt>"mixed"</dt><dd>the array contains a mixture of identifiers and URIs.</dd>
            </dl>
        version (int | Unset): The schema version number of this media type. This representation is version 1.
    """

    links: list[Link] | Unset = UNSET
    resources: list[str] | Unset = UNSET
    template: str | Unset = UNSET
    type_: SelectionType | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        resources: list[str] | Unset = UNSET
        if not isinstance(self.resources, Unset):
            resources = self.resources

        template = self.template

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if links is not UNSET:
            field_dict["links"] = links
        if resources is not UNSET:
            field_dict["resources"] = resources
        if template is not UNSET:
            field_dict["template"] = template
        if type_ is not UNSET:
            field_dict["type"] = type_
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        resources = cast(list[str], d.pop("resources", UNSET))

        template = d.pop("template", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: SelectionType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_selection_type(_type_)

        version = d.pop("version", UNSET)

        selection = cls(
            links=links,
            resources=resources,
            template=template,
            type_=type_,
            version=version,
        )

        selection.additional_properties = d
        return selection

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

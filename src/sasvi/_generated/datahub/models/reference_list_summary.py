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
    from ..models.sas_link import SasLink


T = TypeVar("T", bound="ReferenceListSummary")


@_attrs_define
class ReferenceListSummary:
    """A condensed summary of a Reference List object.

    Attributes:
        version (int | Unset): The internal Data Hub version of the Reference List object.
        id (int | Unset): The numeric identifier of the Reference List object.
        name (str | Unset): The locale-independent name of the Reference List object.
        label (str | Unset): A localized label for the Reference List object.
        max_code_length (int | Unset): The maximum length of the string that is used as the code for list items.
        archived (bool | Unset): Indicates whether the reference list is archived.
        links (list[SasLink] | Unset): A list of links that are available for this Reference List. This contains the
            link to fetch the full Reference List representation.
    """

    version: int | Unset = UNSET
    id: int | Unset = UNSET
    name: str | Unset = UNSET
    label: str | Unset = UNSET
    max_code_length: int | Unset = UNSET
    archived: bool | Unset = UNSET
    links: list[SasLink] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        id = self.id

        name = self.name

        label = self.label

        max_code_length = self.max_code_length

        archived = self.archived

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
        if id is not UNSET:
            field_dict["id"] = id
        if name is not UNSET:
            field_dict["name"] = name
        if label is not UNSET:
            field_dict["label"] = label
        if max_code_length is not UNSET:
            field_dict["maxCodeLength"] = max_code_length
        if archived is not UNSET:
            field_dict["archived"] = archived
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sas_link import SasLink  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        id = d.pop("id", UNSET)

        name = d.pop("name", UNSET)

        label = d.pop("label", UNSET)

        max_code_length = d.pop("maxCodeLength", UNSET)

        archived = d.pop("archived", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[SasLink] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = SasLink.from_dict(links_item_data)

                links.append(links_item)

        reference_list_summary = cls(
            version=version,
            id=id,
            name=name,
            label=label,
            max_code_length=max_code_length,
            archived=archived,
            links=links,
        )

        reference_list_summary.additional_properties = d
        return reference_list_summary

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

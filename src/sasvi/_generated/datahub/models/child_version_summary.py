# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.sas_link import SasLink


T = TypeVar("T", bound="ChildVersionSummary")


@_attrs_define
class ChildVersionSummary:
    """A representation of a single version of a child document. The summary version of this representation omits the
    comparison of field values between the requested and previous version of the child document.

        Attributes:
            type_name (str | Unset): The entity type or relationship type of the underlying document or link.
            id (str | Unset): The ID of the underlying document or link.
            version (str | Unset): The version of the underlying document or link.
            display_label (str | Unset): The display label for the underlying document or link.
            operation (str | Unset): A string that describes what action caused this version to be created.
                Operations: <ul>
                  <li>create</li>
                  <li>delete</li>
                  <li>update</li>
                  <li>unknown</li>
                  <li>unchanged</li>
                </ul>
            created_by (str | Unset): The ID of the user that created this version.
            created_at (datetime.datetime | Unset): The timestamp that indicates when this version was created.
            links (list[SasLink] | Unset): A list of links that are available for this version. This contains a link to the
                full version representation.
            parent_type_name (str | Unset): The object type of the parent document.
            parent_id (str | Unset): The ID of the parent document.
            parent_version (str | Unset): The version of the parent document.
    """

    type_name: str | Unset = UNSET
    id: str | Unset = UNSET
    version: str | Unset = UNSET
    display_label: str | Unset = UNSET
    operation: str | Unset = UNSET
    created_by: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    links: list[SasLink] | Unset = UNSET
    parent_type_name: str | Unset = UNSET
    parent_id: str | Unset = UNSET
    parent_version: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_name = self.type_name

        id = self.id

        version = self.version

        display_label = self.display_label

        operation = self.operation

        created_by = self.created_by

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        parent_type_name = self.parent_type_name

        parent_id = self.parent_id

        parent_version = self.parent_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_name is not UNSET:
            field_dict["typeName"] = type_name
        if id is not UNSET:
            field_dict["id"] = id
        if version is not UNSET:
            field_dict["version"] = version
        if display_label is not UNSET:
            field_dict["displayLabel"] = display_label
        if operation is not UNSET:
            field_dict["operation"] = operation
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if links is not UNSET:
            field_dict["links"] = links
        if parent_type_name is not UNSET:
            field_dict["parentTypeName"] = parent_type_name
        if parent_id is not UNSET:
            field_dict["parentId"] = parent_id
        if parent_version is not UNSET:
            field_dict["parentVersion"] = parent_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sas_link import SasLink  # noqa: PLC0415

        d = dict(src_dict)
        type_name = d.pop("typeName", UNSET)

        id = d.pop("id", UNSET)

        version = d.pop("version", UNSET)

        display_label = d.pop("displayLabel", UNSET)

        operation = d.pop("operation", UNSET)

        created_by = d.pop("createdBy", UNSET)

        _created_at = d.pop("createdAt", UNSET)
        if _created_at is None:
            _created_at = null_as_unset(cls.__name__, "createdAt")
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[SasLink] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = SasLink.from_dict(links_item_data)

                links.append(links_item)

        parent_type_name = d.pop("parentTypeName", UNSET)

        parent_id = d.pop("parentId", UNSET)

        parent_version = d.pop("parentVersion", UNSET)

        child_version_summary = cls(
            type_name=type_name,
            id=id,
            version=version,
            display_label=display_label,
            operation=operation,
            created_by=created_by,
            created_at=created_at,
            links=links,
            parent_type_name=parent_type_name,
            parent_id=parent_id,
            parent_version=parent_version,
        )

        child_version_summary.additional_properties = d
        return child_version_summary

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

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
    from ..models.link import Link


T = TypeVar("T", bound="Summary")


@_attrs_define
class Summary:
    """The summarized representation of a resource. Often used in collection responses when more specific details are not
    needed.

        Attributes:
            id (str): The unique identifier for the resource.
            links (list[Link]): The links that apply to the resource.
            version (int): The version number of the resource. This representation is version 1.
            name (str | Unset): The name of the resource.
            type_ (str | Unset): The type of the resource.
            description (str | Unset): The description of the resource.
            created_by (str | Unset): The user who created the resource.
            creation_time_stamp (datetime.datetime | Unset): The timestamp in YYYY-MM-DDThh:mm:ss.sssZ format when the
                resource was created.
            modified_by (str | Unset): The user who most recently modified the resource.
            modified_time_stamp (datetime.datetime | Unset): The timestamp in YYYY-MM-DDThh:mm:ss.sssZ format when the
                resource was last modified.
    """

    id: str
    links: list[Link]
    version: int
    name: str | Unset = UNSET
    type_: str | Unset = UNSET
    description: str | Unset = UNSET
    created_by: str | Unset = UNSET
    creation_time_stamp: datetime.datetime | Unset = UNSET
    modified_by: str | Unset = UNSET
    modified_time_stamp: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        links = []
        for links_item_data in self.links:
            links_item = links_item_data.to_dict()
            links.append(links_item)

        version = self.version

        name = self.name

        type_ = self.type_

        description = self.description

        created_by = self.created_by

        creation_time_stamp: str | Unset = UNSET
        if not isinstance(self.creation_time_stamp, Unset):
            creation_time_stamp = self.creation_time_stamp.isoformat()

        modified_by = self.modified_by

        modified_time_stamp: str | Unset = UNSET
        if not isinstance(self.modified_time_stamp, Unset):
            modified_time_stamp = self.modified_time_stamp.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "id": id,
            "links": links,
            "version": version,
        })
        if name is not UNSET:
            field_dict["name"] = name
        if type_ is not UNSET:
            field_dict["type"] = type_
        if description is not UNSET:
            field_dict["description"] = description
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        links = []
        _links = d.pop("links") or []
        for links_item_data in _links:
            links_item = Link.from_dict(links_item_data)

            links.append(links_item)

        version = d.pop("version")

        name = d.pop("name", UNSET)

        type_ = d.pop("type", UNSET)

        description = d.pop("description", UNSET)

        created_by = d.pop("createdBy", UNSET)

        _creation_time_stamp = d.pop("creationTimeStamp", UNSET)
        if _creation_time_stamp is None:
            _creation_time_stamp = null_as_unset(cls.__name__, "creationTimeStamp")
        creation_time_stamp: datetime.datetime | Unset
        if isinstance(_creation_time_stamp, Unset):
            creation_time_stamp = UNSET
        else:
            creation_time_stamp = datetime.datetime.fromisoformat(_creation_time_stamp)

        modified_by = d.pop("modifiedBy", UNSET)

        _modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)
        if _modified_time_stamp is None:
            _modified_time_stamp = null_as_unset(cls.__name__, "modifiedTimeStamp")
        modified_time_stamp: datetime.datetime | Unset
        if isinstance(_modified_time_stamp, Unset):
            modified_time_stamp = UNSET
        else:
            modified_time_stamp = datetime.datetime.fromisoformat(_modified_time_stamp)

        summary = cls(
            id=id,
            links=links,
            version=version,
            name=name,
            type_=type_,
            description=description,
            created_by=created_by,
            creation_time_stamp=creation_time_stamp,
            modified_by=modified_by,
            modified_time_stamp=modified_time_stamp,
        )

        summary.additional_properties = d
        return summary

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

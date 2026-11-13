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


T = TypeVar("T", bound="FileResourceSummary")


@_attrs_define
class FileResourceSummary:
    """A generic summary representation of a file.

    Attributes:
        created_by (str | Unset): The name of the author.
        creation_time_stamp (datetime.datetime | Unset): The timestamp that indicates when the file resource was
            created.
        description (str | Unset): The description of the file resource.
        id (str | Unset): The identifier of the file resource.
        links (list[Link] | Unset): The alternate link to fetch the complete representation of the file resource--for
            example, vnd.sas.file.
        modified_by (str | Unset): The name of the user who modified the file resource.
        modified_time_stamp (datetime.datetime | Unset): The timestamp that indicates when the file resource was
            modified.
        name (str | Unset): The name of the file.
        expiration_time_stamp (str | Unset): The timestamp that indicates when the file expires.
        type_def_name (str | Unset): The type definition name of the fileIf the file is associated with a folder and the
            client does not provide the value of this parameter, the  file-service tries to find the best possible value
            using type-registry service. If it fails to find a default value, it defaults to "file".
        version (int | Unset): The version of the media type.
    """

    created_by: str | Unset = UNSET
    creation_time_stamp: datetime.datetime | Unset = UNSET
    description: str | Unset = UNSET
    id: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    modified_by: str | Unset = UNSET
    modified_time_stamp: datetime.datetime | Unset = UNSET
    name: str | Unset = UNSET
    expiration_time_stamp: str | Unset = UNSET
    type_def_name: str | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created_by = self.created_by

        creation_time_stamp: str | Unset = UNSET
        if not isinstance(self.creation_time_stamp, Unset):
            creation_time_stamp = self.creation_time_stamp.isoformat()

        description = self.description

        id = self.id

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        modified_by = self.modified_by

        modified_time_stamp: str | Unset = UNSET
        if not isinstance(self.modified_time_stamp, Unset):
            modified_time_stamp = self.modified_time_stamp.isoformat()

        name = self.name

        expiration_time_stamp = self.expiration_time_stamp

        type_def_name = self.type_def_name

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if description is not UNSET:
            field_dict["description"] = description
        if id is not UNSET:
            field_dict["id"] = id
        if links is not UNSET:
            field_dict["links"] = links
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if name is not UNSET:
            field_dict["name"] = name
        if expiration_time_stamp is not UNSET:
            field_dict["expirationTimeStamp"] = expiration_time_stamp
        if type_def_name is not UNSET:
            field_dict["typeDefName"] = type_def_name
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        created_by = d.pop("createdBy", UNSET)

        _creation_time_stamp = d.pop("creationTimeStamp", UNSET)
        if _creation_time_stamp is None:
            _creation_time_stamp = null_as_unset(cls.__name__, "creationTimeStamp")
        creation_time_stamp: datetime.datetime | Unset
        if isinstance(_creation_time_stamp, Unset):
            creation_time_stamp = UNSET
        else:
            creation_time_stamp = datetime.datetime.fromisoformat(_creation_time_stamp)

        description = d.pop("description", UNSET)

        id = d.pop("id", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        modified_by = d.pop("modifiedBy", UNSET)

        _modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)
        if _modified_time_stamp is None:
            _modified_time_stamp = null_as_unset(cls.__name__, "modifiedTimeStamp")
        modified_time_stamp: datetime.datetime | Unset
        if isinstance(_modified_time_stamp, Unset):
            modified_time_stamp = UNSET
        else:
            modified_time_stamp = datetime.datetime.fromisoformat(_modified_time_stamp)

        name = d.pop("name", UNSET)

        expiration_time_stamp = d.pop("expirationTimeStamp", UNSET)

        type_def_name = d.pop("typeDefName", UNSET)

        version = d.pop("version", UNSET)

        file_resource_summary = cls(
            created_by=created_by,
            creation_time_stamp=creation_time_stamp,
            description=description,
            id=id,
            links=links,
            modified_by=modified_by,
            modified_time_stamp=modified_time_stamp,
            name=name,
            expiration_time_stamp=expiration_time_stamp,
            type_def_name=type_def_name,
            version=version,
        )

        file_resource_summary.additional_properties = d
        return file_resource_summary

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

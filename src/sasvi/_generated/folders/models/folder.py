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
    from ..models.folder_properties import FolderProperties
    from ..models.link import Link


T = TypeVar("T", bound="Folder")


@_attrs_define
class Folder:
    """The full representation of a folder object.

    Attributes:
        id (str | Unset): Folder id.
        name (str | Unset): Localizable folder name.
        description (str | Unset): Folder description.
        parent_folder_uri (str | Unset): The URI of this folder's parent folder. This is writable by the client. In
            order to perform a move, PUT this folder with an updated parentFolderUri pointing to the new parent. It is valid
            for this field to be null, which indicates a root folder.
        creation_time_stamp (datetime.datetime | Unset): Timestamp of folder creation.
        modified_time_stamp (datetime.datetime | Unset): Timestamp of last folder modification.
        created_by (str | Unset): The name of the user who created this folder.
        modified_by (str | Unset): The name of the last user who modified this object.
        type_ (str | Unset): The folder type.
        icon_uri (str | Unset): The folder icon URI.
        member_count (int | Unset): The number of members in the folder.
        links (list[Link] | Unset): Links that apply to this object. Includes "self", "members", and "delete".
        properties (FolderProperties | Unset): A collection of name/value pairs that help describe the folder.
        version (int | Unset): This media type's schema version number. This representation is version 1.
    """

    id: str | Unset = UNSET
    name: str | Unset = UNSET
    description: str | Unset = UNSET
    parent_folder_uri: str | Unset = UNSET
    creation_time_stamp: datetime.datetime | Unset = UNSET
    modified_time_stamp: datetime.datetime | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    type_: str | Unset = UNSET
    icon_uri: str | Unset = UNSET
    member_count: int | Unset = UNSET
    links: list[Link] | Unset = UNSET
    properties: FolderProperties | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        description = self.description

        parent_folder_uri = self.parent_folder_uri

        creation_time_stamp: str | Unset = UNSET
        if not isinstance(self.creation_time_stamp, Unset):
            creation_time_stamp = self.creation_time_stamp.isoformat()

        modified_time_stamp: str | Unset = UNSET
        if not isinstance(self.modified_time_stamp, Unset):
            modified_time_stamp = self.modified_time_stamp.isoformat()

        created_by = self.created_by

        modified_by = self.modified_by

        type_ = self.type_

        icon_uri = self.icon_uri

        member_count = self.member_count

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = self.properties.to_dict()

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if name is not UNSET:
            field_dict["name"] = name
        if description is not UNSET:
            field_dict["description"] = description
        if parent_folder_uri is not UNSET:
            field_dict["parentFolderUri"] = parent_folder_uri
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if type_ is not UNSET:
            field_dict["type"] = type_
        if icon_uri is not UNSET:
            field_dict["iconUri"] = icon_uri
        if member_count is not UNSET:
            field_dict["memberCount"] = member_count
        if links is not UNSET:
            field_dict["links"] = links
        if properties is not UNSET:
            field_dict["properties"] = properties
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.folder_properties import FolderProperties  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        name = d.pop("name", UNSET)

        description = d.pop("description", UNSET)

        parent_folder_uri = d.pop("parentFolderUri", UNSET)

        _creation_time_stamp = d.pop("creationTimeStamp", UNSET)
        if _creation_time_stamp is None:
            _creation_time_stamp = null_as_unset(cls.__name__, "creationTimeStamp")
        creation_time_stamp: datetime.datetime | Unset
        if isinstance(_creation_time_stamp, Unset):
            creation_time_stamp = UNSET
        else:
            creation_time_stamp = datetime.datetime.fromisoformat(_creation_time_stamp)

        _modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)
        if _modified_time_stamp is None:
            _modified_time_stamp = null_as_unset(cls.__name__, "modifiedTimeStamp")
        modified_time_stamp: datetime.datetime | Unset
        if isinstance(_modified_time_stamp, Unset):
            modified_time_stamp = UNSET
        else:
            modified_time_stamp = datetime.datetime.fromisoformat(_modified_time_stamp)

        created_by = d.pop("createdBy", UNSET)

        modified_by = d.pop("modifiedBy", UNSET)

        type_ = d.pop("type", UNSET)

        icon_uri = d.pop("iconUri", UNSET)

        member_count = d.pop("memberCount", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        _properties = d.pop("properties", UNSET)
        if _properties is None:
            _properties = null_as_unset(cls.__name__, "properties")
        properties: FolderProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = FolderProperties.from_dict(_properties)

        version = d.pop("version", UNSET)

        folder = cls(
            id=id,
            name=name,
            description=description,
            parent_folder_uri=parent_folder_uri,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            type_=type_,
            icon_uri=icon_uri,
            member_count=member_count,
            links=links,
            properties=properties,
            version=version,
        )

        folder.additional_properties = d
        return folder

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

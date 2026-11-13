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


T = TypeVar("T", bound="Member")


@_attrs_define
class Member:
    """The full representation of a folder member.

    Attributes:
        id (str | Unset): Member id.
        uri (str | Unset): The URI of the item that the member represents. The service does not make any attempt to
            validate this field, so it can be anything. However, if this is a folder, it MUST be the folder's URI. It should
            come from the folder's "self" link, and not be assembled from pieces.
        added (datetime.datetime | Unset): Timestamp when member was last added to folder.
        type_ (str | Unset): Must be "child" or "reference". Child members are deleted when the  parent folder is
            deleted. Child members that rely on SAS authorization checking inherit authorization settings from the parent
            folder. An object can be a child of one and only one folder. Reference members have no such restrictions. Any
            member object can be referenced from an unrestricted number of containers.
        parent_folder_uri (str | Unset): The URI of this member's parent folder. This is writable by the client. In
            order to perform a move, PUT this member with an updated parentFolderUri pointing to the new parent.
        name (str | Unset): Localizable name of the member object. This attribute is persisted with the folder for
            performance reasons. For SAS managed objects, this value is synchronized with the name attribute of the object
            at the specified URI when the URI is accessible. In that case, the value supplied in the request is overridden,
            so callers should supply the actual name of the object without modification. If the URI is not accessible or
            does not reference a SAS managed object, the name value from the request is used as provided.
        description (str | Unset): Localizable description of the member object. Member attribute is synchronized with
            attribute of member object for SAS managed objects.
        created_by (str | Unset): The user name of the user who created the object represented by this member.
        creation_time_stamp (datetime.datetime | Unset): Timestamp of member object creation. Member attribute is
            synchronized with attribute of member object for SAS managed objects.
        modified_by (str | Unset): The user name of the user who last modified the object represented by this member.
        modified_time_stamp (datetime.datetime | Unset): Timestamp of last member object modification. Member attribute
            is synchronized with attribute of member object for SAS managed objects.
        content_type (str | Unset): Member object type. Member attribute is synchronized with attribute of member object
            for SAS managed objects.
        type_def_name (str | Unset): (version 2) If the resource has a subtype that applies, the client can specify it
            when creating the member. This gives the client navigating the members more information for filtering, sorting,
            or searching for matching members.
        icon_uri (str | Unset): Member object icon URI. Member attribute is synchronized with attribute of member object
            for SAS managed objects.
        order_num (int | Unset): Optional ordering specifier to provide user ordering of members. When retrieving
            members, if no other ordering is specified, members are ordered by this field in ascending order. The values do
            not have to be sequential; the results are ordered according to the values provided. They also do not have to be
            unique. However, duplicates result in arbitrary ordering of records with duplicate values.
        links (list[Link] | Unset): Links that apply to this object. Links for members include "self" and "delete".
        version (int | Unset): This media type's schema version number. This representation is version 2.
    """

    id: str | Unset = UNSET
    uri: str | Unset = UNSET
    added: datetime.datetime | Unset = UNSET
    type_: str | Unset = UNSET
    parent_folder_uri: str | Unset = UNSET
    name: str | Unset = UNSET
    description: str | Unset = UNSET
    created_by: str | Unset = UNSET
    creation_time_stamp: datetime.datetime | Unset = UNSET
    modified_by: str | Unset = UNSET
    modified_time_stamp: datetime.datetime | Unset = UNSET
    content_type: str | Unset = UNSET
    type_def_name: str | Unset = UNSET
    icon_uri: str | Unset = UNSET
    order_num: int | Unset = UNSET
    links: list[Link] | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        uri = self.uri

        added: str | Unset = UNSET
        if not isinstance(self.added, Unset):
            added = self.added.isoformat()

        type_ = self.type_

        parent_folder_uri = self.parent_folder_uri

        name = self.name

        description = self.description

        created_by = self.created_by

        creation_time_stamp: str | Unset = UNSET
        if not isinstance(self.creation_time_stamp, Unset):
            creation_time_stamp = self.creation_time_stamp.isoformat()

        modified_by = self.modified_by

        modified_time_stamp: str | Unset = UNSET
        if not isinstance(self.modified_time_stamp, Unset):
            modified_time_stamp = self.modified_time_stamp.isoformat()

        content_type = self.content_type

        type_def_name = self.type_def_name

        icon_uri = self.icon_uri

        order_num = self.order_num

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if uri is not UNSET:
            field_dict["uri"] = uri
        if added is not UNSET:
            field_dict["added"] = added
        if type_ is not UNSET:
            field_dict["type"] = type_
        if parent_folder_uri is not UNSET:
            field_dict["parentFolderUri"] = parent_folder_uri
        if name is not UNSET:
            field_dict["name"] = name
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
        if content_type is not UNSET:
            field_dict["contentType"] = content_type
        if type_def_name is not UNSET:
            field_dict["typeDefName"] = type_def_name
        if icon_uri is not UNSET:
            field_dict["iconUri"] = icon_uri
        if order_num is not UNSET:
            field_dict["orderNum"] = order_num
        if links is not UNSET:
            field_dict["links"] = links
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        uri = d.pop("uri", UNSET)

        _added = d.pop("added", UNSET)
        if _added is None:
            _added = null_as_unset(cls.__name__, "added")
        added: datetime.datetime | Unset
        if isinstance(_added, Unset):
            added = UNSET
        else:
            added = datetime.datetime.fromisoformat(_added)

        type_ = d.pop("type", UNSET)

        parent_folder_uri = d.pop("parentFolderUri", UNSET)

        name = d.pop("name", UNSET)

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

        content_type = d.pop("contentType", UNSET)

        type_def_name = d.pop("typeDefName", UNSET)

        icon_uri = d.pop("iconUri", UNSET)

        order_num = d.pop("orderNum", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        version = d.pop("version", UNSET)

        member = cls(
            id=id,
            uri=uri,
            added=added,
            type_=type_,
            parent_folder_uri=parent_folder_uri,
            name=name,
            description=description,
            created_by=created_by,
            creation_time_stamp=creation_time_stamp,
            modified_by=modified_by,
            modified_time_stamp=modified_time_stamp,
            content_type=content_type,
            type_def_name=type_def_name,
            icon_uri=icon_uri,
            order_num=order_num,
            links=links,
            version=version,
        )

        member.additional_properties = d
        return member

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

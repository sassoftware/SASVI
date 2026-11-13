# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="MemberIn")


@_attrs_define
class MemberIn:
    """The schema for creating a new folder member.

    Attributes:
        uri (str): The URI of the item that the member represents. The service does not make any attempt to validate
            this field, so it can be anything. However, if this is a folder, it MUST be the folder's URI. It should come
            from the folder's "self" link, and not be assembled from pieces.
        type_ (str): Must be "child" or "reference". Child members are deleted when the parent folder is deleted. Child
            members that rely on SAS authorization checking inherit authorization settings from the parent folder. An object
            can be a child of one and only one folder. Reference members have no such restrictions. Any member object can be
            referenced from an unrestricted number of containers.
        name (str): Localizable name of the member object. This attribute is persisted with the folder for performance
            reasons. For SAS managed objects, this value is synchronized with the name attribute of the object at the
            specified URI when the URI is accessible. In that case, the value supplied in the request is overridden, so
            callers should supply the actual name of the object without modification. If the URI is not accessible or does
            not reference a SAS managed object, the name value from the request is used as provided.
        parent_folder_uri (str | Unset): The URI of this member's parent folder. This is writable by the client. In
            order to perform a move, PUT this member with an updated parentFolderUri pointing to the new parent.
        description (str | Unset): Localizable description of the member object. Member attribute is synchronized with
            attribute of member object for SAS managed objects.
        creation_time_stamp (datetime.datetime | Unset): Timestamp of member object creation. Member attribute is
            synchronized with attribute of member object for SAS managed objects.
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
            not have to be sequential; the results are ordered according to the values provided. The values also do not have
            to be unique. However, duplicates result in arbitrary ordering of records with duplicate values.
        version (int | Unset): This media type's schema version number. This representation is version 2.
    """

    uri: str
    type_: str
    name: str
    parent_folder_uri: str | Unset = UNSET
    description: str | Unset = UNSET
    creation_time_stamp: datetime.datetime | Unset = UNSET
    modified_time_stamp: datetime.datetime | Unset = UNSET
    content_type: str | Unset = UNSET
    type_def_name: str | Unset = UNSET
    icon_uri: str | Unset = UNSET
    order_num: int | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        uri = self.uri

        type_ = self.type_

        name = self.name

        parent_folder_uri = self.parent_folder_uri

        description = self.description

        creation_time_stamp: str | Unset = UNSET
        if not isinstance(self.creation_time_stamp, Unset):
            creation_time_stamp = self.creation_time_stamp.isoformat()

        modified_time_stamp: str | Unset = UNSET
        if not isinstance(self.modified_time_stamp, Unset):
            modified_time_stamp = self.modified_time_stamp.isoformat()

        content_type = self.content_type

        type_def_name = self.type_def_name

        icon_uri = self.icon_uri

        order_num = self.order_num

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "uri": uri,
            "type": type_,
            "name": name,
        })
        if parent_folder_uri is not UNSET:
            field_dict["parentFolderUri"] = parent_folder_uri
        if description is not UNSET:
            field_dict["description"] = description
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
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
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        uri = d.pop("uri")

        type_ = d.pop("type")

        name = d.pop("name")

        parent_folder_uri = d.pop("parentFolderUri", UNSET)

        description = d.pop("description", UNSET)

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

        content_type = d.pop("contentType", UNSET)

        type_def_name = d.pop("typeDefName", UNSET)

        icon_uri = d.pop("iconUri", UNSET)

        order_num = d.pop("orderNum", UNSET)

        version = d.pop("version", UNSET)

        member_in = cls(
            uri=uri,
            type_=type_,
            name=name,
            parent_folder_uri=parent_folder_uri,
            description=description,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            content_type=content_type,
            type_def_name=type_def_name,
            icon_uri=icon_uri,
            order_num=order_num,
            version=version,
        )

        member_in.additional_properties = d
        return member_in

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

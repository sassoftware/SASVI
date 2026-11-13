# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from io import BytesIO
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.icon_image_type import IconImageType, check_icon_image_type
from .._tolerant import null_as_unset
from ..types import UNSET, File, FileTypes, Unset

T = TypeVar("T", bound="Icon")


@_attrs_define
class Icon:
    """The information that describes an icon.

    Attributes:
        id (int | Unset): The primary key that uniquely identifies this metadata object.
        created_by (str | Unset): The user ID that created this metadata object.
        created_at (datetime.datetime | Unset): The timestamp that indicates when this metadata object was created.
        last_updated_by (str | Unset): The user ID that most recently modified this metadata object.
        last_updated_at (datetime.datetime | Unset): The timestamp that indicates when this metadata object was last
            modified.
        name (str | Unset): The name of the icon.
        image_type (IconImageType | Unset): The type of the icon's image.
        image_location (str | Unset): The location where the image is stored.
        bytes_ (File | Unset): The raw binary data for the icon.
        version (int | Unset): The internal Data Hub version for this icon.
    """

    id: int | Unset = UNSET
    created_by: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    last_updated_by: str | Unset = UNSET
    last_updated_at: datetime.datetime | Unset = UNSET
    name: str | Unset = UNSET
    image_type: IconImageType | Unset = UNSET
    image_location: str | Unset = UNSET
    bytes_: File | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        created_by = self.created_by

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        last_updated_by = self.last_updated_by

        last_updated_at: str | Unset = UNSET
        if not isinstance(self.last_updated_at, Unset):
            last_updated_at = self.last_updated_at.isoformat()

        name = self.name

        image_type: str | Unset = UNSET
        if not isinstance(self.image_type, Unset):
            image_type = self.image_type

        image_location = self.image_location

        bytes_: FileTypes | Unset = UNSET
        if not isinstance(self.bytes_, Unset):
            bytes_ = self.bytes_.to_tuple()

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if last_updated_by is not UNSET:
            field_dict["lastUpdatedBy"] = last_updated_by
        if last_updated_at is not UNSET:
            field_dict["lastUpdatedAt"] = last_updated_at
        if name is not UNSET:
            field_dict["name"] = name
        if image_type is not UNSET:
            field_dict["imageType"] = image_type
        if image_location is not UNSET:
            field_dict["imageLocation"] = image_location
        if bytes_ is not UNSET:
            field_dict["bytes"] = bytes_
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        created_by = d.pop("createdBy", UNSET)

        _created_at = d.pop("createdAt", UNSET)
        if _created_at is None:
            _created_at = null_as_unset(cls.__name__, "createdAt")
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        last_updated_by = d.pop("lastUpdatedBy", UNSET)

        _last_updated_at = d.pop("lastUpdatedAt", UNSET)
        if _last_updated_at is None:
            _last_updated_at = null_as_unset(cls.__name__, "lastUpdatedAt")
        last_updated_at: datetime.datetime | Unset
        if isinstance(_last_updated_at, Unset):
            last_updated_at = UNSET
        else:
            last_updated_at = datetime.datetime.fromisoformat(_last_updated_at)

        name = d.pop("name", UNSET)

        _image_type = d.pop("imageType", UNSET)
        if _image_type is None:
            _image_type = null_as_unset(cls.__name__, "imageType")
        image_type: IconImageType | Unset
        if isinstance(_image_type, Unset):
            image_type = UNSET
        else:
            image_type = check_icon_image_type(_image_type)

        image_location = d.pop("imageLocation", UNSET)

        _bytes_ = d.pop("bytes", UNSET)
        if _bytes_ is None:
            _bytes_ = null_as_unset(cls.__name__, "bytes")
        bytes_: File | Unset
        if isinstance(_bytes_, Unset):
            bytes_ = UNSET
        else:
            bytes_ = File(payload=BytesIO(_bytes_))

        version = d.pop("version", UNSET)

        icon = cls(
            id=id,
            created_by=created_by,
            created_at=created_at,
            last_updated_by=last_updated_by,
            last_updated_at=last_updated_at,
            name=name,
            image_type=image_type,
            image_location=image_location,
            bytes_=bytes_,
            version=version,
        )

        icon.additional_properties = d
        return icon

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

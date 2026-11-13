# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.file_properties import FileProperties
    from ..models.sas_link import SasLink


T = TypeVar("T", bound="File")


@_attrs_define
class File:
    """The metadata for a file associated that is with a document. The actual file content is stored by the Files service.

    Attributes:
        links (list[SasLink] | Unset): A list of vnd.sas.link objects as per Link representation.
        id (UUID | Unset): A UUID that uniquely identifies this file.
        name (str | Unset): The name of the file.
        original_name (str | Unset): The original name of the file when it was uploaded.
        category (str | Unset): The category to which the file belongs.
        location (str | Unset): A URI for the content of the file.
        type_ (str | Unset): The MIME type of the file.
        size (int | Unset): The size (in KB) of the file.
        description (str | Unset): A description of the file.
        properties (FileProperties | Unset): The properties to associate with the file.
        uploaded_at (datetime.datetime | Unset): The timestamp that indicates when the file was uploaded.
        uploaded_by (str | Unset): The user who uploaded the file.
        extracted_content (str | Unset): Any content that has been extracted for indexing. If the file association is an
            external link, this field can be used to provide extracted content that will be indexed.
        is_link (bool | Unset): Identifies the location of the content. True is assigned if the file association is a
            link to an external file. False is assigned if the file has been uploaded to the system as an attachment. This
            field is read-only. Incoming values are ignored.
    """

    links: list[SasLink] | Unset = UNSET
    id: UUID | Unset = UNSET
    name: str | Unset = UNSET
    original_name: str | Unset = UNSET
    category: str | Unset = UNSET
    location: str | Unset = UNSET
    type_: str | Unset = UNSET
    size: int | Unset = UNSET
    description: str | Unset = UNSET
    properties: FileProperties | Unset = UNSET
    uploaded_at: datetime.datetime | Unset = UNSET
    uploaded_by: str | Unset = UNSET
    extracted_content: str | Unset = UNSET
    is_link: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        name = self.name

        original_name = self.original_name

        category = self.category

        location = self.location

        type_ = self.type_

        size = self.size

        description = self.description

        properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = self.properties.to_dict()

        uploaded_at: str | Unset = UNSET
        if not isinstance(self.uploaded_at, Unset):
            uploaded_at = self.uploaded_at.isoformat()

        uploaded_by = self.uploaded_by

        extracted_content = self.extracted_content

        is_link = self.is_link

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if links is not UNSET:
            field_dict["links"] = links
        if id is not UNSET:
            field_dict["id"] = id
        if name is not UNSET:
            field_dict["name"] = name
        if original_name is not UNSET:
            field_dict["originalName"] = original_name
        if category is not UNSET:
            field_dict["category"] = category
        if location is not UNSET:
            field_dict["location"] = location
        if type_ is not UNSET:
            field_dict["type"] = type_
        if size is not UNSET:
            field_dict["size"] = size
        if description is not UNSET:
            field_dict["description"] = description
        if properties is not UNSET:
            field_dict["properties"] = properties
        if uploaded_at is not UNSET:
            field_dict["uploadedAt"] = uploaded_at
        if uploaded_by is not UNSET:
            field_dict["uploadedBy"] = uploaded_by
        if extracted_content is not UNSET:
            field_dict["extractedContent"] = extracted_content
        if is_link is not UNSET:
            field_dict["isLink"] = is_link

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.file_properties import FileProperties  # noqa: PLC0415
        from ..models.sas_link import SasLink  # noqa: PLC0415

        d = dict(src_dict)
        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[SasLink] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = SasLink.from_dict(links_item_data)

                links.append(links_item)

        _id = d.pop("id", UNSET)
        if _id is None:
            _id = null_as_unset(cls.__name__, "id")
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        name = d.pop("name", UNSET)

        original_name = d.pop("originalName", UNSET)

        category = d.pop("category", UNSET)

        location = d.pop("location", UNSET)

        type_ = d.pop("type", UNSET)

        size = d.pop("size", UNSET)

        description = d.pop("description", UNSET)

        _properties = d.pop("properties", UNSET)
        if _properties is None:
            _properties = null_as_unset(cls.__name__, "properties")
        properties: FileProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = FileProperties.from_dict(_properties)

        _uploaded_at = d.pop("uploadedAt", UNSET)
        if _uploaded_at is None:
            _uploaded_at = null_as_unset(cls.__name__, "uploadedAt")
        uploaded_at: datetime.datetime | Unset
        if isinstance(_uploaded_at, Unset):
            uploaded_at = UNSET
        else:
            uploaded_at = datetime.datetime.fromisoformat(_uploaded_at)

        uploaded_by = d.pop("uploadedBy", UNSET)

        extracted_content = d.pop("extractedContent", UNSET)

        is_link = d.pop("isLink", UNSET)

        file = cls(
            links=links,
            id=id,
            name=name,
            original_name=original_name,
            category=category,
            location=location,
            type_=type_,
            size=size,
            description=description,
            properties=properties,
            uploaded_at=uploaded_at,
            uploaded_by=uploaded_by,
            extracted_content=extracted_content,
            is_link=is_link,
        )

        file.additional_properties = d
        return file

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

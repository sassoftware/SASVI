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
    from ..models.file_resource_properties import FileResourceProperties
    from ..models.link import Link


T = TypeVar("T", bound="FileResource")


@_attrs_define
class FileResource:
    """Details of file resource

    Attributes:
        parent_uri (str | Unset): The URI of the object that is associated with or linked to a file resource.
        properties (FileResourceProperties | Unset): Properties that are specific to this file. Each property uses a
            "key" : "value" format. Use a comma to separate  properties.
        content_disposition (str | Unset): Value for the Content-Disposition header. It is specified in response when
            downloading the file.
        content_type (str | Unset): The type of the content.
        created_by (str | Unset): The name of the author.
        creation_time_stamp (datetime.datetime | Unset): The timestamp that indicates when the file resource was
            created.
        description (str | Unset): The description of the file resource.
        document_type (str | Unset): The type of the file resource.
        encoding (str | Unset): The encoding of the file resource.
        id (str | Unset): The identifier of the file resource.
        links (list[Link] | Unset): Links that apply to this file resource. The links are "self", "content", "patch",
            "update", and "delete".
        modified_by (str | Unset): The name of the user who modified this file resource.
        modified_time_stamp (datetime.datetime | Unset): The timestamp when the file resource was modified.
        name (str | Unset): The name of the file resource.
        size (int | Unset): The byte size of the file resource content.
        type_def_name (str | Unset): The type definition name of the file. If the file is associated with a folder and
            the client does not provide the value of this parameter, the file-service tries to find the best possible value
            using the type-registry service. If it fails to find a default value, it defaults to "file".
        searchable (bool | Unset): It indicates if a file is searchable or not.
        file_version (int | Unset): It indicates the version of the file. In case the file is not versioned then the
            value will be '0'. If the file is versioned then the file Version will be greater then '0'.
        file_status (str | Unset): It indicates the fileStatus whether locked or unlocked.
        virus_detected (bool | Unset): An indicator specifying if a file contains virus or not.
        url_detected (bool | Unset): An indicator specifying if a file of type html, JS or CSS, contains an URL.
        quarantine (bool | Unset): An indicator that if a file contains vulnerability then the file will be quarantined.
    """

    parent_uri: str | Unset = UNSET
    properties: FileResourceProperties | Unset = UNSET
    content_disposition: str | Unset = UNSET
    content_type: str | Unset = UNSET
    created_by: str | Unset = UNSET
    creation_time_stamp: datetime.datetime | Unset = UNSET
    description: str | Unset = UNSET
    document_type: str | Unset = UNSET
    encoding: str | Unset = UNSET
    id: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    modified_by: str | Unset = UNSET
    modified_time_stamp: datetime.datetime | Unset = UNSET
    name: str | Unset = UNSET
    size: int | Unset = UNSET
    type_def_name: str | Unset = UNSET
    searchable: bool | Unset = UNSET
    file_version: int | Unset = UNSET
    file_status: str | Unset = UNSET
    virus_detected: bool | Unset = UNSET
    url_detected: bool | Unset = UNSET
    quarantine: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        parent_uri = self.parent_uri

        properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = self.properties.to_dict()

        content_disposition = self.content_disposition

        content_type = self.content_type

        created_by = self.created_by

        creation_time_stamp: str | Unset = UNSET
        if not isinstance(self.creation_time_stamp, Unset):
            creation_time_stamp = self.creation_time_stamp.isoformat()

        description = self.description

        document_type = self.document_type

        encoding = self.encoding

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

        size = self.size

        type_def_name = self.type_def_name

        searchable = self.searchable

        file_version = self.file_version

        file_status = self.file_status

        virus_detected = self.virus_detected

        url_detected = self.url_detected

        quarantine = self.quarantine

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if parent_uri is not UNSET:
            field_dict["parentUri"] = parent_uri
        if properties is not UNSET:
            field_dict["properties"] = properties
        if content_disposition is not UNSET:
            field_dict["contentDisposition"] = content_disposition
        if content_type is not UNSET:
            field_dict["contentType"] = content_type
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if description is not UNSET:
            field_dict["description"] = description
        if document_type is not UNSET:
            field_dict["documentType"] = document_type
        if encoding is not UNSET:
            field_dict["encoding"] = encoding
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
        if size is not UNSET:
            field_dict["size"] = size
        if type_def_name is not UNSET:
            field_dict["typeDefName"] = type_def_name
        if searchable is not UNSET:
            field_dict["searchable"] = searchable
        if file_version is not UNSET:
            field_dict["fileVersion"] = file_version
        if file_status is not UNSET:
            field_dict["fileStatus"] = file_status
        if virus_detected is not UNSET:
            field_dict["virusDetected"] = virus_detected
        if url_detected is not UNSET:
            field_dict["urlDetected"] = url_detected
        if quarantine is not UNSET:
            field_dict["quarantine"] = quarantine

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.file_resource_properties import FileResourceProperties  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        parent_uri = d.pop("parentUri", UNSET)

        _properties = d.pop("properties", UNSET)
        if _properties is None:
            _properties = null_as_unset(cls.__name__, "properties")
        properties: FileResourceProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = FileResourceProperties.from_dict(_properties)

        content_disposition = d.pop("contentDisposition", UNSET)

        content_type = d.pop("contentType", UNSET)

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

        document_type = d.pop("documentType", UNSET)

        encoding = d.pop("encoding", UNSET)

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

        size = d.pop("size", UNSET)

        type_def_name = d.pop("typeDefName", UNSET)

        searchable = d.pop("searchable", UNSET)

        file_version = d.pop("fileVersion", UNSET)

        file_status = d.pop("fileStatus", UNSET)

        virus_detected = d.pop("virusDetected", UNSET)

        url_detected = d.pop("urlDetected", UNSET)

        quarantine = d.pop("quarantine", UNSET)

        file_resource = cls(
            parent_uri=parent_uri,
            properties=properties,
            content_disposition=content_disposition,
            content_type=content_type,
            created_by=created_by,
            creation_time_stamp=creation_time_stamp,
            description=description,
            document_type=document_type,
            encoding=encoding,
            id=id,
            links=links,
            modified_by=modified_by,
            modified_time_stamp=modified_time_stamp,
            name=name,
            size=size,
            type_def_name=type_def_name,
            searchable=searchable,
            file_version=file_version,
            file_status=file_status,
            virus_detected=virus_detected,
            url_detected=url_detected,
            quarantine=quarantine,
        )

        file_resource.additional_properties = d
        return file_resource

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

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
    from ..models.file_to_patch_properties import FileToPatchProperties


T = TypeVar("T", bound="FileToPatch")


@_attrs_define
class FileToPatch:
    """File to Patch

    Attributes:
        name (str): The name of the file resource.
        searchable (bool): It indicates if a file is searchable or not.
        parent_uri (str | Unset): The URI of the object that is associated with or linked to a file resource.
        properties (FileToPatchProperties | Unset): The properties that are specific to this file. Each property uses a
            "key" : "value" format. Use a comma to separate properties.
        content_disposition (str | Unset): The value for the Content-Disposition header. This is specified in response
            when downloading the file.
        description (str | Unset): The description of the file resource.
        document_type (str | Unset): The type of the file resource.
        type_def_name (str | Unset): The type definition name of the file. If the file is associated with a folder and
            the client does not provide the value of this parameter, the file-service tries to find the best possible value
            using the type-registry service. If it fails to find a default value, it defaults to "file".
    """

    name: str
    searchable: bool
    parent_uri: str | Unset = UNSET
    properties: FileToPatchProperties | Unset = UNSET
    content_disposition: str | Unset = UNSET
    description: str | Unset = UNSET
    document_type: str | Unset = UNSET
    type_def_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        searchable = self.searchable

        parent_uri = self.parent_uri

        properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = self.properties.to_dict()

        content_disposition = self.content_disposition

        description = self.description

        document_type = self.document_type

        type_def_name = self.type_def_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
            "searchable": searchable,
        })
        if parent_uri is not UNSET:
            field_dict["parentUri"] = parent_uri
        if properties is not UNSET:
            field_dict["properties"] = properties
        if content_disposition is not UNSET:
            field_dict["contentDisposition"] = content_disposition
        if description is not UNSET:
            field_dict["description"] = description
        if document_type is not UNSET:
            field_dict["documentType"] = document_type
        if type_def_name is not UNSET:
            field_dict["typeDefName"] = type_def_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.file_to_patch_properties import FileToPatchProperties  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        searchable = d.pop("searchable")

        parent_uri = d.pop("parentUri", UNSET)

        _properties = d.pop("properties", UNSET)
        if _properties is None:
            _properties = null_as_unset(cls.__name__, "properties")
        properties: FileToPatchProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = FileToPatchProperties.from_dict(_properties)

        content_disposition = d.pop("contentDisposition", UNSET)

        description = d.pop("description", UNSET)

        document_type = d.pop("documentType", UNSET)

        type_def_name = d.pop("typeDefName", UNSET)

        file_to_patch = cls(
            name=name,
            searchable=searchable,
            parent_uri=parent_uri,
            properties=properties,
            content_disposition=content_disposition,
            description=description,
            document_type=document_type,
            type_def_name=type_def_name,
        )

        file_to_patch.additional_properties = d
        return file_to_patch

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

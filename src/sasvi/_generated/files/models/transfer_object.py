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
    from ..models.file_resource_summary import FileResourceSummary
    from ..models.link import Link
    from ..models.transfer_object_connector import TransferObjectConnector
    from ..models.transfer_object_substitutions import TransferObjectSubstitutions


T = TypeVar("T", bound="TransferObject")


@_attrs_define
class TransferObject:
    """Transfer object representation used for export and import operations.

    Attributes:
        id (str | Unset):
        mc_id (str | Unset):
        summary (FileResourceSummary | Unset): A generic summary representation of a file.
        content (str | Unset): Encoded file transfer payload.
        file_service_content (str | Unset): URI reference to file service content used for transfer.
        state (str | Unset):
        content_source_location (str | Unset):
        connectors (list[TransferObjectConnector] | Unset):
        substitutions (TransferObjectSubstitutions | Unset):
        links (list[Link] | Unset):
        version (int | Unset):
    """

    id: str | Unset = UNSET
    mc_id: str | Unset = UNSET
    summary: FileResourceSummary | Unset = UNSET
    content: str | Unset = UNSET
    file_service_content: str | Unset = UNSET
    state: str | Unset = UNSET
    content_source_location: str | Unset = UNSET
    connectors: list[TransferObjectConnector] | Unset = UNSET
    substitutions: TransferObjectSubstitutions | Unset = UNSET
    links: list[Link] | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        mc_id = self.mc_id

        summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = self.summary.to_dict()

        content = self.content

        file_service_content = self.file_service_content

        state = self.state

        content_source_location = self.content_source_location

        connectors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.connectors, Unset):
            connectors = []
            for connectors_item_data in self.connectors:
                connectors_item = connectors_item_data.to_dict()
                connectors.append(connectors_item)

        substitutions: dict[str, Any] | Unset = UNSET
        if not isinstance(self.substitutions, Unset):
            substitutions = self.substitutions.to_dict()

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
        if mc_id is not UNSET:
            field_dict["mcId"] = mc_id
        if summary is not UNSET:
            field_dict["summary"] = summary
        if content is not UNSET:
            field_dict["content"] = content
        if file_service_content is not UNSET:
            field_dict["fileServiceContent"] = file_service_content
        if state is not UNSET:
            field_dict["state"] = state
        if content_source_location is not UNSET:
            field_dict["contentSourceLocation"] = content_source_location
        if connectors is not UNSET:
            field_dict["connectors"] = connectors
        if substitutions is not UNSET:
            field_dict["substitutions"] = substitutions
        if links is not UNSET:
            field_dict["links"] = links
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.file_resource_summary import FileResourceSummary  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415
        from ..models.transfer_object_connector import TransferObjectConnector  # noqa: PLC0415
        from ..models.transfer_object_substitutions import (
            TransferObjectSubstitutions,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        mc_id = d.pop("mcId", UNSET)

        _summary = d.pop("summary", UNSET)
        if _summary is None:
            _summary = null_as_unset(cls.__name__, "summary")
        summary: FileResourceSummary | Unset
        if isinstance(_summary, Unset):
            summary = UNSET
        else:
            summary = FileResourceSummary.from_dict(_summary)

        content = d.pop("content", UNSET)

        file_service_content = d.pop("fileServiceContent", UNSET)

        state = d.pop("state", UNSET)

        content_source_location = d.pop("contentSourceLocation", UNSET)

        _connectors = d.pop("connectors", UNSET)
        if _connectors is None:
            _connectors = null_as_unset(cls.__name__, "connectors")
        connectors: list[TransferObjectConnector] | Unset = UNSET
        if _connectors is not UNSET:
            connectors = []
            for connectors_item_data in _connectors:
                connectors_item = TransferObjectConnector.from_dict(connectors_item_data)

                connectors.append(connectors_item)

        _substitutions = d.pop("substitutions", UNSET)
        if _substitutions is None:
            _substitutions = null_as_unset(cls.__name__, "substitutions")
        substitutions: TransferObjectSubstitutions | Unset
        if isinstance(_substitutions, Unset):
            substitutions = UNSET
        else:
            substitutions = TransferObjectSubstitutions.from_dict(_substitutions)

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

        transfer_object = cls(
            id=id,
            mc_id=mc_id,
            summary=summary,
            content=content,
            file_service_content=file_service_content,
            state=state,
            content_source_location=content_source_location,
            connectors=connectors,
            substitutions=substitutions,
            links=links,
            version=version,
        )

        transfer_object.additional_properties = d
        return transfer_object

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.link import Link
    from ..models.transfer_object_connector_hints import TransferObjectConnectorHints


T = TypeVar("T", bound="TransferObjectConnector")


@_attrs_define
class TransferObjectConnector:
    """Connector details that describe transfer relationships to related resources.

    Attributes:
        id (str | Unset):
        uri (str | Unset):
        related_uris (list[str] | Unset):
        name (str | Unset):
        content_type (str | Unset):
        type_ (str | Unset):
        hints (TransferObjectConnectorHints | Unset):
        links (list[Link] | Unset):
        force_mapping (bool | Unset):
        version (int | Unset):
    """

    id: str | Unset = UNSET
    uri: str | Unset = UNSET
    related_uris: list[str] | Unset = UNSET
    name: str | Unset = UNSET
    content_type: str | Unset = UNSET
    type_: str | Unset = UNSET
    hints: TransferObjectConnectorHints | Unset = UNSET
    links: list[Link] | Unset = UNSET
    force_mapping: bool | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        uri = self.uri

        related_uris: list[str] | Unset = UNSET
        if not isinstance(self.related_uris, Unset):
            related_uris = self.related_uris

        name = self.name

        content_type = self.content_type

        type_ = self.type_

        hints: dict[str, Any] | Unset = UNSET
        if not isinstance(self.hints, Unset):
            hints = self.hints.to_dict()

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        force_mapping = self.force_mapping

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if uri is not UNSET:
            field_dict["uri"] = uri
        if related_uris is not UNSET:
            field_dict["relatedUris"] = related_uris
        if name is not UNSET:
            field_dict["name"] = name
        if content_type is not UNSET:
            field_dict["contentType"] = content_type
        if type_ is not UNSET:
            field_dict["type"] = type_
        if hints is not UNSET:
            field_dict["hints"] = hints
        if links is not UNSET:
            field_dict["links"] = links
        if force_mapping is not UNSET:
            field_dict["forceMapping"] = force_mapping
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415
        from ..models.transfer_object_connector_hints import (
            TransferObjectConnectorHints,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        uri = d.pop("uri", UNSET)

        related_uris = cast(list[str], d.pop("relatedUris", UNSET))

        name = d.pop("name", UNSET)

        content_type = d.pop("contentType", UNSET)

        type_ = d.pop("type", UNSET)

        _hints = d.pop("hints", UNSET)
        if _hints is None:
            _hints = null_as_unset(cls.__name__, "hints")
        hints: TransferObjectConnectorHints | Unset
        if isinstance(_hints, Unset):
            hints = UNSET
        else:
            hints = TransferObjectConnectorHints.from_dict(_hints)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        force_mapping = d.pop("forceMapping", UNSET)

        version = d.pop("version", UNSET)

        transfer_object_connector = cls(
            id=id,
            uri=uri,
            related_uris=related_uris,
            name=name,
            content_type=content_type,
            type_=type_,
            hints=hints,
            links=links,
            force_mapping=force_mapping,
            version=version,
        )

        transfer_object_connector.additional_properties = d
        return transfer_object_connector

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

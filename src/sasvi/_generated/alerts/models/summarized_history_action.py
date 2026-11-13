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
    from ..models.link import Link


T = TypeVar("T", bound="SummarizedHistoryAction")


@_attrs_define
class SummarizedHistoryAction:
    """A summarized history action representation.

    Attributes:
        type_ (str | Unset):
        object_type_label (str | Unset):
        object_id (str | Unset):
        object_version (int | Unset):
        user (str | Unset):
        timestamp (str | Unset):
        links (list[Link] | Unset):
    """

    type_: str | Unset = UNSET
    object_type_label: str | Unset = UNSET
    object_id: str | Unset = UNSET
    object_version: int | Unset = UNSET
    user: str | Unset = UNSET
    timestamp: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        object_type_label = self.object_type_label

        object_id = self.object_id

        object_version = self.object_version

        user = self.user

        timestamp = self.timestamp

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if object_type_label is not UNSET:
            field_dict["objectTypeLabel"] = object_type_label
        if object_id is not UNSET:
            field_dict["objectId"] = object_id
        if object_version is not UNSET:
            field_dict["objectVersion"] = object_version
        if user is not UNSET:
            field_dict["user"] = user
        if timestamp is not UNSET:
            field_dict["timestamp"] = timestamp
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type", UNSET)

        object_type_label = d.pop("objectTypeLabel", UNSET)

        object_id = d.pop("objectId", UNSET)

        object_version = d.pop("objectVersion", UNSET)

        user = d.pop("user", UNSET)

        timestamp = d.pop("timestamp", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        summarized_history_action = cls(
            type_=type_,
            object_type_label=object_type_label,
            object_id=object_id,
            object_version=object_version,
            user=user,
            timestamp=timestamp,
            links=links,
        )

        summarized_history_action.additional_properties = d
        return summarized_history_action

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

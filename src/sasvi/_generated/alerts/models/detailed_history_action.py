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
    from ..models.detailed_history_action_type import DetailedHistoryActionType
    from ..models.history_action_details import HistoryActionDetails
    from ..models.link import Link


T = TypeVar("T", bound="DetailedHistoryAction")


@_attrs_define
class DetailedHistoryAction:
    """A detailed history action representation.

    Attributes:
        details (list[HistoryActionDetails] | Unset):
        type_ (DetailedHistoryActionType | Unset):
        object_type_label (str | Unset):
        object_id (str | Unset):
        object_version (int | Unset):
        user (str | Unset):
        timestamp (str | Unset):
        links (list[Link] | Unset):
    """

    details: list[HistoryActionDetails] | Unset = UNSET
    type_: DetailedHistoryActionType | Unset = UNSET
    object_type_label: str | Unset = UNSET
    object_id: str | Unset = UNSET
    object_version: int | Unset = UNSET
    user: str | Unset = UNSET
    timestamp: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        details: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.details, Unset):
            details = []
            for details_item_data in self.details:
                details_item = details_item_data.to_dict()
                details.append(details_item)

        type_: dict[str, Any] | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.to_dict()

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
        if details is not UNSET:
            field_dict["details"] = details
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
        from ..models.detailed_history_action_type import DetailedHistoryActionType  # noqa: PLC0415
        from ..models.history_action_details import HistoryActionDetails  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        _details = d.pop("details", UNSET)
        if _details is None:
            _details = null_as_unset(cls.__name__, "details")
        details: list[HistoryActionDetails] | Unset = UNSET
        if _details is not UNSET:
            details = []
            for details_item_data in _details:
                details_item = HistoryActionDetails.from_dict(details_item_data)

                details.append(details_item)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: DetailedHistoryActionType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = DetailedHistoryActionType.from_dict(_type_)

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

        detailed_history_action = cls(
            details=details,
            type_=type_,
            object_type_label=object_type_label,
            object_id=object_id,
            object_version=object_version,
            user=user,
            timestamp=timestamp,
            links=links,
        )

        detailed_history_action.additional_properties = d
        return detailed_history_action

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

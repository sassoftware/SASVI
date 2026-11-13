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


T = TypeVar("T", bound="DispositionqueueRep")


@_attrs_define
class DispositionqueueRep:
    """A disposition queue representation.

    Attributes:
        disposition_id (str | Unset):
        disposition_name (str | Unset):
        queue_id (str | Unset):
        queue_name (str | Unset):
        group_id (str | Unset):
        display_code (str | Unset):
        display_cd (str | Unset):
        logical_delete_flag (bool | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    disposition_id: str | Unset = UNSET
    disposition_name: str | Unset = UNSET
    queue_id: str | Unset = UNSET
    queue_name: str | Unset = UNSET
    group_id: str | Unset = UNSET
    display_code: str | Unset = UNSET
    display_cd: str | Unset = UNSET
    logical_delete_flag: bool | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        disposition_id = self.disposition_id

        disposition_name = self.disposition_name

        queue_id = self.queue_id

        queue_name = self.queue_name

        group_id = self.group_id

        display_code = self.display_code

        display_cd = self.display_cd

        logical_delete_flag = self.logical_delete_flag

        creation_time_stamp = self.creation_time_stamp

        modified_time_stamp = self.modified_time_stamp

        created_by = self.created_by

        modified_by = self.modified_by

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if disposition_id is not UNSET:
            field_dict["dispositionId"] = disposition_id
        if disposition_name is not UNSET:
            field_dict["dispositionName"] = disposition_name
        if queue_id is not UNSET:
            field_dict["queueId"] = queue_id
        if queue_name is not UNSET:
            field_dict["queueName"] = queue_name
        if group_id is not UNSET:
            field_dict["groupId"] = group_id
        if display_code is not UNSET:
            field_dict["displayCode"] = display_code
        if display_cd is not UNSET:
            field_dict["displayCd"] = display_cd
        if logical_delete_flag is not UNSET:
            field_dict["logicalDeleteFlag"] = logical_delete_flag
        if creation_time_stamp is not UNSET:
            field_dict["creationTimeStamp"] = creation_time_stamp
        if modified_time_stamp is not UNSET:
            field_dict["modifiedTimeStamp"] = modified_time_stamp
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if modified_by is not UNSET:
            field_dict["modifiedBy"] = modified_by
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        disposition_id = d.pop("dispositionId", UNSET)

        disposition_name = d.pop("dispositionName", UNSET)

        queue_id = d.pop("queueId", UNSET)

        queue_name = d.pop("queueName", UNSET)

        group_id = d.pop("groupId", UNSET)

        display_code = d.pop("displayCode", UNSET)

        display_cd = d.pop("displayCd", UNSET)

        logical_delete_flag = d.pop("logicalDeleteFlag", UNSET)

        creation_time_stamp = d.pop("creationTimeStamp", UNSET)

        modified_time_stamp = d.pop("modifiedTimeStamp", UNSET)

        created_by = d.pop("createdBy", UNSET)

        modified_by = d.pop("modifiedBy", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        dispositionqueue_rep = cls(
            disposition_id=disposition_id,
            disposition_name=disposition_name,
            queue_id=queue_id,
            queue_name=queue_name,
            group_id=group_id,
            display_code=display_code,
            display_cd=display_cd,
            logical_delete_flag=logical_delete_flag,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        dispositionqueue_rep.additional_properties = d
        return dispositionqueue_rep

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

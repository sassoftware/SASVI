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
    from ..models.link import Link


T = TypeVar("T", bound="TaskExecutionHistoryRep")


@_attrs_define
class TaskExecutionHistoryRep:
    """A task execution history representation.

    Attributes:
        name (str | Unset):
        started_time_stamp (datetime.datetime | Unset):
        ended_time_stamp (datetime.datetime | Unset):
        status (str | Unset):
        records_processed (int | Unset):
        error_text (str | Unset):
        creation_time_stamp (str | Unset):
        modified_time_stamp (str | Unset):
        created_by (str | Unset):
        modified_by (str | Unset):
        links (list[Link] | Unset):
    """

    name: str | Unset = UNSET
    started_time_stamp: datetime.datetime | Unset = UNSET
    ended_time_stamp: datetime.datetime | Unset = UNSET
    status: str | Unset = UNSET
    records_processed: int | Unset = UNSET
    error_text: str | Unset = UNSET
    creation_time_stamp: str | Unset = UNSET
    modified_time_stamp: str | Unset = UNSET
    created_by: str | Unset = UNSET
    modified_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        started_time_stamp: str | Unset = UNSET
        if not isinstance(self.started_time_stamp, Unset):
            started_time_stamp = self.started_time_stamp.isoformat()

        ended_time_stamp: str | Unset = UNSET
        if not isinstance(self.ended_time_stamp, Unset):
            ended_time_stamp = self.ended_time_stamp.isoformat()

        status = self.status

        records_processed = self.records_processed

        error_text = self.error_text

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
        if name is not UNSET:
            field_dict["name"] = name
        if started_time_stamp is not UNSET:
            field_dict["startedTimeStamp"] = started_time_stamp
        if ended_time_stamp is not UNSET:
            field_dict["endedTimeStamp"] = ended_time_stamp
        if status is not UNSET:
            field_dict["status"] = status
        if records_processed is not UNSET:
            field_dict["recordsProcessed"] = records_processed
        if error_text is not UNSET:
            field_dict["errorText"] = error_text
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
        name = d.pop("name", UNSET)

        _started_time_stamp = d.pop("startedTimeStamp", UNSET)
        if _started_time_stamp is None:
            _started_time_stamp = null_as_unset(cls.__name__, "startedTimeStamp")
        started_time_stamp: datetime.datetime | Unset
        if isinstance(_started_time_stamp, Unset):
            started_time_stamp = UNSET
        else:
            started_time_stamp = datetime.datetime.fromisoformat(_started_time_stamp)

        _ended_time_stamp = d.pop("endedTimeStamp", UNSET)
        if _ended_time_stamp is None:
            _ended_time_stamp = null_as_unset(cls.__name__, "endedTimeStamp")
        ended_time_stamp: datetime.datetime | Unset
        if isinstance(_ended_time_stamp, Unset):
            ended_time_stamp = UNSET
        else:
            ended_time_stamp = datetime.datetime.fromisoformat(_ended_time_stamp)

        status = d.pop("status", UNSET)

        records_processed = d.pop("recordsProcessed", UNSET)

        error_text = d.pop("errorText", UNSET)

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

        task_execution_history_rep = cls(
            name=name,
            started_time_stamp=started_time_stamp,
            ended_time_stamp=ended_time_stamp,
            status=status,
            records_processed=records_processed,
            error_text=error_text,
            creation_time_stamp=creation_time_stamp,
            modified_time_stamp=modified_time_stamp,
            created_by=created_by,
            modified_by=modified_by,
            links=links,
        )

        task_execution_history_rep.additional_properties = d
        return task_execution_history_rep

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

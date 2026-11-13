# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.job_status import JobStatus, check_job_status
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.job_parameters import JobParameters
    from ..models.task import Task


T = TypeVar("T", bound="Job")


@_attrs_define
class Job:
    """A Job describes a bundle of work to be performed asynchronously. It consists of one or more Tasks.

    Attributes:
        version (int): This media type's schema version number. This representation is version 1.
        parameters (JobParameters): Parameters required for the job
        id (str | Unset): A system-assigned unique identifier (UUID) for this job
        name (str | Unset): A human readable name that could help in identifying this job
        description (str | Unset): A brief description of this job
        tags (list[str] | Unset): A list of tags that could be used to search this job
        status (JobStatus | Unset): Execution status of this job
        message (str | Unset): Messages - generally about any failures or cancellations
        started_by (str | Unset): User who submitted this job for execution
        started_at (datetime.datetime | Unset): Execution start timestamp
        ended_at (datetime.datetime | Unset): Execution end timestamp
        tasks (list[Task] | Unset): Tasks that are part of this job
    """

    version: int
    parameters: JobParameters
    id: str | Unset = UNSET
    name: str | Unset = UNSET
    description: str | Unset = UNSET
    tags: list[str] | Unset = UNSET
    status: JobStatus | Unset = UNSET
    message: str | Unset = UNSET
    started_by: str | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    ended_at: datetime.datetime | Unset = UNSET
    tasks: list[Task] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        parameters = self.parameters.to_dict()

        id = self.id

        name = self.name

        description = self.description

        tags: list[str] | Unset = UNSET
        if not isinstance(self.tags, Unset):
            tags = self.tags

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status

        message = self.message

        started_by = self.started_by

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        ended_at: str | Unset = UNSET
        if not isinstance(self.ended_at, Unset):
            ended_at = self.ended_at.isoformat()

        tasks: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tasks, Unset):
            tasks = []
            for tasks_item_data in self.tasks:
                tasks_item = tasks_item_data.to_dict()
                tasks.append(tasks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "version": version,
            "parameters": parameters,
        })
        if id is not UNSET:
            field_dict["id"] = id
        if name is not UNSET:
            field_dict["name"] = name
        if description is not UNSET:
            field_dict["description"] = description
        if tags is not UNSET:
            field_dict["tags"] = tags
        if status is not UNSET:
            field_dict["status"] = status
        if message is not UNSET:
            field_dict["message"] = message
        if started_by is not UNSET:
            field_dict["startedBy"] = started_by
        if started_at is not UNSET:
            field_dict["startedAt"] = started_at
        if ended_at is not UNSET:
            field_dict["endedAt"] = ended_at
        if tasks is not UNSET:
            field_dict["tasks"] = tasks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.job_parameters import JobParameters  # noqa: PLC0415
        from ..models.task import Task  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        parameters = JobParameters.from_dict(d.pop("parameters"))

        id = d.pop("id", UNSET)

        name = d.pop("name", UNSET)

        description = d.pop("description", UNSET)

        tags = cast(list[str], d.pop("tags", UNSET))

        _status = d.pop("status", UNSET)
        if _status is None:
            _status = null_as_unset(cls.__name__, "status")
        status: JobStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = check_job_status(_status)

        message = d.pop("message", UNSET)

        started_by = d.pop("startedBy", UNSET)

        _started_at = d.pop("startedAt", UNSET)
        if _started_at is None:
            _started_at = null_as_unset(cls.__name__, "startedAt")
        started_at: datetime.datetime | Unset
        if isinstance(_started_at, Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)

        _ended_at = d.pop("endedAt", UNSET)
        if _ended_at is None:
            _ended_at = null_as_unset(cls.__name__, "endedAt")
        ended_at: datetime.datetime | Unset
        if isinstance(_ended_at, Unset):
            ended_at = UNSET
        else:
            ended_at = datetime.datetime.fromisoformat(_ended_at)

        _tasks = d.pop("tasks", UNSET)
        if _tasks is None:
            _tasks = null_as_unset(cls.__name__, "tasks")
        tasks: list[Task] | Unset = UNSET
        if _tasks is not UNSET:
            tasks = []
            for tasks_item_data in _tasks:
                tasks_item = Task.from_dict(tasks_item_data)

                tasks.append(tasks_item)

        job = cls(
            version=version,
            parameters=parameters,
            id=id,
            name=name,
            description=description,
            tags=tags,
            status=status,
            message=message,
            started_by=started_by,
            started_at=started_at,
            ended_at=ended_at,
            tasks=tasks,
        )

        job.additional_properties = d
        return job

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

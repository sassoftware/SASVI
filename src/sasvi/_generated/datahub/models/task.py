# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.task_status import TaskStatus, check_task_status
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.task_parameters import TaskParameters


T = TypeVar("T", bound="Task")


@_attrs_define
class Task:
    """A Task is one unit of work that makes up a Job. It might succeed or fail independent of other Tasks in the same Job.

    Attributes:
        version (int): This media type's schema version number. This representation is version 1.
        name (str): A human readable name that could help in identifying this task
        parameters (TaskParameters): Parameters required for the task
        id (str | Unset): A system-assigned unique identifier (UUID) for this task
        description (str | Unset): A brief description of this task
        status (TaskStatus | Unset): Execution status of this task
        message (str | Unset): Messages - generally about any failures or cancellations
        parent (str | Unset): UUID of the parent job or task
        started_at (datetime.datetime | Unset): Execution start timestamp
        ended_at (datetime.datetime | Unset): Execution end timestamp
        sub_tasks (list[Task] | Unset): Subtasks, if any
    """

    version: int
    name: str
    parameters: TaskParameters
    id: str | Unset = UNSET
    description: str | Unset = UNSET
    status: TaskStatus | Unset = UNSET
    message: str | Unset = UNSET
    parent: str | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    ended_at: datetime.datetime | Unset = UNSET
    sub_tasks: list[Task] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        name = self.name

        parameters = self.parameters.to_dict()

        id = self.id

        description = self.description

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status

        message = self.message

        parent = self.parent

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        ended_at: str | Unset = UNSET
        if not isinstance(self.ended_at, Unset):
            ended_at = self.ended_at.isoformat()

        sub_tasks: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sub_tasks, Unset):
            sub_tasks = []
            for sub_tasks_item_data in self.sub_tasks:
                sub_tasks_item = sub_tasks_item_data.to_dict()
                sub_tasks.append(sub_tasks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "version": version,
            "name": name,
            "parameters": parameters,
        })
        if id is not UNSET:
            field_dict["id"] = id
        if description is not UNSET:
            field_dict["description"] = description
        if status is not UNSET:
            field_dict["status"] = status
        if message is not UNSET:
            field_dict["message"] = message
        if parent is not UNSET:
            field_dict["parent"] = parent
        if started_at is not UNSET:
            field_dict["startedAt"] = started_at
        if ended_at is not UNSET:
            field_dict["endedAt"] = ended_at
        if sub_tasks is not UNSET:
            field_dict["subTasks"] = sub_tasks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.task_parameters import TaskParameters  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        name = d.pop("name")

        parameters = TaskParameters.from_dict(d.pop("parameters"))

        id = d.pop("id", UNSET)

        description = d.pop("description", UNSET)

        _status = d.pop("status", UNSET)
        if _status is None:
            _status = null_as_unset(cls.__name__, "status")
        status: TaskStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = check_task_status(_status)

        message = d.pop("message", UNSET)

        parent = d.pop("parent", UNSET)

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

        _sub_tasks = d.pop("subTasks", UNSET)
        if _sub_tasks is None:
            _sub_tasks = null_as_unset(cls.__name__, "subTasks")
        sub_tasks: list[Task] | Unset = UNSET
        if _sub_tasks is not UNSET:
            sub_tasks = []
            for sub_tasks_item_data in _sub_tasks:
                sub_tasks_item = Task.from_dict(sub_tasks_item_data)

                sub_tasks.append(sub_tasks_item)

        task = cls(
            version=version,
            name=name,
            parameters=parameters,
            id=id,
            description=description,
            status=status,
            message=message,
            parent=parent,
            started_at=started_at,
            ended_at=ended_at,
            sub_tasks=sub_tasks,
        )

        task.additional_properties = d
        return task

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

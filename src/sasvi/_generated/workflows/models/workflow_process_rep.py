# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.workflow_process_rep_state import (
    WorkflowProcessRepState,
    check_workflow_process_rep_state,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.link import Link


T = TypeVar("T", bound="WorkflowProcessRep")


@_attrs_define
class WorkflowProcessRep:
    """A representation of a workflow process.

    Attributes:
        entity_label (str | Unset): The label of the entity.
        resume_failed (bool | Unset): A flag for a process that could not be resumed.
        workflow_definition_id (str | Unset): THe ID of the workflow definition.
        workflow_label (str | Unset): The lLabel of the workflow.
        workflow_description_resource (str | Unset): The resource key for the workflow description.
        suspend_failed (bool | Unset): A fFlag for a process that could not be suspended.
        last_suspended_at (datetime.datetime | Unset): The timestamp for the last time this process was suspended.
        workflow_label_resource (str | Unset): The resource key for the workflow label.
        entity_name (str | Unset): The name of the entity.
        complete_reason (str | Unset): The string that records the final state of the process.
        canceled_by (str | Unset): The user name of the person who canceled the process.
        links (list[Link] | Unset): The links that apply to this resource.
        id (str | Unset): The ID of the workflow process.
        state (WorkflowProcessRepState | Unset): The current state of the process.
        started_at (datetime.datetime | Unset): The timestamp that records the start time.
        completed_at (datetime.datetime | Unset): The timestamp that records the completion time.
        is_suspended (bool | Unset): A flag that indicates whether the process is suspended.
        entity_instance_label (str | Unset): A label of the entity instance this workflow process is running against.
        entity_id (int | Unset): The ID of the entity.
        last_resumed_by (str | Unset): The user name of the person who last resumed the process.
        workflow_name (str | Unset): The name of the workflow.
        last_resumed_at (datetime.datetime | Unset): The timestamp for the last time this process was resumed.
        workflow_description (str | Unset): The description of the workflow.
        entity_instance_id (str | Unset): The ID of the entity instance this workflow process is running against.
        version (int | Unset): This media type's schema version number. This representation is version 1.
        started_by (str | Unset): The user name of the person who started the process.
        workflow_version (int | Unset): The version of the workflow definition.
        last_suspended_by (str | Unset): The user name of the person who last suspended the process.
    """

    entity_label: str | Unset = UNSET
    resume_failed: bool | Unset = UNSET
    workflow_definition_id: str | Unset = UNSET
    workflow_label: str | Unset = UNSET
    workflow_description_resource: str | Unset = UNSET
    suspend_failed: bool | Unset = UNSET
    last_suspended_at: datetime.datetime | Unset = UNSET
    workflow_label_resource: str | Unset = UNSET
    entity_name: str | Unset = UNSET
    complete_reason: str | Unset = UNSET
    canceled_by: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    id: str | Unset = UNSET
    state: WorkflowProcessRepState | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    completed_at: datetime.datetime | Unset = UNSET
    is_suspended: bool | Unset = UNSET
    entity_instance_label: str | Unset = UNSET
    entity_id: int | Unset = UNSET
    last_resumed_by: str | Unset = UNSET
    workflow_name: str | Unset = UNSET
    last_resumed_at: datetime.datetime | Unset = UNSET
    workflow_description: str | Unset = UNSET
    entity_instance_id: str | Unset = UNSET
    version: int | Unset = UNSET
    started_by: str | Unset = UNSET
    workflow_version: int | Unset = UNSET
    last_suspended_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entity_label = self.entity_label

        resume_failed = self.resume_failed

        workflow_definition_id = self.workflow_definition_id

        workflow_label = self.workflow_label

        workflow_description_resource = self.workflow_description_resource

        suspend_failed = self.suspend_failed

        last_suspended_at: str | Unset = UNSET
        if not isinstance(self.last_suspended_at, Unset):
            last_suspended_at = self.last_suspended_at.isoformat()

        workflow_label_resource = self.workflow_label_resource

        entity_name = self.entity_name

        complete_reason = self.complete_reason

        canceled_by = self.canceled_by

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        id = self.id

        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        completed_at: str | Unset = UNSET
        if not isinstance(self.completed_at, Unset):
            completed_at = self.completed_at.isoformat()

        is_suspended = self.is_suspended

        entity_instance_label = self.entity_instance_label

        entity_id = self.entity_id

        last_resumed_by = self.last_resumed_by

        workflow_name = self.workflow_name

        last_resumed_at: str | Unset = UNSET
        if not isinstance(self.last_resumed_at, Unset):
            last_resumed_at = self.last_resumed_at.isoformat()

        workflow_description = self.workflow_description

        entity_instance_id = self.entity_instance_id

        version = self.version

        started_by = self.started_by

        workflow_version = self.workflow_version

        last_suspended_by = self.last_suspended_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if entity_label is not UNSET:
            field_dict["entityLabel"] = entity_label
        if resume_failed is not UNSET:
            field_dict["resumeFailed"] = resume_failed
        if workflow_definition_id is not UNSET:
            field_dict["workflowDefinitionId"] = workflow_definition_id
        if workflow_label is not UNSET:
            field_dict["workflowLabel"] = workflow_label
        if workflow_description_resource is not UNSET:
            field_dict["workflowDescriptionResource"] = workflow_description_resource
        if suspend_failed is not UNSET:
            field_dict["suspendFailed"] = suspend_failed
        if last_suspended_at is not UNSET:
            field_dict["lastSuspendedAt"] = last_suspended_at
        if workflow_label_resource is not UNSET:
            field_dict["workflowLabelResource"] = workflow_label_resource
        if entity_name is not UNSET:
            field_dict["entityName"] = entity_name
        if complete_reason is not UNSET:
            field_dict["completeReason"] = complete_reason
        if canceled_by is not UNSET:
            field_dict["canceledBy"] = canceled_by
        if links is not UNSET:
            field_dict["links"] = links
        if id is not UNSET:
            field_dict["id"] = id
        if state is not UNSET:
            field_dict["state"] = state
        if started_at is not UNSET:
            field_dict["startedAt"] = started_at
        if completed_at is not UNSET:
            field_dict["completedAt"] = completed_at
        if is_suspended is not UNSET:
            field_dict["isSuspended"] = is_suspended
        if entity_instance_label is not UNSET:
            field_dict["entityInstanceLabel"] = entity_instance_label
        if entity_id is not UNSET:
            field_dict["entityId"] = entity_id
        if last_resumed_by is not UNSET:
            field_dict["lastResumedBy"] = last_resumed_by
        if workflow_name is not UNSET:
            field_dict["workflowName"] = workflow_name
        if last_resumed_at is not UNSET:
            field_dict["lastResumedAt"] = last_resumed_at
        if workflow_description is not UNSET:
            field_dict["workflowDescription"] = workflow_description
        if entity_instance_id is not UNSET:
            field_dict["entityInstanceId"] = entity_instance_id
        if version is not UNSET:
            field_dict["version"] = version
        if started_by is not UNSET:
            field_dict["startedBy"] = started_by
        if workflow_version is not UNSET:
            field_dict["workflowVersion"] = workflow_version
        if last_suspended_by is not UNSET:
            field_dict["lastSuspendedBy"] = last_suspended_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        entity_label = d.pop("entityLabel", UNSET)

        resume_failed = d.pop("resumeFailed", UNSET)

        workflow_definition_id = d.pop("workflowDefinitionId", UNSET)

        workflow_label = d.pop("workflowLabel", UNSET)

        workflow_description_resource = d.pop("workflowDescriptionResource", UNSET)

        suspend_failed = d.pop("suspendFailed", UNSET)

        _last_suspended_at = d.pop("lastSuspendedAt", UNSET)
        if _last_suspended_at is None:
            _last_suspended_at = null_as_unset(cls.__name__, "lastSuspendedAt")
        last_suspended_at: datetime.datetime | Unset
        if isinstance(_last_suspended_at, Unset):
            last_suspended_at = UNSET
        else:
            last_suspended_at = datetime.datetime.fromisoformat(_last_suspended_at)

        workflow_label_resource = d.pop("workflowLabelResource", UNSET)

        entity_name = d.pop("entityName", UNSET)

        complete_reason = d.pop("completeReason", UNSET)

        canceled_by = d.pop("canceledBy", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        id = d.pop("id", UNSET)

        _state = d.pop("state", UNSET)
        if _state is None:
            _state = null_as_unset(cls.__name__, "state")
        state: WorkflowProcessRepState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = check_workflow_process_rep_state(_state)

        _started_at = d.pop("startedAt", UNSET)
        if _started_at is None:
            _started_at = null_as_unset(cls.__name__, "startedAt")
        started_at: datetime.datetime | Unset
        if isinstance(_started_at, Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)

        _completed_at = d.pop("completedAt", UNSET)
        if _completed_at is None:
            _completed_at = null_as_unset(cls.__name__, "completedAt")
        completed_at: datetime.datetime | Unset
        if isinstance(_completed_at, Unset):
            completed_at = UNSET
        else:
            completed_at = datetime.datetime.fromisoformat(_completed_at)

        is_suspended = d.pop("isSuspended", UNSET)

        entity_instance_label = d.pop("entityInstanceLabel", UNSET)

        entity_id = d.pop("entityId", UNSET)

        last_resumed_by = d.pop("lastResumedBy", UNSET)

        workflow_name = d.pop("workflowName", UNSET)

        _last_resumed_at = d.pop("lastResumedAt", UNSET)
        if _last_resumed_at is None:
            _last_resumed_at = null_as_unset(cls.__name__, "lastResumedAt")
        last_resumed_at: datetime.datetime | Unset
        if isinstance(_last_resumed_at, Unset):
            last_resumed_at = UNSET
        else:
            last_resumed_at = datetime.datetime.fromisoformat(_last_resumed_at)

        workflow_description = d.pop("workflowDescription", UNSET)

        entity_instance_id = d.pop("entityInstanceId", UNSET)

        version = d.pop("version", UNSET)

        started_by = d.pop("startedBy", UNSET)

        workflow_version = d.pop("workflowVersion", UNSET)

        last_suspended_by = d.pop("lastSuspendedBy", UNSET)

        workflow_process_rep = cls(
            entity_label=entity_label,
            resume_failed=resume_failed,
            workflow_definition_id=workflow_definition_id,
            workflow_label=workflow_label,
            workflow_description_resource=workflow_description_resource,
            suspend_failed=suspend_failed,
            last_suspended_at=last_suspended_at,
            workflow_label_resource=workflow_label_resource,
            entity_name=entity_name,
            complete_reason=complete_reason,
            canceled_by=canceled_by,
            links=links,
            id=id,
            state=state,
            started_at=started_at,
            completed_at=completed_at,
            is_suspended=is_suspended,
            entity_instance_label=entity_instance_label,
            entity_id=entity_id,
            last_resumed_by=last_resumed_by,
            workflow_name=workflow_name,
            last_resumed_at=last_resumed_at,
            workflow_description=workflow_description,
            entity_instance_id=entity_instance_id,
            version=version,
            started_by=started_by,
            workflow_version=workflow_version,
            last_suspended_by=last_suspended_by,
        )

        workflow_process_rep.additional_properties = d
        return workflow_process_rep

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

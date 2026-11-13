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
    from ..models.participant_rep import ParticipantRep
    from ..models.variable_rep import VariableRep


T = TypeVar("T", bound="HistoricalWorkflowTaskRep")


@_attrs_define
class HistoricalWorkflowTaskRep:
    """A collection of information about a workflow task's history.

    Attributes:
        entity_label (str | Unset): The label of the entity.
        participants_variable (VariableRep | Unset): A representation of a workflow variable.
        workflow_definition_id (str | Unset): The ID of the workflow definition.
        description (str | Unset): The description of the task.
        workflow_label (str | Unset): The label of the workflow.
        workflow_description_resource (str | Unset): The resource key for the workflow description.
        duration (int | Unset): The duration of this task.
        workflow_label_resource (str | Unset): The resource key for the workflow label.
        entity_name (str | Unset): The name of the entity.
        action (str | Unset): The task action.
        links (list[Link] | Unset): The links that apply to this resource.
        id (str | Unset): The ID of the task.
        started_at (datetime.datetime | Unset): The start time of this task.
        definition_id (str | Unset): The ID of the workflow definition this task is running against.
        participants (list[ParticipantRep] | Unset): The list of user and group participants who can work on this task.
        claimed_at (datetime.datetime | Unset): The date claimed.
        process_instance_id (str | Unset): The ID of the workflow process this task is running under.
        completed_at (datetime.datetime | Unset): The completion time of this task.
        entity_instance_label (str | Unset): The label of the entity instance this workflow process is running against.
        due_date_time_stamp (datetime.datetime | Unset): The date due.
        entity_id (int | Unset): The ID of the entity.
        workflow_name (str | Unset): The name of the workflow.
        workflow_description (str | Unset): The description of the workflow.
        entity_instance_id (str | Unset): The ID of the entity instance this workflow process is running against.
        version (int | Unset): This media type's schema version number. This representation is version 1.
        name (str | Unset): The name of the task.
        assignee (str | Unset): The user name of the user assigned to this task.
        workflow_version (int | Unset): The version of the workflow definition.
    """

    entity_label: str | Unset = UNSET
    participants_variable: VariableRep | Unset = UNSET
    workflow_definition_id: str | Unset = UNSET
    description: str | Unset = UNSET
    workflow_label: str | Unset = UNSET
    workflow_description_resource: str | Unset = UNSET
    duration: int | Unset = UNSET
    workflow_label_resource: str | Unset = UNSET
    entity_name: str | Unset = UNSET
    action: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    id: str | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    definition_id: str | Unset = UNSET
    participants: list[ParticipantRep] | Unset = UNSET
    claimed_at: datetime.datetime | Unset = UNSET
    process_instance_id: str | Unset = UNSET
    completed_at: datetime.datetime | Unset = UNSET
    entity_instance_label: str | Unset = UNSET
    due_date_time_stamp: datetime.datetime | Unset = UNSET
    entity_id: int | Unset = UNSET
    workflow_name: str | Unset = UNSET
    workflow_description: str | Unset = UNSET
    entity_instance_id: str | Unset = UNSET
    version: int | Unset = UNSET
    name: str | Unset = UNSET
    assignee: str | Unset = UNSET
    workflow_version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entity_label = self.entity_label

        participants_variable: dict[str, Any] | Unset = UNSET
        if not isinstance(self.participants_variable, Unset):
            participants_variable = self.participants_variable.to_dict()

        workflow_definition_id = self.workflow_definition_id

        description = self.description

        workflow_label = self.workflow_label

        workflow_description_resource = self.workflow_description_resource

        duration = self.duration

        workflow_label_resource = self.workflow_label_resource

        entity_name = self.entity_name

        action = self.action

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        id = self.id

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        definition_id = self.definition_id

        participants: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.participants, Unset):
            participants = []
            for participants_item_data in self.participants:
                participants_item = participants_item_data.to_dict()
                participants.append(participants_item)

        claimed_at: str | Unset = UNSET
        if not isinstance(self.claimed_at, Unset):
            claimed_at = self.claimed_at.isoformat()

        process_instance_id = self.process_instance_id

        completed_at: str | Unset = UNSET
        if not isinstance(self.completed_at, Unset):
            completed_at = self.completed_at.isoformat()

        entity_instance_label = self.entity_instance_label

        due_date_time_stamp: str | Unset = UNSET
        if not isinstance(self.due_date_time_stamp, Unset):
            due_date_time_stamp = self.due_date_time_stamp.isoformat()

        entity_id = self.entity_id

        workflow_name = self.workflow_name

        workflow_description = self.workflow_description

        entity_instance_id = self.entity_instance_id

        version = self.version

        name = self.name

        assignee = self.assignee

        workflow_version = self.workflow_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if entity_label is not UNSET:
            field_dict["entityLabel"] = entity_label
        if participants_variable is not UNSET:
            field_dict["participantsVariable"] = participants_variable
        if workflow_definition_id is not UNSET:
            field_dict["workflowDefinitionId"] = workflow_definition_id
        if description is not UNSET:
            field_dict["description"] = description
        if workflow_label is not UNSET:
            field_dict["workflowLabel"] = workflow_label
        if workflow_description_resource is not UNSET:
            field_dict["workflowDescriptionResource"] = workflow_description_resource
        if duration is not UNSET:
            field_dict["duration"] = duration
        if workflow_label_resource is not UNSET:
            field_dict["workflowLabelResource"] = workflow_label_resource
        if entity_name is not UNSET:
            field_dict["entityName"] = entity_name
        if action is not UNSET:
            field_dict["action"] = action
        if links is not UNSET:
            field_dict["links"] = links
        if id is not UNSET:
            field_dict["id"] = id
        if started_at is not UNSET:
            field_dict["startedAt"] = started_at
        if definition_id is not UNSET:
            field_dict["definitionId"] = definition_id
        if participants is not UNSET:
            field_dict["participants"] = participants
        if claimed_at is not UNSET:
            field_dict["claimedAt"] = claimed_at
        if process_instance_id is not UNSET:
            field_dict["processInstanceId"] = process_instance_id
        if completed_at is not UNSET:
            field_dict["completedAt"] = completed_at
        if entity_instance_label is not UNSET:
            field_dict["entityInstanceLabel"] = entity_instance_label
        if due_date_time_stamp is not UNSET:
            field_dict["dueDateTimeStamp"] = due_date_time_stamp
        if entity_id is not UNSET:
            field_dict["entityId"] = entity_id
        if workflow_name is not UNSET:
            field_dict["workflowName"] = workflow_name
        if workflow_description is not UNSET:
            field_dict["workflowDescription"] = workflow_description
        if entity_instance_id is not UNSET:
            field_dict["entityInstanceId"] = entity_instance_id
        if version is not UNSET:
            field_dict["version"] = version
        if name is not UNSET:
            field_dict["name"] = name
        if assignee is not UNSET:
            field_dict["assignee"] = assignee
        if workflow_version is not UNSET:
            field_dict["workflowVersion"] = workflow_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415
        from ..models.participant_rep import ParticipantRep  # noqa: PLC0415
        from ..models.variable_rep import VariableRep  # noqa: PLC0415

        d = dict(src_dict)
        entity_label = d.pop("entityLabel", UNSET)

        _participants_variable = d.pop("participantsVariable", UNSET)
        if _participants_variable is None:
            _participants_variable = null_as_unset(cls.__name__, "participantsVariable")
        participants_variable: VariableRep | Unset
        if isinstance(_participants_variable, Unset):
            participants_variable = UNSET
        else:
            participants_variable = VariableRep.from_dict(_participants_variable)

        workflow_definition_id = d.pop("workflowDefinitionId", UNSET)

        description = d.pop("description", UNSET)

        workflow_label = d.pop("workflowLabel", UNSET)

        workflow_description_resource = d.pop("workflowDescriptionResource", UNSET)

        duration = d.pop("duration", UNSET)

        workflow_label_resource = d.pop("workflowLabelResource", UNSET)

        entity_name = d.pop("entityName", UNSET)

        action = d.pop("action", UNSET)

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

        _started_at = d.pop("startedAt", UNSET)
        if _started_at is None:
            _started_at = null_as_unset(cls.__name__, "startedAt")
        started_at: datetime.datetime | Unset
        if isinstance(_started_at, Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)

        definition_id = d.pop("definitionId", UNSET)

        _participants = d.pop("participants", UNSET)
        if _participants is None:
            _participants = null_as_unset(cls.__name__, "participants")
        participants: list[ParticipantRep] | Unset = UNSET
        if _participants is not UNSET:
            participants = []
            for participants_item_data in _participants:
                participants_item = ParticipantRep.from_dict(participants_item_data)

                participants.append(participants_item)

        _claimed_at = d.pop("claimedAt", UNSET)
        if _claimed_at is None:
            _claimed_at = null_as_unset(cls.__name__, "claimedAt")
        claimed_at: datetime.datetime | Unset
        if isinstance(_claimed_at, Unset):
            claimed_at = UNSET
        else:
            claimed_at = datetime.datetime.fromisoformat(_claimed_at)

        process_instance_id = d.pop("processInstanceId", UNSET)

        _completed_at = d.pop("completedAt", UNSET)
        if _completed_at is None:
            _completed_at = null_as_unset(cls.__name__, "completedAt")
        completed_at: datetime.datetime | Unset
        if isinstance(_completed_at, Unset):
            completed_at = UNSET
        else:
            completed_at = datetime.datetime.fromisoformat(_completed_at)

        entity_instance_label = d.pop("entityInstanceLabel", UNSET)

        _due_date_time_stamp = d.pop("dueDateTimeStamp", UNSET)
        if _due_date_time_stamp is None:
            _due_date_time_stamp = null_as_unset(cls.__name__, "dueDateTimeStamp")
        due_date_time_stamp: datetime.datetime | Unset
        if isinstance(_due_date_time_stamp, Unset):
            due_date_time_stamp = UNSET
        else:
            due_date_time_stamp = datetime.datetime.fromisoformat(_due_date_time_stamp)

        entity_id = d.pop("entityId", UNSET)

        workflow_name = d.pop("workflowName", UNSET)

        workflow_description = d.pop("workflowDescription", UNSET)

        entity_instance_id = d.pop("entityInstanceId", UNSET)

        version = d.pop("version", UNSET)

        name = d.pop("name", UNSET)

        assignee = d.pop("assignee", UNSET)

        workflow_version = d.pop("workflowVersion", UNSET)

        historical_workflow_task_rep = cls(
            entity_label=entity_label,
            participants_variable=participants_variable,
            workflow_definition_id=workflow_definition_id,
            description=description,
            workflow_label=workflow_label,
            workflow_description_resource=workflow_description_resource,
            duration=duration,
            workflow_label_resource=workflow_label_resource,
            entity_name=entity_name,
            action=action,
            links=links,
            id=id,
            started_at=started_at,
            definition_id=definition_id,
            participants=participants,
            claimed_at=claimed_at,
            process_instance_id=process_instance_id,
            completed_at=completed_at,
            entity_instance_label=entity_instance_label,
            due_date_time_stamp=due_date_time_stamp,
            entity_id=entity_id,
            workflow_name=workflow_name,
            workflow_description=workflow_description,
            entity_instance_id=entity_instance_id,
            version=version,
            name=name,
            assignee=assignee,
            workflow_version=workflow_version,
        )

        historical_workflow_task_rep.additional_properties = d
        return historical_workflow_task_rep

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

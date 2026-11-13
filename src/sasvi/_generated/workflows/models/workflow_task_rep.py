# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.workflow_task_rep_boundary_event_type import (
    WorkflowTaskRepBoundaryEventType,
    check_workflow_task_rep_boundary_event_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.action_rep import ActionRep
    from ..models.link import Link
    from ..models.participant_rep import ParticipantRep
    from ..models.variable_rep import VariableRep


T = TypeVar("T", bound="WorkflowTaskRep")


@_attrs_define
class WorkflowTaskRep:
    """A representation of a workflow task.

    Attributes:
        entity_label (str | Unset): The label of the entity.
        participants_variable (VariableRep | Unset): A representation of a workflow variable.
        workflow_definition_id (str | Unset): The ID of the workflow definition.
        description (str | Unset): The description of the task.
        workflow_label (str | Unset): The label of the workflow.
        saved_assignee_on_complete_variable (VariableRep | Unset): A representation of a workflow variable.
        workflow_description_resource (str | Unset): The resource key for the workflow description.
        workflow_label_resource (str | Unset): The resource key for the workflow label.
        created_at (datetime.datetime | Unset): The task creation time.
        boundary_event_type (WorkflowTaskRepBoundaryEventType | Unset): The type of boundary timer event (duration or
            date).
        is_process_instance_suspended (bool | Unset): A flag designating whether the process associated with the task is
            suspended.
        is_boundary_event_interrupting (bool | Unset): A flag designating whether the boundary timer event cancels this
            task when triggered.
        boundary_event_due_date_time_stamp (int | Unset): The time for the boundary event.
        entity_name (str | Unset): The name of the entity.
        links (list[Link] | Unset): The links that apply to this resource
        id (str | Unset): The ID of the task.
        tag (VariableRep | Unset): A representation of a workflow variable.
        definition_id (str | Unset): The ID of the workflow definition this task is running against.
        participants (list[ParticipantRep] | Unset): A list of user and group participants who can work this task.
        claimed_at (datetime.datetime | Unset): The date claimed.
        owner (str | Unset): The owner of the task.
        process_instance_id (str | Unset): The ID of the workflow process this task is running under.
        entity_instance_label (str | Unset): The label of the entity instance this workflow process is running against.
        due_date_time_stamp (int | Unset): The due date.
        entity_id (int | Unset): The ID of the entity.
        workflow_name (str | Unset): The name of the workflow.
        workflow_description (str | Unset): The description of the workflow.
        entity_instance_id (str | Unset): The ID of the entity instance this workflow process is running against.
        version (int | Unset): This media type's schema version number. This representation is version 1.
        is_claimed_by_current_user (bool | Unset): The flag designating whether the task is claimed by the user issuing
            the request.
        auto_assignee_variable (VariableRep | Unset): A representation of a workflow variable.
        name (str | Unset): The name of the task.
        assignee (str | Unset): The user name of the user assigned to this task.
        workflow_version (int | Unset): The version of the workflow definition.
        actions (list[ActionRep] | Unset): A list of actions for this task.
    """

    entity_label: str | Unset = UNSET
    participants_variable: VariableRep | Unset = UNSET
    workflow_definition_id: str | Unset = UNSET
    description: str | Unset = UNSET
    workflow_label: str | Unset = UNSET
    saved_assignee_on_complete_variable: VariableRep | Unset = UNSET
    workflow_description_resource: str | Unset = UNSET
    workflow_label_resource: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    boundary_event_type: WorkflowTaskRepBoundaryEventType | Unset = UNSET
    is_process_instance_suspended: bool | Unset = UNSET
    is_boundary_event_interrupting: bool | Unset = UNSET
    boundary_event_due_date_time_stamp: int | Unset = UNSET
    entity_name: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    id: str | Unset = UNSET
    tag: VariableRep | Unset = UNSET
    definition_id: str | Unset = UNSET
    participants: list[ParticipantRep] | Unset = UNSET
    claimed_at: datetime.datetime | Unset = UNSET
    owner: str | Unset = UNSET
    process_instance_id: str | Unset = UNSET
    entity_instance_label: str | Unset = UNSET
    due_date_time_stamp: int | Unset = UNSET
    entity_id: int | Unset = UNSET
    workflow_name: str | Unset = UNSET
    workflow_description: str | Unset = UNSET
    entity_instance_id: str | Unset = UNSET
    version: int | Unset = UNSET
    is_claimed_by_current_user: bool | Unset = UNSET
    auto_assignee_variable: VariableRep | Unset = UNSET
    name: str | Unset = UNSET
    assignee: str | Unset = UNSET
    workflow_version: int | Unset = UNSET
    actions: list[ActionRep] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entity_label = self.entity_label

        participants_variable: dict[str, Any] | Unset = UNSET
        if not isinstance(self.participants_variable, Unset):
            participants_variable = self.participants_variable.to_dict()

        workflow_definition_id = self.workflow_definition_id

        description = self.description

        workflow_label = self.workflow_label

        saved_assignee_on_complete_variable: dict[str, Any] | Unset = UNSET
        if not isinstance(self.saved_assignee_on_complete_variable, Unset):
            saved_assignee_on_complete_variable = self.saved_assignee_on_complete_variable.to_dict()

        workflow_description_resource = self.workflow_description_resource

        workflow_label_resource = self.workflow_label_resource

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        boundary_event_type: str | Unset = UNSET
        if not isinstance(self.boundary_event_type, Unset):
            boundary_event_type = self.boundary_event_type

        is_process_instance_suspended = self.is_process_instance_suspended

        is_boundary_event_interrupting = self.is_boundary_event_interrupting

        boundary_event_due_date_time_stamp = self.boundary_event_due_date_time_stamp

        entity_name = self.entity_name

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        id = self.id

        tag: dict[str, Any] | Unset = UNSET
        if not isinstance(self.tag, Unset):
            tag = self.tag.to_dict()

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

        owner = self.owner

        process_instance_id = self.process_instance_id

        entity_instance_label = self.entity_instance_label

        due_date_time_stamp = self.due_date_time_stamp

        entity_id = self.entity_id

        workflow_name = self.workflow_name

        workflow_description = self.workflow_description

        entity_instance_id = self.entity_instance_id

        version = self.version

        is_claimed_by_current_user = self.is_claimed_by_current_user

        auto_assignee_variable: dict[str, Any] | Unset = UNSET
        if not isinstance(self.auto_assignee_variable, Unset):
            auto_assignee_variable = self.auto_assignee_variable.to_dict()

        name = self.name

        assignee = self.assignee

        workflow_version = self.workflow_version

        actions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.actions, Unset):
            actions = []
            for actions_item_data in self.actions:
                actions_item = actions_item_data.to_dict()
                actions.append(actions_item)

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
        if saved_assignee_on_complete_variable is not UNSET:
            field_dict["savedAssigneeOnCompleteVariable"] = saved_assignee_on_complete_variable
        if workflow_description_resource is not UNSET:
            field_dict["workflowDescriptionResource"] = workflow_description_resource
        if workflow_label_resource is not UNSET:
            field_dict["workflowLabelResource"] = workflow_label_resource
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if boundary_event_type is not UNSET:
            field_dict["boundaryEventType"] = boundary_event_type
        if is_process_instance_suspended is not UNSET:
            field_dict["isProcessInstanceSuspended"] = is_process_instance_suspended
        if is_boundary_event_interrupting is not UNSET:
            field_dict["isBoundaryEventInterrupting"] = is_boundary_event_interrupting
        if boundary_event_due_date_time_stamp is not UNSET:
            field_dict["boundaryEventDueDateTimeStamp"] = boundary_event_due_date_time_stamp
        if entity_name is not UNSET:
            field_dict["entityName"] = entity_name
        if links is not UNSET:
            field_dict["links"] = links
        if id is not UNSET:
            field_dict["id"] = id
        if tag is not UNSET:
            field_dict["tag"] = tag
        if definition_id is not UNSET:
            field_dict["definitionId"] = definition_id
        if participants is not UNSET:
            field_dict["participants"] = participants
        if claimed_at is not UNSET:
            field_dict["claimedAt"] = claimed_at
        if owner is not UNSET:
            field_dict["owner"] = owner
        if process_instance_id is not UNSET:
            field_dict["processInstanceId"] = process_instance_id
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
        if is_claimed_by_current_user is not UNSET:
            field_dict["isClaimedByCurrentUser"] = is_claimed_by_current_user
        if auto_assignee_variable is not UNSET:
            field_dict["autoAssigneeVariable"] = auto_assignee_variable
        if name is not UNSET:
            field_dict["name"] = name
        if assignee is not UNSET:
            field_dict["assignee"] = assignee
        if workflow_version is not UNSET:
            field_dict["workflowVersion"] = workflow_version
        if actions is not UNSET:
            field_dict["actions"] = actions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.action_rep import ActionRep  # noqa: PLC0415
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

        _saved_assignee_on_complete_variable = d.pop("savedAssigneeOnCompleteVariable", UNSET)
        if _saved_assignee_on_complete_variable is None:
            _saved_assignee_on_complete_variable = null_as_unset(cls.__name__, "savedAssigneeOnCompleteVariable")
        saved_assignee_on_complete_variable: VariableRep | Unset
        if isinstance(_saved_assignee_on_complete_variable, Unset):
            saved_assignee_on_complete_variable = UNSET
        else:
            saved_assignee_on_complete_variable = VariableRep.from_dict(
                _saved_assignee_on_complete_variable
            )

        workflow_description_resource = d.pop("workflowDescriptionResource", UNSET)

        workflow_label_resource = d.pop("workflowLabelResource", UNSET)

        _created_at = d.pop("createdAt", UNSET)
        if _created_at is None:
            _created_at = null_as_unset(cls.__name__, "createdAt")
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _boundary_event_type = d.pop("boundaryEventType", UNSET)
        if _boundary_event_type is None:
            _boundary_event_type = null_as_unset(cls.__name__, "boundaryEventType")
        boundary_event_type: WorkflowTaskRepBoundaryEventType | Unset
        if isinstance(_boundary_event_type, Unset):
            boundary_event_type = UNSET
        else:
            boundary_event_type = check_workflow_task_rep_boundary_event_type(_boundary_event_type)

        is_process_instance_suspended = d.pop("isProcessInstanceSuspended", UNSET)

        is_boundary_event_interrupting = d.pop("isBoundaryEventInterrupting", UNSET)

        boundary_event_due_date_time_stamp = d.pop("boundaryEventDueDateTimeStamp", UNSET)

        entity_name = d.pop("entityName", UNSET)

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

        _tag = d.pop("tag", UNSET)
        if _tag is None:
            _tag = null_as_unset(cls.__name__, "tag")
        tag: VariableRep | Unset
        if isinstance(_tag, Unset):
            tag = UNSET
        else:
            tag = VariableRep.from_dict(_tag)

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

        owner = d.pop("owner", UNSET)

        process_instance_id = d.pop("processInstanceId", UNSET)

        entity_instance_label = d.pop("entityInstanceLabel", UNSET)

        due_date_time_stamp = d.pop("dueDateTimeStamp", UNSET)

        entity_id = d.pop("entityId", UNSET)

        workflow_name = d.pop("workflowName", UNSET)

        workflow_description = d.pop("workflowDescription", UNSET)

        entity_instance_id = d.pop("entityInstanceId", UNSET)

        version = d.pop("version", UNSET)

        is_claimed_by_current_user = d.pop("isClaimedByCurrentUser", UNSET)

        _auto_assignee_variable = d.pop("autoAssigneeVariable", UNSET)
        if _auto_assignee_variable is None:
            _auto_assignee_variable = null_as_unset(cls.__name__, "autoAssigneeVariable")
        auto_assignee_variable: VariableRep | Unset
        if isinstance(_auto_assignee_variable, Unset):
            auto_assignee_variable = UNSET
        else:
            auto_assignee_variable = VariableRep.from_dict(_auto_assignee_variable)

        name = d.pop("name", UNSET)

        assignee = d.pop("assignee", UNSET)

        workflow_version = d.pop("workflowVersion", UNSET)

        _actions = d.pop("actions", UNSET)
        if _actions is None:
            _actions = null_as_unset(cls.__name__, "actions")
        actions: list[ActionRep] | Unset = UNSET
        if _actions is not UNSET:
            actions = []
            for actions_item_data in _actions:
                actions_item = ActionRep.from_dict(actions_item_data)

                actions.append(actions_item)

        workflow_task_rep = cls(
            entity_label=entity_label,
            participants_variable=participants_variable,
            workflow_definition_id=workflow_definition_id,
            description=description,
            workflow_label=workflow_label,
            saved_assignee_on_complete_variable=saved_assignee_on_complete_variable,
            workflow_description_resource=workflow_description_resource,
            workflow_label_resource=workflow_label_resource,
            created_at=created_at,
            boundary_event_type=boundary_event_type,
            is_process_instance_suspended=is_process_instance_suspended,
            is_boundary_event_interrupting=is_boundary_event_interrupting,
            boundary_event_due_date_time_stamp=boundary_event_due_date_time_stamp,
            entity_name=entity_name,
            links=links,
            id=id,
            tag=tag,
            definition_id=definition_id,
            participants=participants,
            claimed_at=claimed_at,
            owner=owner,
            process_instance_id=process_instance_id,
            entity_instance_label=entity_instance_label,
            due_date_time_stamp=due_date_time_stamp,
            entity_id=entity_id,
            workflow_name=workflow_name,
            workflow_description=workflow_description,
            entity_instance_id=entity_instance_id,
            version=version,
            is_claimed_by_current_user=is_claimed_by_current_user,
            auto_assignee_variable=auto_assignee_variable,
            name=name,
            assignee=assignee,
            workflow_version=workflow_version,
            actions=actions,
        )

        workflow_task_rep.additional_properties = d
        return workflow_task_rep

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

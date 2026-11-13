# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.link import Link
    from ..models.variable_rep import VariableRep
    from ..models.workflow_instance_context_rep import WorkflowInstanceContextRep
    from ..models.workflow_rep_resource_strings import WorkflowRepResourceStrings


T = TypeVar("T", bound="WorkflowRep")


@_attrs_define
class WorkflowRep:
    """A representation of a workflow definition view.

    Attributes:
        entity_label (str | Unset): The label of the entity.
        xml_model (str | Unset): The Business Process Model and Notation (BPMN) XML model representation of the
            workflow.
        entity_instances (list[WorkflowInstanceContextRep] | Unset): The list of entities running with this template.
        last_updated_at (datetime.datetime | Unset): The timestamp for the last updated time.
        description (str | Unset): The description of the workflow.
        use_for_auto_start (bool | Unset): A flag indicating that this workflow should be used on entity creation.
        enabled (bool | Unset): A flag indicating that this workflow can be run.
        description_resource (str | Unset): The resource key for the workflow.
        created_at (datetime.datetime | Unset): The timestamp for the creation time.
        entity_name (str | Unset): The name of the entity.
        links (list[Link] | Unset): The links that apply to this resource.
        id (str | Unset): The ID of the workflow.
        entity_defined_process_variables (list[str] | Unset): The workflow variables derived from the entity.
        user_defined_process_variables (list[VariableRep] | Unset): The workflow variables defined by users.
        label_resource (str | Unset): The resource key for the workflow label.
        entity_id (int | Unset): The ID of the entity.
        label (str | Unset): The label of the workflow.
        version (int | Unset): This media type's schema version number. This representation is version 2.
        graphical_model (str | Unset): The GoJS model representation of the workflow.
        created_by (str | Unset): The string for the creator's user name.
        name (str | Unset): The name of the workflow.
        resource_strings (WorkflowRepResourceStrings | Unset): A collection of resource keys and strings for the
            translatable strings in the workflow.
        workflow_version (int | Unset): The version of the workflow.
        start_on_new_entity_instance (bool | Unset): A flag for starting on entity creation.
        last_updated_by (str | Unset): The string for the user name of the last person to update this definition.
    """

    entity_label: str | Unset = UNSET
    xml_model: str | Unset = UNSET
    entity_instances: list[WorkflowInstanceContextRep] | Unset = UNSET
    last_updated_at: datetime.datetime | Unset = UNSET
    description: str | Unset = UNSET
    use_for_auto_start: bool | Unset = UNSET
    enabled: bool | Unset = UNSET
    description_resource: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    entity_name: str | Unset = UNSET
    links: list[Link] | Unset = UNSET
    id: str | Unset = UNSET
    entity_defined_process_variables: list[str] | Unset = UNSET
    user_defined_process_variables: list[VariableRep] | Unset = UNSET
    label_resource: str | Unset = UNSET
    entity_id: int | Unset = UNSET
    label: str | Unset = UNSET
    version: int | Unset = UNSET
    graphical_model: str | Unset = UNSET
    created_by: str | Unset = UNSET
    name: str | Unset = UNSET
    resource_strings: WorkflowRepResourceStrings | Unset = UNSET
    workflow_version: int | Unset = UNSET
    start_on_new_entity_instance: bool | Unset = UNSET
    last_updated_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entity_label = self.entity_label

        xml_model = self.xml_model

        entity_instances: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.entity_instances, Unset):
            entity_instances = []
            for entity_instances_item_data in self.entity_instances:
                entity_instances_item = entity_instances_item_data.to_dict()
                entity_instances.append(entity_instances_item)

        last_updated_at: str | Unset = UNSET
        if not isinstance(self.last_updated_at, Unset):
            last_updated_at = self.last_updated_at.isoformat()

        description = self.description

        use_for_auto_start = self.use_for_auto_start

        enabled = self.enabled

        description_resource = self.description_resource

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        entity_name = self.entity_name

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        id = self.id

        entity_defined_process_variables: list[str] | Unset = UNSET
        if not isinstance(self.entity_defined_process_variables, Unset):
            entity_defined_process_variables = self.entity_defined_process_variables

        user_defined_process_variables: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.user_defined_process_variables, Unset):
            user_defined_process_variables = []
            for user_defined_process_variables_item_data in self.user_defined_process_variables:
                user_defined_process_variables_item = (
                    user_defined_process_variables_item_data.to_dict()
                )
                user_defined_process_variables.append(user_defined_process_variables_item)

        label_resource = self.label_resource

        entity_id = self.entity_id

        label = self.label

        version = self.version

        graphical_model = self.graphical_model

        created_by = self.created_by

        name = self.name

        resource_strings: dict[str, Any] | Unset = UNSET
        if not isinstance(self.resource_strings, Unset):
            resource_strings = self.resource_strings.to_dict()

        workflow_version = self.workflow_version

        start_on_new_entity_instance = self.start_on_new_entity_instance

        last_updated_by = self.last_updated_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if entity_label is not UNSET:
            field_dict["entityLabel"] = entity_label
        if xml_model is not UNSET:
            field_dict["xmlModel"] = xml_model
        if entity_instances is not UNSET:
            field_dict["entityInstances"] = entity_instances
        if last_updated_at is not UNSET:
            field_dict["lastUpdatedAt"] = last_updated_at
        if description is not UNSET:
            field_dict["description"] = description
        if use_for_auto_start is not UNSET:
            field_dict["useForAutoStart"] = use_for_auto_start
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if description_resource is not UNSET:
            field_dict["descriptionResource"] = description_resource
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if entity_name is not UNSET:
            field_dict["entityName"] = entity_name
        if links is not UNSET:
            field_dict["links"] = links
        if id is not UNSET:
            field_dict["id"] = id
        if entity_defined_process_variables is not UNSET:
            field_dict["entityDefinedProcessVariables"] = entity_defined_process_variables
        if user_defined_process_variables is not UNSET:
            field_dict["userDefinedProcessVariables"] = user_defined_process_variables
        if label_resource is not UNSET:
            field_dict["labelResource"] = label_resource
        if entity_id is not UNSET:
            field_dict["entityId"] = entity_id
        if label is not UNSET:
            field_dict["label"] = label
        if version is not UNSET:
            field_dict["version"] = version
        if graphical_model is not UNSET:
            field_dict["graphicalModel"] = graphical_model
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if name is not UNSET:
            field_dict["name"] = name
        if resource_strings is not UNSET:
            field_dict["resourceStrings"] = resource_strings
        if workflow_version is not UNSET:
            field_dict["workflowVersion"] = workflow_version
        if start_on_new_entity_instance is not UNSET:
            field_dict["startOnNewEntityInstance"] = start_on_new_entity_instance
        if last_updated_by is not UNSET:
            field_dict["lastUpdatedBy"] = last_updated_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415
        from ..models.variable_rep import VariableRep  # noqa: PLC0415
        from ..models.workflow_instance_context_rep import (
            WorkflowInstanceContextRep,  # noqa: PLC0415
        )
        from ..models.workflow_rep_resource_strings import (
            WorkflowRepResourceStrings,  # noqa: PLC0415
        )

        d = dict(src_dict)
        entity_label = d.pop("entityLabel", UNSET)

        xml_model = d.pop("xmlModel", UNSET)

        _entity_instances = d.pop("entityInstances", UNSET)
        if _entity_instances is None:
            _entity_instances = null_as_unset(cls.__name__, "entityInstances")
        entity_instances: list[WorkflowInstanceContextRep] | Unset = UNSET
        if _entity_instances is not UNSET:
            entity_instances = []
            for entity_instances_item_data in _entity_instances:
                entity_instances_item = WorkflowInstanceContextRep.from_dict(
                    entity_instances_item_data
                )

                entity_instances.append(entity_instances_item)

        _last_updated_at = d.pop("lastUpdatedAt", UNSET)
        if _last_updated_at is None:
            _last_updated_at = null_as_unset(cls.__name__, "lastUpdatedAt")
        last_updated_at: datetime.datetime | Unset
        if isinstance(_last_updated_at, Unset):
            last_updated_at = UNSET
        else:
            last_updated_at = datetime.datetime.fromisoformat(_last_updated_at)

        description = d.pop("description", UNSET)

        use_for_auto_start = d.pop("useForAutoStart", UNSET)

        enabled = d.pop("enabled", UNSET)

        description_resource = d.pop("descriptionResource", UNSET)

        _created_at = d.pop("createdAt", UNSET)
        if _created_at is None:
            _created_at = null_as_unset(cls.__name__, "createdAt")
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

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

        entity_defined_process_variables = cast(
            list[str], d.pop("entityDefinedProcessVariables", UNSET)
        )

        _user_defined_process_variables = d.pop("userDefinedProcessVariables", UNSET)
        if _user_defined_process_variables is None:
            _user_defined_process_variables = null_as_unset(cls.__name__, "userDefinedProcessVariables")
        user_defined_process_variables: list[VariableRep] | Unset = UNSET
        if _user_defined_process_variables is not UNSET:
            user_defined_process_variables = []
            for user_defined_process_variables_item_data in _user_defined_process_variables:
                user_defined_process_variables_item = VariableRep.from_dict(
                    user_defined_process_variables_item_data
                )

                user_defined_process_variables.append(user_defined_process_variables_item)

        label_resource = d.pop("labelResource", UNSET)

        entity_id = d.pop("entityId", UNSET)

        label = d.pop("label", UNSET)

        version = d.pop("version", UNSET)

        graphical_model = d.pop("graphicalModel", UNSET)

        created_by = d.pop("createdBy", UNSET)

        name = d.pop("name", UNSET)

        _resource_strings = d.pop("resourceStrings", UNSET)
        if _resource_strings is None:
            _resource_strings = null_as_unset(cls.__name__, "resourceStrings")
        resource_strings: WorkflowRepResourceStrings | Unset
        if isinstance(_resource_strings, Unset):
            resource_strings = UNSET
        else:
            resource_strings = WorkflowRepResourceStrings.from_dict(_resource_strings)

        workflow_version = d.pop("workflowVersion", UNSET)

        start_on_new_entity_instance = d.pop("startOnNewEntityInstance", UNSET)

        last_updated_by = d.pop("lastUpdatedBy", UNSET)

        workflow_rep = cls(
            entity_label=entity_label,
            xml_model=xml_model,
            entity_instances=entity_instances,
            last_updated_at=last_updated_at,
            description=description,
            use_for_auto_start=use_for_auto_start,
            enabled=enabled,
            description_resource=description_resource,
            created_at=created_at,
            entity_name=entity_name,
            links=links,
            id=id,
            entity_defined_process_variables=entity_defined_process_variables,
            user_defined_process_variables=user_defined_process_variables,
            label_resource=label_resource,
            entity_id=entity_id,
            label=label,
            version=version,
            graphical_model=graphical_model,
            created_by=created_by,
            name=name,
            resource_strings=resource_strings,
            workflow_version=workflow_version,
            start_on_new_entity_instance=start_on_new_entity_instance,
            last_updated_by=last_updated_by,
        )

        workflow_rep.additional_properties = d
        return workflow_rep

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

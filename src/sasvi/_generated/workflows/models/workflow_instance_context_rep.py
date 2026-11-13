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
    from ..models.workflow_instance_context_rep_variables import WorkflowInstanceContextRepVariables


T = TypeVar("T", bound="WorkflowInstanceContextRep")


@_attrs_define
class WorkflowInstanceContextRep:
    """A representation of a workflow instance's context.

    Attributes:
        variables (WorkflowInstanceContextRepVariables | Unset): A map of the workflow variables for this instance.
        entity_instance_id (str | Unset): The ID of the entity instance.
    """

    variables: WorkflowInstanceContextRepVariables | Unset = UNSET
    entity_instance_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        variables: dict[str, Any] | Unset = UNSET
        if not isinstance(self.variables, Unset):
            variables = self.variables.to_dict()

        entity_instance_id = self.entity_instance_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if variables is not UNSET:
            field_dict["variables"] = variables
        if entity_instance_id is not UNSET:
            field_dict["entityInstanceId"] = entity_instance_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.workflow_instance_context_rep_variables import (
            WorkflowInstanceContextRepVariables,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _variables = d.pop("variables", UNSET)
        if _variables is None:
            _variables = null_as_unset(cls.__name__, "variables")
        variables: WorkflowInstanceContextRepVariables | Unset
        if isinstance(_variables, Unset):
            variables = UNSET
        else:
            variables = WorkflowInstanceContextRepVariables.from_dict(_variables)

        entity_instance_id = d.pop("entityInstanceId", UNSET)

        workflow_instance_context_rep = cls(
            variables=variables,
            entity_instance_id=entity_instance_id,
        )

        workflow_instance_context_rep.additional_properties = d
        return workflow_instance_context_rep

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.variable_rep_type import VariableRepType, check_variable_rep_type
from ..models.variable_rep_user_selection_strategy import (
    VariableRepUserSelectionStrategy,
    check_variable_rep_user_selection_strategy,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="VariableRep")


@_attrs_define
class VariableRep:
    """A representation of a workflow variable.

    Attributes:
        entity_instance_id_variable_name (str | Unset): The name of the process variable that contains the entity
            instance ID of the entity field variable reference where the value can be obtained.
        value_variable_id (str | Unset): The ID of the process variable or entity field variable reference where the
            value can be obtained.
        default_value (str | Unset): The default value of the variable.
        is_entity (bool | Unset): A flag for distinguishing entities.
        user_selection_strategy (VariableRepUserSelectionStrategy | Unset): The object containing user or group settings
            (used only for variables of USER_GROUP data type). The representation of the user or group data include:
            USERS,GROUPS, or USERS_AND_GROUPS
        label (str | Unset): The label of the variable.
        type_ (VariableRepType | Unset): The data type of the variable.
        default_value_resource (str | Unset): The resource key of the default value.
        allow_multiple_selections (bool | Unset): A flag for allowing multiple selections (used only for variables of
            USER_GROUP data type) A flag for allowing multiple users or groups.
        verify_value_is_set (bool | Unset): A flag for the additional confirmation window.
        entity_name (str | Unset): The entity name for the entity field variable reference where the value can be
            obtained.
        name (str | Unset): The name of the variable.
        value_variable_name (str | Unset): The name of the process variable or entity field variable reference where the
            value can be obtained.
        value_resource (str | Unset): The resource key of the current value.
        id (str | Unset): The ID of the variable.
        set_to_null (bool | Unset): A flag to indicate to set the variable to null value.
        value (str | Unset): The current value of the variable.
    """

    entity_instance_id_variable_name: str | Unset = UNSET
    value_variable_id: str | Unset = UNSET
    default_value: str | Unset = UNSET
    is_entity: bool | Unset = UNSET
    user_selection_strategy: VariableRepUserSelectionStrategy | Unset = UNSET
    label: str | Unset = UNSET
    type_: VariableRepType | Unset = UNSET
    default_value_resource: str | Unset = UNSET
    allow_multiple_selections: bool | Unset = UNSET
    verify_value_is_set: bool | Unset = UNSET
    entity_name: str | Unset = UNSET
    name: str | Unset = UNSET
    value_variable_name: str | Unset = UNSET
    value_resource: str | Unset = UNSET
    id: str | Unset = UNSET
    set_to_null: bool | Unset = UNSET
    value: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entity_instance_id_variable_name = self.entity_instance_id_variable_name

        value_variable_id = self.value_variable_id

        default_value = self.default_value

        is_entity = self.is_entity

        user_selection_strategy: str | Unset = UNSET
        if not isinstance(self.user_selection_strategy, Unset):
            user_selection_strategy = self.user_selection_strategy

        label = self.label

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        default_value_resource = self.default_value_resource

        allow_multiple_selections = self.allow_multiple_selections

        verify_value_is_set = self.verify_value_is_set

        entity_name = self.entity_name

        name = self.name

        value_variable_name = self.value_variable_name

        value_resource = self.value_resource

        id = self.id

        set_to_null = self.set_to_null

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if entity_instance_id_variable_name is not UNSET:
            field_dict["entityInstanceIdVariableName"] = entity_instance_id_variable_name
        if value_variable_id is not UNSET:
            field_dict["valueVariableId"] = value_variable_id
        if default_value is not UNSET:
            field_dict["defaultValue"] = default_value
        if is_entity is not UNSET:
            field_dict["isEntity"] = is_entity
        if user_selection_strategy is not UNSET:
            field_dict["userSelectionStrategy"] = user_selection_strategy
        if label is not UNSET:
            field_dict["label"] = label
        if type_ is not UNSET:
            field_dict["type"] = type_
        if default_value_resource is not UNSET:
            field_dict["defaultValueResource"] = default_value_resource
        if allow_multiple_selections is not UNSET:
            field_dict["allowMultipleSelections"] = allow_multiple_selections
        if verify_value_is_set is not UNSET:
            field_dict["verifyValueIsSet"] = verify_value_is_set
        if entity_name is not UNSET:
            field_dict["entityName"] = entity_name
        if name is not UNSET:
            field_dict["name"] = name
        if value_variable_name is not UNSET:
            field_dict["valueVariableName"] = value_variable_name
        if value_resource is not UNSET:
            field_dict["valueResource"] = value_resource
        if id is not UNSET:
            field_dict["id"] = id
        if set_to_null is not UNSET:
            field_dict["setToNull"] = set_to_null
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        entity_instance_id_variable_name = d.pop("entityInstanceIdVariableName", UNSET)

        value_variable_id = d.pop("valueVariableId", UNSET)

        default_value = d.pop("defaultValue", UNSET)

        is_entity = d.pop("isEntity", UNSET)

        _user_selection_strategy = d.pop("userSelectionStrategy", UNSET)
        if _user_selection_strategy is None:
            _user_selection_strategy = null_as_unset(cls.__name__, "userSelectionStrategy")
        user_selection_strategy: VariableRepUserSelectionStrategy | Unset
        if isinstance(_user_selection_strategy, Unset):
            user_selection_strategy = UNSET
        else:
            user_selection_strategy = check_variable_rep_user_selection_strategy(
                _user_selection_strategy
            )

        label = d.pop("label", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VariableRepType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_variable_rep_type(_type_)

        default_value_resource = d.pop("defaultValueResource", UNSET)

        allow_multiple_selections = d.pop("allowMultipleSelections", UNSET)

        verify_value_is_set = d.pop("verifyValueIsSet", UNSET)

        entity_name = d.pop("entityName", UNSET)

        name = d.pop("name", UNSET)

        value_variable_name = d.pop("valueVariableName", UNSET)

        value_resource = d.pop("valueResource", UNSET)

        id = d.pop("id", UNSET)

        set_to_null = d.pop("setToNull", UNSET)

        value = d.pop("value", UNSET)

        variable_rep = cls(
            entity_instance_id_variable_name=entity_instance_id_variable_name,
            value_variable_id=value_variable_id,
            default_value=default_value,
            is_entity=is_entity,
            user_selection_strategy=user_selection_strategy,
            label=label,
            type_=type_,
            default_value_resource=default_value_resource,
            allow_multiple_selections=allow_multiple_selections,
            verify_value_is_set=verify_value_is_set,
            entity_name=entity_name,
            name=name,
            value_variable_name=value_variable_name,
            value_resource=value_resource,
            id=id,
            set_to_null=set_to_null,
            value=value,
        )

        variable_rep.additional_properties = d
        return variable_rep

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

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
    from ..models.page_prompt_rep import PagePromptRep
    from ..models.variable_rep import VariableRep


T = TypeVar("T", bound="ActionRep")


@_attrs_define
class ActionRep:
    """The action for a task in the workflow.

    Attributes:
        entity_field_variables (list[VariableRep] | Unset): Entity fields to be updated upon completion of this action.
        name (str | Unset): The name of the action.
        disabled (bool | Unset): The disable action is disabled for user {NEW PROPERTY}.
        id (str | Unset): The ID of the action.
        process_variables (list[VariableRep] | Unset): The workflow process variables to be updated upon completion of
            this action.
        page_prompt (PagePromptRep | Unset): The page template used when completing workflow tasks.
        tag (VariableRep | Unset): A representation of a workflow variable.
    """

    entity_field_variables: list[VariableRep] | Unset = UNSET
    name: str | Unset = UNSET
    disabled: bool | Unset = UNSET
    id: str | Unset = UNSET
    process_variables: list[VariableRep] | Unset = UNSET
    page_prompt: PagePromptRep | Unset = UNSET
    tag: VariableRep | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entity_field_variables: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.entity_field_variables, Unset):
            entity_field_variables = []
            for entity_field_variables_item_data in self.entity_field_variables:
                entity_field_variables_item = entity_field_variables_item_data.to_dict()
                entity_field_variables.append(entity_field_variables_item)

        name = self.name

        disabled = self.disabled

        id = self.id

        process_variables: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.process_variables, Unset):
            process_variables = []
            for process_variables_item_data in self.process_variables:
                process_variables_item = process_variables_item_data.to_dict()
                process_variables.append(process_variables_item)

        page_prompt: dict[str, Any] | Unset = UNSET
        if not isinstance(self.page_prompt, Unset):
            page_prompt = self.page_prompt.to_dict()

        tag: dict[str, Any] | Unset = UNSET
        if not isinstance(self.tag, Unset):
            tag = self.tag.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if entity_field_variables is not UNSET:
            field_dict["entityFieldVariables"] = entity_field_variables
        if name is not UNSET:
            field_dict["name"] = name
        if disabled is not UNSET:
            field_dict["disabled"] = disabled
        if id is not UNSET:
            field_dict["id"] = id
        if process_variables is not UNSET:
            field_dict["processVariables"] = process_variables
        if page_prompt is not UNSET:
            field_dict["pagePrompt"] = page_prompt
        if tag is not UNSET:
            field_dict["tag"] = tag

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.page_prompt_rep import PagePromptRep  # noqa: PLC0415
        from ..models.variable_rep import VariableRep  # noqa: PLC0415

        d = dict(src_dict)
        _entity_field_variables = d.pop("entityFieldVariables", UNSET)
        if _entity_field_variables is None:
            _entity_field_variables = null_as_unset(cls.__name__, "entityFieldVariables")
        entity_field_variables: list[VariableRep] | Unset = UNSET
        if _entity_field_variables is not UNSET:
            entity_field_variables = []
            for entity_field_variables_item_data in _entity_field_variables:
                entity_field_variables_item = VariableRep.from_dict(
                    entity_field_variables_item_data
                )

                entity_field_variables.append(entity_field_variables_item)

        name = d.pop("name", UNSET)

        disabled = d.pop("disabled", UNSET)

        id = d.pop("id", UNSET)

        _process_variables = d.pop("processVariables", UNSET)
        if _process_variables is None:
            _process_variables = null_as_unset(cls.__name__, "processVariables")
        process_variables: list[VariableRep] | Unset = UNSET
        if _process_variables is not UNSET:
            process_variables = []
            for process_variables_item_data in _process_variables:
                process_variables_item = VariableRep.from_dict(process_variables_item_data)

                process_variables.append(process_variables_item)

        _page_prompt = d.pop("pagePrompt", UNSET)
        if _page_prompt is None:
            _page_prompt = null_as_unset(cls.__name__, "pagePrompt")
        page_prompt: PagePromptRep | Unset
        if isinstance(_page_prompt, Unset):
            page_prompt = UNSET
        else:
            page_prompt = PagePromptRep.from_dict(_page_prompt)

        _tag = d.pop("tag", UNSET)
        if _tag is None:
            _tag = null_as_unset(cls.__name__, "tag")
        tag: VariableRep | Unset
        if isinstance(_tag, Unset):
            tag = UNSET
        else:
            tag = VariableRep.from_dict(_tag)

        action_rep = cls(
            entity_field_variables=entity_field_variables,
            name=name,
            disabled=disabled,
            id=id,
            process_variables=process_variables,
            page_prompt=page_prompt,
            tag=tag,
        )

        action_rep.additional_properties = d
        return action_rep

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

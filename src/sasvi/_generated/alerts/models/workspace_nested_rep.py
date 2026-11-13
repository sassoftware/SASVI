# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.workspace_nested_rep_visualization_type import (
    WorkspaceNestedRepVisualizationType,
    check_workspace_nested_rep_visualization_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.entity_handle import EntityHandle


T = TypeVar("T", bound="WorkspaceNestedRep")


@_attrs_define
class WorkspaceNestedRep:
    """A workspace representation in the nested format.

    Attributes:
        version (int | Unset):
        workspace_name (str | Unset):
        visualization_type (WorkspaceNestedRepVisualizationType | Unset):
        members (list[EntityHandle] | Unset):
    """

    version: int | Unset = UNSET
    workspace_name: str | Unset = UNSET
    visualization_type: WorkspaceNestedRepVisualizationType | Unset = UNSET
    members: list[EntityHandle] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        workspace_name = self.workspace_name

        visualization_type: str | Unset = UNSET
        if not isinstance(self.visualization_type, Unset):
            visualization_type = self.visualization_type

        members: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.members, Unset):
            members = []
            for members_item_data in self.members:
                members_item = members_item_data.to_dict()
                members.append(members_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if workspace_name is not UNSET:
            field_dict["workspaceName"] = workspace_name
        if visualization_type is not UNSET:
            field_dict["visualizationType"] = visualization_type
        if members is not UNSET:
            field_dict["members"] = members

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.entity_handle import EntityHandle  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        workspace_name = d.pop("workspaceName", UNSET)

        _visualization_type = d.pop("visualizationType", UNSET)
        if _visualization_type is None:
            _visualization_type = null_as_unset(cls.__name__, "visualizationType")
        visualization_type: WorkspaceNestedRepVisualizationType | Unset
        if isinstance(_visualization_type, Unset):
            visualization_type = UNSET
        else:
            visualization_type = check_workspace_nested_rep_visualization_type(_visualization_type)

        _members = d.pop("members", UNSET)
        if _members is None:
            _members = null_as_unset(cls.__name__, "members")
        members: list[EntityHandle] | Unset = UNSET
        if _members is not UNSET:
            members = []
            for members_item_data in _members:
                members_item = EntityHandle.from_dict(members_item_data)

                members.append(members_item)

        workspace_nested_rep = cls(
            version=version,
            workspace_name=workspace_name,
            visualization_type=visualization_type,
            members=members,
        )

        workspace_nested_rep.additional_properties = d
        return workspace_nested_rep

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

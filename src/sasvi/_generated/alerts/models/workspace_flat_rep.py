# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="WorkspaceFlatRep")


@_attrs_define
class WorkspaceFlatRep:
    """A workspace representation in the flat format.

    Attributes:
        alerting_event_id (str | Unset):
        workspace_id (str | Unset):
        workspace_name (str | Unset):
        visualization_type (str | Unset):
    """

    alerting_event_id: str | Unset = UNSET
    workspace_id: str | Unset = UNSET
    workspace_name: str | Unset = UNSET
    visualization_type: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alerting_event_id = self.alerting_event_id

        workspace_id = self.workspace_id

        workspace_name = self.workspace_name

        visualization_type = self.visualization_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if alerting_event_id is not UNSET:
            field_dict["alertingEventId"] = alerting_event_id
        if workspace_id is not UNSET:
            field_dict["workspaceId"] = workspace_id
        if workspace_name is not UNSET:
            field_dict["workspaceName"] = workspace_name
        if visualization_type is not UNSET:
            field_dict["visualizationType"] = visualization_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        alerting_event_id = d.pop("alertingEventId", UNSET)

        workspace_id = d.pop("workspaceId", UNSET)

        workspace_name = d.pop("workspaceName", UNSET)

        visualization_type = d.pop("visualizationType", UNSET)

        workspace_flat_rep = cls(
            alerting_event_id=alerting_event_id,
            workspace_id=workspace_id,
            workspace_name=workspace_name,
            visualization_type=visualization_type,
        )

        workspace_flat_rep.additional_properties = d
        return workspace_flat_rep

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

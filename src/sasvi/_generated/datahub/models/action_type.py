# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ActionType")


@_attrs_define
class ActionType:
    """Represents a type of action that the client can filter on.

    Attributes:
        action_type (str | Unset): A unique string that represents an action.
            For example: <ul>
              <li>DOCUMENT_EDIT</li>
              <li>COMMENT_CREATE</li>
              <li>FILE_UPLOAD</li>
            </ul>
            When requesting filtered action history, the client passes this string in the filter parameter.
        localized_message (str | Unset): A localized message that represents this filter option. This could be displayed
            in a drop-down filter selection menu.
    """

    action_type: str | Unset = UNSET
    localized_message: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action_type = self.action_type

        localized_message = self.localized_message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if action_type is not UNSET:
            field_dict["actionType"] = action_type
        if localized_message is not UNSET:
            field_dict["localizedMessage"] = localized_message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action_type = d.pop("actionType", UNSET)

        localized_message = d.pop("localizedMessage", UNSET)

        action_type = cls(
            action_type=action_type,
            localized_message=localized_message,
        )

        action_type.additional_properties = d
        return action_type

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

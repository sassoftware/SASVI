# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.action_request_action_type import (
    ActionRequestActionType,
    check_action_request_action_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="ActionRequest")


@_attrs_define
class ActionRequest:
    """An action request representation.

    Attributes:
        version (int | Unset):
        alert_id (str | Unset):
        action_type (ActionRequestActionType | Unset):
        user (str | Unset):
    """

    version: int | Unset = UNSET
    alert_id: str | Unset = UNSET
    action_type: ActionRequestActionType | Unset = UNSET
    user: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        alert_id = self.alert_id

        action_type: str | Unset = UNSET
        if not isinstance(self.action_type, Unset):
            action_type = self.action_type

        user = self.user

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if action_type is not UNSET:
            field_dict["actionType"] = action_type
        if user is not UNSET:
            field_dict["user"] = user

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        alert_id = d.pop("alertId", UNSET)

        _action_type = d.pop("actionType", UNSET)
        if _action_type is None:
            _action_type = null_as_unset(cls.__name__, "actionType")
        action_type: ActionRequestActionType | Unset
        if isinstance(_action_type, Unset):
            action_type = UNSET
        else:
            action_type = check_action_request_action_type(_action_type)

        user = d.pop("user", UNSET)

        action_request = cls(
            version=version,
            alert_id=alert_id,
            action_type=action_type,
            user=user,
        )

        action_request.additional_properties = d
        return action_request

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

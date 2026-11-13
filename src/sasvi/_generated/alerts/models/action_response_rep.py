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
    from ..models.alert_rep import AlertRep


T = TypeVar("T", bound="ActionResponseRep")


@_attrs_define
class ActionResponseRep:
    """An action response representation.

    Attributes:
        alert (AlertRep | Unset): A full alert representation.
        alert_id (str | Unset):
        message (str | Unset):
        success (bool | Unset):
        alert_changed (bool | Unset):
    """

    alert: AlertRep | Unset = UNSET
    alert_id: str | Unset = UNSET
    message: str | Unset = UNSET
    success: bool | Unset = UNSET
    alert_changed: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alert: dict[str, Any] | Unset = UNSET
        if not isinstance(self.alert, Unset):
            alert = self.alert.to_dict()

        alert_id = self.alert_id

        message = self.message

        success = self.success

        alert_changed = self.alert_changed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if alert is not UNSET:
            field_dict["alert"] = alert
        if alert_id is not UNSET:
            field_dict["alertId"] = alert_id
        if message is not UNSET:
            field_dict["message"] = message
        if success is not UNSET:
            field_dict["success"] = success
        if alert_changed is not UNSET:
            field_dict["alertChanged"] = alert_changed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.alert_rep import AlertRep  # noqa: PLC0415

        d = dict(src_dict)
        _alert = d.pop("alert", UNSET)
        if _alert is None:
            _alert = null_as_unset(cls.__name__, "alert")
        alert: AlertRep | Unset
        if isinstance(_alert, Unset):
            alert = UNSET
        else:
            alert = AlertRep.from_dict(_alert)

        alert_id = d.pop("alertId", UNSET)

        message = d.pop("message", UNSET)

        success = d.pop("success", UNSET)

        alert_changed = d.pop("alertChanged", UNSET)

        action_response_rep = cls(
            alert=alert,
            alert_id=alert_id,
            message=message,
            success=success,
            alert_changed=alert_changed,
        )

        action_response_rep.additional_properties = d
        return action_response_rep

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ActionRequestRep")


@_attrs_define
class ActionRequestRep:
    """An action request representation.

    Attributes:
        version (int | Unset):
        alert_ids (list[str] | Unset):
        user_id (str | Unset):
    """

    version: int | Unset = UNSET
    alert_ids: list[str] | Unset = UNSET
    user_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        alert_ids: list[str] | Unset = UNSET
        if not isinstance(self.alert_ids, Unset):
            alert_ids = self.alert_ids

        user_id = self.user_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if alert_ids is not UNSET:
            field_dict["alertIds"] = alert_ids
        if user_id is not UNSET:
            field_dict["userId"] = user_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version", UNSET)

        alert_ids = cast(list[str], d.pop("alertIds", UNSET))

        user_id = d.pop("userId", UNSET)

        action_request_rep = cls(
            version=version,
            alert_ids=alert_ids,
            user_id=user_id,
        )

        action_request_rep.additional_properties = d
        return action_request_rep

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

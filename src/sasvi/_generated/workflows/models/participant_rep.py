# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.participant_rep_type import ParticipantRepType, check_participant_rep_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="ParticipantRep")


@_attrs_define
class ParticipantRep:
    """A participant assigned to a workflow task

    Attributes:
        name (str | Unset): The name of the participant.
        id (str | Unset): The ID of the participant.
        type_ (ParticipantRepType | Unset): The type (user or group) of the participant.
    """

    name: str | Unset = UNSET
    id: str | Unset = UNSET
    type_: ParticipantRepType | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        id = self.id

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if id is not UNSET:
            field_dict["id"] = id
        if type_ is not UNSET:
            field_dict["type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        id = d.pop("id", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: ParticipantRepType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_participant_rep_type(_type_)

        participant_rep = cls(
            name=name,
            id=id,
            type_=type_,
        )

        participant_rep.additional_properties = d
        return participant_rep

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

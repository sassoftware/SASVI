# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ScenarioFiredEventFieldDescriptionRep")


@_attrs_define
class ScenarioFiredEventFieldDescriptionRep:
    """A scenario fired event field description representation.

    Attributes:
        field_name (str | Unset):
        label_text (str | Unset):
        header_text (str | Unset):
        data_type (str | Unset):
    """

    field_name: str | Unset = UNSET
    label_text: str | Unset = UNSET
    header_text: str | Unset = UNSET
    data_type: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field_name = self.field_name

        label_text = self.label_text

        header_text = self.header_text

        data_type = self.data_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if field_name is not UNSET:
            field_dict["fieldName"] = field_name
        if label_text is not UNSET:
            field_dict["labelText"] = label_text
        if header_text is not UNSET:
            field_dict["headerText"] = header_text
        if data_type is not UNSET:
            field_dict["dataType"] = data_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field_name = d.pop("fieldName", UNSET)

        label_text = d.pop("labelText", UNSET)

        header_text = d.pop("headerText", UNSET)

        data_type = d.pop("dataType", UNSET)

        scenario_fired_event_field_description_rep = cls(
            field_name=field_name,
            label_text=label_text,
            header_text=header_text,
            data_type=data_type,
        )

        scenario_fired_event_field_description_rep.additional_properties = d
        return scenario_fired_event_field_description_rep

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

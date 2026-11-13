# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ConditionEvaluationRequest")


@_attrs_define
class ConditionEvaluationRequest:
    """A request to evaluate a condition against a specific object.

    Attributes:
        condition_id (str): The ID of the condition to evaluate. This condition must be applicable to the entity type
            of the object that this request specifies.
        object_type_name (str): The entity type of the object that this request specifies.
        object_id (str): The ID of the object that this request specifies.
    """

    condition_id: str
    object_type_name: str
    object_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        condition_id = self.condition_id

        object_type_name = self.object_type_name

        object_id = self.object_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "conditionId": condition_id,
            "objectTypeName": object_type_name,
            "objectId": object_id,
        })

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        condition_id = d.pop("conditionId")

        object_type_name = d.pop("objectTypeName")

        object_id = d.pop("objectId")

        condition_evaluation_request = cls(
            condition_id=condition_id,
            object_type_name=object_type_name,
            object_id=object_id,
        )

        condition_evaluation_request.additional_properties = d
        return condition_evaluation_request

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

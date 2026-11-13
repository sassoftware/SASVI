# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.condition_evaluation_response import ConditionEvaluationResponse


T = TypeVar("T", bound="BulkConditionEvaluationResponse")


@_attrs_define
class BulkConditionEvaluationResponse:
    """The results from processing a bulk condition evaluation request. Individual requests succeed and fail independently,
    and successes are reported alongside failures in the responses.

        Attributes:
            responses (list[ConditionEvaluationResponse]): The results of processing the condition evaluation requests.
    """

    responses: list[ConditionEvaluationResponse]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        responses = []
        for responses_item_data in self.responses:
            responses_item = responses_item_data.to_dict()
            responses.append(responses_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "responses": responses,
        })

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.condition_evaluation_response import (
            ConditionEvaluationResponse,  # noqa: PLC0415
        )

        d = dict(src_dict)
        responses = []
        _responses = d.pop("responses") or []
        for responses_item_data in _responses:
            responses_item = ConditionEvaluationResponse.from_dict(responses_item_data)

            responses.append(responses_item)

        bulk_condition_evaluation_response = cls(
            responses=responses,
        )

        bulk_condition_evaluation_response.additional_properties = d
        return bulk_condition_evaluation_response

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

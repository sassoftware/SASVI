# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.condition_evaluation_request import ConditionEvaluationRequest


T = TypeVar("T", bound="ConditionEvaluationResponse")


@_attrs_define
class ConditionEvaluationResponse:
    """The response that is generated when a condition is evaluated against an object.

    Attributes:
        requested (ConditionEvaluationRequest): A request to evaluate a condition against a specific object.
        result (bool | Unset): The result of a successfully completed evaluation. This property is omitted if the
            evaluation fails.
        error_code (str | Unset): An error code that explains why the evaluation failed. This property is omitted if the
            evaluation succeeds.
        error_message (str | Unset): An error message that explains why the evaluation failed. This property is omitted
            if the evaluation succeeds.
    """

    requested: ConditionEvaluationRequest
    result: bool | Unset = UNSET
    error_code: str | Unset = UNSET
    error_message: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        requested = self.requested.to_dict()

        result = self.result

        error_code = self.error_code

        error_message = self.error_message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "requested": requested,
        })
        if result is not UNSET:
            field_dict["result"] = result
        if error_code is not UNSET:
            field_dict["errorCode"] = error_code
        if error_message is not UNSET:
            field_dict["errorMessage"] = error_message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.condition_evaluation_request import (
            ConditionEvaluationRequest,  # noqa: PLC0415
        )

        d = dict(src_dict)
        requested = ConditionEvaluationRequest.from_dict(d.pop("requested"))

        result = d.pop("result", UNSET)

        error_code = d.pop("errorCode", UNSET)

        error_message = d.pop("errorMessage", UNSET)

        condition_evaluation_response = cls(
            requested=requested,
            result=result,
            error_code=error_code,
            error_message=error_message,
        )

        condition_evaluation_response.additional_properties = d
        return condition_evaluation_response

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

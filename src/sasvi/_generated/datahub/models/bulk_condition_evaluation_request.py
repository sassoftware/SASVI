# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.condition_evaluation_request import ConditionEvaluationRequest


T = TypeVar("T", bound="BulkConditionEvaluationRequest")


@_attrs_define
class BulkConditionEvaluationRequest:
    """A request to process multiple condition evaluation requests at the same time.

    Attributes:
        requests (list[ConditionEvaluationRequest]): A set of condition evaluation requests to be processed.
    """

    requests: list[ConditionEvaluationRequest]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        requests = []
        for requests_item_data in self.requests:
            requests_item = requests_item_data.to_dict()
            requests.append(requests_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "requests": requests,
        })

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.condition_evaluation_request import (
            ConditionEvaluationRequest,  # noqa: PLC0415
        )

        d = dict(src_dict)
        requests = []
        _requests = d.pop("requests") or []
        for requests_item_data in _requests:
            requests_item = ConditionEvaluationRequest.from_dict(requests_item_data)

            requests.append(requests_item)

        bulk_condition_evaluation_request = cls(
            requests=requests,
        )

        bulk_condition_evaluation_request.additional_properties = d
        return bulk_condition_evaluation_request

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

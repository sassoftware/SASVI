# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.solution_publish_result_item_type import (
    SolutionPublishResultItemType,
    check_solution_publish_result_item_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.solution_publish_result_error import SolutionPublishResultError


T = TypeVar("T", bound="SolutionPublishResultItem")


@_attrs_define
class SolutionPublishResultItem:
    """The results of a publish operation for a specific item type. This includes counts of how many items were published
    and a summary of any that failed.

        Attributes:
            type_ (SolutionPublishResultItemType | Unset): The internal name for the item type that was published.
            label (str | Unset): The localized name of the item.
            successful (int | Unset): The number of items that were successfully published.
            failed (int | Unset): The number of items that could not be published.
            errors (list[SolutionPublishResultError] | Unset):
    """

    type_: SolutionPublishResultItemType | Unset = UNSET
    label: str | Unset = UNSET
    successful: int | Unset = UNSET
    failed: int | Unset = UNSET
    errors: list[SolutionPublishResultError] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        label = self.label

        successful = self.successful

        failed = self.failed

        errors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = []
            for errors_item_data in self.errors:
                errors_item = errors_item_data.to_dict()
                errors.append(errors_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if label is not UNSET:
            field_dict["label"] = label
        if successful is not UNSET:
            field_dict["successful"] = successful
        if failed is not UNSET:
            field_dict["failed"] = failed
        if errors is not UNSET:
            field_dict["errors"] = errors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.solution_publish_result_error import (
            SolutionPublishResultError,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: SolutionPublishResultItemType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_solution_publish_result_item_type(_type_)

        label = d.pop("label", UNSET)

        successful = d.pop("successful", UNSET)

        failed = d.pop("failed", UNSET)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[SolutionPublishResultError] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = SolutionPublishResultError.from_dict(errors_item_data)

                errors.append(errors_item)

        solution_publish_result_item = cls(
            type_=type_,
            label=label,
            successful=successful,
            failed=failed,
            errors=errors,
        )

        solution_publish_result_item.additional_properties = d
        return solution_publish_result_item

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

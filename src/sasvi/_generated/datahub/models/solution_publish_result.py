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
    from ..models.solution_publish_result_item import SolutionPublishResultItem


T = TypeVar("T", bound="SolutionPublishResult")


@_attrs_define
class SolutionPublishResult:
    """The results of a publish operation. This includes counts of how many items were published and a summary of any that
    failed.

        Attributes:
            solution_name (str | Unset): The name of the solution.
            solution_label (str | Unset): The localized name of the solution.
            successful (int | Unset): The number of items that were successfully published.
            failed (int | Unset): The number of items that could not be published.
            results (list[SolutionPublishResultItem] | Unset):
    """

    solution_name: str | Unset = UNSET
    solution_label: str | Unset = UNSET
    successful: int | Unset = UNSET
    failed: int | Unset = UNSET
    results: list[SolutionPublishResultItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        solution_name = self.solution_name

        solution_label = self.solution_label

        successful = self.successful

        failed = self.failed

        results: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.results, Unset):
            results = []
            for results_item_data in self.results:
                results_item = results_item_data.to_dict()
                results.append(results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if solution_name is not UNSET:
            field_dict["solutionName"] = solution_name
        if solution_label is not UNSET:
            field_dict["solutionLabel"] = solution_label
        if successful is not UNSET:
            field_dict["successful"] = successful
        if failed is not UNSET:
            field_dict["failed"] = failed
        if results is not UNSET:
            field_dict["results"] = results

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.solution_publish_result_item import SolutionPublishResultItem  # noqa: PLC0415

        d = dict(src_dict)
        solution_name = d.pop("solutionName", UNSET)

        solution_label = d.pop("solutionLabel", UNSET)

        successful = d.pop("successful", UNSET)

        failed = d.pop("failed", UNSET)

        _results = d.pop("results", UNSET)
        if _results is None:
            _results = null_as_unset(cls.__name__, "results")
        results: list[SolutionPublishResultItem] | Unset = UNSET
        if _results is not UNSET:
            results = []
            for results_item_data in _results:
                results_item = SolutionPublishResultItem.from_dict(results_item_data)

                results.append(results_item)

        solution_publish_result = cls(
            solution_name=solution_name,
            solution_label=solution_label,
            successful=successful,
            failed=failed,
            results=results,
        )

        solution_publish_result.additional_properties = d
        return solution_publish_result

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

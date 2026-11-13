# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="VisualizationResponseTypeTimebarBucket")


@_attrs_define
class VisualizationResponseTypeTimebarBucket:
    """An interval within the context of the Time Bar visualization.

    Attributes:
        start (datetime.datetime | Unset): The ISO formatted string for the date time value.
        hit_count (int | Unset): The number of objects with events within this interval.
    """

    start: datetime.datetime | Unset = UNSET
    hit_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        start: str | Unset = UNSET
        if not isinstance(self.start, Unset):
            start = self.start.isoformat()

        hit_count = self.hit_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if start is not UNSET:
            field_dict["start"] = start
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _start = d.pop("start", UNSET)
        if _start is None:
            _start = null_as_unset(cls.__name__, "start")
        start: datetime.datetime | Unset
        if isinstance(_start, Unset):
            start = UNSET
        else:
            start = datetime.datetime.fromisoformat(_start)

        hit_count = d.pop("hitCount", UNSET)

        visualization_response_type_timebar_bucket = cls(
            start=start,
            hit_count=hit_count,
        )

        visualization_response_type_timebar_bucket.additional_properties = d
        return visualization_response_type_timebar_bucket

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

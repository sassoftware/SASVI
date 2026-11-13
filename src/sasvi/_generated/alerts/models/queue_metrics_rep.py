# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="QueueMetricsRep")


@_attrs_define
class QueueMetricsRep:
    """Today's alert counts and ages for one queue of a strategy.

    Attributes:
        id (str | Unset):
        name (str | Unset):
        active_alerts (int | Unset):
        num_serviceable (int | Unset):
        high_count (int | Unset):
        med_count (int | Unset):
        low_count (int | Unset):
        none_count (int | Unset):
        unscored_count (int | Unset):
        median_score (float | None | Unset):
        median_age (float | None | Unset):
        oldest (float | None | Unset):
    """

    id: str | Unset = UNSET
    name: str | Unset = UNSET
    active_alerts: int | Unset = UNSET
    num_serviceable: int | Unset = UNSET
    high_count: int | Unset = UNSET
    med_count: int | Unset = UNSET
    low_count: int | Unset = UNSET
    none_count: int | Unset = UNSET
    unscored_count: int | Unset = UNSET
    median_score: float | None | Unset = UNSET
    median_age: float | None | Unset = UNSET
    oldest: float | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        active_alerts = self.active_alerts

        num_serviceable = self.num_serviceable

        high_count = self.high_count

        med_count = self.med_count

        low_count = self.low_count

        none_count = self.none_count

        unscored_count = self.unscored_count

        median_score: float | None | Unset
        if isinstance(self.median_score, Unset):
            median_score = UNSET
        else:
            median_score = self.median_score

        median_age: float | None | Unset
        if isinstance(self.median_age, Unset):
            median_age = UNSET
        else:
            median_age = self.median_age

        oldest: float | None | Unset
        if isinstance(self.oldest, Unset):
            oldest = UNSET
        else:
            oldest = self.oldest

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if name is not UNSET:
            field_dict["name"] = name
        if active_alerts is not UNSET:
            field_dict["active_alerts"] = active_alerts
        if num_serviceable is not UNSET:
            field_dict["num_serviceable"] = num_serviceable
        if high_count is not UNSET:
            field_dict["high_count"] = high_count
        if med_count is not UNSET:
            field_dict["med_count"] = med_count
        if low_count is not UNSET:
            field_dict["low_count"] = low_count
        if none_count is not UNSET:
            field_dict["none_count"] = none_count
        if unscored_count is not UNSET:
            field_dict["unscored_count"] = unscored_count
        if median_score is not UNSET:
            field_dict["median_score"] = median_score
        if median_age is not UNSET:
            field_dict["median_age"] = median_age
        if oldest is not UNSET:
            field_dict["oldest"] = oldest

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id", UNSET)

        name = d.pop("name", UNSET)

        active_alerts = d.pop("active_alerts", UNSET)

        num_serviceable = d.pop("num_serviceable", UNSET)

        high_count = d.pop("high_count", UNSET)

        med_count = d.pop("med_count", UNSET)

        low_count = d.pop("low_count", UNSET)

        none_count = d.pop("none_count", UNSET)

        unscored_count = d.pop("unscored_count", UNSET)

        def _parse_median_score(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        median_score = _parse_median_score(d.pop("median_score", UNSET))

        def _parse_median_age(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        median_age = _parse_median_age(d.pop("median_age", UNSET))

        def _parse_oldest(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        oldest = _parse_oldest(d.pop("oldest", UNSET))

        queue_metrics_rep = cls(
            id=id,
            name=name,
            active_alerts=active_alerts,
            num_serviceable=num_serviceable,
            high_count=high_count,
            med_count=med_count,
            low_count=low_count,
            none_count=none_count,
            unscored_count=unscored_count,
            median_score=median_score,
            median_age=median_age,
            oldest=oldest,
        )

        queue_metrics_rep.additional_properties = d
        return queue_metrics_rep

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.analytics_exploration_level_category import (
    AnalyticsExplorationLevelCategory,
    check_analytics_exploration_level_category,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="AnalyticsExplorationLevel")


@_attrs_define
class AnalyticsExplorationLevel:
    """The exploration level within the text analytics results.

    Attributes:
        category (AnalyticsExplorationLevelCategory | Unset): The selected category of analytics result. This member is
            mandatory when a value is provided for phrase.
        phrase (str | Unset): The selected term, phrase, topic, or entity. This member is mandatory when a value is
            provided for nextLevel.
        next_level (AnalyticsExplorationLevel | Unset): The exploration level within the text analytics results.
    """

    category: AnalyticsExplorationLevelCategory | Unset = UNSET
    phrase: str | Unset = UNSET
    next_level: AnalyticsExplorationLevel | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category: str | Unset = UNSET
        if not isinstance(self.category, Unset):
            category = self.category

        phrase = self.phrase

        next_level: dict[str, Any] | Unset = UNSET
        if not isinstance(self.next_level, Unset):
            next_level = self.next_level.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if category is not UNSET:
            field_dict["category"] = category
        if phrase is not UNSET:
            field_dict["phrase"] = phrase
        if next_level is not UNSET:
            field_dict["nextLevel"] = next_level

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _category = d.pop("category", UNSET)
        if _category is None:
            _category = null_as_unset(cls.__name__, "category")
        category: AnalyticsExplorationLevelCategory | Unset
        if isinstance(_category, Unset):
            category = UNSET
        else:
            category = check_analytics_exploration_level_category(_category)

        phrase = d.pop("phrase", UNSET)

        _next_level = d.pop("nextLevel", UNSET)
        if _next_level is None:
            _next_level = null_as_unset(cls.__name__, "nextLevel")
        next_level: AnalyticsExplorationLevel | Unset
        if isinstance(_next_level, Unset):
            next_level = UNSET
        else:
            next_level = AnalyticsExplorationLevel.from_dict(_next_level)

        analytics_exploration_level = cls(
            category=category,
            phrase=phrase,
            next_level=next_level,
        )

        analytics_exploration_level.additional_properties = d
        return analytics_exploration_level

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

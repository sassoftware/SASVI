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
    from ..models.analytics_exploration_level import AnalyticsExplorationLevel


T = TypeVar("T", bound="AnalyticsExplore")


@_attrs_define
class AnalyticsExplore:
    """The request to /analytics/{jobId}/results and /analytics/{jobId}/categories to retrieve the text analytics results
    and categories of result, respectively at a given exploration level.

        Attributes:
            version (int | Unset): The representation version (1).
            level (AnalyticsExplorationLevel | Unset): The exploration level within the text analytics results.
    """

    version: int | Unset = UNSET
    level: AnalyticsExplorationLevel | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        level: dict[str, Any] | Unset = UNSET
        if not isinstance(self.level, Unset):
            level = self.level.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if level is not UNSET:
            field_dict["level"] = level

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_exploration_level import AnalyticsExplorationLevel  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        _level = d.pop("level", UNSET)
        if _level is None:
            _level = null_as_unset(cls.__name__, "level")
        level: AnalyticsExplorationLevel | Unset
        if isinstance(_level, Unset):
            level = UNSET
        else:
            level = AnalyticsExplorationLevel.from_dict(_level)

        analytics_explore = cls(
            version=version,
            level=level,
        )

        analytics_explore.additional_properties = d
        return analytics_explore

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

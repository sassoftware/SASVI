# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.analytics_sankey_diagram_request_from_category import (
    AnalyticsSankeyDiagramRequestFromCategory,
    check_analytics_sankey_diagram_request_from_category,
)
from ..models.analytics_sankey_diagram_request_to_category import (
    AnalyticsSankeyDiagramRequestToCategory,
    check_analytics_sankey_diagram_request_to_category,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.analytics_exploration_level import AnalyticsExplorationLevel


T = TypeVar("T", bound="AnalyticsSankeyDiagramRequest")


@_attrs_define
class AnalyticsSankeyDiagramRequest:
    """The request to /analytics/{jobId}/sankeyDiagrams to generate a Sankey diagram from the text analytics results at the
    specified exploration level.

        Attributes:
            version (int | Unset): The representation version (1).
            level (AnalyticsExplorationLevel | Unset): The exploration level within the text analytics results.
            from_category (AnalyticsSankeyDiagramRequestFromCategory | Unset): The category of results to use for the `from`
                nodes.
            to_category (AnalyticsSankeyDiagramRequestToCategory | Unset): The category of results to use for the `to`
                nodes.
            from_and_to (bool | Unset): Whether to base the diagram on the values extracted from the `from` and `to` fields
                instead of using the `from` and `to` categories specified above.
            max_links (int | Unset): The maximum number of links to return. Accepts values in the range 1 to 100. The
                default value is 20.
    """

    version: int | Unset = UNSET
    level: AnalyticsExplorationLevel | Unset = UNSET
    from_category: AnalyticsSankeyDiagramRequestFromCategory | Unset = UNSET
    to_category: AnalyticsSankeyDiagramRequestToCategory | Unset = UNSET
    from_and_to: bool | Unset = UNSET
    max_links: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        level: dict[str, Any] | Unset = UNSET
        if not isinstance(self.level, Unset):
            level = self.level.to_dict()

        from_category: str | Unset = UNSET
        if not isinstance(self.from_category, Unset):
            from_category = self.from_category

        to_category: str | Unset = UNSET
        if not isinstance(self.to_category, Unset):
            to_category = self.to_category

        from_and_to = self.from_and_to

        max_links = self.max_links

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if level is not UNSET:
            field_dict["level"] = level
        if from_category is not UNSET:
            field_dict["fromCategory"] = from_category
        if to_category is not UNSET:
            field_dict["toCategory"] = to_category
        if from_and_to is not UNSET:
            field_dict["fromAndTo"] = from_and_to
        if max_links is not UNSET:
            field_dict["maxLinks"] = max_links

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

        _from_category = d.pop("fromCategory", UNSET)
        if _from_category is None:
            _from_category = null_as_unset(cls.__name__, "fromCategory")
        from_category: AnalyticsSankeyDiagramRequestFromCategory | Unset
        if isinstance(_from_category, Unset):
            from_category = UNSET
        else:
            from_category = check_analytics_sankey_diagram_request_from_category(_from_category)

        _to_category = d.pop("toCategory", UNSET)
        if _to_category is None:
            _to_category = null_as_unset(cls.__name__, "toCategory")
        to_category: AnalyticsSankeyDiagramRequestToCategory | Unset
        if isinstance(_to_category, Unset):
            to_category = UNSET
        else:
            to_category = check_analytics_sankey_diagram_request_to_category(_to_category)

        from_and_to = d.pop("fromAndTo", UNSET)

        max_links = d.pop("maxLinks", UNSET)

        analytics_sankey_diagram_request = cls(
            version=version,
            level=level,
            from_category=from_category,
            to_category=to_category,
            from_and_to=from_and_to,
            max_links=max_links,
        )

        analytics_sankey_diagram_request.additional_properties = d
        return analytics_sankey_diagram_request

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

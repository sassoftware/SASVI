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
    from ..models.analytics_result import AnalyticsResult
    from ..models.link import Link


T = TypeVar("T", bound="AnalyticsResults")


@_attrs_define
class AnalyticsResults:
    """The response from /analytics/{jobId}/results containing the text analytics results that are available at a given
    exploration level

        Attributes:
            version (int | Unset): The representation version (2).
            identifier (str | Unset): The identifier for the analytics job from the request.
            level (AnalyticsExplorationLevel | Unset): The exploration level within the text analytics results.
            results (list[AnalyticsResult] | Unset): The results at this exploration level.
            links (list[Link] | Unset): Zero or more links to related resources or operations. See the link relations table
                for a description of the link types.
    """

    version: int | Unset = UNSET
    identifier: str | Unset = UNSET
    level: AnalyticsExplorationLevel | Unset = UNSET
    results: list[AnalyticsResult] | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        identifier = self.identifier

        level: dict[str, Any] | Unset = UNSET
        if not isinstance(self.level, Unset):
            level = self.level.to_dict()

        results: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.results, Unset):
            results = []
            for results_item_data in self.results:
                results_item = results_item_data.to_dict()
                results.append(results_item)

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if identifier is not UNSET:
            field_dict["identifier"] = identifier
        if level is not UNSET:
            field_dict["level"] = level
        if results is not UNSET:
            field_dict["results"] = results
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_exploration_level import AnalyticsExplorationLevel  # noqa: PLC0415
        from ..models.analytics_result import AnalyticsResult  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        identifier = d.pop("identifier", UNSET)

        _level = d.pop("level", UNSET)
        if _level is None:
            _level = null_as_unset(cls.__name__, "level")
        level: AnalyticsExplorationLevel | Unset
        if isinstance(_level, Unset):
            level = UNSET
        else:
            level = AnalyticsExplorationLevel.from_dict(_level)

        _results = d.pop("results", UNSET)
        if _results is None:
            _results = null_as_unset(cls.__name__, "results")
        results: list[AnalyticsResult] | Unset = UNSET
        if _results is not UNSET:
            results = []
            for results_item_data in _results:
                results_item = AnalyticsResult.from_dict(results_item_data)

                results.append(results_item)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        analytics_results = cls(
            version=version,
            identifier=identifier,
            level=level,
            results=results,
            links=links,
        )

        analytics_results.additional_properties = d
        return analytics_results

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

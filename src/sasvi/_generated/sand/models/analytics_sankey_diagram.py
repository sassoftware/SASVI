# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.analytics_sankey_diagram_from_category import (
    AnalyticsSankeyDiagramFromCategory,
    check_analytics_sankey_diagram_from_category,
)
from ..models.analytics_sankey_diagram_to_category import (
    AnalyticsSankeyDiagramToCategory,
    check_analytics_sankey_diagram_to_category,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.analytics_exploration_level import AnalyticsExplorationLevel
    from ..models.analytics_sankey_link import AnalyticsSankeyLink
    from ..models.analytics_sankey_node import AnalyticsSankeyNode
    from ..models.link import Link


T = TypeVar("T", bound="AnalyticsSankeyDiagram")


@_attrs_define
class AnalyticsSankeyDiagram:
    """The response from /analytics/{jobId}/sankeyDiagrams containing a Sankey diagram generated from the text analytics
    results at the specified exploration level.

        Attributes:
            version (int | Unset): The representation version (2).
            identifier (str | Unset): The identifier for the analytics job from the request.
            level (AnalyticsExplorationLevel | Unset): The exploration level within the text analytics results.
            from_category (AnalyticsSankeyDiagramFromCategory | Unset): The `from` results category from the request.
            to_category (AnalyticsSankeyDiagramToCategory | Unset): The `to` results category from the request.
            from_and_to (bool | Unset): Whether the diagram is based on the values extracted from the `from` and `to` fields
                instead of using the `from` and `to` categories specified above.
            max_links (int | Unset): The maximum number of links from the request.
            sankey_nodes (list[AnalyticsSankeyNode] | Unset): The collection of Sankey nodes.
            sankey_links (list[AnalyticsSankeyLink] | Unset): The collection of Sankey links.
            links (list[Link] | Unset): Zero or more links to related resources or operations. See the link relations table
                for a description of the link types.
    """

    version: int | Unset = UNSET
    identifier: str | Unset = UNSET
    level: AnalyticsExplorationLevel | Unset = UNSET
    from_category: AnalyticsSankeyDiagramFromCategory | Unset = UNSET
    to_category: AnalyticsSankeyDiagramToCategory | Unset = UNSET
    from_and_to: bool | Unset = UNSET
    max_links: int | Unset = UNSET
    sankey_nodes: list[AnalyticsSankeyNode] | Unset = UNSET
    sankey_links: list[AnalyticsSankeyLink] | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        identifier = self.identifier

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

        sankey_nodes: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sankey_nodes, Unset):
            sankey_nodes = []
            for sankey_nodes_item_data in self.sankey_nodes:
                sankey_nodes_item = sankey_nodes_item_data.to_dict()
                sankey_nodes.append(sankey_nodes_item)

        sankey_links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.sankey_links, Unset):
            sankey_links = []
            for sankey_links_item_data in self.sankey_links:
                sankey_links_item = sankey_links_item_data.to_dict()
                sankey_links.append(sankey_links_item)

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
        if from_category is not UNSET:
            field_dict["fromCategory"] = from_category
        if to_category is not UNSET:
            field_dict["toCategory"] = to_category
        if from_and_to is not UNSET:
            field_dict["fromAndTo"] = from_and_to
        if max_links is not UNSET:
            field_dict["maxLinks"] = max_links
        if sankey_nodes is not UNSET:
            field_dict["sankeyNodes"] = sankey_nodes
        if sankey_links is not UNSET:
            field_dict["sankeyLinks"] = sankey_links
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_exploration_level import AnalyticsExplorationLevel  # noqa: PLC0415
        from ..models.analytics_sankey_link import AnalyticsSankeyLink  # noqa: PLC0415
        from ..models.analytics_sankey_node import AnalyticsSankeyNode  # noqa: PLC0415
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

        _from_category = d.pop("fromCategory", UNSET)
        if _from_category is None:
            _from_category = null_as_unset(cls.__name__, "fromCategory")
        from_category: AnalyticsSankeyDiagramFromCategory | Unset
        if isinstance(_from_category, Unset):
            from_category = UNSET
        else:
            from_category = check_analytics_sankey_diagram_from_category(_from_category)

        _to_category = d.pop("toCategory", UNSET)
        if _to_category is None:
            _to_category = null_as_unset(cls.__name__, "toCategory")
        to_category: AnalyticsSankeyDiagramToCategory | Unset
        if isinstance(_to_category, Unset):
            to_category = UNSET
        else:
            to_category = check_analytics_sankey_diagram_to_category(_to_category)

        from_and_to = d.pop("fromAndTo", UNSET)

        max_links = d.pop("maxLinks", UNSET)

        _sankey_nodes = d.pop("sankeyNodes", UNSET)
        if _sankey_nodes is None:
            _sankey_nodes = null_as_unset(cls.__name__, "sankeyNodes")
        sankey_nodes: list[AnalyticsSankeyNode] | Unset = UNSET
        if _sankey_nodes is not UNSET:
            sankey_nodes = []
            for sankey_nodes_item_data in _sankey_nodes:
                sankey_nodes_item = AnalyticsSankeyNode.from_dict(sankey_nodes_item_data)

                sankey_nodes.append(sankey_nodes_item)

        _sankey_links = d.pop("sankeyLinks", UNSET)
        if _sankey_links is None:
            _sankey_links = null_as_unset(cls.__name__, "sankeyLinks")
        sankey_links: list[AnalyticsSankeyLink] | Unset = UNSET
        if _sankey_links is not UNSET:
            sankey_links = []
            for sankey_links_item_data in _sankey_links:
                sankey_links_item = AnalyticsSankeyLink.from_dict(sankey_links_item_data)

                sankey_links.append(sankey_links_item)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        analytics_sankey_diagram = cls(
            version=version,
            identifier=identifier,
            level=level,
            from_category=from_category,
            to_category=to_category,
            from_and_to=from_and_to,
            max_links=max_links,
            sankey_nodes=sankey_nodes,
            sankey_links=sankey_links,
            links=links,
        )

        analytics_sankey_diagram.additional_properties = d
        return analytics_sankey_diagram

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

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
    from ..models.type_configuration_event import TypeConfigurationEvent
    from ..models.type_configuration_facet import TypeConfigurationFacet
    from ..models.type_configuration_facet_date import TypeConfigurationFacetDate
    from ..models.type_configuration_facet_numerical import TypeConfigurationFacetNumerical
    from ..models.type_configuration_facet_terms import TypeConfigurationFacetTerms
    from ..models.type_configuration_facet_type_facet import TypeConfigurationFacetTypeFacet
    from ..models.type_configuration_graph import TypeConfigurationGraph
    from ..models.type_configuration_label import TypeConfigurationLabel
    from ..models.type_configuration_summary import TypeConfigurationSummary
    from ..models.type_configuration_table import TypeConfigurationTable
    from ..models.type_configuration_text_analytics import TypeConfigurationTextAnalytics


T = TypeVar("T", bound="TypeConfiguration")


@_attrs_define
class TypeConfiguration:
    """The configuration relating to the various search visualizations. Although each sub-section is optional, their
    absence reduces the functionality available when interacting with objects or relationships of this type.

        Attributes:
            summary (TypeConfigurationSummary | Unset): The configuration options for the Summary visualization.
            table (TypeConfigurationTable | Unset): The configuration options for the Table visualization.
            graph (TypeConfigurationGraph | Unset): The configuration options for the Network visualization
            facets (list[TypeConfigurationFacet | TypeConfigurationFacetDate | TypeConfigurationFacetNumerical |
                TypeConfigurationFacetTerms | TypeConfigurationFacetTypeFacet] | Unset): The configuration options for the
                Facets visualization.
            text_analytics (TypeConfigurationTextAnalytics | Unset): The configuration options for the Text Analytics
                visualization.
            events (list[TypeConfigurationEvent] | Unset): The events configuration relating to the Map, Map Feature, Time
                Line, and Time Bar visualizations. This is relevant only to object types of the entity category.
            label (TypeConfigurationLabel | Unset): The label or description configuration.
            description (TypeConfigurationLabel | Unset): The label or description configuration.
    """

    summary: TypeConfigurationSummary | Unset = UNSET
    table: TypeConfigurationTable | Unset = UNSET
    graph: TypeConfigurationGraph | Unset = UNSET
    facets: (
        list[
            TypeConfigurationFacet
            | TypeConfigurationFacetDate
            | TypeConfigurationFacetNumerical
            | TypeConfigurationFacetTerms
            | TypeConfigurationFacetTypeFacet
        ]
        | Unset
    ) = UNSET
    text_analytics: TypeConfigurationTextAnalytics | Unset = UNSET
    events: list[TypeConfigurationEvent] | Unset = UNSET
    label: TypeConfigurationLabel | Unset = UNSET
    description: TypeConfigurationLabel | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.type_configuration_facet import TypeConfigurationFacet  # noqa: PLC0415
        from ..models.type_configuration_facet_numerical import (
            TypeConfigurationFacetNumerical,  # noqa: PLC0415
        )
        from ..models.type_configuration_facet_terms import (
            TypeConfigurationFacetTerms,  # noqa: PLC0415
        )
        from ..models.type_configuration_facet_type_facet import (
            TypeConfigurationFacetTypeFacet,  # noqa: PLC0415
        )

        summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = self.summary.to_dict()

        table: dict[str, Any] | Unset = UNSET
        if not isinstance(self.table, Unset):
            table = self.table.to_dict()

        graph: dict[str, Any] | Unset = UNSET
        if not isinstance(self.graph, Unset):
            graph = self.graph.to_dict()

        facets: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.facets, Unset):
            facets = []
            for facets_item_data in self.facets:
                facets_item: dict[str, Any]
                if isinstance(facets_item_data, TypeConfigurationFacet):
                    facets_item = facets_item_data.to_dict()
                elif isinstance(facets_item_data, TypeConfigurationFacetTerms):
                    facets_item = facets_item_data.to_dict()
                elif isinstance(facets_item_data, TypeConfigurationFacetNumerical):
                    facets_item = facets_item_data.to_dict()
                elif isinstance(facets_item_data, TypeConfigurationFacetTypeFacet):
                    facets_item = facets_item_data.to_dict()
                else:
                    facets_item = facets_item_data.to_dict()

                facets.append(facets_item)

        text_analytics: dict[str, Any] | Unset = UNSET
        if not isinstance(self.text_analytics, Unset):
            text_analytics = self.text_analytics.to_dict()

        events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = []
            for events_item_data in self.events:
                events_item = events_item_data.to_dict()
                events.append(events_item)

        label: dict[str, Any] | Unset = UNSET
        if not isinstance(self.label, Unset):
            label = self.label.to_dict()

        description: dict[str, Any] | Unset = UNSET
        if not isinstance(self.description, Unset):
            description = self.description.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if summary is not UNSET:
            field_dict["summary"] = summary
        if table is not UNSET:
            field_dict["table"] = table
        if graph is not UNSET:
            field_dict["graph"] = graph
        if facets is not UNSET:
            field_dict["facets"] = facets
        if text_analytics is not UNSET:
            field_dict["textAnalytics"] = text_analytics
        if events is not UNSET:
            field_dict["events"] = events
        if label is not UNSET:
            field_dict["label"] = label
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.type_configuration_event import TypeConfigurationEvent  # noqa: PLC0415
        from ..models.type_configuration_facet import TypeConfigurationFacet  # noqa: PLC0415
        from ..models.type_configuration_facet_date import (
            TypeConfigurationFacetDate,  # noqa: PLC0415
        )
        from ..models.type_configuration_facet_numerical import (
            TypeConfigurationFacetNumerical,  # noqa: PLC0415
        )
        from ..models.type_configuration_facet_terms import (
            TypeConfigurationFacetTerms,  # noqa: PLC0415
        )
        from ..models.type_configuration_facet_type_facet import (
            TypeConfigurationFacetTypeFacet,  # noqa: PLC0415
        )
        from ..models.type_configuration_graph import TypeConfigurationGraph  # noqa: PLC0415
        from ..models.type_configuration_label import TypeConfigurationLabel  # noqa: PLC0415
        from ..models.type_configuration_summary import TypeConfigurationSummary  # noqa: PLC0415
        from ..models.type_configuration_table import TypeConfigurationTable  # noqa: PLC0415
        from ..models.type_configuration_text_analytics import (
            TypeConfigurationTextAnalytics,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _summary = d.pop("summary", UNSET)
        if _summary is None:
            _summary = null_as_unset(cls.__name__, "summary")
        summary: TypeConfigurationSummary | Unset
        if isinstance(_summary, Unset):
            summary = UNSET
        else:
            summary = TypeConfigurationSummary.from_dict(_summary)

        _table = d.pop("table", UNSET)
        if _table is None:
            _table = null_as_unset(cls.__name__, "table")
        table: TypeConfigurationTable | Unset
        if isinstance(_table, Unset):
            table = UNSET
        else:
            table = TypeConfigurationTable.from_dict(_table)

        _graph = d.pop("graph", UNSET)
        if _graph is None:
            _graph = null_as_unset(cls.__name__, "graph")
        graph: TypeConfigurationGraph | Unset
        if isinstance(_graph, Unset):
            graph = UNSET
        else:
            graph = TypeConfigurationGraph.from_dict(_graph)

        _facets = d.pop("facets", UNSET)
        if _facets is None:
            _facets = null_as_unset(cls.__name__, "facets")
        facets: (
            list[
                TypeConfigurationFacet
                | TypeConfigurationFacetDate
                | TypeConfigurationFacetNumerical
                | TypeConfigurationFacetTerms
                | TypeConfigurationFacetTypeFacet
            ]
            | Unset
        ) = UNSET
        if _facets is not UNSET:
            facets = []
            for facets_item_data in _facets:

                def _parse_facets_item(
                    data: object,
                ) -> (
                    TypeConfigurationFacet
                    | TypeConfigurationFacetDate
                    | TypeConfigurationFacetNumerical
                    | TypeConfigurationFacetTerms
                    | TypeConfigurationFacetTypeFacet
                ):
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        facets_item_type_0 = TypeConfigurationFacet.from_dict(data)

                        return facets_item_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        facets_item_type_1 = TypeConfigurationFacetTerms.from_dict(data)

                        return facets_item_type_1
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        facets_item_type_2 = TypeConfigurationFacetNumerical.from_dict(data)

                        return facets_item_type_2
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        facets_item_type_3 = TypeConfigurationFacetTypeFacet.from_dict(data)

                        return facets_item_type_3
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    facets_item_type_4 = TypeConfigurationFacetDate.from_dict(data)

                    return facets_item_type_4

                facets_item = _parse_facets_item(facets_item_data)

                facets.append(facets_item)

        _text_analytics = d.pop("textAnalytics", UNSET)
        if _text_analytics is None:
            _text_analytics = null_as_unset(cls.__name__, "textAnalytics")
        text_analytics: TypeConfigurationTextAnalytics | Unset
        if isinstance(_text_analytics, Unset):
            text_analytics = UNSET
        else:
            text_analytics = TypeConfigurationTextAnalytics.from_dict(_text_analytics)

        _events = d.pop("events", UNSET)
        if _events is None:
            _events = null_as_unset(cls.__name__, "events")
        events: list[TypeConfigurationEvent] | Unset = UNSET
        if _events is not UNSET:
            events = []
            for events_item_data in _events:
                events_item = TypeConfigurationEvent.from_dict(events_item_data)

                events.append(events_item)

        _label = d.pop("label", UNSET)
        if _label is None:
            _label = null_as_unset(cls.__name__, "label")
        label: TypeConfigurationLabel | Unset
        if isinstance(_label, Unset):
            label = UNSET
        else:
            label = TypeConfigurationLabel.from_dict(_label)

        _description = d.pop("description", UNSET)
        if _description is None:
            _description = null_as_unset(cls.__name__, "description")
        description: TypeConfigurationLabel | Unset
        if isinstance(_description, Unset):
            description = UNSET
        else:
            description = TypeConfigurationLabel.from_dict(_description)

        type_configuration = cls(
            summary=summary,
            table=table,
            graph=graph,
            facets=facets,
            text_analytics=text_analytics,
            events=events,
            label=label,
            description=description,
        )

        type_configuration.additional_properties = d
        return type_configuration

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

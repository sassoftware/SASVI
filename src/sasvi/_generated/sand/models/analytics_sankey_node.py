# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.analytics_sankey_node_category import (
    AnalyticsSankeyNodeCategory,
    check_analytics_sankey_node_category,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.analytics_result import AnalyticsResult
    from ..models.object_identifier import ObjectIdentifier


T = TypeVar("T", bound="AnalyticsSankeyNode")


@_attrs_define
class AnalyticsSankeyNode:
    """A node in a Sankey diagram.

    Attributes:
        phrase (str | Unset): The resultant term, phrase, topic, or entity name.
        frequency_count (int | Unset): The number of times this phrase appears in the Corpus.
        weight (float | Unset): The average statistical weighting if the phrase is a significant term or topic.
        object_ids (list[ObjectIdentifier] | Unset): The list of identifiers for the objects that contain the phrase.
            These can be used in a request to /searches to retrieve the objects.
        aliases (list[AnalyticsResult] | Unset): Any known aliases if the phrase is an entity name. Each alias object
            has phrase, frequencyCount, and objectIds members as described above.
        identifier (int | Unset): The unique identifier for the node. Used to identify the endpoints of the links. Note
            the identifier is not guaranteed to be the same across multiple diagrams.
        category (AnalyticsSankeyNodeCategory | Unset): The category of result.
    """

    phrase: str | Unset = UNSET
    frequency_count: int | Unset = UNSET
    weight: float | Unset = UNSET
    object_ids: list[ObjectIdentifier] | Unset = UNSET
    aliases: list[AnalyticsResult] | Unset = UNSET
    identifier: int | Unset = UNSET
    category: AnalyticsSankeyNodeCategory | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrase = self.phrase

        frequency_count = self.frequency_count

        weight = self.weight

        object_ids: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.object_ids, Unset):
            object_ids = []
            for object_ids_item_data in self.object_ids:
                object_ids_item = object_ids_item_data.to_dict()
                object_ids.append(object_ids_item)

        aliases: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.aliases, Unset):
            aliases = []
            for aliases_item_data in self.aliases:
                aliases_item = aliases_item_data.to_dict()
                aliases.append(aliases_item)

        identifier = self.identifier

        category: str | Unset = UNSET
        if not isinstance(self.category, Unset):
            category = self.category

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if phrase is not UNSET:
            field_dict["phrase"] = phrase
        if frequency_count is not UNSET:
            field_dict["frequencyCount"] = frequency_count
        if weight is not UNSET:
            field_dict["weight"] = weight
        if object_ids is not UNSET:
            field_dict["objectIds"] = object_ids
        if aliases is not UNSET:
            field_dict["aliases"] = aliases
        if identifier is not UNSET:
            field_dict["identifier"] = identifier
        if category is not UNSET:
            field_dict["category"] = category

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_result import AnalyticsResult  # noqa: PLC0415
        from ..models.object_identifier import ObjectIdentifier  # noqa: PLC0415

        d = dict(src_dict)
        phrase = d.pop("phrase", UNSET)

        frequency_count = d.pop("frequencyCount", UNSET)

        weight = d.pop("weight", UNSET)

        _object_ids = d.pop("objectIds", UNSET)
        if _object_ids is None:
            _object_ids = null_as_unset(cls.__name__, "objectIds")
        object_ids: list[ObjectIdentifier] | Unset = UNSET
        if _object_ids is not UNSET:
            object_ids = []
            for object_ids_item_data in _object_ids:
                object_ids_item = ObjectIdentifier.from_dict(object_ids_item_data)

                object_ids.append(object_ids_item)

        _aliases = d.pop("aliases", UNSET)
        if _aliases is None:
            _aliases = null_as_unset(cls.__name__, "aliases")
        aliases: list[AnalyticsResult] | Unset = UNSET
        if _aliases is not UNSET:
            aliases = []
            for aliases_item_data in _aliases:
                aliases_item = AnalyticsResult.from_dict(aliases_item_data)

                aliases.append(aliases_item)

        identifier = d.pop("identifier", UNSET)

        _category = d.pop("category", UNSET)
        if _category is None:
            _category = null_as_unset(cls.__name__, "category")
        category: AnalyticsSankeyNodeCategory | Unset
        if isinstance(_category, Unset):
            category = UNSET
        else:
            category = check_analytics_sankey_node_category(_category)

        analytics_sankey_node = cls(
            phrase=phrase,
            frequency_count=frequency_count,
            weight=weight,
            object_ids=object_ids,
            aliases=aliases,
            identifier=identifier,
            category=category,
        )

        analytics_sankey_node.additional_properties = d
        return analytics_sankey_node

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

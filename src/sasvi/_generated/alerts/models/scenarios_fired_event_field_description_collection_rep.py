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
    from ..models.link import Link
    from ..models.scenario_fired_event_field_description_rep import (
        ScenarioFiredEventFieldDescriptionRep,
    )


T = TypeVar("T", bound="ScenariosFiredEventFieldDescriptionCollectionRep")


@_attrs_define
class ScenariosFiredEventFieldDescriptionCollectionRep:
    """A collection of scenario fired event field description representations.

    Attributes:
        accept (str | Unset): A space-delimited list of media types from which an `Accept` header can be constructed.
        count (int | Unset): If populated, this value indicates the number of items in the collection.
        limit (int | Unset): The number of items that were requested for the collection.
        links (list[Link] | Unset): The links that apply to the collection.
        name (str | Unset): The name of the collection.
        start (int | Unset): The zero-based index of the first item in the collection.
        version (int | Unset): The version number of the collection representation. This representation is version 2.
        items (list[ScenarioFiredEventFieldDescriptionRep] | Unset):
    """

    accept: str | Unset = UNSET
    count: int | Unset = UNSET
    limit: int | Unset = UNSET
    links: list[Link] | Unset = UNSET
    name: str | Unset = UNSET
    start: int | Unset = UNSET
    version: int | Unset = UNSET
    items: list[ScenarioFiredEventFieldDescriptionRep] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accept = self.accept

        count = self.count

        limit = self.limit

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        name = self.name

        start = self.start

        version = self.version

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if accept is not UNSET:
            field_dict["accept"] = accept
        if count is not UNSET:
            field_dict["count"] = count
        if limit is not UNSET:
            field_dict["limit"] = limit
        if links is not UNSET:
            field_dict["links"] = links
        if name is not UNSET:
            field_dict["name"] = name
        if start is not UNSET:
            field_dict["start"] = start
        if version is not UNSET:
            field_dict["version"] = version
        if items is not UNSET:
            field_dict["items"] = items

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415
        from ..models.scenario_fired_event_field_description_rep import (
            ScenarioFiredEventFieldDescriptionRep,  # noqa: PLC0415
        )

        d = dict(src_dict)
        accept = d.pop("accept", UNSET)

        count = d.pop("count", UNSET)

        limit = d.pop("limit", UNSET)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        name = d.pop("name", UNSET)

        start = d.pop("start", UNSET)

        version = d.pop("version", UNSET)

        _items = d.pop("items", UNSET)
        if _items is None:
            _items = null_as_unset(cls.__name__, "items")
        items: list[ScenarioFiredEventFieldDescriptionRep] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = ScenarioFiredEventFieldDescriptionRep.from_dict(items_item_data)

                items.append(items_item)

        scenarios_fired_event_field_description_collection_rep = cls(
            accept=accept,
            count=count,
            limit=limit,
            links=links,
            name=name,
            start=start,
            version=version,
            items=items,
        )

        scenarios_fired_event_field_description_collection_rep.additional_properties = d
        return scenarios_fired_event_field_description_collection_rep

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

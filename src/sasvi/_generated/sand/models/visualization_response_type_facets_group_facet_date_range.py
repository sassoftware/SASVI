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

T = TypeVar("T", bound="VisualizationResponseTypeFacetsGroupFacetDateRange")


@_attrs_define
class VisualizationResponseTypeFacetsGroupFacetDateRange:
    """The results for a pre-configured date range

    Attributes:
        description (str | Unset): The description of this range.
        id (str | Unset): The id of this range.
        gt (datetime.datetime | Unset): The optional ISO formatted date time string for the greater than value.
        gte (datetime.datetime | Unset): The optional ISO formatted date time string for the greater than or equal to
            value.
        lt (datetime.datetime | Unset): The optional ISO formatted date time string for the less than value.
        lte (datetime.datetime | Unset): The optional ISO formatted date time string for the less than or equal to
            value.
        hit_count (int | Unset): The number of hits for the current range.
        selected_hit_count (int | Unset): The subset of hits for the current range that match the selection criteria in
            the search request.
        selected (bool | Unset): True if the search request included a filter for this range.
    """

    description: str | Unset = UNSET
    id: str | Unset = UNSET
    gt: datetime.datetime | Unset = UNSET
    gte: datetime.datetime | Unset = UNSET
    lt: datetime.datetime | Unset = UNSET
    lte: datetime.datetime | Unset = UNSET
    hit_count: int | Unset = UNSET
    selected_hit_count: int | Unset = UNSET
    selected: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        id = self.id

        gt: str | Unset = UNSET
        if not isinstance(self.gt, Unset):
            gt = self.gt.isoformat()

        gte: str | Unset = UNSET
        if not isinstance(self.gte, Unset):
            gte = self.gte.isoformat()

        lt: str | Unset = UNSET
        if not isinstance(self.lt, Unset):
            lt = self.lt.isoformat()

        lte: str | Unset = UNSET
        if not isinstance(self.lte, Unset):
            lte = self.lte.isoformat()

        hit_count = self.hit_count

        selected_hit_count = self.selected_hit_count

        selected = self.selected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if description is not UNSET:
            field_dict["description"] = description
        if id is not UNSET:
            field_dict["id"] = id
        if gt is not UNSET:
            field_dict["gt"] = gt
        if gte is not UNSET:
            field_dict["gte"] = gte
        if lt is not UNSET:
            field_dict["lt"] = lt
        if lte is not UNSET:
            field_dict["lte"] = lte
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if selected_hit_count is not UNSET:
            field_dict["selectedHitCount"] = selected_hit_count
        if selected is not UNSET:
            field_dict["selected"] = selected

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        description = d.pop("description", UNSET)

        id = d.pop("id", UNSET)

        _gt = d.pop("gt", UNSET)
        if _gt is None:
            _gt = null_as_unset(cls.__name__, "gt")
        gt: datetime.datetime | Unset
        if isinstance(_gt, Unset):
            gt = UNSET
        else:
            gt = datetime.datetime.fromisoformat(_gt)

        _gte = d.pop("gte", UNSET)
        if _gte is None:
            _gte = null_as_unset(cls.__name__, "gte")
        gte: datetime.datetime | Unset
        if isinstance(_gte, Unset):
            gte = UNSET
        else:
            gte = datetime.datetime.fromisoformat(_gte)

        _lt = d.pop("lt", UNSET)
        if _lt is None:
            _lt = null_as_unset(cls.__name__, "lt")
        lt: datetime.datetime | Unset
        if isinstance(_lt, Unset):
            lt = UNSET
        else:
            lt = datetime.datetime.fromisoformat(_lt)

        _lte = d.pop("lte", UNSET)
        if _lte is None:
            _lte = null_as_unset(cls.__name__, "lte")
        lte: datetime.datetime | Unset
        if isinstance(_lte, Unset):
            lte = UNSET
        else:
            lte = datetime.datetime.fromisoformat(_lte)

        hit_count = d.pop("hitCount", UNSET)

        selected_hit_count = d.pop("selectedHitCount", UNSET)

        selected = d.pop("selected", UNSET)

        visualization_response_type_facets_group_facet_date_range = cls(
            description=description,
            id=id,
            gt=gt,
            gte=gte,
            lt=lt,
            lte=lte,
            hit_count=hit_count,
            selected_hit_count=selected_hit_count,
            selected=selected,
        )

        visualization_response_type_facets_group_facet_date_range.additional_properties = d
        return visualization_response_type_facets_group_facet_date_range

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

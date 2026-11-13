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
    from ..models.visualization_response_type_facets_group_facet_terms_bucket_term import (
        VisualizationResponseTypeFacetsGroupFacetTermsBucketTerm,
    )


T = TypeVar("T", bound="VisualizationResponseTypeFacetsGroupFacetTermsBucket")


@_attrs_define
class VisualizationResponseTypeFacetsGroupFacetTermsBucket:
    """A bucket for the terms facet.

    Attributes:
        term (VisualizationResponseTypeFacetsGroupFacetTermsBucketTerm | Unset): The field value. This is usually a
            string but it can be a boolean or numerical value if the facet is configured for such a field.
        hit_count (int | Unset): The number of hits for the current field value.
        selected_hit_count (int | Unset): The subset of hits for the field value that match the selection criteria in
            the search request.
        selected (bool | Unset): True if the search request included a filter on the current field value.
    """

    term: VisualizationResponseTypeFacetsGroupFacetTermsBucketTerm | Unset = UNSET
    hit_count: int | Unset = UNSET
    selected_hit_count: int | Unset = UNSET
    selected: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        term: dict[str, Any] | Unset = UNSET
        if not isinstance(self.term, Unset):
            term = self.term.to_dict()

        hit_count = self.hit_count

        selected_hit_count = self.selected_hit_count

        selected = self.selected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if term is not UNSET:
            field_dict["term"] = term
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if selected_hit_count is not UNSET:
            field_dict["selectedHitCount"] = selected_hit_count
        if selected is not UNSET:
            field_dict["selected"] = selected

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visualization_response_type_facets_group_facet_terms_bucket_term import (
            VisualizationResponseTypeFacetsGroupFacetTermsBucketTerm,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _term = d.pop("term", UNSET)
        if _term is None:
            _term = null_as_unset(cls.__name__, "term")
        term: VisualizationResponseTypeFacetsGroupFacetTermsBucketTerm | Unset
        if isinstance(_term, Unset):
            term = UNSET
        else:
            term = VisualizationResponseTypeFacetsGroupFacetTermsBucketTerm.from_dict(_term)

        hit_count = d.pop("hitCount", UNSET)

        selected_hit_count = d.pop("selectedHitCount", UNSET)

        selected = d.pop("selected", UNSET)

        visualization_response_type_facets_group_facet_terms_bucket = cls(
            term=term,
            hit_count=hit_count,
            selected_hit_count=selected_hit_count,
            selected=selected,
        )

        visualization_response_type_facets_group_facet_terms_bucket.additional_properties = d
        return visualization_response_type_facets_group_facet_terms_bucket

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

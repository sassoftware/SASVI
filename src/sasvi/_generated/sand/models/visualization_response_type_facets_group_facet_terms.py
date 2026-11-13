# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_response_type_facets_group_facet_type import (
    VisualizationResponseTypeFacetsGroupFacetType,
    check_visualization_response_type_facets_group_facet_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.filter_type_and import FilterTypeAnd
    from ..models.filter_type_box import FilterTypeBox
    from ..models.filter_type_date_range import FilterTypeDateRange
    from ..models.filter_type_not import FilterTypeNot
    from ..models.filter_type_or import FilterTypeOr
    from ..models.filter_type_polygon import FilterTypePolygon
    from ..models.filter_type_query import FilterTypeQuery
    from ..models.filter_type_radius import FilterTypeRadius
    from ..models.filter_type_range import FilterTypeRange
    from ..models.filter_type_shape import FilterTypeShape
    from ..models.filter_type_terms import FilterTypeTerms
    from ..models.filter_type_type import FilterTypeType
    from ..models.visualization_response_type_facets_group_facet_terms_bucket import (
        VisualizationResponseTypeFacetsGroupFacetTermsBucket,
    )


T = TypeVar("T", bound="VisualizationResponseTypeFacetsGroupFacetTerms")


@_attrs_define
class VisualizationResponseTypeFacetsGroupFacetTerms:
    """A group of terms facet results.

    Attributes:
        type_ (VisualizationResponseTypeFacetsGroupFacetType | Unset): The type of this facet object. The value of this
            property determines which other properties are expected.
        field (str | Unset): The name of the field.
        field_label (str | Unset): The localized display name of the field.
        hit_count (int | Unset): The number of hits relevant to this facet.
        selected_hit_count (int | Unset): The subset of hits relevant to this facet that match the selection criteria in
            the search request.
        display_limit (int | Unset): A limit on the number of buckets to display in a UI should the buckets list be
            greater than this limit. Intended to be set by the administrator if screen space is limited. There is a
            separately configurable hard limit to restrict the number of buckets returned.
        user_entered_filters (list[FilterTypeAnd | FilterTypeBox | FilterTypeDateRange | FilterTypeNot | FilterTypeOr |
            FilterTypePolygon | FilterTypeQuery | FilterTypeRadius | FilterTypeRange | FilterTypeShape | FilterTypeTerms |
            FilterTypeType] | Unset): The collection of user entered filters for this field provided in the search request.
            Intended to be used to track the users filters without requiring server or client side caching of search
            requests.
        buckets (list[VisualizationResponseTypeFacetsGroupFacetTermsBucket] | Unset): The results for this facet.
    """

    type_: VisualizationResponseTypeFacetsGroupFacetType | Unset = UNSET
    field: str | Unset = UNSET
    field_label: str | Unset = UNSET
    hit_count: int | Unset = UNSET
    selected_hit_count: int | Unset = UNSET
    display_limit: int | Unset = UNSET
    user_entered_filters: (
        list[
            FilterTypeAnd
            | FilterTypeBox
            | FilterTypeDateRange
            | FilterTypeNot
            | FilterTypeOr
            | FilterTypePolygon
            | FilterTypeQuery
            | FilterTypeRadius
            | FilterTypeRange
            | FilterTypeShape
            | FilterTypeTerms
            | FilterTypeType
        ]
        | Unset
    ) = UNSET
    buckets: list[VisualizationResponseTypeFacetsGroupFacetTermsBucket] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.filter_type_and import FilterTypeAnd  # noqa: PLC0415
        from ..models.filter_type_box import FilterTypeBox  # noqa: PLC0415
        from ..models.filter_type_date_range import FilterTypeDateRange  # noqa: PLC0415
        from ..models.filter_type_not import FilterTypeNot  # noqa: PLC0415
        from ..models.filter_type_or import FilterTypeOr  # noqa: PLC0415
        from ..models.filter_type_polygon import FilterTypePolygon  # noqa: PLC0415
        from ..models.filter_type_query import FilterTypeQuery  # noqa: PLC0415
        from ..models.filter_type_radius import FilterTypeRadius  # noqa: PLC0415
        from ..models.filter_type_range import FilterTypeRange  # noqa: PLC0415
        from ..models.filter_type_terms import FilterTypeTerms  # noqa: PLC0415
        from ..models.filter_type_type import FilterTypeType  # noqa: PLC0415

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        field = self.field

        field_label = self.field_label

        hit_count = self.hit_count

        selected_hit_count = self.selected_hit_count

        display_limit = self.display_limit

        user_entered_filters: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.user_entered_filters, Unset):
            user_entered_filters = []
            for user_entered_filters_item_data in self.user_entered_filters:
                user_entered_filters_item: dict[str, Any]
                if isinstance(user_entered_filters_item_data, FilterTypeAnd):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypeBox):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypeDateRange):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypeNot):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypeOr):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypePolygon):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypeQuery):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypeRadius):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypeRange):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypeTerms):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                elif isinstance(user_entered_filters_item_data, FilterTypeType):
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()
                else:
                    user_entered_filters_item = user_entered_filters_item_data.to_dict()

                user_entered_filters.append(user_entered_filters_item)

        buckets: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.buckets, Unset):
            buckets = []
            for buckets_item_data in self.buckets:
                buckets_item = buckets_item_data.to_dict()
                buckets.append(buckets_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if field is not UNSET:
            field_dict["field"] = field
        if field_label is not UNSET:
            field_dict["fieldLabel"] = field_label
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if selected_hit_count is not UNSET:
            field_dict["selectedHitCount"] = selected_hit_count
        if display_limit is not UNSET:
            field_dict["displayLimit"] = display_limit
        if user_entered_filters is not UNSET:
            field_dict["userEnteredFilters"] = user_entered_filters
        if buckets is not UNSET:
            field_dict["buckets"] = buckets

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.filter_type_and import FilterTypeAnd  # noqa: PLC0415
        from ..models.filter_type_box import FilterTypeBox  # noqa: PLC0415
        from ..models.filter_type_date_range import FilterTypeDateRange  # noqa: PLC0415
        from ..models.filter_type_not import FilterTypeNot  # noqa: PLC0415
        from ..models.filter_type_or import FilterTypeOr  # noqa: PLC0415
        from ..models.filter_type_polygon import FilterTypePolygon  # noqa: PLC0415
        from ..models.filter_type_query import FilterTypeQuery  # noqa: PLC0415
        from ..models.filter_type_radius import FilterTypeRadius  # noqa: PLC0415
        from ..models.filter_type_range import FilterTypeRange  # noqa: PLC0415
        from ..models.filter_type_shape import FilterTypeShape  # noqa: PLC0415
        from ..models.filter_type_terms import FilterTypeTerms  # noqa: PLC0415
        from ..models.filter_type_type import FilterTypeType  # noqa: PLC0415
        from ..models.visualization_response_type_facets_group_facet_terms_bucket import (
            VisualizationResponseTypeFacetsGroupFacetTermsBucket,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VisualizationResponseTypeFacetsGroupFacetType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_visualization_response_type_facets_group_facet_type(_type_)

        field = d.pop("field", UNSET)

        field_label = d.pop("fieldLabel", UNSET)

        hit_count = d.pop("hitCount", UNSET)

        selected_hit_count = d.pop("selectedHitCount", UNSET)

        display_limit = d.pop("displayLimit", UNSET)

        _user_entered_filters = d.pop("userEnteredFilters", UNSET)
        if _user_entered_filters is None:
            _user_entered_filters = null_as_unset(cls.__name__, "userEnteredFilters")
        user_entered_filters: (
            list[
                FilterTypeAnd
                | FilterTypeBox
                | FilterTypeDateRange
                | FilterTypeNot
                | FilterTypeOr
                | FilterTypePolygon
                | FilterTypeQuery
                | FilterTypeRadius
                | FilterTypeRange
                | FilterTypeShape
                | FilterTypeTerms
                | FilterTypeType
            ]
            | Unset
        ) = UNSET
        if _user_entered_filters is not UNSET:
            user_entered_filters = []
            for user_entered_filters_item_data in _user_entered_filters:

                def _parse_user_entered_filters_item(
                    data: object,
                ) -> (
                    FilterTypeAnd
                    | FilterTypeBox
                    | FilterTypeDateRange
                    | FilterTypeNot
                    | FilterTypeOr
                    | FilterTypePolygon
                    | FilterTypeQuery
                    | FilterTypeRadius
                    | FilterTypeRange
                    | FilterTypeShape
                    | FilterTypeTerms
                    | FilterTypeType
                ):
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_0 = FilterTypeAnd.from_dict(data)

                        return componentsschemasfilter_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_1 = FilterTypeBox.from_dict(data)

                        return componentsschemasfilter_type_1
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_2 = FilterTypeDateRange.from_dict(data)

                        return componentsschemasfilter_type_2
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_3 = FilterTypeNot.from_dict(data)

                        return componentsschemasfilter_type_3
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_4 = FilterTypeOr.from_dict(data)

                        return componentsschemasfilter_type_4
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_5 = FilterTypePolygon.from_dict(data)

                        return componentsschemasfilter_type_5
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_6 = FilterTypeQuery.from_dict(data)

                        return componentsschemasfilter_type_6
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_7 = FilterTypeRadius.from_dict(data)

                        return componentsschemasfilter_type_7
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_8 = FilterTypeRange.from_dict(data)

                        return componentsschemasfilter_type_8
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_9 = FilterTypeTerms.from_dict(data)

                        return componentsschemasfilter_type_9
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemasfilter_type_10 = FilterTypeType.from_dict(data)

                        return componentsschemasfilter_type_10
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemasfilter_type_11 = FilterTypeShape.from_dict(data)

                    return componentsschemasfilter_type_11

                user_entered_filters_item = _parse_user_entered_filters_item(
                    user_entered_filters_item_data
                )

                user_entered_filters.append(user_entered_filters_item)

        _buckets = d.pop("buckets", UNSET)
        if _buckets is None:
            _buckets = null_as_unset(cls.__name__, "buckets")
        buckets: list[VisualizationResponseTypeFacetsGroupFacetTermsBucket] | Unset = UNSET
        if _buckets is not UNSET:
            buckets = []
            for buckets_item_data in _buckets:
                buckets_item = VisualizationResponseTypeFacetsGroupFacetTermsBucket.from_dict(
                    buckets_item_data
                )

                buckets.append(buckets_item)

        visualization_response_type_facets_group_facet_terms = cls(
            type_=type_,
            field=field,
            field_label=field_label,
            hit_count=hit_count,
            selected_hit_count=selected_hit_count,
            display_limit=display_limit,
            user_entered_filters=user_entered_filters,
            buckets=buckets,
        )

        visualization_response_type_facets_group_facet_terms.additional_properties = d
        return visualization_response_type_facets_group_facet_terms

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

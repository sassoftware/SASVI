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
    from ..models.selection_query_and_object_references import SelectionQueryAndObjectReferences


T = TypeVar("T", bound="Selection")


@_attrs_define
class Selection:
    """The criteria by which search results are marked as selected. In order to perform certain tasks within SAS Visual
    Investigator, such as adding search results to a workspace or expanding nodes in a network, the search results must
    first be selected. Manually selecting large numbers of results can be tedious; therefore, SAND allows manual
    selection to be combined with query-based selection. In query-based selection, all matching objects are marked as
    selected. In facet-based selection, all objects matching any of the filters are marked as selected. The filter
    parameter represents the facet-based selection; the include parameter represents the manual and query based
    selections; the exclude parameter represents the manual and query based de-selections. All parameters are optional
    such that selections can be made by filter only, by include query only, or by object references and compound values.
    Objects matching either the filter or the include parameter are selected as long as they do not match the exclude
    parameter.

        Attributes:
            version (int | Unset): The representation version (2).
            filter_ (FilterTypeAnd | FilterTypeBox | FilterTypeDateRange | FilterTypeNot | FilterTypeOr | FilterTypePolygon
                | FilterTypeQuery | FilterTypeRadius | FilterTypeRange | FilterTypeShape | FilterTypeTerms | FilterTypeType |
                Unset): The different filter types that can be applied to narrow or drill down into the search results. See
                specific filter definitions for more details.
            include (SelectionQueryAndObjectReferences | Unset): The query-based selection as well as the object references
                and compound values representing the manually included or excluded hits.
            exclude (SelectionQueryAndObjectReferences | Unset): The query-based selection as well as the object references
                and compound values representing the manually included or excluded hits.
    """

    version: int | Unset = UNSET
    filter_: (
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
        | Unset
    ) = UNSET
    include: SelectionQueryAndObjectReferences | Unset = UNSET
    exclude: SelectionQueryAndObjectReferences | Unset = UNSET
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

        version = self.version

        filter_: dict[str, Any] | Unset
        if isinstance(self.filter_, Unset):
            filter_ = UNSET
        elif isinstance(self.filter_, FilterTypeAnd):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeBox):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeDateRange):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeNot):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeOr):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypePolygon):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeQuery):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeRadius):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeRange):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeTerms):
            filter_ = self.filter_.to_dict()
        elif isinstance(self.filter_, FilterTypeType):
            filter_ = self.filter_.to_dict()
        else:
            filter_ = self.filter_.to_dict()

        include: dict[str, Any] | Unset = UNSET
        if not isinstance(self.include, Unset):
            include = self.include.to_dict()

        exclude: dict[str, Any] | Unset = UNSET
        if not isinstance(self.exclude, Unset):
            exclude = self.exclude.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if filter_ is not UNSET:
            field_dict["filter"] = filter_
        if include is not UNSET:
            field_dict["include"] = include
        if exclude is not UNSET:
            field_dict["exclude"] = exclude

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
        from ..models.selection_query_and_object_references import (
            SelectionQueryAndObjectReferences,  # noqa: PLC0415
        )

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        def _parse_filter_(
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
            | Unset
        ):
            if isinstance(data, Unset):
                return data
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

        filter_ = _parse_filter_(d.pop("filter", UNSET))

        _include = d.pop("include", UNSET)
        if _include is None:
            _include = null_as_unset(cls.__name__, "include")
        include: SelectionQueryAndObjectReferences | Unset
        if isinstance(_include, Unset):
            include = UNSET
        else:
            include = SelectionQueryAndObjectReferences.from_dict(_include)

        _exclude = d.pop("exclude", UNSET)
        if _exclude is None:
            _exclude = null_as_unset(cls.__name__, "exclude")
        exclude: SelectionQueryAndObjectReferences | Unset
        if isinstance(_exclude, Unset):
            exclude = UNSET
        else:
            exclude = SelectionQueryAndObjectReferences.from_dict(_exclude)

        selection = cls(
            version=version,
            filter_=filter_,
            include=include,
            exclude=exclude,
        )

        selection.additional_properties = d
        return selection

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

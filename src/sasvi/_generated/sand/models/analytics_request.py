# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.analytics_request_categories_item import (
    AnalyticsRequestCategoriesItem,
    check_analytics_request_categories_item,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.analytics_excludes_map import AnalyticsExcludesMap
    from ..models.analytics_identities_map import AnalyticsIdentitiesMap
    from ..models.query_type_and import QueryTypeAnd
    from ..models.query_type_compound import QueryTypeCompound
    from ..models.query_type_object import QueryTypeObject
    from ..models.query_type_or import QueryTypeOr
    from ..models.query_type_text import QueryTypeText


T = TypeVar("T", bound="AnalyticsRequest")


@_attrs_define
class AnalyticsRequest:
    """The request to /analytics to initiate a new text analytics job. The job analyses unstructured text in the matching
    search results to extract significant terms, phrases, and topics as well as resolve named person, organization, and
    location entities.

        Attributes:
            version (int | Unset): The representation version (2).
            types (list[str] | Unset): The optional list of type names for the object types to search. If missing, all types
                are searched.
            query (QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset): The different
                query types that can be used to search for objects. See specific query definitions for more details.
            categories (list[AnalyticsRequestCategoriesItem] | Unset): The optional list of categories specifying which
                types of analytics results to generate.
            fields (list[str] | Unset): The optional list of fields whose values are combined to generate the corpus. Using
                this parameter overrides the administrator defined fields specified in the object type.
            from_field (str | Unset): The optional field whose values are used when generating the Sankey diagram. Using
                this parameter overrides the administrator defined `from` field specified in the object type.
            to_fields (list[str] | Unset): The optional fields whose values are used when generating the Sankey diagram.
                Using this parameter overrides the administrator defined `to` fields specified in the object type.
            excludes (AnalyticsExcludesMap | Unset): The optional list of terms, phrases, topics, and entities to exclude
                from the analytics results keyed by category.
            identities (AnalyticsIdentitiesMap | Unset): The identities keyed by category (person, organization, or
                location). Resolved entity results matching any of the aliases are grouped under the respective identity name.
            max_results_per_category (int | Unset): The maximum number of results to generate per category. Accepts values
                in the range 10 to 1000. The default value is 100.
            locale (str | Unset): The locale of the data as a BCP-47 language tag.
    """

    version: int | Unset = UNSET
    types: list[str] | Unset = UNSET
    query: (
        QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
    ) = UNSET
    categories: list[AnalyticsRequestCategoriesItem] | Unset = UNSET
    fields: list[str] | Unset = UNSET
    from_field: str | Unset = UNSET
    to_fields: list[str] | Unset = UNSET
    excludes: AnalyticsExcludesMap | Unset = UNSET
    identities: AnalyticsIdentitiesMap | Unset = UNSET
    max_results_per_category: int | Unset = UNSET
    locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415

        version = self.version

        types: list[str] | Unset = UNSET
        if not isinstance(self.types, Unset):
            types = self.types

        query: dict[str, Any] | Unset
        if isinstance(self.query, Unset):
            query = UNSET
        elif isinstance(self.query, QueryTypeAnd):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeCompound):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeObject):
            query = self.query.to_dict()
        elif isinstance(self.query, QueryTypeOr):
            query = self.query.to_dict()
        else:
            query = self.query.to_dict()

        categories: list[str] | Unset = UNSET
        if not isinstance(self.categories, Unset):
            categories = []
            for categories_item_data in self.categories:
                categories_item: str = categories_item_data
                categories.append(categories_item)

        fields: list[str] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = self.fields

        from_field = self.from_field

        to_fields: list[str] | Unset = UNSET
        if not isinstance(self.to_fields, Unset):
            to_fields = self.to_fields

        excludes: dict[str, Any] | Unset = UNSET
        if not isinstance(self.excludes, Unset):
            excludes = self.excludes.to_dict()

        identities: dict[str, Any] | Unset = UNSET
        if not isinstance(self.identities, Unset):
            identities = self.identities.to_dict()

        max_results_per_category = self.max_results_per_category

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if version is not UNSET:
            field_dict["version"] = version
        if types is not UNSET:
            field_dict["types"] = types
        if query is not UNSET:
            field_dict["query"] = query
        if categories is not UNSET:
            field_dict["categories"] = categories
        if fields is not UNSET:
            field_dict["fields"] = fields
        if from_field is not UNSET:
            field_dict["fromField"] = from_field
        if to_fields is not UNSET:
            field_dict["toFields"] = to_fields
        if excludes is not UNSET:
            field_dict["excludes"] = excludes
        if identities is not UNSET:
            field_dict["identities"] = identities
        if max_results_per_category is not UNSET:
            field_dict["maxResultsPerCategory"] = max_results_per_category
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_excludes_map import AnalyticsExcludesMap  # noqa: PLC0415
        from ..models.analytics_identities_map import AnalyticsIdentitiesMap  # noqa: PLC0415
        from ..models.query_type_and import QueryTypeAnd  # noqa: PLC0415
        from ..models.query_type_compound import QueryTypeCompound  # noqa: PLC0415
        from ..models.query_type_object import QueryTypeObject  # noqa: PLC0415
        from ..models.query_type_or import QueryTypeOr  # noqa: PLC0415
        from ..models.query_type_text import QueryTypeText  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version", UNSET)

        types = cast(list[str], d.pop("types", UNSET))

        def _parse_query(
            data: object,
        ) -> (
            QueryTypeAnd | QueryTypeCompound | QueryTypeObject | QueryTypeOr | QueryTypeText | Unset
        ):
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_0 = QueryTypeAnd.from_dict(data)

                return componentsschemasquery_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_1 = QueryTypeCompound.from_dict(data)

                return componentsschemasquery_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_2 = QueryTypeObject.from_dict(data)

                return componentsschemasquery_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemasquery_type_3 = QueryTypeOr.from_dict(data)

                return componentsschemasquery_type_3
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            componentsschemasquery_type_4 = QueryTypeText.from_dict(data)

            return componentsschemasquery_type_4

        query = _parse_query(d.pop("query", UNSET))

        _categories = d.pop("categories", UNSET)
        if _categories is None:
            _categories = null_as_unset(cls.__name__, "categories")
        categories: list[AnalyticsRequestCategoriesItem] | Unset = UNSET
        if _categories is not UNSET:
            categories = []
            for categories_item_data in _categories:
                categories_item = check_analytics_request_categories_item(categories_item_data)

                categories.append(categories_item)

        fields = cast(list[str], d.pop("fields", UNSET))

        from_field = d.pop("fromField", UNSET)

        to_fields = cast(list[str], d.pop("toFields", UNSET))

        _excludes = d.pop("excludes", UNSET)
        if _excludes is None:
            _excludes = null_as_unset(cls.__name__, "excludes")
        excludes: AnalyticsExcludesMap | Unset
        if isinstance(_excludes, Unset):
            excludes = UNSET
        else:
            excludes = AnalyticsExcludesMap.from_dict(_excludes)

        _identities = d.pop("identities", UNSET)
        if _identities is None:
            _identities = null_as_unset(cls.__name__, "identities")
        identities: AnalyticsIdentitiesMap | Unset
        if isinstance(_identities, Unset):
            identities = UNSET
        else:
            identities = AnalyticsIdentitiesMap.from_dict(_identities)

        max_results_per_category = d.pop("maxResultsPerCategory", UNSET)

        locale = d.pop("locale", UNSET)

        analytics_request = cls(
            version=version,
            types=types,
            query=query,
            categories=categories,
            fields=fields,
            from_field=from_field,
            to_fields=to_fields,
            excludes=excludes,
            identities=identities,
            max_results_per_category=max_results_per_category,
            locale=locale,
        )

        analytics_request.additional_properties = d
        return analytics_request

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

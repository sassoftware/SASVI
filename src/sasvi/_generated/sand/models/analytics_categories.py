# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.analytics_categories_categories_item import (
    AnalyticsCategoriesCategoriesItem,
    check_analytics_categories_categories_item,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.analytics_exploration_level import AnalyticsExplorationLevel
    from ..models.error_2 import Error2
    from ..models.link import Link


T = TypeVar("T", bound="AnalyticsCategories")


@_attrs_define
class AnalyticsCategories:
    """The response from /analytics/{jobId}/categories containing the categories of text analytics results that are
    available at a given exploration level.

        Attributes:
            version (int | Unset): The representation version (2).
            identifier (str | Unset): The identifier for the analytics job from the request.
            level (AnalyticsExplorationLevel | Unset): The exploration level within the text analytics results.
            categories (list[AnalyticsCategoriesCategoriesItem] | Unset): The categories of results that are available at
                this exploration level.
            from_and_to (bool | Unset): Whether `from` and `to` values were extracted from the objects at this exploration
                level.
            errors (list[Error2] | Unset): Any errors relating to the text analytics job.
            links (list[Link] | Unset): Zero or more links to related resources or operations. See the link relations table
                for a description of the link types.
    """

    version: int | Unset = UNSET
    identifier: str | Unset = UNSET
    level: AnalyticsExplorationLevel | Unset = UNSET
    categories: list[AnalyticsCategoriesCategoriesItem] | Unset = UNSET
    from_and_to: bool | Unset = UNSET
    errors: list[Error2] | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        identifier = self.identifier

        level: dict[str, Any] | Unset = UNSET
        if not isinstance(self.level, Unset):
            level = self.level.to_dict()

        categories: list[str] | Unset = UNSET
        if not isinstance(self.categories, Unset):
            categories = []
            for categories_item_data in self.categories:
                categories_item: str = categories_item_data
                categories.append(categories_item)

        from_and_to = self.from_and_to

        errors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.errors, Unset):
            errors = []
            for errors_item_data in self.errors:
                errors_item = errors_item_data.to_dict()
                errors.append(errors_item)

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
        if categories is not UNSET:
            field_dict["categories"] = categories
        if from_and_to is not UNSET:
            field_dict["fromAndTo"] = from_and_to
        if errors is not UNSET:
            field_dict["errors"] = errors
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.analytics_exploration_level import AnalyticsExplorationLevel  # noqa: PLC0415
        from ..models.error_2 import Error2  # noqa: PLC0415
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

        _categories = d.pop("categories", UNSET)
        if _categories is None:
            _categories = null_as_unset(cls.__name__, "categories")
        categories: list[AnalyticsCategoriesCategoriesItem] | Unset = UNSET
        if _categories is not UNSET:
            categories = []
            for categories_item_data in _categories:
                categories_item = check_analytics_categories_categories_item(categories_item_data)

                categories.append(categories_item)

        from_and_to = d.pop("fromAndTo", UNSET)

        _errors = d.pop("errors", UNSET)
        if _errors is None:
            _errors = null_as_unset(cls.__name__, "errors")
        errors: list[Error2] | Unset = UNSET
        if _errors is not UNSET:
            errors = []
            for errors_item_data in _errors:
                errors_item = Error2.from_dict(errors_item_data)

                errors.append(errors_item)

        _links = d.pop("links", UNSET)
        if _links is None:
            _links = null_as_unset(cls.__name__, "links")
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        analytics_categories = cls(
            version=version,
            identifier=identifier,
            level=level,
            categories=categories,
            from_and_to=from_and_to,
            errors=errors,
            links=links,
        )

        analytics_categories.additional_properties = d
        return analytics_categories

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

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
    from ..models.child_object_highlighting import ChildObjectHighlighting


T = TypeVar("T", bound="ChildObjectTypeHighlighting")


@_attrs_define
class ChildObjectTypeHighlighting:
    """The part of the response from /highlighting that groups highlighting snippets by child object type.

    Attributes:
        start (int | Unset): The start paging parameter from the request.
        limit (int | Unset): The limit paging parameter from the request.
        count (int | Unset): The total number of child objects with highlighting snippets.
        child_objects (list[ChildObjectHighlighting] | Unset): The current page of child objects with highlighting
            snippets.
    """

    start: int | Unset = UNSET
    limit: int | Unset = UNSET
    count: int | Unset = UNSET
    child_objects: list[ChildObjectHighlighting] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        start = self.start

        limit = self.limit

        count = self.count

        child_objects: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.child_objects, Unset):
            child_objects = []
            for child_objects_item_data in self.child_objects:
                child_objects_item = child_objects_item_data.to_dict()
                child_objects.append(child_objects_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if start is not UNSET:
            field_dict["start"] = start
        if limit is not UNSET:
            field_dict["limit"] = limit
        if count is not UNSET:
            field_dict["count"] = count
        if child_objects is not UNSET:
            field_dict["childObjects"] = child_objects

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.child_object_highlighting import ChildObjectHighlighting  # noqa: PLC0415

        d = dict(src_dict)
        start = d.pop("start", UNSET)

        limit = d.pop("limit", UNSET)

        count = d.pop("count", UNSET)

        _child_objects = d.pop("childObjects", UNSET)
        if _child_objects is None:
            _child_objects = null_as_unset(cls.__name__, "childObjects")
        child_objects: list[ChildObjectHighlighting] | Unset = UNSET
        if _child_objects is not UNSET:
            child_objects = []
            for child_objects_item_data in _child_objects:
                child_objects_item = ChildObjectHighlighting.from_dict(child_objects_item_data)

                child_objects.append(child_objects_item)

        child_object_type_highlighting = cls(
            start=start,
            limit=limit,
            count=count,
            child_objects=child_objects,
        )

        child_object_type_highlighting.additional_properties = d
        return child_object_type_highlighting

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

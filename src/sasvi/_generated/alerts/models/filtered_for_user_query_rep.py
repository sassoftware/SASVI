# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="FilteredForUserQueryRep")


@_attrs_define
class FilteredForUserQueryRep:
    """A filtered for user query representation.

    Attributes:
        user_id (str | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        start (int | Unset):
        limit (int | Unset):
    """

    user_id: str | Unset = UNSET
    filter_: str | Unset = UNSET
    sort_by: str | Unset = UNSET
    start: int | Unset = UNSET
    limit: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        user_id = self.user_id

        filter_ = self.filter_

        sort_by = self.sort_by

        start = self.start

        limit = self.limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if user_id is not UNSET:
            field_dict["userId"] = user_id
        if filter_ is not UNSET:
            field_dict["filter"] = filter_
        if sort_by is not UNSET:
            field_dict["sortBy"] = sort_by
        if start is not UNSET:
            field_dict["start"] = start
        if limit is not UNSET:
            field_dict["limit"] = limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        user_id = d.pop("userId", UNSET)

        filter_ = d.pop("filter", UNSET)

        sort_by = d.pop("sortBy", UNSET)

        start = d.pop("start", UNSET)

        limit = d.pop("limit", UNSET)

        filtered_for_user_query_rep = cls(
            user_id=user_id,
            filter_=filter_,
            sort_by=sort_by,
            start=start,
            limit=limit,
        )

        filtered_for_user_query_rep.additional_properties = d
        return filtered_for_user_query_rep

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

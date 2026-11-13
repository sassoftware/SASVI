# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ReportUserDetailsQueryRep")


@_attrs_define
class ReportUserDetailsQueryRep:
    """A report user details query representation.

    Attributes:
        userid (str | Unset):
        domain_id (str | Unset):
        strategy_id (str | Unset):
        queue_id (str | Unset):
        filter_ (str | Unset):
        sort_by (str | Unset):
        start (int | Unset):
        limit (int | Unset):
    """

    userid: str | Unset = UNSET
    domain_id: str | Unset = UNSET
    strategy_id: str | Unset = UNSET
    queue_id: str | Unset = UNSET
    filter_: str | Unset = UNSET
    sort_by: str | Unset = UNSET
    start: int | Unset = UNSET
    limit: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        userid = self.userid

        domain_id = self.domain_id

        strategy_id = self.strategy_id

        queue_id = self.queue_id

        filter_ = self.filter_

        sort_by = self.sort_by

        start = self.start

        limit = self.limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if userid is not UNSET:
            field_dict["userid"] = userid
        if domain_id is not UNSET:
            field_dict["domainId"] = domain_id
        if strategy_id is not UNSET:
            field_dict["strategyId"] = strategy_id
        if queue_id is not UNSET:
            field_dict["queueId"] = queue_id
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
        userid = d.pop("userid", UNSET)

        domain_id = d.pop("domainId", UNSET)

        strategy_id = d.pop("strategyId", UNSET)

        queue_id = d.pop("queueId", UNSET)

        filter_ = d.pop("filter", UNSET)

        sort_by = d.pop("sortBy", UNSET)

        start = d.pop("start", UNSET)

        limit = d.pop("limit", UNSET)

        report_user_details_query_rep = cls(
            userid=userid,
            domain_id=domain_id,
            strategy_id=strategy_id,
            queue_id=queue_id,
            filter_=filter_,
            sort_by=sort_by,
            start=start,
            limit=limit,
        )

        report_user_details_query_rep.additional_properties = d
        return report_user_details_query_rep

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

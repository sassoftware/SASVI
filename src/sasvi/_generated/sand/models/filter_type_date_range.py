# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.filter_type_date_range_accuracy import (
    FilterTypeDateRangeAccuracy,
    check_filter_type_date_range_accuracy,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="FilterTypeDateRange")


@_attrs_define
class FilterTypeDateRange:
    """Filters objects by values in date fields. Objects containing a date value in the specified field within the given
    range are included in the search results.

        Attributes:
            field (str | Unset): The name of the field to filter on.
            accuracy (FilterTypeDateRangeAccuracy | Unset): The accuracy of the date range parameters. The date values are
                adjusted to this accuracy level prior to the filter being applied. The default value is day.
            gt (datetime.datetime | Unset): The optional greater than range parameter as an ISO formatted date time string.
            gte (datetime.datetime | Unset): The optional greater than or equal to range parameter as an ISO formatted date
                time string.
            lt (datetime.datetime | Unset): The optional less than range parameter as an ISO formatted date time string.
            lte (datetime.datetime | Unset): The optional less than or equal to range parameter as an ISO formatted date
                time string.
    """

    field: str | Unset = UNSET
    accuracy: FilterTypeDateRangeAccuracy | Unset = UNSET
    gt: datetime.datetime | Unset = UNSET
    gte: datetime.datetime | Unset = UNSET
    lt: datetime.datetime | Unset = UNSET
    lte: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field = self.field

        accuracy: str | Unset = UNSET
        if not isinstance(self.accuracy, Unset):
            accuracy = self.accuracy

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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if field is not UNSET:
            field_dict["field"] = field
        if accuracy is not UNSET:
            field_dict["accuracy"] = accuracy
        if gt is not UNSET:
            field_dict["gt"] = gt
        if gte is not UNSET:
            field_dict["gte"] = gte
        if lt is not UNSET:
            field_dict["lt"] = lt
        if lte is not UNSET:
            field_dict["lte"] = lte

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field = d.pop("field", UNSET)

        _accuracy = d.pop("accuracy", UNSET)
        if _accuracy is None:
            _accuracy = null_as_unset(cls.__name__, "accuracy")
        accuracy: FilterTypeDateRangeAccuracy | Unset
        if isinstance(_accuracy, Unset):
            accuracy = UNSET
        else:
            accuracy = check_filter_type_date_range_accuracy(_accuracy)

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

        filter_type_date_range = cls(
            field=field,
            accuracy=accuracy,
            gt=gt,
            gte=gte,
            lt=lt,
            lte=lte,
        )

        filter_type_date_range.additional_properties = d
        return filter_type_date_range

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visualization_request_type import (
    VisualizationRequestType,
    check_visualization_request_type,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.object_type_fields import ObjectTypeFields
    from ..models.visualization_request_order import VisualizationRequestOrder
    from ..models.visualization_response_type_summary_result import (
        VisualizationResponseTypeSummaryResult,
    )


T = TypeVar("T", bound="VisualizationResponseTypeSummary")


@_attrs_define
class VisualizationResponseTypeSummary:
    """The response parameters for the Summary visualization that returns a page of summary objects, one for each object
    found in the search. In order to get more meaningful information returned in each summary object, an administrator
    is required to configure the fields and highlighting sections for each type via the /admin/config endpoint. Clients
    can optionally specify a set of fields for each type using the 'fields' property.

        Attributes:
            type_ (VisualizationRequestType | Unset): The type of visualization. The value of this property determines which
                other properties are expected.
            start (int | Unset): The number of the first hit to include in the page of results. The very first hit is number
                1, which is assumed if the parameter is missing from the request.
            limit (int | Unset): The maximum number of hits to include in the page of results. The minimum acceptable value
                is 1 and the maximum is 2000. The default value is 50, which is assumed if the parameter is missing from the
                request.
            order (VisualizationRequestOrder | Unset): The means by which the search results are to be ordered.
            fields (list[ObjectTypeFields] | Unset): The set of fields to return grouped by object type. This overrides the
                fields configured by an administrator.
            hit_count (int | Unset): The total number of objects that matched the search criteria.
            results (list[VisualizationResponseTypeSummaryResult] | Unset): The result objects for the requested page of
                hits.
    """

    type_: VisualizationRequestType | Unset = UNSET
    start: int | Unset = UNSET
    limit: int | Unset = UNSET
    order: VisualizationRequestOrder | Unset = UNSET
    fields: list[ObjectTypeFields] | Unset = UNSET
    hit_count: int | Unset = UNSET
    results: list[VisualizationResponseTypeSummaryResult] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        start = self.start

        limit = self.limit

        order: dict[str, Any] | Unset = UNSET
        if not isinstance(self.order, Unset):
            order = self.order.to_dict()

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

        hit_count = self.hit_count

        results: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.results, Unset):
            results = []
            for results_item_data in self.results:
                results_item = results_item_data.to_dict()
                results.append(results_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if start is not UNSET:
            field_dict["start"] = start
        if limit is not UNSET:
            field_dict["limit"] = limit
        if order is not UNSET:
            field_dict["order"] = order
        if fields is not UNSET:
            field_dict["fields"] = fields
        if hit_count is not UNSET:
            field_dict["hitCount"] = hit_count
        if results is not UNSET:
            field_dict["results"] = results

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.object_type_fields import ObjectTypeFields  # noqa: PLC0415
        from ..models.visualization_request_order import VisualizationRequestOrder  # noqa: PLC0415
        from ..models.visualization_response_type_summary_result import (
            VisualizationResponseTypeSummaryResult,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: VisualizationRequestType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_visualization_request_type(_type_)

        start = d.pop("start", UNSET)

        limit = d.pop("limit", UNSET)

        _order = d.pop("order", UNSET)
        if _order is None:
            _order = null_as_unset(cls.__name__, "order")
        order: VisualizationRequestOrder | Unset
        if isinstance(_order, Unset):
            order = UNSET
        else:
            order = VisualizationRequestOrder.from_dict(_order)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[ObjectTypeFields] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = ObjectTypeFields.from_dict(fields_item_data)

                fields.append(fields_item)

        hit_count = d.pop("hitCount", UNSET)

        _results = d.pop("results", UNSET)
        if _results is None:
            _results = null_as_unset(cls.__name__, "results")
        results: list[VisualizationResponseTypeSummaryResult] | Unset = UNSET
        if _results is not UNSET:
            results = []
            for results_item_data in _results:
                results_item = VisualizationResponseTypeSummaryResult.from_dict(results_item_data)

                results.append(results_item)

        visualization_response_type_summary = cls(
            type_=type_,
            start=start,
            limit=limit,
            order=order,
            fields=fields,
            hit_count=hit_count,
            results=results,
        )

        visualization_response_type_summary.additional_properties = d
        return visualization_response_type_summary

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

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
    from ..models.visualization_response_type_table_column import (
        VisualizationResponseTypeTableColumn,
    )


T = TypeVar("T", bound="VisualizationResponseTypeTable")


@_attrs_define
class VisualizationResponseTypeTable:
    """The response parameters for the Table visualization that returns the objects found in the search as a table where
    columns are fields and rows are hits. When results are viewed for multiple types, only the type and label columns
    are shown but a configurable number of columns are shown when viewing results of a single type. In order to get more
    meaningful information returned in each table object, an administrator is required to configure the columns for each
    type via the /admin/config endpoint. Clients can optionally specify a set of fields for each type using the 'fields'
    property. In this case, a single column will be returned for fields with the same name and type. If one of those
    fields is masked, all of the values for that column are masked.

        Attributes:
            type_ (VisualizationRequestType | Unset): The type of visualization. The value of this property determines which
                other properties are expected.
            start (int | Unset): The number of the first hit to include in the page of results. The very first hit is number
                1, which is assumed if the parameter is missing from the request.
            limit (int | Unset): The maximum number of hits to include in the page of results. The minimum acceptable value
                is 1 and the maximum is 500. The default value is 50, which is assumed if the parameter is missing from the
                request.
            order (VisualizationRequestOrder | Unset): The means by which the search results are to be ordered.
            fields (list[ObjectTypeFields] | Unset): The set of fields to return grouped by object type. This overrides the
                fields configured by an administrator.
            hit_count (int | Unset): The total number of objects that matched the search criteria.
            column_headings (list[VisualizationResponseTypeTableColumn] | Unset): The columns for the requested page of
                hits.
            data (list[Any] | Unset): The row data for the requested page of hits. Each array entry represents a single row
                as a map keyed by field name (matching up with the column headings). All rows have an id data entry for their
                unique identifier. Rows relating to resolved entities have an additional, compoundValues data entry for their
                unique set of compound values.
    """

    type_: VisualizationRequestType | Unset = UNSET
    start: int | Unset = UNSET
    limit: int | Unset = UNSET
    order: VisualizationRequestOrder | Unset = UNSET
    fields: list[ObjectTypeFields] | Unset = UNSET
    hit_count: int | Unset = UNSET
    column_headings: list[VisualizationResponseTypeTableColumn] | Unset = UNSET
    data: list[Any] | Unset = UNSET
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

        column_headings: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.column_headings, Unset):
            column_headings = []
            for column_headings_item_data in self.column_headings:
                column_headings_item = column_headings_item_data.to_dict()
                column_headings.append(column_headings_item)

        data: list[Any] | Unset = UNSET
        if not isinstance(self.data, Unset):
            data = self.data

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
        if column_headings is not UNSET:
            field_dict["columnHeadings"] = column_headings
        if data is not UNSET:
            field_dict["data"] = data

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.object_type_fields import ObjectTypeFields  # noqa: PLC0415
        from ..models.visualization_request_order import VisualizationRequestOrder  # noqa: PLC0415
        from ..models.visualization_response_type_table_column import (
            VisualizationResponseTypeTableColumn,  # noqa: PLC0415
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

        _column_headings = d.pop("columnHeadings", UNSET)
        if _column_headings is None:
            _column_headings = null_as_unset(cls.__name__, "columnHeadings")
        column_headings: list[VisualizationResponseTypeTableColumn] | Unset = UNSET
        if _column_headings is not UNSET:
            column_headings = []
            for column_headings_item_data in _column_headings:
                column_headings_item = VisualizationResponseTypeTableColumn.from_dict(
                    column_headings_item_data
                )

                column_headings.append(column_headings_item)

        data = cast(list[Any], d.pop("data", UNSET))

        visualization_response_type_table = cls(
            type_=type_,
            start=start,
            limit=limit,
            order=order,
            fields=fields,
            hit_count=hit_count,
            column_headings=column_headings,
            data=data,
        )

        visualization_response_type_table.additional_properties = d
        return visualization_response_type_table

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

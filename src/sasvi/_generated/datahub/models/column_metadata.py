# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.column_data_type import ColumnDataType, check_column_data_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

T = TypeVar("T", bound="ColumnMetadata")


@_attrs_define
class ColumnMetadata:
    """The metadata for a data store table.

    Attributes:
        data_type (ColumnDataType | Unset): The enum for all the column data types.
        name (str | Unset): The column name.
        length (int | Unset): The column length.
        precision (int | Unset): The precision of the column.
        scale (int | Unset): The scale of the column.
        required (bool | Unset): Specifies whether the value in the column is a required value. Set to True if the value
            is required.
        primary_key_column (bool | Unset): Specifies whether the column is a primary key. Set to True if the column is a
            primary key.
        ordinal_position (int | Unset): The ordinal position of the column.
        primary_key_seq_no (int | Unset): The primary key sequence number.
    """

    data_type: ColumnDataType | Unset = UNSET
    name: str | Unset = UNSET
    length: int | Unset = UNSET
    precision: int | Unset = UNSET
    scale: int | Unset = UNSET
    required: bool | Unset = UNSET
    primary_key_column: bool | Unset = UNSET
    ordinal_position: int | Unset = UNSET
    primary_key_seq_no: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data_type: str | Unset = UNSET
        if not isinstance(self.data_type, Unset):
            data_type = self.data_type

        name = self.name

        length = self.length

        precision = self.precision

        scale = self.scale

        required = self.required

        primary_key_column = self.primary_key_column

        ordinal_position = self.ordinal_position

        primary_key_seq_no = self.primary_key_seq_no

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if data_type is not UNSET:
            field_dict["dataType"] = data_type
        if name is not UNSET:
            field_dict["name"] = name
        if length is not UNSET:
            field_dict["length"] = length
        if precision is not UNSET:
            field_dict["precision"] = precision
        if scale is not UNSET:
            field_dict["scale"] = scale
        if required is not UNSET:
            field_dict["required"] = required
        if primary_key_column is not UNSET:
            field_dict["primaryKeyColumn"] = primary_key_column
        if ordinal_position is not UNSET:
            field_dict["ordinalPosition"] = ordinal_position
        if primary_key_seq_no is not UNSET:
            field_dict["primaryKeySeqNo"] = primary_key_seq_no

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _data_type = d.pop("dataType", UNSET)
        if _data_type is None:
            _data_type = null_as_unset(cls.__name__, "dataType")
        data_type: ColumnDataType | Unset
        if isinstance(_data_type, Unset):
            data_type = UNSET
        else:
            data_type = check_column_data_type(_data_type)

        name = d.pop("name", UNSET)

        length = d.pop("length", UNSET)

        precision = d.pop("precision", UNSET)

        scale = d.pop("scale", UNSET)

        required = d.pop("required", UNSET)

        primary_key_column = d.pop("primaryKeyColumn", UNSET)

        ordinal_position = d.pop("ordinalPosition", UNSET)

        primary_key_seq_no = d.pop("primaryKeySeqNo", UNSET)

        column_metadata = cls(
            data_type=data_type,
            name=name,
            length=length,
            precision=precision,
            scale=scale,
            required=required,
            primary_key_column=primary_key_column,
            ordinal_position=ordinal_position,
            primary_key_seq_no=primary_key_seq_no,
        )

        column_metadata.additional_properties = d
        return column_metadata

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

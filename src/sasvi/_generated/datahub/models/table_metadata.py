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
    from ..models.column_metadata import ColumnMetadata


T = TypeVar("T", bound="TableMetadata")


@_attrs_define
class TableMetadata:
    """The metadata for a data store table.

    Attributes:
        type_ (str | Unset): The type of database.
        name (str | Unset): The name of the table.
        schema (str | Unset): The database schema.
        data_store_name (str | Unset): The name of the data store.
        database_product_name (str | Unset): The name of the database.
        selectable (bool | Unset): Specifies whether the table is selectable. Set to True if the table is selectable and
            False if it is not selectable.
        columns (list[ColumnMetadata] | Unset): A list of all column metadata for the table.
    """

    type_: str | Unset = UNSET
    name: str | Unset = UNSET
    schema: str | Unset = UNSET
    data_store_name: str | Unset = UNSET
    database_product_name: str | Unset = UNSET
    selectable: bool | Unset = UNSET
    columns: list[ColumnMetadata] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        name = self.name

        schema = self.schema

        data_store_name = self.data_store_name

        database_product_name = self.database_product_name

        selectable = self.selectable

        columns: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.columns, Unset):
            columns = []
            for columns_item_data in self.columns:
                columns_item = columns_item_data.to_dict()
                columns.append(columns_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["type"] = type_
        if name is not UNSET:
            field_dict["name"] = name
        if schema is not UNSET:
            field_dict["schema"] = schema
        if data_store_name is not UNSET:
            field_dict["dataStoreName"] = data_store_name
        if database_product_name is not UNSET:
            field_dict["databaseProductName"] = database_product_name
        if selectable is not UNSET:
            field_dict["selectable"] = selectable
        if columns is not UNSET:
            field_dict["columns"] = columns

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.column_metadata import ColumnMetadata  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type", UNSET)

        name = d.pop("name", UNSET)

        schema = d.pop("schema", UNSET)

        data_store_name = d.pop("dataStoreName", UNSET)

        database_product_name = d.pop("databaseProductName", UNSET)

        selectable = d.pop("selectable", UNSET)

        _columns = d.pop("columns", UNSET)
        if _columns is None:
            _columns = null_as_unset(cls.__name__, "columns")
        columns: list[ColumnMetadata] | Unset = UNSET
        if _columns is not UNSET:
            columns = []
            for columns_item_data in _columns:
                columns_item = ColumnMetadata.from_dict(columns_item_data)

                columns.append(columns_item)

        table_metadata = cls(
            type_=type_,
            name=name,
            schema=schema,
            data_store_name=data_store_name,
            database_product_name=database_product_name,
            selectable=selectable,
            columns=columns,
        )

        table_metadata.additional_properties = d
        return table_metadata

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

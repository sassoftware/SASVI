# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.entity_type_summary_type import EntityTypeSummaryType, check_entity_type_summary_type
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.entity_type_field import EntityTypeField


T = TypeVar("T", bound="EntityTypeSummary")


@_attrs_define
class EntityTypeSummary:
    """A short summary of an entity type.

    Attributes:
        id (int | Unset): The primary key that uniquely identifies this entity type.
        label (str | Unset): The locale neutral label for this entity type.
        name (str | Unset): The name of this entity type.
        data_store_name (str | Unset): The name of the data store where this type of entity is stored.
        table_name (str | Unset): The name of the database table where this type of entity is stored.
        system_reserved (bool | Unset): Indicates whether this entity is reserved for internal use only.
        valid_from_field_name (str | Unset): The name of the field that contains the validFrom date/time value.
        type_ (EntityTypeSummaryType | Unset): Indicates whether this entity is managed internally or if it resides in
            an external read-only database.
        marker_color (str | Unset): The color that is used to display the marker for this entity on a map.
        indexed_for_search (bool | Unset): Indicates whether this entity should be indexed for search.
        fields (list[EntityTypeField] | Unset): An array that contains the fields that are associated with this entity
            type.
        parent_name (str | Unset): The name of parent entity type for this entity type.
        allow_element_group_root_assignment (bool | Unset): Indicates whether this entity can be used as an element
            group root.
    """

    id: int | Unset = UNSET
    label: str | Unset = UNSET
    name: str | Unset = UNSET
    data_store_name: str | Unset = UNSET
    table_name: str | Unset = UNSET
    system_reserved: bool | Unset = UNSET
    valid_from_field_name: str | Unset = UNSET
    type_: EntityTypeSummaryType | Unset = UNSET
    marker_color: str | Unset = UNSET
    indexed_for_search: bool | Unset = UNSET
    fields: list[EntityTypeField] | Unset = UNSET
    parent_name: str | Unset = UNSET
    allow_element_group_root_assignment: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        label = self.label

        name = self.name

        data_store_name = self.data_store_name

        table_name = self.table_name

        system_reserved = self.system_reserved

        valid_from_field_name = self.valid_from_field_name

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_

        marker_color = self.marker_color

        indexed_for_search = self.indexed_for_search

        fields: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = []
            for fields_item_data in self.fields:
                fields_item = fields_item_data.to_dict()
                fields.append(fields_item)

        parent_name = self.parent_name

        allow_element_group_root_assignment = self.allow_element_group_root_assignment

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if label is not UNSET:
            field_dict["label"] = label
        if name is not UNSET:
            field_dict["name"] = name
        if data_store_name is not UNSET:
            field_dict["dataStoreName"] = data_store_name
        if table_name is not UNSET:
            field_dict["tableName"] = table_name
        if system_reserved is not UNSET:
            field_dict["systemReserved"] = system_reserved
        if valid_from_field_name is not UNSET:
            field_dict["validFromFieldName"] = valid_from_field_name
        if type_ is not UNSET:
            field_dict["type"] = type_
        if marker_color is not UNSET:
            field_dict["markerColor"] = marker_color
        if indexed_for_search is not UNSET:
            field_dict["indexedForSearch"] = indexed_for_search
        if fields is not UNSET:
            field_dict["fields"] = fields
        if parent_name is not UNSET:
            field_dict["parentName"] = parent_name
        if allow_element_group_root_assignment is not UNSET:
            field_dict["allowElementGroupRootAssignment"] = allow_element_group_root_assignment

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.entity_type_field import EntityTypeField  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        label = d.pop("label", UNSET)

        name = d.pop("name", UNSET)

        data_store_name = d.pop("dataStoreName", UNSET)

        table_name = d.pop("tableName", UNSET)

        system_reserved = d.pop("systemReserved", UNSET)

        valid_from_field_name = d.pop("validFromFieldName", UNSET)

        _type_ = d.pop("type", UNSET)
        if _type_ is None:
            _type_ = null_as_unset(cls.__name__, "type")
        type_: EntityTypeSummaryType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = check_entity_type_summary_type(_type_)

        marker_color = d.pop("markerColor", UNSET)

        indexed_for_search = d.pop("indexedForSearch", UNSET)

        _fields = d.pop("fields", UNSET)
        if _fields is None:
            _fields = null_as_unset(cls.__name__, "fields")
        fields: list[EntityTypeField] | Unset = UNSET
        if _fields is not UNSET:
            fields = []
            for fields_item_data in _fields:
                fields_item = EntityTypeField.from_dict(fields_item_data)

                fields.append(fields_item)

        parent_name = d.pop("parentName", UNSET)

        allow_element_group_root_assignment = d.pop("allowElementGroupRootAssignment", UNSET)

        entity_type_summary = cls(
            id=id,
            label=label,
            name=name,
            data_store_name=data_store_name,
            table_name=table_name,
            system_reserved=system_reserved,
            valid_from_field_name=valid_from_field_name,
            type_=type_,
            marker_color=marker_color,
            indexed_for_search=indexed_for_search,
            fields=fields,
            parent_name=parent_name,
            allow_element_group_root_assignment=allow_element_group_root_assignment,
        )

        entity_type_summary.additional_properties = d
        return entity_type_summary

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

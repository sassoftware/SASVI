# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Historyinfo")


@_attrs_define
class Historyinfo:
    """Represents additional information about a historical version of a document. For example, showing that a change
    occurred to an insight.

        Attributes:
            history_info_id (int | Unset): The ID for this additional history information record.
            item_ref_id (str | Unset): The ID of the object that this additional history information references. For
                example, this could be the ID of a file association.
            item_type (str | Unset): The type of object that this additional history information references.
            item_label (str | Unset): A label for the object that this additional history information references.
            operation (str | Unset): Represents the generic type of operation that this additional history information
                references.
            owner_type (str | Unset): The object type of the document to which this additional history information belongs.
            owner_id (str | Unset): The ID of the document to which this additional history information belongs.
            owner_version (str | Unset): The version of the document to which this additional history information belongs.
    """

    history_info_id: int | Unset = UNSET
    item_ref_id: str | Unset = UNSET
    item_type: str | Unset = UNSET
    item_label: str | Unset = UNSET
    operation: str | Unset = UNSET
    owner_type: str | Unset = UNSET
    owner_id: str | Unset = UNSET
    owner_version: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        history_info_id = self.history_info_id

        item_ref_id = self.item_ref_id

        item_type = self.item_type

        item_label = self.item_label

        operation = self.operation

        owner_type = self.owner_type

        owner_id = self.owner_id

        owner_version = self.owner_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if history_info_id is not UNSET:
            field_dict["historyInfoId"] = history_info_id
        if item_ref_id is not UNSET:
            field_dict["itemRefId"] = item_ref_id
        if item_type is not UNSET:
            field_dict["itemType"] = item_type
        if item_label is not UNSET:
            field_dict["itemLabel"] = item_label
        if operation is not UNSET:
            field_dict["operation"] = operation
        if owner_type is not UNSET:
            field_dict["ownerType"] = owner_type
        if owner_id is not UNSET:
            field_dict["ownerId"] = owner_id
        if owner_version is not UNSET:
            field_dict["ownerVersion"] = owner_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        history_info_id = d.pop("historyInfoId", UNSET)

        item_ref_id = d.pop("itemRefId", UNSET)

        item_type = d.pop("itemType", UNSET)

        item_label = d.pop("itemLabel", UNSET)

        operation = d.pop("operation", UNSET)

        owner_type = d.pop("ownerType", UNSET)

        owner_id = d.pop("ownerId", UNSET)

        owner_version = d.pop("ownerVersion", UNSET)

        historyinfo = cls(
            history_info_id=history_info_id,
            item_ref_id=item_ref_id,
            item_type=item_type,
            item_label=item_label,
            operation=operation,
            owner_type=owner_type,
            owner_id=owner_id,
            owner_version=owner_version,
        )

        historyinfo.additional_properties = d
        return historyinfo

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

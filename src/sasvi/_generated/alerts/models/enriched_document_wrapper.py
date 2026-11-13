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
    from ..models.field_values import FieldValues


T = TypeVar("T", bound="EnrichedDocumentWrapper")


@_attrs_define
class EnrichedDocumentWrapper:
    """An enriched document wrapper representation.

    Attributes:
        object_type_name (str | Unset):
        object_type_id (float | Unset):
        object_type_version (int | Unset):
        id (str | Unset):
        field_values (FieldValues | Unset): A field values representation.
        display_label (str | Unset):
        created_at (str | Unset):
        last_update_at (str | Unset):
        valid_from (str | Unset):
    """

    object_type_name: str | Unset = UNSET
    object_type_id: float | Unset = UNSET
    object_type_version: int | Unset = UNSET
    id: str | Unset = UNSET
    field_values: FieldValues | Unset = UNSET
    display_label: str | Unset = UNSET
    created_at: str | Unset = UNSET
    last_update_at: str | Unset = UNSET
    valid_from: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        object_type_name = self.object_type_name

        object_type_id = self.object_type_id

        object_type_version = self.object_type_version

        id = self.id

        field_values: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_values, Unset):
            field_values = self.field_values.to_dict()

        display_label = self.display_label

        created_at = self.created_at

        last_update_at = self.last_update_at

        valid_from = self.valid_from

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if object_type_name is not UNSET:
            field_dict["objectTypeName"] = object_type_name
        if object_type_id is not UNSET:
            field_dict["objectTypeId"] = object_type_id
        if object_type_version is not UNSET:
            field_dict["objectTypeVersion"] = object_type_version
        if id is not UNSET:
            field_dict["id"] = id
        if field_values is not UNSET:
            field_dict["fieldValues"] = field_values
        if display_label is not UNSET:
            field_dict["displayLabel"] = display_label
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if last_update_at is not UNSET:
            field_dict["lastUpdateAt"] = last_update_at
        if valid_from is not UNSET:
            field_dict["validFrom"] = valid_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.field_values import FieldValues  # noqa: PLC0415

        d = dict(src_dict)
        object_type_name = d.pop("objectTypeName", UNSET)

        object_type_id = d.pop("objectTypeId", UNSET)

        object_type_version = d.pop("objectTypeVersion", UNSET)

        id = d.pop("id", UNSET)

        _field_values = d.pop("fieldValues", UNSET)
        if _field_values is None:
            _field_values = null_as_unset(cls.__name__, "fieldValues")
        field_values: FieldValues | Unset
        if isinstance(_field_values, Unset):
            field_values = UNSET
        else:
            field_values = FieldValues.from_dict(_field_values)

        display_label = d.pop("displayLabel", UNSET)

        created_at = d.pop("createdAt", UNSET)

        last_update_at = d.pop("lastUpdateAt", UNSET)

        valid_from = d.pop("validFrom", UNSET)

        enriched_document_wrapper = cls(
            object_type_name=object_type_name,
            object_type_id=object_type_id,
            object_type_version=object_type_version,
            id=id,
            field_values=field_values,
            display_label=display_label,
            created_at=created_at,
            last_update_at=last_update_at,
            valid_from=valid_from,
        )

        enriched_document_wrapper.additional_properties = d
        return enriched_document_wrapper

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

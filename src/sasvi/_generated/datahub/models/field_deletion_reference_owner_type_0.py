# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.field_deletion_reference_owner_type_0_storage import (
    FieldDeletionReferenceOwnerType0Storage,
    check_field_deletion_reference_owner_type_0_storage,
)
from ..models.field_deletion_reference_owner_type_0_type import (
    FieldDeletionReferenceOwnerType0Type,
    check_field_deletion_reference_owner_type_0_type,
)

T = TypeVar("T", bound="FieldDeletionReferenceOwnerType0")


@_attrs_define
class FieldDeletionReferenceOwnerType0:
    """The data-object context of the referenced metadata. Null for global page templates or
    Object Managers, or when an associated condition owner is outside of the inspected family.
    For entity views configured on a parent, this identifies the parent even when the
    referenced field belongs to a child. Transactions use external storage.

        Attributes:
            type_ (FieldDeletionReferenceOwnerType0Type): The kind of data object that owns the referenced configuration.
            name (str): The technical owner name. Relationships use their qualified name.
            storage (FieldDeletionReferenceOwnerType0Storage): Whether Data Hub manages the owner's data or accesses an
                external source.
    """

    type_: FieldDeletionReferenceOwnerType0Type
    name: str
    storage: FieldDeletionReferenceOwnerType0Storage
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str = self.type_

        name = self.name

        storage: str = self.storage

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "type": type_,
            "name": name,
            "storage": storage,
        })

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = check_field_deletion_reference_owner_type_0_type(d.pop("type"))

        name = d.pop("name")

        storage = check_field_deletion_reference_owner_type_0_storage(d.pop("storage"))

        field_deletion_reference_owner_type_0 = cls(
            type_=type_,
            name=name,
            storage=storage,
        )

        field_deletion_reference_owner_type_0.additional_properties = d
        return field_deletion_reference_owner_type_0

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

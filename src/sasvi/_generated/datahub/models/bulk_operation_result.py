# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_operation_result_operation import (
    BulkOperationResultOperation,
    check_bulk_operation_result_operation,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.sas_collection import SasCollection


T = TypeVar("T", bound="BulkOperationResult")


@_attrs_define
class BulkOperationResult:
    """When performing a bulk Insert or Update operation on documents, this type represents the result from that operation
    for an individual document. The result is either success or failure. If the error property is present, the operation
    failed. If there is no value in the error property, the operation was successful.

        Attributes:
            id (str | Unset): The ID for the document.
            entity_type (str | Unset): The entity type of the document.
            operation (BulkOperationResultOperation | Unset): The type of operation being performed for the document.
            error (SasCollection | Unset): This is a base schema that is used to define paginated collections of resources.
                It is based on http://{SAS API Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can
                extend this base schema by adding an "items" array property.
    """

    id: str | Unset = UNSET
    entity_type: str | Unset = UNSET
    operation: BulkOperationResultOperation | Unset = UNSET
    error: SasCollection | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        entity_type = self.entity_type

        operation: str | Unset = UNSET
        if not isinstance(self.operation, Unset):
            operation = self.operation

        error: dict[str, Any] | Unset = UNSET
        if not isinstance(self.error, Unset):
            error = self.error.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if entity_type is not UNSET:
            field_dict["entityType"] = entity_type
        if operation is not UNSET:
            field_dict["operation"] = operation
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sas_collection import SasCollection  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        entity_type = d.pop("entityType", UNSET)

        _operation = d.pop("operation", UNSET)
        if _operation is None:
            _operation = null_as_unset(cls.__name__, "operation")
        operation: BulkOperationResultOperation | Unset
        if isinstance(_operation, Unset):
            operation = UNSET
        else:
            operation = check_bulk_operation_result_operation(_operation)

        _error = d.pop("error", UNSET)
        if _error is None:
            _error = null_as_unset(cls.__name__, "error")
        error: SasCollection | Unset
        if isinstance(_error, Unset):
            error = UNSET
        else:
            error = SasCollection.from_dict(_error)

        bulk_operation_result = cls(
            id=id,
            entity_type=entity_type,
            operation=operation,
            error=error,
        )

        bulk_operation_result.additional_properties = d
        return bulk_operation_result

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

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.link_bulk_operation_result_operation import (
    LinkBulkOperationResultOperation,
    check_link_bulk_operation_result_operation,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.sas_collection import SasCollection


T = TypeVar("T", bound="LinkBulkOperationResult")


@_attrs_define
class LinkBulkOperationResult:
    """When performing a bulk Insert or Update operation on links, this type represents the result from that operation for
    an individual link. The result is either success or failure. If the error property is present, the operation failed.
    If there is no value in the error property, the operation was successful.

        Attributes:
            id (str | Unset): The ID for the link object that connects the "from" and "to" documents.
            from_entity_type (str | Unset): The entity type of the "from" document.
            from_id (str | Unset): The ID for the "from" document.
            to_entity_type (str | Unset): The entity type of the "to" document.
            to_id (str | Unset): The ID for the "to" document.
            relationship_type_name (str | Unset): The relationship type name of the link.
            operation (LinkBulkOperationResultOperation | Unset): The type of operation being performed for the link.
            error (SasCollection | Unset): This is a base schema that is used to define paginated collections of resources.
                It is based on http://{SAS API Portal}/reference/schema/baseCollection/v2/baseCollection2.json. Other APIs can
                extend this base schema by adding an "items" array property.
    """

    id: str | Unset = UNSET
    from_entity_type: str | Unset = UNSET
    from_id: str | Unset = UNSET
    to_entity_type: str | Unset = UNSET
    to_id: str | Unset = UNSET
    relationship_type_name: str | Unset = UNSET
    operation: LinkBulkOperationResultOperation | Unset = UNSET
    error: SasCollection | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        from_entity_type = self.from_entity_type

        from_id = self.from_id

        to_entity_type = self.to_entity_type

        to_id = self.to_id

        relationship_type_name = self.relationship_type_name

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
        if from_entity_type is not UNSET:
            field_dict["fromEntityType"] = from_entity_type
        if from_id is not UNSET:
            field_dict["fromId"] = from_id
        if to_entity_type is not UNSET:
            field_dict["toEntityType"] = to_entity_type
        if to_id is not UNSET:
            field_dict["toId"] = to_id
        if relationship_type_name is not UNSET:
            field_dict["relationshipTypeName"] = relationship_type_name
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

        from_entity_type = d.pop("fromEntityType", UNSET)

        from_id = d.pop("fromId", UNSET)

        to_entity_type = d.pop("toEntityType", UNSET)

        to_id = d.pop("toId", UNSET)

        relationship_type_name = d.pop("relationshipTypeName", UNSET)

        _operation = d.pop("operation", UNSET)
        if _operation is None:
            _operation = null_as_unset(cls.__name__, "operation")
        operation: LinkBulkOperationResultOperation | Unset
        if isinstance(_operation, Unset):
            operation = UNSET
        else:
            operation = check_link_bulk_operation_result_operation(_operation)

        _error = d.pop("error", UNSET)
        if _error is None:
            _error = null_as_unset(cls.__name__, "error")
        error: SasCollection | Unset
        if isinstance(_error, Unset):
            error = UNSET
        else:
            error = SasCollection.from_dict(_error)

        link_bulk_operation_result = cls(
            id=id,
            from_entity_type=from_entity_type,
            from_id=from_id,
            to_entity_type=to_entity_type,
            to_id=to_id,
            relationship_type_name=relationship_type_name,
            operation=operation,
            error=error,
        )

        link_bulk_operation_result.additional_properties = d
        return link_bulk_operation_result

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

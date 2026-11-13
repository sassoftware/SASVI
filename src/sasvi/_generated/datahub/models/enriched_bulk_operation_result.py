# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.enriched_bulk_operation_result_operation import (
    EnrichedBulkOperationResultOperation,
    check_enriched_bulk_operation_result_operation,
)
from .._tolerant import null_as_unset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.enriched_document import EnrichedDocument
    from ..models.sas_error import SasError


T = TypeVar("T", bound="EnrichedBulkOperationResult")


@_attrs_define
class EnrichedBulkOperationResult:
    """The result of a bulk patch operation on a single document, optionally enriched with the full document
    representation. On success, `id`, `entityType`, `operation`, and optionally `document` are populated. On failure,
    `error` is populated with details about the failure.

        Attributes:
            id (str | Unset): The ID of the document that was affected by the operation.
            entity_type (str | Unset): The entity type name of the document.
            operation (EnrichedBulkOperationResultOperation | Unset): The operation that was performed.
            error (SasError | Unset): The representation of an error. This schema is based on http://{SAS API
                Portal}/reference/schema/application/vnd.sas.error/v2/error2.json.
            document (EnrichedDocument | Unset): The actual data that is associated with a particular Entity Type. Entity
                Types are the metadata and Documents are the data. The document is "enriched" with additional data such as
                comments, insights, and workspaces.
    """

    id: str | Unset = UNSET
    entity_type: str | Unset = UNSET
    operation: EnrichedBulkOperationResultOperation | Unset = UNSET
    error: SasError | Unset = UNSET
    document: EnrichedDocument | Unset = UNSET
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

        document: dict[str, Any] | Unset = UNSET
        if not isinstance(self.document, Unset):
            document = self.document.to_dict()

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
        if document is not UNSET:
            field_dict["document"] = document

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.enriched_document import EnrichedDocument  # noqa: PLC0415
        from ..models.sas_error import SasError  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id", UNSET)

        entity_type = d.pop("entityType", UNSET)

        _operation = d.pop("operation", UNSET)
        if _operation is None:
            _operation = null_as_unset(cls.__name__, "operation")
        operation: EnrichedBulkOperationResultOperation | Unset
        if isinstance(_operation, Unset):
            operation = UNSET
        else:
            operation = check_enriched_bulk_operation_result_operation(_operation)

        _error = d.pop("error", UNSET)
        if _error is None:
            _error = null_as_unset(cls.__name__, "error")
        error: SasError | Unset
        if isinstance(_error, Unset):
            error = UNSET
        else:
            error = SasError.from_dict(_error)

        _document = d.pop("document", UNSET)
        if _document is None:
            _document = null_as_unset(cls.__name__, "document")
        document: EnrichedDocument | Unset
        if isinstance(_document, Unset):
            document = UNSET
        else:
            document = EnrichedDocument.from_dict(_document)

        enriched_bulk_operation_result = cls(
            id=id,
            entity_type=entity_type,
            operation=operation,
            error=error,
            document=document,
        )

        enriched_bulk_operation_result.additional_properties = d
        return enriched_bulk_operation_result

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

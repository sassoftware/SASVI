# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Field-value and identity metadata helpers for the document runtime.

Extracts document identifiers, labels, and type names from generated snapshots
and builds serialized field-value payloads for Data Hub document updates.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, cast

from ._entity_metadata import EntityFieldInfo, entity_type_fields, serialize_field_values
from ._generated.datahub.models.document_field_values import DocumentFieldValues
from ._generated.datahub.models.enriched_document import EnrichedDocument
from ._generated.datahub.models.entity_type import EntityType
from ._generated.datahub.types import UNSET, Unset
from .errors import DocumentNotFoundError, DocumentOperationError

DocumentRuntimeError = DocumentOperationError


def _missing_error(message: str) -> DocumentNotFoundError:
    """Build the typed error for a resource the runtime expected to exist.

    Args:
        message: What was looked for and where.

    Returns:
        The not-found error, carrying ``status_code=404``.
    """
    # A missing attachment, image, sheet or document raised the plain
    # operation error with no status, so a caller handling "gone" with
    # ``except NotFoundError`` (the contract comments and relationship links
    # honour) did not catch it and could not tell "deleted by a colleague" from
    # a failed request.
    return DocumentNotFoundError(message, status_code=404)


def _source_type_refusal(operation: str, target: str, subject: str) -> DocumentOperationError:
    """Build the error for a write to a document whose entity type is SOURCE.

    Args:
        operation: What was attempted, such as ``"update"``.
        target: What it was attempted on, for the message.
        subject: The SOURCE entity type as the message should name it.

    Returns:
        The operation error, with the one wording every write site uses.
    """
    return DocumentOperationError(
        f"Cannot {operation} {target}: {subject} is a SOURCE entity type. "
        "Visual Investigator only supports create, update, and delete for MANAGED entity types."
    )


def _field_values(snapshot: Any) -> dict[str, Any]:
    field_values = getattr(snapshot, "field_values", UNSET)
    if isinstance(field_values, Unset):
        return {}
    return dict(field_values.additional_properties)


def _snapshot_version(snapshot: EnrichedDocument) -> int | None:
    version = _field_values(snapshot).get("version")
    return version if isinstance(version, int) else None


def _document_identifier(snapshot: Any) -> str | None:
    identifier = getattr(snapshot, "id", UNSET)
    if identifier is UNSET:
        field_values = _field_values(snapshot)
        for key, value in field_values.items():
            if key.endswith("_id") and isinstance(value, str) and value:
                return value
        return None
    return cast(str, identifier)


def _field_write_block_reason(field_info: EntityFieldInfo) -> str:
    if field_info.read_only:
        return "it is read-only"
    if field_info.system_reserved:
        return "it is system-reserved"
    if field_info.auto_generated:
        return "it is auto-generated"
    return "it is not writable"


def _validated_serialized_field_values(
    values: Mapping[str, Any],
    *,
    entity_type: EntityType | None,
    entity_name: str,
) -> dict[str, Any]:
    pending_values = dict(values)
    if not pending_values:
        return {}
    if entity_type is None:
        raise DocumentRuntimeError(
            f"Validated updates to {entity_name!r} require resolvable entity metadata"
        )
    field_infos = entity_type_fields(entity_type, writable_only=False)
    for field_name in pending_values:
        field_info = field_infos.get(field_name)
        if field_info is None:
            raise DocumentRuntimeError(f"Unknown field {field_name!r} for {entity_name!r}")
        if not field_info.writable:
            raise DocumentRuntimeError(
                f"Cannot update field {field_name!r} on {entity_name!r}: "
                f"{_field_write_block_reason(field_info)}"
            )
    return serialize_field_values(pending_values, field_infos=field_infos)


def _build_field_values(values: Mapping[str, Any]) -> DocumentFieldValues:
    field_values = DocumentFieldValues()
    field_values.additional_properties = dict(values)
    return field_values


def _document_label(snapshot: Any) -> str | None:
    for field_name in ("display_label", "displayLabel", "title", "label", "name"):
        value = getattr(snapshot, field_name, UNSET)
        if value is not UNSET and isinstance(value, str) and value:
            return value
    for field_name in (
        "title",
        "label",
        "name",
        "displayLabel",
        "actionable_entity_nm",
        "entity_nm",
    ):
        value = _field_values(snapshot).get(field_name)
        if isinstance(value, str) and value:
            return value
    return None


__all__ = [
    "_build_field_values",
    "_document_identifier",
    "_document_label",
    "_field_values",
]

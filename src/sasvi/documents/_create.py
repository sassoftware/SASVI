# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Creating documents and child documents: input checks, the request, its answer.

``DocumentCollection.create`` and ``ChildDocumentCollection.create`` share the
rules here. Which create inputs are accepted and how they combine; a SOURCE
entity type is refused before anything is sent, from the one entity-type read
the create makes; and a create's answer must identify the new record. A
success answer that does not raises ``MalformedResponseError``, because the
record was probably created and a resend would duplicate it.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, cast

from .._document_runtime import ensure_datahub_success
from .._document_runtime_metadata import _source_type_refusal
from .._entity_metadata import entity_type_fields, serialize_field_values
from .._errors_build import http_status_error as _http_status_error
from .._errors_build import malformed_success_error as _malformed_success_error
from .._generated.datahub import errors as _datahub_errors
from .._generated.datahub.models.document_and_link import DocumentAndLink
from .._generated.datahub.models.enriched_document import EnrichedDocument
from .._generated.datahub.models.entity_type import EntityType
from .._generated.datahub.models.sas_error import SasError
from .._generated.datahub.types import UNSET
from .._generated_reply import generated_reply, generated_reply_async
from ..api import DatahubAPI
from ..api._namespace import _LazyOp
from ..errors import DocumentOperationError, MalformedResponseError

if TYPE_CHECKING:
    from .._generated.datahub.api.documents import (
        create_new_internal_document as _create_document_op,
    )
else:
    # Imported on first use, so building a client loads none of them.
    _create_document_op = _LazyOp(
        "sasvi._generated.datahub.api.documents.create_new_internal_document"
    )


def _field_values_from_input(values: dict[str, Any]) -> Any:
    from .._document_runtime import _build_field_values

    return _build_field_values(values)


def _create_inputs(
    entity_type_name: str,
    field_values: Mapping[str, Any] | None,
    extra: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Separate the modelled create keys from the raw extras.

    Args:
        entity_type_name: The entity type the document is created in.
        field_values: The structured field values, if any.
        extra: The raw payload properties the caller passed.

    Returns:
        The field values to serialize and the extras to forward as they are.

    Raises:
        DocumentOperationError: If ``objectTypeName`` names another type, if
            ``fieldValues`` is not a mapping, or if both ``field_values`` and
            ``fieldValues`` are given.
    """
    # `EnrichedDocument.to_dict` writes the modelled attributes after
    # the additional properties, so `fieldValues=` and `objectTypeName=`
    # passed as extras vanished from the wire without a word: a caller who
    # used the wire name got a document with empty field values.
    extras = dict(extra)
    raw_type = extras.pop("objectTypeName", None)
    if raw_type is not None and raw_type != entity_type_name:
        raise DocumentOperationError(
            f"objectTypeName={raw_type!r} does not match entity_type_name={entity_type_name!r}; "
            "pass the type once, as entity_type_name"
        )
    raw_values = extras.pop("fieldValues", None)
    if raw_values is None:
        return dict(field_values or {}), extras
    if field_values is not None:
        raise DocumentOperationError(
            "Pass the field values once, as field_values (or as fieldValues), not both"
        )
    if not isinstance(raw_values, Mapping):
        raise DocumentOperationError(
            f"fieldValues must be a mapping of field name to value, got {type(raw_values).__name__}"
        )
    return dict(raw_values), extras


def _mutable_entity_type(
    datahub_api: Any,
    *,
    entity_type_name: str,
    operation: str,
    missing_is_none: bool = True,
) -> EntityType | None:
    """Fetch an entity type once and refuse it when it is a SOURCE type.

    Args:
        datahub_api: Generated Data Hub namespace.
        entity_type_name: Entity type to read.
        operation: Operation name for the error message.
        missing_is_none: Whether an unknown type returns ``None`` instead of raising.

    Returns:
        The entity type, or ``None`` when it is unknown and that is tolerated.

    Raises:
        DocumentRuntimeError: When the type is a SOURCE type.
        DocumentNotFoundError: When the type is unknown and ``missing_is_none`` is False.
    """
    # Callers used to run the SOURCE check and then fetch the same type
    # again for field serialization. One read now serves both.
    result = ensure_datahub_success(
        datahub_api.get_stored_object_by_name(
            name=entity_type_name,
            exclude_unauthorized=False,
        ),
        missing_is_none=missing_is_none,
    )
    return _refuse_source_entity_type(
        result, entity_type_name=entity_type_name, operation=operation
    )


async def _mutable_entity_type_async(
    datahub_api: Any,
    *,
    entity_type_name: str,
    operation: str,
    missing_is_none: bool = True,
) -> EntityType | None:
    """Async twin of :func:`_mutable_entity_type`."""
    result = ensure_datahub_success(
        await datahub_api.get_stored_object_by_name_async(
            name=entity_type_name,
            exclude_unauthorized=False,
        ),
        missing_is_none=missing_is_none,
    )
    return _refuse_source_entity_type(
        result, entity_type_name=entity_type_name, operation=operation
    )


def _refuse_source_entity_type(
    result: Any, *, entity_type_name: str, operation: str
) -> EntityType | None:
    if result is None:
        return None
    type_code = getattr(result, "type_", UNSET)
    if type_code == "SOURCE":
        raise _source_type_refusal(operation, repr(entity_type_name), "it")
    return cast(EntityType, result)


def _create_payload(
    entity_type_name: str,
    field_values: dict[str, Any],
    extra: Mapping[str, Any],
    *,
    entity_type: EntityType | None,
) -> EnrichedDocument:
    """Build the ``POST /documents`` body from checked create inputs.

    Args:
        entity_type_name: The entity type the document is created in.
        field_values: Field values from :func:`_create_inputs`.
        extra: Raw payload properties from :func:`_create_inputs`.
        entity_type: The entity type read once for the create, or ``None``
            when it is unknown.

    Returns:
        The request body, with the field values serialized for their types.
    """
    field_infos = (
        entity_type_fields(entity_type, writable_only=False) if entity_type is not None else {}
    )
    payload = EnrichedDocument(
        object_type_name=entity_type_name,
        field_values=_field_values_from_input(
            serialize_field_values(
                field_values,
                field_infos=field_infos,
            )
        ),
    )
    for key, value in extra.items():
        payload.additional_properties[key] = value
    return payload


def create_document(
    datahub_api: DatahubAPI,
    *,
    entity_type_name: str,
    field_values: dict[str, Any] | None,
    extra: Mapping[str, Any],
) -> EnrichedDocument:
    """Create a managed document through ``POST /documents``.

    Args:
        datahub_api: Generated Data Hub namespace.
        entity_type_name: Visual Investigator entity type name.
        field_values: Initial field values keyed by VI field name.
        extra: Additional raw payload properties forwarded to Data Hub.

    Returns:
        The created document's snapshot.

    Raises:
        DocumentRuntimeError: If the inputs conflict, the entity type is not mutable, or the
            create request fails.
        MalformedResponseError: If the server answered 201 with a body the SDK cannot
            read, or one that names no document id (missing, null or empty). The document
            was probably created; ``status_code`` carries the 201.
    """
    # The SOURCE-type check and the field serialization each fetched
    # the entity type, so every create sent three requests where the guide
    # promises two.
    values, extras = _create_inputs(entity_type_name, field_values, extra)
    entity_type = _mutable_entity_type(
        datahub_api,
        entity_type_name=entity_type_name,
        operation="create",
    )
    payload = _create_payload(entity_type_name, values, extras, entity_type=entity_type)
    # `/documents` answers with an `EnrichedDocument` or a `DocumentAndLink`
    # wrapper. The request went by hand for that; the generated
    # operation sends the same one, and the reply's status and body are read
    # here, so the union is still resolved in one place.
    generated_client = cast(Any, datahub_api)._client
    reply = generated_reply(
        lambda: _create_document_op.sync_detailed(client=generated_client, body=payload),
        _datahub_errors,
    )
    return _created_document_snapshot(reply.as_response(), entity_type_name=entity_type_name)


async def create_document_async(
    datahub_api: DatahubAPI,
    *,
    entity_type_name: str,
    field_values: dict[str, Any] | None,
    extra: Mapping[str, Any],
) -> EnrichedDocument:
    """Create a managed document through ``POST /documents`` without blocking the event loop.

    Args:
        datahub_api: Generated Data Hub namespace.
        entity_type_name: Visual Investigator entity type name.
        field_values: Initial field values keyed by VI field name.
        extra: Additional raw payload properties forwarded to Data Hub.

    Returns:
        The created document's snapshot.

    Raises:
        DocumentRuntimeError: If the inputs conflict, the entity type is not mutable, or the
            create request fails.
        MalformedResponseError: If the server answered 201 with a body the SDK cannot
            read, or one that names no document id (missing, null or empty). The document
            was probably created; ``status_code`` carries the 201.
    """
    values, extras = _create_inputs(entity_type_name, field_values, extra)
    # One entity-type read, as in ``create_document``.
    entity_type = await _mutable_entity_type_async(
        datahub_api,
        entity_type_name=entity_type_name,
        operation="create",
    )
    payload = _create_payload(entity_type_name, values, extras, entity_type=entity_type)
    # See ``create_document``.
    generated_client = cast(Any, datahub_api)._client
    reply = await generated_reply_async(
        lambda: _create_document_op.asyncio_detailed(client=generated_client, body=payload),
        _datahub_errors,
    )
    return _created_document_snapshot(reply.as_response(), entity_type_name=entity_type_name)


def _created_document_snapshot(response: Any, *, entity_type_name: str) -> EnrichedDocument:
    """Read the document a ``POST /documents`` response created.

    Args:
        response: The HTTPX response to the create request.
        entity_type_name: Entity type of the created document, for messages.

    Returns:
        The created document's snapshot.

    Raises:
        MalformedResponseError: When the server answered 201 but the body
            cannot be read or names no document id. The document was probably
            created.
        DocumentRuntimeError: When the request failed.
    """
    # Only the JSON decode and the top-level shape were checked. A 201
    # whose members did not fit the model (fieldValues: [1], document: null, a
    # bad validFrom) raised a raw TypeError or ValueError with no status, so the
    # caller could not tell that the document had probably been created.
    created: DocumentAndLink | EnrichedDocument | SasError
    if response.status_code == 201:
        try:
            response_payload = response.json()
            if not isinstance(response_payload, Mapping):
                raise TypeError("the response is not a JSON object")
            if "document" in response_payload:
                created = DocumentAndLink.from_dict(response_payload)
            else:
                created = EnrichedDocument.from_dict(response_payload)
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise _malformed_success_error(
                "document",
                "POST /documents",
                status_code=response.status_code,
                content=response.content,
            ) from exc
    else:
        # One typed error for every failing status, built from the
        # body when it can be read.
        raise _http_status_error(
            "document",
            "POST /documents",
            status_code=response.status_code,
            content=response.content,
        )
    parsed = ensure_datahub_success(created)
    # A 201 with no payload, or whose document had a missing, null or
    # empty id, raised a plain DocumentOperationError with no status. The bulk
    # classifier and any caller reading the structured fields took that as
    # "nothing was created" and resent the create, duplicating the record.
    # The server accepted the write, so this is an unreadable success answer.
    if parsed is None:
        raise MalformedResponseError(
            f"Document creation for {entity_type_name} returned no payload "
            f"(HTTP {response.status_code}); the document was probably created. "
            "Search for it before creating it again.",
            status_code=response.status_code,
            raw=response.content,
        )
    document = getattr(parsed, "document", UNSET)
    snapshot = cast(EnrichedDocument, parsed if document is UNSET else document)
    snapshot_id = getattr(snapshot, "id", None)
    if not isinstance(snapshot_id, str) or not snapshot_id:
        raise MalformedResponseError(
            f"Created {entity_type_name} document did not include an id "
            f"(HTTP {response.status_code}); the document was probably created. "
            "Search for it before creating it again.",
            status_code=response.status_code,
            raw=response.content,
        )
    return snapshot


def _unidentified_child_error(child_type_name: str) -> MalformedResponseError:
    """Build the error for a child create whose answer names no child id.

    Args:
        child_type_name: Child entity type name, for the message.

    Returns:
        The error to raise. The parent write succeeded, so the child was
        probably created.
    """
    # A child create whose parent write succeeded but whose answer named
    # no id (missing, null or empty) raised a plain DocumentOperationError, and
    # an empty id even bound a handle that addressed nothing. Either way the
    # caller read "nothing was created" and a resend added the child twice.
    return MalformedResponseError(
        f"Created child {child_type_name!r} did not include an id; the child was "
        "probably created. Refetch the parent's children before creating it again."
    )


def _created_child_id(created_payload: Mapping[str, Any], *, child_type_name: str) -> str:
    """Return the id a child create's answer gives the new child.

    Args:
        created_payload: The new child's payload, from :func:`_match_created_child`.
        child_type_name: Child entity type name.

    Returns:
        The payload's ``id``, or else its ``<child type>_id`` field value.

    Raises:
        MalformedResponseError: When neither names the child. The parent write
            succeeded, so the child was probably created.
    """
    child_id = created_payload.get("id")
    child_id_field = f"{child_type_name}_id"
    if not isinstance(child_id, str) or not child_id:
        created_fields = created_payload.get("fieldValues", {})
        if isinstance(created_fields, dict):
            nested_child_id = created_fields.get(child_id_field)
            if isinstance(nested_child_id, str):
                child_id = nested_child_id
    if not isinstance(child_id, str) or not child_id:
        # See _unidentified_child_error.
        raise _unidentified_child_error(child_type_name)
    return child_id


def _match_created_child(
    *,
    existing: list[Any],
    updated: list[Any],
) -> dict[str, Any]:
    existing_ids = {
        str(item.get("id"))
        for item in existing
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    new_payloads: list[dict[str, Any]] = []
    for item in updated:
        payload = item.to_dict() if hasattr(item, "to_dict") else dict(item)
        item_id = payload.get("id")
        if isinstance(item_id, str) and item_id and item_id not in existing_ids:
            new_payloads.append(payload)
    if len(new_payloads) == 1:
        return new_payloads[0]
    # The first new id was returned even when another writer had added a
    # child in the same window, so the handle could name someone else's record.
    # The write landed, so this must not read as safe to resend; the
    # plain error did, and a retry added the child a second time.
    if len(new_payloads) > 1:
        raise MalformedResponseError(
            f"Child creation succeeded, but {len(new_payloads)} new children appeared on the "
            "parent at once (another writer added one), so the SDK cannot tell which is "
            "yours. Do not create it again; refetch the parent's children instead."
        )
    if not updated:
        # The parent write succeeded, so the child probably exists.
        raise MalformedResponseError(
            "Child creation succeeded but no child documents were returned; refetch the "
            "parent's children before creating it again."
        )
    # The create flow appends the new child last, so ``updated[-1]`` is safe only
    # when exactly one child was added. If the set-diff above found no new id and
    # the count did not grow by exactly one, the new child cannot be
    # unambiguously identified — raise instead of binding to a pre-existing child.
    if len(updated) == len(existing) + 1:
        last = updated[-1]
        return last.to_dict() if hasattr(last, "to_dict") else dict(last)
    # As above, the write landed; only its answer is unreadable.
    raise MalformedResponseError(
        "Child creation succeeded but the new child could not be unambiguously "
        "identified in the server response; refetch the parent's children."
    )

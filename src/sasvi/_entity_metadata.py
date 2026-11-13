# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Normalization of generated entity-type metadata into stable SDK shapes.

Converts generated Data Hub entity-type payloads into ``EntityFieldInfo`` and
``FileCategoryInfo`` records, and serializes Python field values into the wire
shapes Data Hub expects for document updates.
"""

from __future__ import annotations

import datetime as dt
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from ._generated.datahub.models.entity_type import EntityType
from ._generated.datahub.types import UNSET
from ._typing import JsonObject
from .errors import DocumentOperationError
from .values import GroupRef, UserRef, serialize_user_group_value

if TYPE_CHECKING:
    from .reference_lists import ReferenceListItemRecord


@dataclass(frozen=True, slots=True)
class EntityFieldInfo:
    """Normalized metadata for one entity field."""

    name: str
    label: str | None = None
    description: str | None = None
    data_type: str | None = None
    logical_data_type: str | None = None
    required: bool = False
    read_only: bool = False
    system_reserved: bool = False
    auto_generated: bool = False
    allow_multiple_selections: bool = False
    constraining_list_name: str | None = None
    cascading_reference_data_filter_by_code: str | None = None
    cascading_reference_data_filter_by_field: str | None = None
    additional_properties: dict[str, Any] = field(default_factory=dict)
    _reference_lists_service: Any = field(default=None, repr=False, compare=False)

    @property
    def writable(self) -> bool:
        """Whether the field accepts caller-supplied values on document writes."""
        return not (self.read_only or self.system_reserved or self.auto_generated)

    def __repr__(self) -> str:
        """Return a compact, human-readable summary of the field metadata."""
        parts = [f"name={self.name!r}"]
        if self.label and self.label != self.name:
            parts.append(f"label={self.label!r}")
        if self.data_type:
            parts.append(f"data_type={self.data_type!r}")
        if self.required:
            parts.append("required=True")
        if not self.writable:
            parts.append("writable=False")
        if self.constraining_list_name:
            parts.append(f"list={self.constraining_list_name!r}")
        return f"EntityFieldInfo({', '.join(parts)})"

    def resolve_reference_options(
        self,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> list[ReferenceListItemRecord]:
        """Resolve available reference-list options for this normalized field.

        Cascading reference-data hierarchies are not part of the first-class
        reference-list SDK surface. If a parent code is resolved, this helper
        returns an empty list instead of reading hierarchy children through an
        unsupported typed endpoint.

        Args:
            parent_code: Optional parent reference-data code for cascading metadata.
            field_values: Optional document field values used to infer a cascading
                parent code.

        Returns:
            The items of the field's constraining reference list; empty when the
            field has no constraining list, the list does not exist, or a
            cascading parent code applies.

        Raises:
            AdminOperationError: If the field was built without a bound
                ``ReferenceListsService`` to read the list through.
        """
        if self.constraining_list_name is None:
            return []
        reference_list = self._bound_reference_lists().get(name=self.constraining_list_name)
        if reference_list is None:
            return []
        if self._parent_code(parent_code, field_values) is not None:
            return []
        return cast("list[ReferenceListItemRecord]", reference_list.items.list())

    async def resolve_reference_options_async(
        self,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> list[ReferenceListItemRecord]:
        """Asynchronously resolve available reference-list options for this field.

        Resolves the same options as :meth:`resolve_reference_options`, with
        the reference-list read awaited.

        Args:
            parent_code: Optional parent reference-data code for cascading metadata.
            field_values: Optional document field values used to infer a cascading
                parent code.

        Returns:
            The items of the field's constraining reference list; empty when the
            field has no constraining list, the list does not exist, or a
            cascading parent code applies.

        Raises:
            AdminOperationError: If the field was built without a bound
                ``ReferenceListsService`` to read the list through.
        """
        if self.constraining_list_name is None:
            return []
        reference_list = await self._bound_reference_lists().get_async(
            name=self.constraining_list_name
        )
        if reference_list is None:
            return []
        if self._parent_code(parent_code, field_values) is not None:
            return []
        return cast("list[ReferenceListItemRecord]", await reference_list.items.list_async())

    def _bound_reference_lists(self) -> Any:
        """Return the bound ``ReferenceListsService``.

        Raises:
            AdminOperationError: When none is bound.
        """
        from .errors import AdminOperationError

        reference_lists_service = self._reference_lists_service
        if reference_lists_service is None:
            raise AdminOperationError(
                "Reference option lookup requires a bound ReferenceListsService"
            )
        return reference_lists_service

    def _parent_code(
        self, parent_code: str | None, field_values: Mapping[str, Any] | None
    ) -> str | None:
        """Return the cascading parent code that applies, if any."""
        resolved_parent_code = parent_code
        if (
            resolved_parent_code is None
            and field_values is not None
            and self.cascading_reference_data_filter_by_field is not None
        ):
            value = field_values.get(self.cascading_reference_data_filter_by_field)
            if isinstance(value, str) and value:
                resolved_parent_code = value
            elif isinstance(value, Mapping):
                code = value.get("code")
                if isinstance(code, str) and code:
                    resolved_parent_code = code
            elif hasattr(value, "code"):
                code = getattr(value, "code", None)
                if isinstance(code, str) and code:
                    resolved_parent_code = code
        if (
            resolved_parent_code is None
            and self.cascading_reference_data_filter_by_code is not None
        ):
            resolved_parent_code = self.cascading_reference_data_filter_by_code
        return resolved_parent_code

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the field metadata."""
        return {
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "data_type": self.data_type,
            "logical_data_type": self.logical_data_type,
            "required": self.required,
            "read_only": self.read_only,
            "system_reserved": self.system_reserved,
            "auto_generated": self.auto_generated,
            "allow_multiple_selections": self.allow_multiple_selections,
            "constraining_list_name": self.constraining_list_name,
            "cascading_reference_data_filter_by_code": (
                self.cascading_reference_data_filter_by_code
            ),
            "cascading_reference_data_filter_by_field": (
                self.cascading_reference_data_filter_by_field
            ),
            "additional_properties": dict(self.additional_properties),
        }


@dataclass(frozen=True, slots=True)
class FileCategoryInfo:
    """Normalized metadata for one file/image category."""

    name: str
    label: str | None = None
    description: str | None = None
    required: bool = False
    allow_multiple: bool = False
    additional_properties: dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        """Return a compact, human-readable summary of the file category."""
        parts = [f"name={self.name!r}"]
        if self.label and self.label != self.name:
            parts.append(f"label={self.label!r}")
        if self.description:
            parts.append(f"description={self.description!r}")
        if self.required:
            parts.append("required=True")
        if self.allow_multiple:
            parts.append("allow_multiple=True")
        return f"FileCategoryInfo({', '.join(parts)})"

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the file category metadata."""
        return {
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "required": self.required,
            "allow_multiple": self.allow_multiple,
            "additional_properties": dict(self.additional_properties),
        }


def _unset_to_none(value: Any) -> Any:
    if value is UNSET:
        return None
    return value


def _camel_case(snake_name: str) -> str:
    head, *rest = snake_name.split("_")
    return head + "".join(part.capitalize() for part in rest)


# The snake/camel pairs were rebuilt for every field on every call,
# which was most of the normalizer's time on a large entity type and pushed
# the field-normalization benchmark over its budget.
_ATTR_ALIASES: tuple[tuple[str, str], ...] = tuple(
    (name, _camel_case(name))
    for name in (
        "length",
        "precision",
        "scale",
        "column_name",
        "owner_name",
        "cascading_reference_data_filter_by_code",
        "cascading_reference_data_filter_by_field",
    )
)


def entity_field_info(field: Any, *, reference_lists_service: Any = None) -> EntityFieldInfo | None:
    """Normalize one generated field definition into ``EntityFieldInfo``.

    Args:
        field: Generated entity-type field payload from Data Hub.
        reference_lists_service: Optional service used by the returned metadata
            object to resolve reference-list options.

    Returns:
        Normalized field metadata, or ``None`` when the payload does not expose
        a usable field name.
    """
    name = _unset_to_none(getattr(field, "name", UNSET))
    if not isinstance(name, str) or not name:
        return None
    extras = dict(getattr(field, "additional_properties", {}))
    for attr_name, camel_name in _ATTR_ALIASES:
        value = _unset_to_none(getattr(field, attr_name, UNSET))
        if value is None:
            value = extras.get(camel_name, extras.get(attr_name))
        if value is None:
            continue
        extras.setdefault(attr_name, value)
        extras.setdefault(camel_name, value)
    return EntityFieldInfo(
        name=name,
        label=cast(str | None, _unset_to_none(getattr(field, "label", UNSET))),
        description=cast(str | None, _unset_to_none(getattr(field, "description", UNSET))),
        data_type=cast(str | None, _unset_to_none(getattr(field, "data_type", UNSET))),
        logical_data_type=cast(
            str | None,
            _unset_to_none(getattr(field, "logical_data_type", UNSET)),
        ),
        required=bool(_unset_to_none(getattr(field, "required", UNSET)) or False),
        read_only=bool(_unset_to_none(getattr(field, "read_only", UNSET)) or False),
        system_reserved=bool(_unset_to_none(getattr(field, "system_reserved", UNSET)) or False),
        auto_generated=bool(_unset_to_none(getattr(field, "auto_generated", UNSET)) or False),
        allow_multiple_selections=bool(
            _unset_to_none(getattr(field, "allow_multiple_selections", UNSET)) or False
        ),
        constraining_list_name=cast(
            str | None,
            _unset_to_none(getattr(field, "constraining_list_name", UNSET)),
        ),
        cascading_reference_data_filter_by_code=cast(
            str | None,
            extras.get("cascading_reference_data_filter_by_code"),
        ),
        cascading_reference_data_filter_by_field=cast(
            str | None,
            extras.get("cascading_reference_data_filter_by_field"),
        ),
        additional_properties=extras,
        _reference_lists_service=reference_lists_service,
    )


def entity_type_fields(
    entity_type: EntityType,
    *,
    writable_only: bool = True,
    reference_lists_service: Any = None,
) -> dict[str, EntityFieldInfo]:
    """Return normalized field metadata keyed by field name.

    Args:
        entity_type: Generated Data Hub entity-type payload.
        writable_only: Whether to omit read-only, system, and auto-generated
            fields.
        reference_lists_service: Optional service bound into returned field
            metadata for reference-list option lookup.

    Returns:
        Normalized field metadata keyed by VI field name.
    """
    raw_fields = getattr(entity_type, "fields", UNSET)
    if raw_fields is UNSET:
        return {}

    fields: dict[str, EntityFieldInfo] = {}
    for item in cast(list[Any], raw_fields):
        info = entity_field_info(item, reference_lists_service=reference_lists_service)
        if info is None:
            continue
        if writable_only and not info.writable:
            continue
        fields[info.name] = info
    return fields


def entity_type_file_categories(entity_type: EntityType) -> dict[str, FileCategoryInfo]:
    """Return normalized file-category metadata keyed by category name.

    Args:
        entity_type: Generated Data Hub entity-type payload.

    Returns:
        Normalized file/image category metadata keyed by category name.
    """
    raw_categories = getattr(entity_type, "additional_properties", {}).get("fileCategories", [])
    if not isinstance(raw_categories, list):
        return {}

    categories: dict[str, FileCategoryInfo] = {}
    for item in raw_categories:
        if hasattr(item, "to_dict"):
            payload = cast(dict[str, Any], item.to_dict())
        elif isinstance(item, dict):
            payload = dict(item)
        else:
            continue
        name = payload.get("name") or payload.get("category") or payload.get("id")
        if not isinstance(name, str) or not name:
            continue
        categories[name] = FileCategoryInfo(
            name=name,
            # Data Hub stores a file category's label as ``displayName``
            # (live, 2026-10-20); reading only ``label`` reported every
            # category as unlabelled.
            label=cast(str | None, payload.get("displayName", payload.get("label"))),
            description=cast(str | None, payload.get("description")),
            required=bool(payload.get("required", False)),
            allow_multiple=bool(
                payload.get(
                    "allowMultiple",
                    payload.get(
                        "allow_multiple",
                        payload.get(
                            "allowMultipleSelections",
                            payload.get("allow_multiple_selections", False),
                        ),
                    ),
                )
            ),
            additional_properties=payload,
        )
    return categories


def _is_typed_user_group_value(value: Any) -> bool:
    """Whether ``value`` is a UserRef/GroupRef, or a non-empty list of only those."""
    if isinstance(value, UserRef | GroupRef):
        return True
    return (
        isinstance(value, list)
        and len(value) > 0
        and all(isinstance(item, UserRef | GroupRef) for item in value)
    )


#: Data types whose scalar coercion turns a sequence into garbage (its repr, a
#: TypeError, or ``True``). JSON fields take sequences as values.
_SCALAR_DATA_TYPES = frozenset({
    "STRING",
    "BOOLEAN",
    "INTEGER",
    "LONG",
    "SMALLINT",
    "FLOAT",
    "DOUBLE",
    "NUMERIC",
    "DATE",
    "TIMESTAMP",
    "TIMESTAMP_WITH_TIME_ZONE",
})


# Built once; ``list | tuple`` in the call made a new union per field value.
_SEQUENCE_TYPES = (list, tuple)


_BOOLEAN_WORDS = {"true": True, "yes": True, "1": True, "false": False, "no": False, "0": False}
_INTEGER_DATA_TYPES = frozenset({"INTEGER", "LONG", "SMALLINT"})
_DECIMAL_DATA_TYPES = frozenset({"FLOAT", "DOUBLE", "NUMERIC"})
_TIMESTAMP_DATA_TYPES = frozenset({"TIMESTAMP", "TIMESTAMP_WITH_TIME_ZONE"})


def _refused(field_info: EntityFieldInfo, value: Any, takes: str) -> DocumentOperationError:
    return DocumentOperationError(
        f"Field {field_info.name!r} takes {takes}; got {type(value).__name__} {value!r:.80}"
    )


def _coerce_boolean(value: Any, field_info: EntityFieldInfo) -> bool:
    # This was ``bool(value)``, so the strings "false", "0" and "no"
    # (a CSV column, an environment variable, a quoted JSON member) were
    # stored as true with no error.
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        word = _BOOLEAN_WORDS.get(value.strip().lower())
        if word is not None:
            return word
    raise _refused(field_info, value, "True, False, 0, 1 or one of 'true'/'false'/'yes'/'no'")


def _coerce_integer(value: Any, field_info: EntityFieldInfo, data_type: str) -> int:
    # ``int(value)`` let a bare ValueError or TypeError escape, which
    # ``except SVIError`` does not catch, and truncated 2.345 to 2 in silence.
    if isinstance(value, bool | int):
        return int(value)
    if isinstance(value, float | Decimal):
        if not math.isfinite(value) or value != int(value):
            raise _refused(field_info, value, f"a whole {data_type} number")
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            raise _refused(field_info, value, f"a {data_type} value") from None
    raise _refused(field_info, value, f"a {data_type} value")


def _coerce_decimal(value: Any, field_info: EntityFieldInfo, data_type: str) -> float:
    if isinstance(value, bool | int | float | Decimal):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            raise _refused(field_info, value, f"a {data_type} value") from None
    else:
        raise _refused(field_info, value, f"a {data_type} value")
    # Python's JSON encoder writes NaN and Infinity, which JSON does not
    # define, so the value reached the wire as a body the service rejects.
    if not math.isfinite(number):
        raise _refused(field_info, value, f"a finite {data_type} value")
    return number


def _coerce_date(value: Any, field_info: EntityFieldInfo) -> str:
    if isinstance(value, dt.datetime):
        return value.date().isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, str):
        return value
    raise _refused(field_info, value, "a date, a datetime or an ISO date string")


def _coerce_timestamp(value: Any, field_info: EntityFieldInfo) -> str:
    if isinstance(value, dt.datetime):
        return value.isoformat()
    if isinstance(value, dt.date):
        return dt.datetime.combine(value, dt.time()).isoformat()
    if isinstance(value, str):
        return value
    raise _refused(field_info, value, "a datetime, a date or an ISO timestamp string")


def _coerce_string(value: Any, field_info: EntityFieldInfo) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, bool | int | float | Decimal | UUID):
        return str(value)
    if isinstance(value, dt.datetime | dt.date):
        return value.isoformat()
    # ``str(value)`` stored a dict as "{'k': 1}" (its repr, not JSON),
    # bytes as "b'x'" and a set as "{'a'}", silently. Lists were already refused
    # on scalar fields for the same reason, but every other non-scalar type was
    # left through.
    raise DocumentOperationError(
        f"Field {field_info.name!r} takes a STRING value; got {type(value).__name__}. "
        "Encode a mapping or sequence with json.dumps() first, and a user or group "
        "reference with sasvi.values.serialize_user_group_value()."
    )


def serialize_field_value(value: Any, *, field_info: EntityFieldInfo | None) -> object:
    """Coerce a Python value into the shape expected by Data Hub for one field.

    Args:
        value: Python value supplied by the caller.
        field_info: Normalized metadata for the target field, when available.

    Returns:
        The serialized value ready for Data Hub field updates.

    Raises:
        DocumentOperationError: When a list or tuple is given for a scalar field
            that does not allow multiple selections, or when the value cannot be
            converted to the field's data type: a string a BOOLEAN field does not
            recognise, a non-numeric string or a number with a fractional part
            on an integer field, NaN or infinity on a numeric field, a mapping,
            bytes or other object on a STRING, DATE or TIMESTAMP field.
        ValidationError: When a USER_GROUP value is not a ``UserRef``, a
            ``GroupRef``, an ``{"id": ..., "type": ...}`` mapping, an
            ``(id, type)`` tuple or a list of those.
    """
    if value is None:
        return value
    # A typed user/group reference is never meant to be stored as its repr. The
    # tenant reports manifest-provisioned user_ref fields as plain STRING with no
    # selection strategy, so the field metadata cannot identify them; the value's
    # own type can.
    if _is_typed_user_group_value(value):
        return serialize_user_group_value(value)
    if field_info is None or field_info.data_type is None:
        return value

    data_type = field_info.data_type
    if field_info.logical_data_type == "USER_GROUP" or data_type == "USER_GROUP":
        return serialize_user_group_value(value)
    # Multi-select values must be turned into a list BEFORE the scalar coercions
    # below — otherwise a multi-select INTEGER value hits ``int([1, 2])``
    # (TypeError) and a multi-select BOOLEAN value returns ``bool([...])``
    # (always True). Coerce each element by the field's type.
    # Only tuples were handled, so the documented list form,
    # tags=["high-risk", "vendor"], stored the string "['high-risk', 'vendor']" on a
    # STRING field (including reference-data fields, which arrive as STRING).
    if isinstance(value, _SEQUENCE_TYPES):
        if field_info.allow_multiple_selections:
            return [serialize_field_value(item, field_info=field_info) for item in value]
        if data_type in _SCALAR_DATA_TYPES:
            raise DocumentOperationError(
                f"Field {field_info.name!r} takes one {data_type} value, not a "
                f"{type(value).__name__}; it does not allow multiple selections"
            )
    if data_type == "DATE":
        return _coerce_date(value, field_info)
    if data_type in _TIMESTAMP_DATA_TYPES:
        return _coerce_timestamp(value, field_info)
    if data_type == "BOOLEAN":
        return _coerce_boolean(value, field_info)
    if data_type in _INTEGER_DATA_TYPES:
        return _coerce_integer(value, field_info, data_type)
    if data_type in _DECIMAL_DATA_TYPES:
        return _coerce_decimal(value, field_info, data_type)
    if data_type in {"JSON", "REFERENCE_DATA"}:
        return value
    if data_type == "STRING":
        return _coerce_string(value, field_info)
    return value


def serialize_field_values(
    values: dict[str, Any],
    *,
    field_infos: dict[str, EntityFieldInfo],
) -> dict[str, object]:
    """Serialize multiple field values using normalized field metadata.

    Args:
        values: Field values keyed by VI field name.
        field_infos: Normalized field metadata keyed by VI field name.

    Returns:
        Serialized field values ready for Data Hub updates.
    """
    return {
        name: serialize_field_value(value, field_info=field_infos.get(name))
        for name, value in values.items()
    }

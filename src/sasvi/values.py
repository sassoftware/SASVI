# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Public chooser-value types for VI user and group references.

VI fields that store a user or group reference (selection type
``USER_GROUP``) require values shaped as JSON-encoded arrays of
``{"id": ..., "type": "user" | "group"}`` objects. The helpers in this module
let callers pass strongly-typed :class:`UserRef` / :class:`GroupRef` instances
(or plain mappings / tuples) and have the SDK do the serialization.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Literal, cast

from .errors import ValidationError


@dataclass(frozen=True, slots=True)
class UserRef:
    """Reference to one VI user account by id."""

    id: str

    def to_dict(self) -> dict[str, str]:
        """Return the chooser payload for this user reference."""
        return {"id": self.id, "type": "user"}


@dataclass(frozen=True, slots=True)
class GroupRef:
    """Reference to one VI user group by id."""

    id: str

    def to_dict(self) -> dict[str, str]:
        """Return the chooser payload for this group reference."""
        return {"id": self.id, "type": "group"}


UserGroupSelectionType = Literal["user", "group"]


def _normalize_one_user_group_ref(value: Any) -> dict[str, str]:
    if isinstance(value, UserRef | GroupRef):
        return value.to_dict()
    if isinstance(value, dict):
        identifier = value.get("id")
        selection_type = value.get("type")
        if isinstance(identifier, str) and selection_type in {"user", "group"}:
            return {"id": identifier, "type": cast(UserGroupSelectionType, selection_type)}
    if isinstance(value, tuple) and len(value) == 2:
        identifier, selection_type = value
        if isinstance(identifier, str) and selection_type in {"user", "group"}:
            return {"id": identifier, "type": cast(UserGroupSelectionType, selection_type)}
    raise ValidationError(
        "USER_GROUP values must be UserRef, GroupRef, "
        "{'id': ..., 'type': 'user'|'group'}, or (id, type) tuples"
    )


def serialize_user_group_value(value: Any) -> object:
    """Serialize one or more user/group references for VI field updates.

    VI expects chooser values as a JSON-encoded array string even when a field
    only contains one user or group.

    Args:
        value: One reference (:class:`UserRef`, :class:`GroupRef`, a
            mapping with ``id`` and ``type`` (``user`` or ``group``) keys, or an
            ``(id, type)`` tuple), a ``list`` of such references, or a
            pre-serialized string. A tuple is always read as one ``(id, type)``
            pair, so pass several references as a list. A string that starts
            with ``[`` or ``{`` is validated as the JSON array VI stores; any
            other string, and any other value such as ``None`` or an ``int``,
            is returned unchanged for VI to judge.

    Returns:
        The VI-compatible chooser payload, typically a JSON-encoded array
        string.

    Raises:
        ValidationError: When a reference has another shape, or a JSON-shaped
            string is not a valid JSON array of such references.
    """
    if value is None:
        return value

    if isinstance(value, str):
        stripped = value.lstrip()
        if stripped.startswith(("[", "{")):
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValidationError(
                    "USER_GROUP string values that look like JSON must be "
                    "valid JSON arrays of {'id': ..., 'type': 'user'|'group'}"
                ) from exc
            if not isinstance(parsed, list):
                raise ValidationError(
                    "USER_GROUP JSON-shaped string values must serialize a "
                    f"JSON array; got {type(parsed).__name__}"
                )
            for item in parsed:
                _normalize_one_user_group_ref(item)
        return value

    if isinstance(value, UserRef | GroupRef | dict | tuple):
        payload = [_normalize_one_user_group_ref(value)]
        return json.dumps(payload, separators=(",", ":"))

    if isinstance(value, list):
        payload = [_normalize_one_user_group_ref(item) for item in value]
        return json.dumps(payload, separators=(",", ":"))

    return value


__all__ = [
    "GroupRef",
    "UserGroupSelectionType",
    "UserRef",
    "serialize_user_group_value",
]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Handwritten service and bound records for reference lists.

Lists, fetches, creates, and mutates Data Hub reference lists and their items,
exposing autosaving bound records plus value-validation helpers. Validation
misses raise :class:`sasvi.errors.ReferenceListValidationError`; malformed item
inputs raise :class:`sasvi.errors.AdminOperationError`; a stale-snapshot write
conflict (``If-Match`` precondition failure) raises
:class:`sasvi.errors.ReferenceListConcurrentModificationError`; and Data Hub call
failures surface via ``ensure_datahub_success`` as
:class:`sasvi.errors.DocumentOperationError`.
"""

from __future__ import annotations

import builtins
import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, cast

from .._generated.datahub.models.reference_list import ReferenceList
from .._generated.datahub.models.reference_list_item import ReferenceListItem
from .._generated.datahub.models.reference_list_summary import ReferenceListSummary
from .._generated.datahub.models.reference_list_summary_collection import (
    ReferenceListSummaryCollection,
)
from .._generated.datahub.types import UNSET
from .._service_utils import Page, paginate, paginate_async, server_count
from .._typing import JsonObject, JsonValue
from ..api import DatahubAPI
from ..errors import (
    AdminOperationError,
    ConflictError,
    DocumentOperationError,
    MalformedResponseError,
    ReferenceListConcurrentModificationError,
    ReferenceListNotFoundError,
    ReferenceListValidationError,
    ensure_datahub_success,
)
from ..handles import RawBackedHandle, raw_get, raw_int, raw_str

_MISSING: Any = object()
"""Sentinel for "this field is not in anything the record has loaded yet"."""

_SUPPORTED_LOOKUP_KEYS = frozenset({"code", "label"})
_SUPPORTED_CODE_STRATEGIES = frozenset({"label", "lower", "numeric", "upper_slug"})
_NORMAL_REFERENCE_LIST_TYPE = "LIST"
_DEFAULT_LOCALE = "en-US"
_LOCALIZED_TEXT_KEYS = {"label": "localizedLabels", "description": "localizedDescriptions"}
_METADATA_WIRE_NAMES = {
    "max_code_length": "maxCodeLength",
    "alphabetical_sort": "alphabeticalSort",
}

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ReferenceListValidationIssue:
    """One reference-list validation miss or duplicate input value."""

    value: Any
    count: int | None = None

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the validation issue."""
        payload: JsonObject = {"value": self.value}
        if self.count is not None:
            payload["count"] = self.count
        return payload


@dataclass(frozen=True, slots=True)
class ReferenceListValidationResult:
    """Result of validating values against a reference-list lookup.

    Use ``bool(result)`` for a quick pass/fail check, ``result.missing_values``
    and ``result.duplicate_values`` for compact lists, and
    ``result.raise_for_invalid()`` to abort early when any input was invalid.
    """

    valid: bool
    checked_count: int
    missing: tuple[ReferenceListValidationIssue, ...] = ()
    duplicates: tuple[ReferenceListValidationIssue, ...] = ()

    def __bool__(self) -> bool:
        """Return whether validation passed (no missing or duplicate values)."""
        return self.valid

    def __repr__(self) -> str:
        """Return a concise debug representation with the pass flag and counts."""
        return (
            f"ReferenceListValidationResult(valid={self.valid}, "
            f"checked={self.checked_count}, missing={len(self.missing)}, "
            f"duplicates={len(self.duplicates)})"
        )

    @property
    def missing_values(self) -> list[object]:
        """Convenience accessor: list of values that were not found."""
        return [issue.value for issue in self.missing]

    @property
    def duplicate_values(self) -> list[object]:
        """Convenience accessor: list of values that occurred more than once."""
        return [issue.value for issue in self.duplicates]

    def raise_for_invalid(self) -> None:
        """Raise :class:`ReferenceListValidationError` when validation failed.

        Pattern matching ``raise_for_status()``: use to abort an ingestion
        pipeline immediately on bad input.
        """
        if self.valid:
            return
        from ..errors import ReferenceListValidationError

        raise ReferenceListValidationError(
            f"Reference list validation failed: {len(self.missing)} missing, "
            f"{len(self.duplicates)} duplicate value(s)",
            details=[
                *(f"missing: {issue.value!r}" for issue in self.missing),
                *(f"duplicate: {issue.value!r}" for issue in self.duplicates),
            ],
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the validation result."""
        return {
            "valid": self.valid,
            "checked_count": self.checked_count,
            "missing": [issue.to_dict() for issue in self.missing],
            "duplicates": [issue.to_dict() for issue in self.duplicates],
        }


@dataclass(frozen=True, slots=True)
class ReferenceListItemInput:
    """Handwritten input model for normal reference-list items."""

    code: str
    label: str | None = None
    description: str | None = None
    archived: bool = False
    localized_labels: tuple[Mapping[str, Any], ...] = ()
    additional_properties: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable constructor snapshot."""
        payload = dict(self.additional_properties)
        payload["code"] = self.code
        payload["archived"] = self.archived
        if self.label is not None:
            payload["label"] = self.label
        if self.description is not None:
            payload["description"] = self.description
        if self.localized_labels:
            payload["localizedLabels"] = [dict(item) for item in self.localized_labels]
        return payload

    def raw_dict(self) -> JsonObject:
        """Return the Data Hub item payload."""
        return self.to_dict()


def _reference_list_item_payload(
    item: (
        str
        | ReferenceListItem
        | ReferenceListItemRecord
        | ReferenceListItemInput
        | Mapping[str, Any]
    ),
) -> dict[str, Any]:
    if isinstance(item, str):
        return {"code": item}
    if isinstance(item, ReferenceListItemRecord):
        if isinstance(item.raw, Mapping):
            return dict(item.raw)
        return cast(dict[str, Any], cast(ReferenceListItem, item.raw).to_dict())
    if isinstance(item, ReferenceListItem):
        return cast(dict[str, Any], item.to_dict())
    if isinstance(item, ReferenceListItemInput):
        return item.raw_dict()
    return dict(item)


def _input_item_code(
    item: (
        str
        | ReferenceListItem
        | ReferenceListItemRecord
        | ReferenceListItemInput
        | Mapping[str, Any]
    ),
) -> str:
    if isinstance(item, str):
        return item
    if isinstance(item, ReferenceListItemRecord):
        if item.code is None:
            raise AdminOperationError("Reference list item is missing a code")
        return item.code
    if isinstance(item, ReferenceListItem):
        code = cast(str | None, item.code)
        if code is None:
            raise AdminOperationError("Reference list item is missing a code")
        return code
    if isinstance(item, ReferenceListItemInput):
        return item.code
    code = item.get("code")
    if not isinstance(code, str) or not code:
        raise AdminOperationError("Reference list item mappings must include a code")
    return code


# Data Hub makes the label and the description it shows from `localizedLabels` and
# `localizedDescriptions`. It ignores the plain `label` and `description` of a write
# without an error, so each plain text is also written under its locale.
def _localized_texts(payload: Mapping[str, Any], name: str) -> dict[str, Any]:
    """Return the ``{locale: text}`` entries ``payload`` carries for ``name``."""
    entries = payload.get(_LOCALIZED_TEXT_KEYS[name]) or ()
    return {entry["localeCd"]: entry.get(name) for entry in entries if entry.get("localeCd")}


class _Locales:
    """Which locale a plain text of one reference list belongs to.

    The server does not name the locale it showed, so it is read off the
    snapshot: a locale that has an entry the server did not show is not it.

    Args:
        owner: Wire payload of the list as the server returned it.
        explicit: Locale the caller named, which settles the question.
    """

    def __init__(self, owner: Mapping[str, Any], explicit: str | None) -> None:
        self.explicit = explicit
        known: set[str] = set()
        ruled_out: set[str] = set()
        for payload in (owner, *(owner.get("items") or ())):
            for name in _LOCALIZED_TEXT_KEYS:
                for locale, text in _localized_texts(payload, name).items():
                    known.add(locale)
                    if text != payload.get(name):
                        ruled_out.add(locale)
        shown = known if len(known) == 1 else known - ruled_out
        self._shown = next(iter(shown)) if len(shown) == 1 else None
        self._any_known = bool(known)

    def of_text(self, payload: Mapping[str, Any], name: str) -> str:
        """Return the locale whose ``name`` the server showed for ``payload``."""
        texts = _localized_texts(payload, name)
        if self.explicit is not None or not texts:
            return self.of_new_text()
        if self._shown in texts:
            return cast(str, self._shown)
        # The shown locale has no entry here, so the server fell back to another.
        matches = [locale for locale, text in texts.items() if text == payload.get(name)]
        candidates = matches or list(texts)
        if len(candidates) == 1:
            return candidates[0]
        raise self._ambiguous(name)

    def of_new_text(self) -> str:
        """Return the locale for a text that replaces none."""
        if self.explicit is not None:
            return self.explicit
        if self._shown is not None:
            return self._shown
        if not self._any_known:
            return _DEFAULT_LOCALE
        raise self._ambiguous("label or description")

    @staticmethod
    def _ambiguous(name: str) -> AdminOperationError:
        return AdminOperationError(
            f"Cannot tell which locale the {name} belongs to, because the list reads the "
            "same in several locales. Pass locale=... to name it. Nothing was sent."
        )


def _set_localized_text(payload: dict[str, Any], name: str, text: str | None, locale: str) -> None:
    """Write ``text`` as ``name`` for ``locale`` and keep the other locales.

    ``None`` removes the locale's text.
    """
    key = _LOCALIZED_TEXT_KEYS[name]
    entries = [dict(entry) for entry in payload.get(key) or ()]
    current = next((entry for entry in entries if entry.get("localeCd") == locale), None)
    if text is None:
        payload.pop(name, None)
        payload[key] = [entry for entry in entries if entry is not current]
        return
    payload[name] = text
    if current is None:
        entries.append({"localeCd": locale, name: text})
    else:
        current[name] = text
    payload[key] = entries


def _localize_new(payload: dict[str, Any], locales: _Locales) -> None:
    """Add the plain texts of a new list or item under their locale.

    An entry the caller wrote wins over the plain text.
    """
    for name in _LOCALIZED_TEXT_KEYS:
        text = payload.get(name)
        texts = _localized_texts(payload, name)
        if not isinstance(text, str) or text in texts.values():
            continue
        locale = locales.of_new_text()
        if locale not in texts:
            _set_localized_text(payload, name, text, locale)


def _localize_changed(
    payload: dict[str, Any], before: Mapping[str, Any], locales: _Locales
) -> None:
    """Write the plain texts that ``payload`` changes in the item ``before``.

    The other locales are kept. Entries the caller changed win over the plain
    text, and a text that reads as the server showed it is no change.
    """
    for name, key in _LOCALIZED_TEXT_KEYS.items():
        text = payload.get(name)
        if not isinstance(text, str):
            continue
        as_read = text == before.get(name)
        if key in payload:
            if as_read or _localized_texts(payload, name) != _localized_texts(before, name):
                continue
        else:
            payload[key] = before.get(key) or []
            if as_read and not locales.explicit:
                continue
        _set_localized_text(payload, name, text, locales.of_text(before, name))


def _validate_lookup_key(by: str) -> None:
    if by not in _SUPPORTED_LOOKUP_KEYS:
        choices = ", ".join(sorted(_SUPPORTED_LOOKUP_KEYS))
        raise ReferenceListValidationError(
            f"by must be one of: {choices}",
            details=[f"by={by!r}"],
        )


def _normalize_reference_value(value: Any, *, case_sensitive: bool) -> str:
    text = str(value)
    return text if case_sensitive else text.casefold()


def _upper_slug(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", value.strip().upper())
    return re.sub(r"_+", "_", slug).strip("_")


def _generated_reference_code(label: str, *, strategy: str, index: int) -> str:
    if strategy not in _SUPPORTED_CODE_STRATEGIES:
        choices = ", ".join(sorted(_SUPPORTED_CODE_STRATEGIES))
        raise ReferenceListValidationError(
            f"code_strategy must be one of: {choices}",
            details=[f"code_strategy={strategy!r}"],
        )
    if strategy == "label":
        return label
    if strategy == "lower":
        return label.lower()
    if strategy == "numeric":
        return str(index + 1)
    code = _upper_slug(label)
    if not code:
        raise AdminOperationError(f"Generated reference-list code is empty for label {label!r}")
    return code


def _ensure_reference_codes_are_usable(
    code_to_labels: Mapping[str, Sequence[str]],
    *,
    max_code_length: int,
) -> None:
    too_long = [code for code in code_to_labels if len(code) > max_code_length]
    if too_long:
        formatted = ", ".join(repr(code) for code in too_long)
        raise AdminOperationError(
            f"Reference-list item code exceeds max_code_length={max_code_length}: {formatted}"
        )
    duplicates = {code: labels for code, labels in code_to_labels.items() if len(labels) > 1}
    if duplicates:
        formatted = "; ".join(
            f"{code!r} from labels {', '.join(repr(label) for label in labels)}"
            for code, labels in duplicates.items()
        )
        raise AdminOperationError(f"Duplicate reference-list item codes generated: {formatted}")


def _lookup_value_for_item(item: ReferenceListItemRecord, *, by: str) -> str | None:
    value = item.code if by == "code" else item.label
    if value is None and by == "label":
        value = item.code
    return value


def _normalize_item_payload_keys(payload: Mapping[str, Any]) -> dict[str, Any]:
    normalized = dict(payload)
    if "display_index" in normalized and "displayIndex" not in normalized:
        normalized["displayIndex"] = normalized.pop("display_index")
    if "localized_labels" in normalized and "localizedLabels" not in normalized:
        normalized["localizedLabels"] = normalized.pop("localized_labels")
    if "localized_descriptions" in normalized and "localizedDescriptions" not in normalized:
        normalized["localizedDescriptions"] = normalized.pop("localized_descriptions")
    return normalized


def _normalize_reference_list_item_payloads(
    items: Sequence[
        str
        | ReferenceListItem
        | ReferenceListItemRecord
        | ReferenceListItemInput
        | Mapping[str, Any]
    ],
    *,
    alphabetical_sort: bool,
    locales: _Locales | None,
    before: Sequence[Mapping[str, Any]] = (),
) -> list[dict[str, Any]]:
    by_id = {item["id"]: item for item in before if item.get("id") is not None}
    by_code = {item.get("code"): item for item in reversed(before)}
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        payload = _reference_list_item_payload(item)
        normalized_payload = _normalize_item_payload_keys(payload)
        normalized_payload.setdefault("archived", False)
        if alphabetical_sort:
            # The server accepts no other index in a list that sorts alphabetically.
            normalized_payload["displayIndex"] = 0
        else:
            normalized_payload.setdefault("displayIndex", index)
        code = normalized_payload.get("code")
        if not isinstance(code, str) or not code:
            raise AdminOperationError("Reference list item mappings must include a code")
        # A record is what the server returned, so it changes no text.
        if locales is not None and not isinstance(item, ReferenceListItemRecord):
            existing = by_id.get(normalized_payload.get("id")) or by_code.get(code)
            if existing is None:
                _localize_new(normalized_payload, locales)
            else:
                _localize_changed(normalized_payload, existing, locales)
        normalized.append(normalized_payload)
    return normalized


def _normalize_reference_list_items(
    items: list[
        str
        | ReferenceListItem
        | ReferenceListItemRecord
        | ReferenceListItemInput
        | Mapping[str, Any]
    ],
    snapshot: ReferenceList,
    locale: str | None,
) -> list[ReferenceListItem]:
    owner = snapshot.to_dict()
    payloads = _normalize_reference_list_item_payloads(
        items,
        alphabetical_sort=bool(owner.get("alphabeticalSort")),
        locales=_Locales(owner, locale),
        before=owner.get("items") or (),
    )
    return [ReferenceListItem.from_dict(payload) for payload in payloads]


class ReferenceListItemRecord(RawBackedHandle):
    """Read-only view of one reference-list item.

    Args:
        raw: Generated reference-list item payload.
    """

    _hidden_raw_keys = frozenset({
        "localizedLabels",
        "localizedDescriptions",
        "localized_labels",
        "localized_descriptions",
    })

    def __init__(self, raw: ReferenceListItem | Mapping[str, Any]) -> None:
        """Wrap a generated reference-list item payload.

        Args:
            raw: Generated reference-list item payload.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a debug representation showing code, label, and archived state."""
        parts = [f"code={self.code!r}"]
        if self.label and self.label != self.code:
            parts.append(f"label={self.label!r}")
        if self.archived:
            parts.append("archived=True")
        return f"ReferenceListItemRecord({', '.join(parts)})"

    @property
    def id(self) -> int | None:
        """The item's server-assigned id, or ``None`` if it is unsaved."""
        return raw_int(self.raw, "id")

    @property
    def code(self) -> str | None:
        """The item's code -- its stored lookup value -- or ``None`` if unset."""
        return raw_str(self.raw, "code")

    @property
    def label(self) -> str | None:
        """The item label.

        Returns:
            The item label, or ``None`` when the item is unlabeled.
        """
        return raw_str(self.raw, "label")

    @property
    def description(self) -> str | None:
        """The item description.

        Returns:
            The item description, or ``None`` when absent.
        """
        return raw_str(self.raw, "description")

    @property
    def archived(self) -> bool:
        """Whether the item is archived.

        Returns:
            ``True`` when the item is archived.
        """
        return bool(raw_get(self.raw, "archived", default=False))

    @property
    def display_index(self) -> int | None:
        """The item's display-order index, or ``None`` if unset."""
        return raw_int(self.raw, "display_index", "displayIndex")

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the item."""
        payload: dict[str, JsonValue] = {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "description": self.description,
            "archived": self.archived,
            "display_index": self.display_index,
        }
        return payload


def _items_with_appended(
    existing: Sequence[ReferenceListItemRecord],
    item: (
        str
        | ReferenceListItem
        | ReferenceListItemRecord
        | ReferenceListItemInput
        | Mapping[str, Any]
    ),
) -> list[Any]:
    """Return the item collection with ``item`` appended, or revived in place.

    Args:
        existing: The items the list holds now.
        item: Item payload or record to append.

    Returns:
        The replacement item collection.
    """
    # The server archives a removed item instead of deleting it, so
    # appending the same code again sent two entries for one code. An archived
    # entry with the input's code is replaced in place instead, keeping its id
    # and display index.
    target_code = _input_item_code(item)
    items: list[Any] = []
    revived = False
    for current in existing:
        if not revived and current.archived and current.code == target_code:
            items.append(_carry_identity(current, item))
            revived = True
            continue
        items.append(current)
    if not revived:
        items.append(item)
    return items


def _items_with_upserted(
    existing: Sequence[ReferenceListItemRecord],
    item: (
        str
        | ReferenceListItem
        | ReferenceListItemRecord
        | ReferenceListItemInput
        | Mapping[str, Any]
    ),
) -> list[Any]:
    """Return the item collection with ``item`` replacing its code or appended.

    Args:
        existing: The items the list holds now.
        item: Item payload or record to upsert.

    Returns:
        The replacement item collection.
    """
    # The replaced item was dropped and the input appended at the end,
    # so the normalizer gave it a position-based display index that collided
    # with a kept item's, and the server broke the tie. The input now takes
    # the replaced item's place, id and display index.
    target_code = _input_item_code(item)
    items: list[Any] = []
    replaced = False
    for current in existing:
        if current.code != target_code:
            items.append(current)
        elif not replaced:
            items.append(_carry_identity(current, item))
            replaced = True
    if not replaced:
        items.append(item)
    return items


def _carry_identity(
    existing: ReferenceListItemRecord,
    item: (
        str
        | ReferenceListItem
        | ReferenceListItemRecord
        | ReferenceListItemInput
        | Mapping[str, Any]
    ),
) -> dict[str, Any]:
    """Return ``item`` as a payload that keeps what it does not say from ``existing``.

    That is the id, the display index, and the label and description in every
    locale. A label or description the input carries replaces the one the
    server showed and keeps the other locales.

    The input wins on every key it carries, so a caller can still move or
    re-identify an item deliberately. ``archived`` is not carried over: an
    input that does not say otherwise is live, which is what revives an
    archived code.

    Args:
        existing: The item being replaced.
        item: The replacement payload or record.

    Returns:
        The payload to send in the item's place.
    """
    payload = _normalize_item_payload_keys(_reference_list_item_payload(item))
    if existing.id is not None:
        payload.setdefault("id", existing.id)
    if existing.display_index is not None:
        payload.setdefault("displayIndex", existing.display_index)
    before = _reference_list_item_payload(existing)
    for name, key in _LOCALIZED_TEXT_KEYS.items():
        # A text the input does carry is written by _localize_changed.
        if key not in payload and payload.get(name) is None and before.get(key):
            payload[key] = before[key]
    return payload


def _items_without(existing: Sequence[ReferenceListItemRecord], *, code: str) -> list[Any]:
    """Return the item collection without the item carrying ``code``.

    Args:
        existing: The items the list holds now.
        code: Reference-list item code to leave out.

    Returns:
        The replacement item collection.
    """
    return [current for current in existing if current.code != code]


class ReferenceListItemsManager:
    """Mutable helper for the items inside one bound reference list.

    Args:
        owner: Bound reference-list record that owns the items.
    """

    def __init__(self, owner: ReferenceListRecord) -> None:
        """Bind the items manager to its owning reference-list record.

        Args:
            owner: Bound reference-list record that owns the items.
        """
        self._owner = owner

    def list(self) -> list[ReferenceListItemRecord]:
        """Return the current items as bound records."""
        snapshot = self._owner._ensure_snapshot()
        return [ReferenceListItemRecord(item) for item in self._owner._snapshot_items(snapshot)]

    async def list_async(self) -> builtins.list[ReferenceListItemRecord]:
        """Asynchronously return the current items as bound records."""
        snapshot = await self._owner._ensure_snapshot_async()
        return [ReferenceListItemRecord(item) for item in self._owner._snapshot_items(snapshot)]

    def replace(
        self,
        items: builtins.list[
            str
            | ReferenceListItem
            | ReferenceListItemRecord
            | ReferenceListItemInput
            | Mapping[str, Any]
        ],
        *,
        locale: str | None = None,
    ) -> ReferenceListRecord:
        """Replace the full item collection on the parent reference list.

        Args:
            items: Replacement item payloads or records.
            locale: Locale that labels and descriptions are written for. By default
                it is the one the server showed, read off the list's texts.

        Returns:
            The updated parent reference-list record.

        Raises:
            AdminOperationError: If a label or description is written without
                ``locale`` and the list reads the same in several locales.
                Nothing is sent.
        """
        # Edits go to a copy, so a rejected write leaves the cache as read.
        snapshot = _copied(self._owner._ensure_snapshot())
        snapshot.items = _normalize_reference_list_items(items, snapshot, locale)
        return self._owner._save(snapshot)

    async def replace_async(
        self,
        items: builtins.list[
            str
            | ReferenceListItem
            | ReferenceListItemRecord
            | ReferenceListItemInput
            | Mapping[str, Any]
        ],
        *,
        locale: str | None = None,
    ) -> ReferenceListRecord:
        """Asynchronously replace the full item collection.

        Args:
            items: Replacement item payloads or records.
            locale: Locale that labels and descriptions are written for. By default
                it is the one the server showed, read off the list's texts.

        Returns:
            The updated parent reference-list record.

        Raises:
            AdminOperationError: If a label or description is written without
                ``locale`` and the list reads the same in several locales.
                Nothing is sent.
        """
        snapshot = _copied(await self._owner._ensure_snapshot_async())
        snapshot.items = _normalize_reference_list_items(items, snapshot, locale)
        return await self._owner._save_async(snapshot)

    def append(
        self,
        item: (
            str
            | ReferenceListItem
            | ReferenceListItemRecord
            | ReferenceListItemInput
            | Mapping[str, Any]
        ),
        *,
        locale: str | None = None,
    ) -> ReferenceListRecord:
        """Append one item and persist the updated reference list.

        When an archived item carries the same code (the server archives a
        removed item rather than deleting it), that item is revived in place,
        keeping its id and display index, instead of a second entry being added.

        Args:
            item: Item payload or record to append.
            locale: Locale that labels and descriptions are written for. By default
                it is the one the server showed, read off the list's texts.

        Returns:
            The updated parent reference-list record.

        Raises:
            AdminOperationError: If a label or description is written without
                ``locale`` and the list reads the same in several locales.
                Nothing is sent.
        """
        return self.replace(_items_with_appended(self.list(), item), locale=locale)

    async def append_async(
        self,
        item: (
            str
            | ReferenceListItem
            | ReferenceListItemRecord
            | ReferenceListItemInput
            | Mapping[str, Any]
        ),
        *,
        locale: str | None = None,
    ) -> ReferenceListRecord:
        """Asynchronously append one item and persist the updated reference list.

        See :meth:`append` for how an archived item with the same code is revived.

        Args:
            item: Item payload or record to append.
            locale: Locale that labels and descriptions are written for. By default
                it is the one the server showed, read off the list's texts.

        Returns:
            The updated parent reference-list record.

        Raises:
            AdminOperationError: If a label or description is written without
                ``locale`` and the list reads the same in several locales.
                Nothing is sent.
        """
        # The mutators had no async twin, so an async caller's only
        # option ran a GET and a whole-list PUT on the event-loop thread.
        return await self.replace_async(
            _items_with_appended(await self.list_async(), item), locale=locale
        )

    def upsert(
        self,
        item: (
            str
            | ReferenceListItem
            | ReferenceListItemRecord
            | ReferenceListItemInput
            | Mapping[str, Any]
        ),
        *,
        locale: str | None = None,
    ) -> ReferenceListRecord:
        """Replace an existing item by code or append it when missing.

        The replacement takes the existing item's place in the list and keeps
        its id, display index, label and description unless the input carries
        its own. An archived
        item with that code is revived the same way.

        Args:
            item: Item payload or record to upsert.
            locale: Locale that labels and descriptions are written for. By default
                it is the one the server showed, read off the list's texts.

        Returns:
            The updated parent reference-list record.

        Raises:
            AdminOperationError: If a label or description is written without
                ``locale`` and the list reads the same in several locales.
                Nothing is sent.
        """
        return self.replace(_items_with_upserted(self.list(), item), locale=locale)

    async def upsert_async(
        self,
        item: (
            str
            | ReferenceListItem
            | ReferenceListItemRecord
            | ReferenceListItemInput
            | Mapping[str, Any]
        ),
        *,
        locale: str | None = None,
    ) -> ReferenceListRecord:
        """Asynchronously replace an existing item by code or append it when missing.

        See :meth:`upsert` for what the replacement keeps from the existing item.

        Args:
            item: Item payload or record to upsert.
            locale: Locale that labels and descriptions are written for. By default
                it is the one the server showed, read off the list's texts.

        Returns:
            The updated parent reference-list record.

        Raises:
            AdminOperationError: If a label or description is written without
                ``locale`` and the list reads the same in several locales.
                Nothing is sent.
        """
        # See append_async.
        return await self.replace_async(
            _items_with_upserted(await self.list_async(), item), locale=locale
        )

    def remove(self, *, code: str) -> ReferenceListRecord:
        """Remove the item with the given code and persist the updated list.

        The item is left out of the list the SDK writes back. The server keeps
        it and marks it ``archived`` rather than deleting it, so it still
        appears in :meth:`list` with ``archived=True``; ``to_lookup`` and
        ``validate_values`` leave archived items out by default, and
        :meth:`append` or :meth:`upsert` of the same code revives it.

        Args:
            code: Reference-list item code to remove.

        Returns:
            The updated parent reference-list record.
        """
        return self.replace(_items_without(self.list(), code=code))

    async def remove_async(self, *, code: str) -> ReferenceListRecord:
        """Asynchronously remove the item with the given code and persist the list.

        See :meth:`remove`: the server archives the item rather than deleting it.

        Args:
            code: Reference-list item code to remove.

        Returns:
            The updated parent reference-list record.
        """
        # See append_async.
        return await self.replace_async(_items_without(await self.list_async(), code=code))


def _response_etag(response: object) -> str | None:
    """Return the ``ETag`` header of a detailed response, or ``None``.

    Args:
        response: A generated detailed response, or a fake without headers.

    Returns:
        The header value, or ``None`` when the response carries none.
    """
    headers = getattr(response, "headers", None)
    if headers is None:
        return None
    return cast("str | None", headers.get("ETag"))


def _checked_reference_list(result: object, name: str) -> ReferenceList:
    """Return ``result`` when the by-name read parsed as a ``ReferenceList``.

    Args:
        result: Parsed success body of ``get_reference_list_or_lists``.
        name: Reference-list name the read asked for.

    Returns:
        ``result``, narrowed to ``ReferenceList``.

    Raises:
        MalformedResponseError: If the body parsed as another variant.
    """
    # The generated parser tries ReferenceList first and falls through
    # to ReferenceListSummaryCollection on a mismatch. A cast let that through,
    # so get() returned a record whose label read as None and whose first write
    # failed with "has no id".
    if not isinstance(result, ReferenceList):
        to_dict = getattr(result, "to_dict", None)
        raise MalformedResponseError(
            f"get_reference_list_or_lists(name={name!r}) returned a "
            f"{type(result).__name__} where a ReferenceList was expected. The body did "
            "not parse as a ReferenceList, so the SDK will not treat it as one.",
            raw=to_dict() if callable(to_dict) else result,
        )
    return result


def _fetch_reference_list(
    datahub_api: DatahubAPI, name: str
) -> tuple[ReferenceList | None, str | None]:
    """Read one reference list and the ETag that belongs to that body.

    Args:
        datahub_api: Generated Data Hub API namespace.
        name: Reference-list name.

    Returns:
        The list and its ETag from one response. ``(None, None)`` when the list
        does not exist. The ETag is ``None`` when the server sent none.
    """
    # Use the _detailed variant to capture the ETag header, so writes
    # can attach If-Match and the server can reject a stale snapshot instead
    # of silently overwriting concurrent reference-list edits.
    # This fell back to the plain binding when the API had no
    # _detailed method, which only test fakes lacked. The fallback dropped
    # the ETag without a log line, the failure mode again, so the
    # detailed binding is required and the fakes provide it.
    response = datahub_api.get_reference_list_or_lists_detailed(name=name)
    result = ensure_datahub_success(response.parsed, missing_is_none=True)
    if result is None:
        return None, None
    return _checked_reference_list(result, name), _response_etag(response)


async def _fetch_reference_list_async(
    datahub_api: DatahubAPI, name: str
) -> tuple[ReferenceList | None, str | None]:
    """Asynchronously read one reference list and the ETag of that body.

    Args:
        datahub_api: Generated Data Hub API namespace.
        name: Reference-list name.

    Returns:
        The list and its ETag from one response. ``(None, None)`` when the list
        does not exist. The ETag is ``None`` when the server sent none.
    """
    # See the sync twin.
    response = await datahub_api.get_reference_list_or_lists_detailed_async(name=name)
    result = ensure_datahub_success(response.parsed, missing_is_none=True)
    if result is None:
        return None, None
    return _checked_reference_list(result, name), _response_etag(response)


class ReferenceListRecord(RawBackedHandle):
    """Mutable bound reference-list record.

    Args:
        datahub_api: Generated Data Hub API namespace used for list operations.
        name: Reference-list name.
        raw: Optional generated reference-list snapshot.
    """

    _editable_fields = {"label", "description", "archived", "max_code_length", "alphabetical_sort"}
    _raw_attr = "_snapshot"
    _hidden_raw_keys = frozenset({"links"})

    _datahub_api: DatahubAPI
    _name: str
    _snapshot: ReferenceList | None
    _summary: ReferenceListSummary | None
    items: ReferenceListItemsManager

    def __init__(
        self,
        *,
        datahub_api: DatahubAPI,
        name: str,
        raw: ReferenceList | None = None,
        summary: ReferenceListSummary | None = None,
        etag: str | None = None,
    ) -> None:
        """Bind the record to a Data Hub API namespace and reference-list name.

        Args:
            datahub_api: Generated Data Hub API namespace used for list operations.
            name: Reference-list name.
            raw: Optional generated reference-list snapshot to seed the record.
            summary: Optional listing summary to seed the fields it carries,
                ``label``, ``archived`` and ``max_code_length``, so reading one
                of them after a listing sends no request.
            etag: ETag from the response that produced ``raw``. The first
                whole-list PUT sends it as ``If-Match``.
        """
        # ``list()`` threw the summary fields away, so reading any of them cost a GET per
        # record and ``sasvi refs list`` over N lists made N+1 requests.
        #
        # A record seeded with a snapshot and no ETag sent its first whole-list PUT without
        # ``If-Match``, so it erased a colleague's items.
        object.__setattr__(self, "_datahub_api", datahub_api)
        object.__setattr__(self, "_name", name)
        object.__setattr__(self, "_snapshot", raw)
        object.__setattr__(self, "_summary", summary)
        object.__setattr__(self, "_etag", etag if raw is not None else None)
        object.__setattr__(self, "items", ReferenceListItemsManager(self))

    def _loaded(self, *names: str) -> Any:
        """Return a field from whatever is already in hand, or ``_MISSING``.

        Args:
            *names: Field name spellings to look for, snake_case first.

        Returns:
            The value from the full snapshot when one is loaded, else from the
            listing summary when it carries the field, else ``_MISSING``.
        """
        snapshot = cast(ReferenceList | None, object.__getattribute__(self, "_snapshot"))
        if snapshot is not None:
            return raw_get(snapshot, *names, default=_MISSING)
        summary = cast("ReferenceListSummary | None", object.__getattribute__(self, "_summary"))
        if summary is not None:
            value = raw_get(summary, *names, default=_MISSING)
            if value is not _MISSING:
                return value
        return _MISSING

    def __repr__(self) -> str:
        """Return a debug representation showing the list name and label."""
        return f"ReferenceListRecord(name={self.name!r}, label={self.label!r})"

    def __setattr__(self, name: str, value: Any) -> None:
        """Block direct field assignment, steering callers to ``update_metadata``.

        Args:
            name: Attribute name being assigned.
            value: Proposed attribute value.

        Raises:
            AttributeError: If ``name`` is an editable metadata field (use
                ``update_metadata`` instead) or is otherwise not writable.
        """
        if name.startswith("_") or name == "items":
            object.__setattr__(self, name, value)
            return
        if name in self._editable_fields:
            raise AttributeError(
                f"{name} is not autosavable on ReferenceListRecord; use update_metadata({name}=...)"
            )
        raise AttributeError(f"{name} is not editable on ReferenceListRecord")

    @property
    def name(self) -> str:
        """The reference-list name -- its stable tenant-unique identifier."""
        return cast(str, object.__getattribute__(self, "_name"))

    @property
    def label(self) -> str | None:
        """The list label.

        Returns:
            The list label, or ``None`` when unlabeled.
        """
        loaded = self._loaded("label")
        if loaded is not _MISSING:
            return None if loaded is None else str(loaded)
        return raw_str(self._ensure_snapshot(), "label")

    @property
    def description(self) -> str | None:
        """The list description.

        Returns:
            The list description, or ``None`` when absent.
        """
        return raw_str(self._ensure_snapshot(), "description")

    @property
    def archived(self) -> bool:
        """Whether the list is archived.

        Returns:
            ``True`` when the list is archived.
        """
        loaded = self._loaded("archived")
        if loaded is not _MISSING:
            return bool(loaded)
        return bool(raw_get(self._ensure_snapshot(), "archived", default=False))

    @property
    def max_code_length(self) -> int | None:
        """The maximum allowed code length.

        Returns:
            The configured maximum code length, or ``None`` when unspecified.
        """
        loaded = self._loaded("max_code_length", "maxCodeLength")
        if loaded is not _MISSING:
            return None if loaded is None else int(loaded)
        return raw_int(self._ensure_snapshot(), "max_code_length", "maxCodeLength")

    @property
    def alphabetical_sort(self) -> bool:
        """Whether the list sorts alphabetically.

        Returns:
            ``True`` when alphabetical sorting is enabled.
        """
        return bool(
            raw_get(self._ensure_snapshot(), "alphabetical_sort", "alphabeticalSort", default=False)
        )

    def refresh(self) -> ReferenceListRecord:
        """Reload the reference-list snapshot from the service."""
        object.__setattr__(self, "_snapshot", self._fetch())
        return self

    async def refresh_async(self) -> ReferenceListRecord:
        """Asynchronously reload the reference-list snapshot from the service."""
        object.__setattr__(self, "_snapshot", await self._fetch_async())
        return self

    def update_metadata(self, *, locale: str | None = None, **changes: Any) -> ReferenceListRecord:
        """Update editable reference-list metadata fields.

        Args:
            locale: Locale a label or description is written for. By default it is
                the one the server showed, read off the list's texts.
            **changes: Editable metadata fields such as ``label`` or ``description``.
                A label or description keeps its other locales. ``None`` removes
                it.
                ``alphabetical_sort=True`` also clears the items' display order,
                which the server requires.

        Returns:
            The updated bound reference-list record.

        Raises:
            AdminOperationError: If a label or description is written without
                ``locale`` and the list reads the same in several locales.
                Nothing is sent.
        """
        # Each key was applied to the cached snapshot as it was checked,
        # so a typo after a valid key, or a write the server rejected, left the
        # change in the cache and every later write sent it. Validate first,
        # then edit a copy.
        self._check_editable(changes)
        snapshot = self._ensure_snapshot()
        return self._save(_with_metadata(snapshot, changes, locale))

    async def update_metadata_async(
        self, *, locale: str | None = None, **changes: Any
    ) -> ReferenceListRecord:
        """Asynchronously update editable reference-list metadata fields.

        Args:
            locale: Locale a label or description is written for. By default it is
                the one the server showed, read off the list's texts.
            **changes: Editable metadata fields such as ``label`` or ``description``.
                A label or description keeps its other locales. ``None`` removes
                it.
                ``alphabetical_sort=True`` also clears the items' display order,
                which the server requires.

        Returns:
            The updated bound reference-list record.

        Raises:
            AdminOperationError: If a label or description is written without
                ``locale`` and the list reads the same in several locales.
                Nothing is sent.
        """
        self._check_editable(changes)
        snapshot = await self._ensure_snapshot_async()
        return await self._save_async(_with_metadata(snapshot, changes, locale))

    def _check_editable(self, changes: Mapping[str, Any]) -> None:
        for name in changes:
            if name not in self._editable_fields:
                raise AttributeError(f"{name} is not editable on ReferenceListRecord")

    def _forget_state(self) -> None:
        # The listing summary survived a metadata write, so label and
        # to_dict() reported the old value. Every cached view is dropped after a
        # write, whether it succeeded or failed, and the next read refetches.
        object.__setattr__(self, "_snapshot", None)
        object.__setattr__(self, "_etag", None)
        object.__setattr__(self, "_summary", None)

    def item(self, code: str) -> ReferenceListItemRecord | None:
        """Return one item by code.

        Archived items are returned too: check ``item.archived`` when a code
        retired with ``items.remove`` must not count as present.

        Args:
            code: Reference-list item code.

        Returns:
            The matching item record, or ``None`` when not found.

        Raises:
            ReferenceListNotFoundError: When the record has not loaded its items
                and the list no longer exists.
        """
        for item in self.items.list():
            if item.code == code:
                return item
        return None

    async def item_async(self, code: str) -> ReferenceListItemRecord | None:
        """Asynchronously return one item by code.

        Reads the items the record already holds. A record that has not loaded
        its items (one from a listing, or after a write) awaits one read of
        the list first, exactly as :meth:`item` reads it synchronously.
        Archived items are returned too.

        Args:
            code: Reference-list item code.

        Returns:
            The matching item record, or ``None`` when not found.

        Raises:
            ReferenceListNotFoundError: When the record has not loaded its items
                and the list no longer exists.
        """
        for item in await self.items.list_async():
            if item.code == code:
                return item
        return None

    def to_lookup(self, *, by: str = "code", include_archived: bool = False) -> dict[str, str]:
        """Return a simple code/label lookup for the reference list.

        Args:
            by: Lookup direction. ``"code"`` returns ``{code: label}``; ``"label"``
                returns ``{label: code}``.
            include_archived: Whether archived items are part of the lookup.
                They are left out by default, because a code retired with
                ``items.remove`` stays on the server as archived.

        Returns:
            A dictionary useful for validation and import workflows.

        Raises:
            ReferenceListValidationError: When ``by`` is not ``"code"`` or
                ``"label"``.
            AdminOperationError: When two items share the ``by`` value, so the
                lookup would be ambiguous.
        """
        _validate_lookup_key(by)
        return self._lookup(self.items.list(), by=by, include_archived=include_archived)

    async def to_lookup_async(
        self, *, by: str = "code", include_archived: bool = False
    ) -> dict[str, str]:
        """Asynchronously return a simple code/label lookup for the reference list.

        A record that has not loaded its items awaits one read of the list
        first, exactly as :meth:`to_lookup` reads it synchronously.

        Args:
            by: Lookup direction. ``"code"`` returns ``{code: label}``; ``"label"``
                returns ``{label: code}``.
            include_archived: Whether archived items are part of the lookup.
                They are left out by default, because a code retired with
                ``items.remove`` stays on the server as archived.

        Returns:
            A dictionary useful for validation and import workflows.

        Raises:
            ReferenceListValidationError: When ``by`` is not ``"code"`` or
                ``"label"``. Nothing is sent.
            AdminOperationError: When two items share the ``by`` value, so the
                lookup would be ambiguous.
        """
        _validate_lookup_key(by)
        return self._lookup(await self.items.list_async(), by=by, include_archived=include_archived)

    def _lookup(
        self,
        items: Sequence[ReferenceListItemRecord],
        *,
        by: str,
        include_archived: bool,
    ) -> dict[str, str]:
        """Build the ``to_lookup`` mapping from items already read."""
        lookup: dict[str, str] = {}
        duplicates: dict[str, int] = {}
        for item in items:
            # Archived items counted as valid values, so a code retired
            # with items.remove() still passed validate_values().
            if item.archived and not include_archived:
                continue
            key = _lookup_value_for_item(item, by=by)
            value = (item.label or item.code) if by == "code" else item.code
            if key is None or value is None:
                continue
            if key in lookup:
                duplicates[key] = duplicates.get(key, 1) + 1
                continue
            lookup[key] = value
        if duplicates:
            formatted = ", ".join(repr(key) for key in sorted(duplicates))
            raise AdminOperationError(
                f"Reference list {self.name!r} has duplicate {by} values: {formatted}"
            )
        return lookup

    def validate_values(
        self,
        values: Sequence[Any],
        *,
        by: str = "code",
        case_sensitive: bool = True,
        include_archived: bool = False,
    ) -> ReferenceListValidationResult:
        """Validate incoming values against reference-list item codes or labels.

        Args:
            values: Incoming codes or labels to validate.
            by: Validate against ``"code"`` or ``"label"`` values.
            case_sensitive: Whether comparisons preserve case.
            include_archived: Whether an archived item's value counts as valid.
                It does not by default, because a code retired with
                ``items.remove`` stays on the server as archived.

        Returns:
            A structured validation result containing missing and duplicate inputs.

        Raises:
            ReferenceListValidationError: When ``by`` is not ``"code"`` or
                ``"label"``.
            AdminOperationError: When two items share the ``by`` value (labels
                are not unique on the server), so no lookup can be built.
        """
        _validate_lookup_key(by)
        materialized_values = list(values)
        lookup = self.to_lookup(by=by, include_archived=include_archived)
        return _validation_result(materialized_values, lookup, case_sensitive=case_sensitive)

    async def validate_values_async(
        self,
        values: Sequence[Any],
        *,
        by: str = "code",
        case_sensitive: bool = True,
        include_archived: bool = False,
    ) -> ReferenceListValidationResult:
        """Asynchronously validate values against reference-list item codes or labels.

        A record that has not loaded its items awaits one read of the list
        first, exactly as :meth:`validate_values` reads it synchronously. The
        check itself is local.

        Args:
            values: Incoming codes or labels to validate.
            by: Validate against ``"code"`` or ``"label"`` values.
            case_sensitive: Whether comparisons preserve case.
            include_archived: Whether an archived item's value counts as valid.
                It does not by default, because a code retired with
                ``items.remove`` stays on the server as archived.

        Returns:
            A structured validation result containing missing and duplicate inputs.

        Raises:
            ReferenceListValidationError: When ``by`` is not ``"code"`` or
                ``"label"``. Nothing is sent.
            AdminOperationError: When two items share the ``by`` value (labels
                are not unique on the server), so no lookup can be built.
        """
        _validate_lookup_key(by)
        materialized_values = list(values)
        lookup = await self.to_lookup_async(by=by, include_archived=include_archived)
        return _validation_result(materialized_values, lookup, case_sensitive=case_sensitive)

    def _ensure_snapshot(self) -> ReferenceList:
        snapshot = cast(ReferenceList | None, object.__getattribute__(self, "_snapshot"))
        if snapshot is None:
            snapshot = self._fetch()
            object.__setattr__(self, "_snapshot", snapshot)
        return snapshot

    async def _ensure_snapshot_async(self) -> ReferenceList:
        snapshot = cast(ReferenceList | None, object.__getattribute__(self, "_snapshot"))
        if snapshot is None:
            snapshot = await self._fetch_async()
            object.__setattr__(self, "_snapshot", snapshot)
        return snapshot

    def _current_etag(self) -> str | None:
        """Capture the current server-side ETag for optimistic concurrency."""
        cached = (
            cast(str | None, object.__getattribute__(self, "_etag"))
            if hasattr(self, "_etag")
            else None
        )
        return cached

    def _fetch(self) -> ReferenceList:
        result, etag = _fetch_reference_list(self._datahub_api, self.name)
        if result is None:
            # Raise the documented typed not-found error
            # (a ReferenceListError AND NotFoundError) instead of the generic
            # AdminOperationError, so both catches fire.
            raise ReferenceListNotFoundError(f"Reference list {self.name!r} was not found")
        object.__setattr__(self, "_etag", etag)
        return result

    async def _fetch_async(self) -> ReferenceList:
        result, etag = await _fetch_reference_list_async(self._datahub_api, self.name)
        if result is None:
            # Raise the documented typed not-found error
            # (a ReferenceListError AND NotFoundError) instead of the generic
            # AdminOperationError, so both catches fire.
            raise ReferenceListNotFoundError(f"Reference list {self.name!r} was not found")
        object.__setattr__(self, "_etag", etag)
        return result

    def _warn_unguarded_write(self) -> None:
        # A whole-list PUT without If-Match overwrites whatever a
        # colleague saved since the read. It only happens when the server sent
        # no ETag, and then it must not happen silently.
        logger.warning(
            "Reference list %r: the server sent no ETag, so this write carries no "
            "If-Match and replaces the list without a concurrency check.",
            self.name,
        )

    def _save(self, snapshot: ReferenceList) -> ReferenceListRecord:
        list_id = getattr(snapshot, "id", UNSET)
        if list_id is UNSET:
            raise AdminOperationError(f"Reference list {self.name!r} has no id")
        etag = cast(
            str | None,
            object.__getattribute__(self, "_etag") if hasattr(self, "_etag") else None,
        )
        # Send If-Match so concurrent writers cannot silently clobber
        # each other; on 412 the server returns a SasError which surfaces as
        # DocumentOperationError via ensure_datahub_success.
        update_kwargs: dict[str, Any] = {
            "reference_list_id": str(list_id),
            "body": snapshot,
        }
        if etag is not None:
            update_kwargs["if_match"] = etag
        else:
            self._warn_unguarded_write()
        try:
            # Validate the response (raises on error) but discard it —
            # the snapshot is cleared below to force a fresh ETag-bearing refetch.
            ensure_datahub_success(self._datahub_api.update_reference_list(**update_kwargs))
        except DocumentOperationError as exc:
            # Surface as a typed concurrent-modification error so callers can
            # distinguish a stale-snapshot conflict from generic failures and
            # refresh-and-retry (it is a ConflictError, not a generic admin error).
            # Branch on the status, not on message text. The status is
            # attached now, and the wording came from whatever the server sent.
            if isinstance(exc, ConflictError) or exc.status_code in {409, 412}:
                raise ReferenceListConcurrentModificationError(
                    f"Concurrent modification detected on reference list {self.name!r}: "
                    "the snapshot changed since it was loaded. Refresh and retry."
                ) from exc
            raise
        finally:
            # Clear BOTH the snapshot and the ETag after a write. Keeping the
            # updated snapshot while nulling the ETag left the next write with a
            # non-None snapshot (so _ensure_snapshot never refetched) and a None
            # ETag (so no If-Match was sent) — silently defeating the optimistic
            # concurrency on consecutive writes to the same bound record. Forcing a
            # fresh detailed refetch re-arms If-Match. After a failed write too.
            self._forget_state()
        return self

    async def _save_async(self, snapshot: ReferenceList) -> ReferenceListRecord:
        list_id = getattr(snapshot, "id", UNSET)
        if list_id is UNSET:
            raise AdminOperationError(f"Reference list {self.name!r} has no id")
        etag = cast(
            str | None,
            object.__getattribute__(self, "_etag") if hasattr(self, "_etag") else None,
        )
        update_kwargs: dict[str, Any] = {
            "reference_list_id": str(list_id),
            "body": snapshot,
        }
        if etag is not None:
            update_kwargs["if_match"] = etag
        else:
            self._warn_unguarded_write()
        try:
            # Validate (raises on error) and discard; snapshot is cleared
            # below to force a fresh ETag-bearing refetch.
            ensure_datahub_success(
                await self._datahub_api.update_reference_list_async(**update_kwargs)
            )
        except DocumentOperationError as exc:
            # Branch on the status, not on message text. The status is
            # attached now, and the wording came from whatever the server sent.
            if isinstance(exc, ConflictError) or exc.status_code in {409, 412}:
                raise ReferenceListConcurrentModificationError(
                    f"Concurrent modification detected on reference list {self.name!r}: "
                    "the snapshot changed since it was loaded. Refresh and retry."
                ) from exc
            raise
        finally:
            # See _save.
            self._forget_state()
        return self

    def _snapshot_items(
        self,
        snapshot: ReferenceList,
    ) -> list[ReferenceListItem]:
        items = getattr(snapshot, "items", UNSET)
        if items is UNSET:
            return []
        return [cast(ReferenceListItem, item) for item in cast(list[Any], items)]

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of what this record has loaded.

        Serializing sends no requests. Fields the record has not loaded are
        ``None`` rather than fabricated, and ``items`` is ``None`` rather than an
        empty list. Call
        :meth:`refresh` (or :meth:`refresh_async`) first for the full picture.

        Returns:
            The loaded reference-list state.
        """
        # This used to call ``_ensure_snapshot()`` and ``items.list()``, so
        # serializing a record fetched it, and fetched its items. Rendering a listing with
        # ``--json`` cost a request per row from inside a ``json.dumps`` call, and
        # serializing depended on the client still being open. It is local-only now,
        # exactly as ``Document.to_dict()`` is.
        snapshot = cast(ReferenceList | None, object.__getattribute__(self, "_snapshot"))
        loaded_items = None if snapshot is None else self._snapshot_items(snapshot)
        return {
            "id": self._local_or_none("id"),
            "name": self.name,
            "label": self._local_or_none("label"),
            "description": self._local_or_none("description"),
            "archived": self._local_or_none("archived"),
            "max_code_length": self._local_or_none("max_code_length", "maxCodeLength"),
            "alphabetical_sort": self._local_or_none("alphabetical_sort", "alphabeticalSort"),
            "items": None if loaded_items is None else [item.to_dict() for item in loaded_items],
        }

    def _local_or_none(self, *names: str) -> Any:
        """Return a loaded field, or ``None`` when nothing in hand carries it.

        Args:
            *names: Field name spellings to look for, snake_case first.

        Returns:
            The loaded value, or ``None``.
        """
        value = self._loaded(*names)
        return None if value is _MISSING else value


class ReferenceListsService:
    """Service for listing, fetching, and creating reference lists.

    Args:
        datahub_api: Generated Data Hub API namespace used for list operations.
    """

    def __init__(self, *, datahub_api: DatahubAPI) -> None:
        """Bind the service to a generated Data Hub API namespace.

        Args:
            datahub_api: Generated Data Hub API namespace used for list operations.
        """
        self._datahub_api = datahub_api

    def list(
        self,
        *,
        page_size: int = 1000,
        max_items: int | None = None,
    ) -> list[ReferenceListRecord]:
        """List available reference lists as bound records.

        Args:
            page_size: Number of summaries to request per page.
            max_items: Optional maximum number of records to return.

        Returns:
            Bound reference-list records visible to the current user.

        Raises:
            ReferenceListValidationError: When ``page_size`` or ``max_items`` is
                not positive.
            IncompleteListingError: When the listing cannot be finished because
                the server stopped advancing or the page cap was reached. The
                offset to resume from is on the error.
        """
        if page_size <= 0:
            raise ReferenceListValidationError(
                "page_size must be greater than 0",
                details=[f"page_size={page_size!r}"],
            )
        if max_items is not None and max_items <= 0:
            raise ReferenceListValidationError(
                "max_items must be greater than 0",
                details=[f"max_items={max_items!r}"],
            )

        # The sync and async twins of this loop had drifted into
        # different termination rules. The sync one checked the short page
        # before the server's count, so a server that clamped ``limit`` below
        # what was asked ended the listing at page one; only the async one got
        # the treatment. Neither had a page cap or repeat detection.
        # Deleting both loops in favor of the shared paginator is what keeps
        # them from drifting apart again.
        served_single = False

        def fetch_page(start: int, limit: int) -> Page[ReferenceListRecord]:
            nonlocal served_single
            if served_single:
                # The endpoint answered with one bare ReferenceList rather than
                # a collection, so the whole answer was already returned.
                return Page(items=[], total=1, consumed=0)
            result = ensure_datahub_success(
                self._datahub_api.get_reference_list_or_lists(start=start, limit=limit)
            )
            if result is None:
                return Page(items=[], total=0, consumed=0)
            if isinstance(result, ReferenceList):
                served_single = True
                # The record was seeded with this body and no ETag, so
                # its first write went out without If-Match while the WARNING
                # blamed the server. It starts empty instead: the first read or
                # write fetches body and ETag from one detailed response.
                return Page(
                    items=[
                        ReferenceListRecord(
                            datahub_api=self._datahub_api,
                            name=result.name,
                        )
                    ],
                    total=1,
                    consumed=1,
                )
            if not isinstance(result, ReferenceListSummaryCollection):
                return Page(items=[], total=0, consumed=0)
            items = getattr(result, "items", UNSET)
            if items is UNSET:
                return Page(items=[], total=0, consumed=0)
            raw_items = cast(list[Any], items)
            return Page(
                items=[
                    ReferenceListRecord(
                        datahub_api=self._datahub_api,
                        name=item.name,
                        # Keep the label, archived flag and code length
                        # the listing already returned. Dropping them made
                        # every metadata read a GET per record.
                        summary=cast(ReferenceListSummary, item),
                    )
                    for item in raw_items
                    if getattr(item, "name", UNSET) is not UNSET
                ],
                total=server_count(result),
                # Advance on the RAW server page length,
                # not the filtered record count. A summary dropped for a missing
                # name would otherwise make a full page look short.
                consumed=len(raw_items),
            )

        return list(
            paginate(
                fetch_page,
                page_size=page_size,
                max_items=max_items,
                id_of=lambda record: record.name,
                label="Reference list",
            )
        )

    async def list_async(
        self,
        *,
        page_size: int = 1000,
        max_items: int | None = None,
    ) -> builtins.list[ReferenceListRecord]:
        """Asynchronously list available reference lists as bound records.

        Args:
            page_size: Number of summaries to request per page.
            max_items: Optional maximum number of records to return.

        Returns:
            Bound reference-list records visible to the current user.

        Raises:
            ReferenceListValidationError: When ``page_size`` or ``max_items`` is
                not positive.
            IncompleteListingError: When the listing cannot be finished because
                the server stopped advancing or the page cap was reached. The
                offset to resume from is on the error.
        """
        if page_size <= 0:
            raise ReferenceListValidationError(
                "page_size must be greater than 0",
                details=[f"page_size={page_size!r}"],
            )
        if max_items is not None and max_items <= 0:
            raise ReferenceListValidationError(
                "max_items must be greater than 0",
                details=[f"max_items={max_items!r}"],
            )

        # The sync and async twins of this loop had drifted into
        # different termination rules. The sync one checked the short page
        # before the server's count, so a server that clamped ``limit`` below
        # what was asked ended the listing at page one; only the async one got
        # the treatment. Neither had a page cap or repeat detection.
        # Deleting both loops in favor of the shared paginator is what keeps
        # them from drifting apart again.
        served_single = False

        async def fetch_page(start: int, limit: int) -> Page[ReferenceListRecord]:
            nonlocal served_single
            if served_single:
                # The endpoint answered with one bare ReferenceList rather than
                # a collection, so the whole answer was already returned.
                return Page(items=[], total=1, consumed=0)
            result = ensure_datahub_success(
                await self._datahub_api.get_reference_list_or_lists_async(start=start, limit=limit)
            )
            if result is None:
                return Page(items=[], total=0, consumed=0)
            if isinstance(result, ReferenceList):
                served_single = True
                # The record was seeded with this body and no ETag, so
                # its first write went out without If-Match while the WARNING
                # blamed the server. It starts empty instead: the first read or
                # write fetches body and ETag from one detailed response.
                return Page(
                    items=[
                        ReferenceListRecord(
                            datahub_api=self._datahub_api,
                            name=result.name,
                        )
                    ],
                    total=1,
                    consumed=1,
                )
            if not isinstance(result, ReferenceListSummaryCollection):
                return Page(items=[], total=0, consumed=0)
            items = getattr(result, "items", UNSET)
            if items is UNSET:
                return Page(items=[], total=0, consumed=0)
            raw_items = cast(list[Any], items)
            return Page(
                items=[
                    ReferenceListRecord(
                        datahub_api=self._datahub_api,
                        name=item.name,
                        # Keep the label, archived flag and code length
                        # the listing already returned. Dropping them made
                        # every metadata read a GET per record.
                        summary=cast(ReferenceListSummary, item),
                    )
                    for item in raw_items
                    if getattr(item, "name", UNSET) is not UNSET
                ],
                total=server_count(result),
                # Advance on the RAW server page length,
                # not the filtered record count. A summary dropped for a missing
                # name would otherwise make a full page look short.
                consumed=len(raw_items),
            )

        return [
            record
            async for record in paginate_async(
                fetch_page,
                page_size=page_size,
                max_items=max_items,
                id_of=lambda record: record.name,
                label="Reference list",
            )
        ]

    def list_all(
        self,
        *,
        page_size: int = 1000,
        max_items: int | None = None,
    ) -> builtins.list[ReferenceListRecord]:
        """Alias for :meth:`list` with explicit paging controls.

        Args:
            page_size: Number of reference lists to request per page.
            max_items: Optional maximum number of records to return.
        """
        return self.list(page_size=page_size, max_items=max_items)

    async def list_all_async(
        self,
        *,
        page_size: int = 1000,
        max_items: int | None = None,
    ) -> builtins.list[ReferenceListRecord]:
        """Async alias for :meth:`list_async` with explicit paging controls.

        Args:
            page_size: Number of reference lists to request per page.
            max_items: Optional maximum number of records to return.
        """
        return await self.list_async(page_size=page_size, max_items=max_items)

    def get(self, *, name: str) -> ReferenceListRecord | None:
        """Fetch a reference list by name.

        Args:
            name: Reference-list name.

        Returns:
            The bound reference-list record, or ``None`` when not found.
        """
        # The plain read dropped the ETag, so the first write on the
        # returned record went out without If-Match and erased concurrent edits.
        result, etag = _fetch_reference_list(self._datahub_api, name)
        if result is None:
            return None
        return ReferenceListRecord(
            datahub_api=self._datahub_api,
            name=name,
            raw=result,
            etag=etag,
        )

    async def get_async(self, *, name: str) -> ReferenceListRecord | None:
        """Asynchronously fetch a reference list by name.

        Args:
            name: Reference-list name.

        Returns:
            The bound reference-list record, or ``None`` when not found.
        """
        # See get(). The ETag travels with the body it describes.
        result, etag = await _fetch_reference_list_async(self._datahub_api, name)
        if result is None:
            return None
        return ReferenceListRecord(
            datahub_api=self._datahub_api,
            name=name,
            raw=result,
            etag=etag,
        )

    def create(
        self,
        *,
        name: str,
        archived: bool = False,
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        label: str | None = None,
        description: str | None = None,
        items: Sequence[
            str
            | ReferenceListItem
            | ReferenceListItemRecord
            | ReferenceListItemInput
            | Mapping[str, Any]
        ]
        | None = None,
        locale: str | None = _DEFAULT_LOCALE,
    ) -> ReferenceListRecord:
        """Create a reference list.

        Args:
            name: Reference-list name.
            archived: Whether the list starts archived.
            max_code_length: Maximum allowed item-code length.
            alphabetical_sort: Whether the list should sort alphabetically.
            label: Optional display label.
            description: Optional description text.
            items: Optional initial item payloads. A code string gets the label
                the server makes from it.
            locale: Locale the labels and descriptions are written for. The tenant
                must support it. With ``None`` they are sent without a locale, and
                the server ignores them.

        Returns:
            The created bound reference-list record.
        """
        payload = _create_payload(
            name,
            items,
            label=label,
            description=description,
            max_code_length=max_code_length,
            alphabetical_sort=alphabetical_sort,
            archived=archived,
            locale=locale,
        )
        return self._create_from_payload(payload)

    async def create_async(
        self,
        *,
        name: str,
        archived: bool = False,
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        label: str | None = None,
        description: str | None = None,
        items: Sequence[
            str
            | ReferenceListItem
            | ReferenceListItemRecord
            | ReferenceListItemInput
            | Mapping[str, Any]
        ]
        | None = None,
        locale: str | None = _DEFAULT_LOCALE,
    ) -> ReferenceListRecord:
        """Asynchronously create a reference list.

        Args:
            name: Reference-list name.
            archived: Whether the list starts archived.
            max_code_length: Maximum allowed item-code length.
            alphabetical_sort: Whether the list should sort alphabetically.
            label: Optional display label.
            description: Optional description text.
            items: Optional initial item payloads. A code string gets the label
                the server makes from it.
            locale: Locale the labels and descriptions are written for. The tenant
                must support it. With ``None`` they are sent without a locale, and
                the server ignores them.

        Returns:
            The created bound reference-list record.
        """
        # This bridged create() onto a worker thread, the only thread
        # bridge in the module and a write that cannot be cancelled, for one
        # POST that has a native async binding.
        payload = _create_payload(
            name,
            items,
            label=label,
            description=description,
            max_code_length=max_code_length,
            alphabetical_sort=alphabetical_sort,
            archived=archived,
            locale=locale,
        )
        return await self._create_from_payload_async(payload)

    def create_from_values(
        self,
        name: str,
        values: Sequence[str],
        *,
        label: str | None = None,
        description: str | None = None,
        code_strategy: str = "upper_slug",
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        archived: bool = False,
        locale: str | None = _DEFAULT_LOCALE,
    ) -> ReferenceListRecord:
        """Create a reference list from display values.

        Args:
            name: Reference-list name.
            values: Display labels to create as items.
            label: Optional list label. Defaults to ``name`` for localized labels.
            description: Optional description text.
            code_strategy: Strategy used to generate item codes: ``"label"``,
                ``"lower"``, ``"numeric"``, or ``"upper_slug"``.
            max_code_length: Maximum allowed item-code length.
            alphabetical_sort: Whether the list should sort alphabetically.
            archived: Whether the list starts archived.
            locale: Locale the labels and the description are written for. The
                tenant must support it. With ``None`` they are sent without a
                locale, and the server ignores them.

        Returns:
            The created bound reference-list record.

        Raises:
            ReferenceListValidationError: When ``code_strategy`` is unknown.
                Nothing is sent.
            AdminOperationError: When a generated code is empty, too long or
                not unique. Nothing is sent.
            DocumentOperationError: When the server rejects the list.
        """
        payload = _payload_from_values(
            name,
            values,
            label=label,
            description=description,
            code_strategy=code_strategy,
            max_code_length=max_code_length,
            alphabetical_sort=alphabetical_sort,
            archived=archived,
            locale=locale,
        )
        return self._create_from_payload(payload)

    async def create_from_values_async(
        self,
        name: str,
        values: Sequence[str],
        *,
        label: str | None = None,
        description: str | None = None,
        code_strategy: str = "upper_slug",
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        archived: bool = False,
        locale: str | None = _DEFAULT_LOCALE,
    ) -> ReferenceListRecord:
        """Asynchronously create a reference list from display values.

        Args:
            name: Reference-list name.
            values: Display labels to create as items.
            label: Optional list label. Defaults to ``name`` for localized labels.
            description: Optional description text.
            code_strategy: Strategy used to generate item codes: ``"label"``,
                ``"lower"``, ``"numeric"``, or ``"upper_slug"``.
            max_code_length: Maximum allowed item-code length.
            alphabetical_sort: Whether the list should sort alphabetically.
            archived: Whether the list starts archived.
            locale: Locale the labels and the description are written for. The
                tenant must support it. With ``None`` they are sent without a
                locale, and the server ignores them.

        Returns:
            The created bound reference-list record.

        Raises:
            ReferenceListValidationError: When ``code_strategy`` is unknown.
                Nothing is sent.
            AdminOperationError: When a generated code is empty, too long or
                not unique. Nothing is sent.
            DocumentOperationError: When the server rejects the list.
        """
        payload = _payload_from_values(
            name,
            values,
            label=label,
            description=description,
            code_strategy=code_strategy,
            max_code_length=max_code_length,
            alphabetical_sort=alphabetical_sort,
            archived=archived,
            locale=locale,
        )
        return await self._create_from_payload_async(payload)

    def create_from_mapping(
        self,
        name: str,
        items: Mapping[str, str],
        *,
        label: str | None = None,
        description: str | None = None,
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        archived: bool = False,
        locale: str | None = _DEFAULT_LOCALE,
    ) -> ReferenceListRecord:
        """Create a reference list from ``{code: label}`` items.

        Args:
            name: Reference-list name.
            items: Mapping of item codes to display labels. Insertion order is
                kept with ``alphabetical_sort=False``.
            label: Optional list label. Defaults to ``name`` for localized labels.
            description: Optional description text.
            max_code_length: Maximum allowed item-code length.
            alphabetical_sort: Whether the list should sort alphabetically.
            archived: Whether the list starts archived.
            locale: Locale the labels and the description are written for. The
                tenant must support it. With ``None`` they are sent without a
                locale, and the server ignores them.

        Returns:
            The created bound reference-list record.

        Raises:
            AdminOperationError: When a code is longer than
                ``max_code_length``. Nothing is sent.
            DocumentOperationError: When the server rejects the list.
        """
        payload = _payload_from_mapping(
            name,
            items,
            label=label,
            description=description,
            max_code_length=max_code_length,
            alphabetical_sort=alphabetical_sort,
            archived=archived,
            locale=locale,
        )
        return self._create_from_payload(payload)

    async def create_from_mapping_async(
        self,
        name: str,
        items: Mapping[str, str],
        *,
        label: str | None = None,
        description: str | None = None,
        max_code_length: int = 50,
        alphabetical_sort: bool = True,
        archived: bool = False,
        locale: str | None = _DEFAULT_LOCALE,
    ) -> ReferenceListRecord:
        """Asynchronously create a reference list from ``{code: label}`` items.

        Args:
            name: Reference-list name.
            items: Mapping of item codes to display labels. Insertion order is
                kept with ``alphabetical_sort=False``.
            label: Optional list label. Defaults to ``name`` for localized labels.
            description: Optional description text.
            max_code_length: Maximum allowed item-code length.
            alphabetical_sort: Whether the list should sort alphabetically.
            archived: Whether the list starts archived.
            locale: Locale the labels and the description are written for. The
                tenant must support it. With ``None`` they are sent without a
                locale, and the server ignores them.

        Returns:
            The created bound reference-list record.

        Raises:
            AdminOperationError: When a code is longer than
                ``max_code_length``. Nothing is sent.
            DocumentOperationError: When the server rejects the list.
        """
        payload = _payload_from_mapping(
            name,
            items,
            label=label,
            description=description,
            max_code_length=max_code_length,
            alphabetical_sort=alphabetical_sort,
            archived=archived,
            locale=locale,
        )
        return await self._create_from_payload_async(payload)

    def _create_from_model(self, body: ReferenceList) -> ReferenceListRecord:
        # The detailed binding is required; see _fetch_reference_list.
        response = self._datahub_api.create_reference_list_detailed(body=body)
        created = ensure_datahub_success(response.parsed)
        etag = _response_etag(response)
        # A created record seeded with a body and no ETag sent its first
        # whole-list PUT without If-Match. With no ETag on the 201 the record
        # starts empty, so the first read or write fetches body and ETag from
        # one response. Fetching only a fresh ETag for the older 201 body would
        # pass If-Match while writing stale items (the shape).
        return ReferenceListRecord(
            datahub_api=self._datahub_api,
            name=body.name,
            raw=cast(ReferenceList, created) if etag is not None else None,
            etag=etag,
        )

    async def _create_from_model_async(self, body: ReferenceList) -> ReferenceListRecord:
        # The detailed binding is required; see _fetch_reference_list.
        response = await self._datahub_api.create_reference_list_detailed_async(body=body)
        created = ensure_datahub_success(response.parsed)
        etag = _response_etag(response)
        # See _create_from_model.
        return ReferenceListRecord(
            datahub_api=self._datahub_api,
            name=body.name,
            raw=cast(ReferenceList, created) if etag is not None else None,
            etag=etag,
        )

    def _create_from_payload(self, payload: Mapping[str, Any]) -> ReferenceListRecord:
        body = ReferenceList.from_dict(payload)
        return self._create_from_model(body)

    async def _create_from_payload_async(self, payload: Mapping[str, Any]) -> ReferenceListRecord:
        body = ReferenceList.from_dict(payload)
        return await self._create_from_model_async(body)


def _create_payload(
    name: str,
    items: Sequence[
        str
        | ReferenceListItem
        | ReferenceListItemRecord
        | ReferenceListItemInput
        | Mapping[str, Any]
    ]
    | None,
    *,
    label: str | None,
    description: str | None,
    max_code_length: int,
    alphabetical_sort: bool,
    archived: bool,
    locale: str | None,
) -> dict[str, Any]:
    """Build the create body for ``create`` and the builders on top of it.

    Returns:
        The ``ReferenceList`` wire payload.
    """
    payload: dict[str, Any] = {
        "name": name,
        "archived": archived,
        "maxCodeLength": max_code_length,
        "alphabeticalSort": alphabetical_sort,
        "referenceListType": _NORMAL_REFERENCE_LIST_TYPE,
        "hierarchyLevel": 0,
    }
    if label is not None:
        payload["label"] = label
    if description is not None:
        payload["description"] = description
    locales = None if locale is None else _Locales({}, locale)
    if locales is not None:
        _localize_new(payload, locales)
    if items is not None:
        payload["items"] = _normalize_reference_list_item_payloads(
            items, alphabetical_sort=alphabetical_sort, locales=locales
        )
    return payload


def _payload_from_values(
    name: str,
    values: Sequence[str],
    *,
    label: str | None,
    description: str | None,
    code_strategy: str,
    max_code_length: int,
    alphabetical_sort: bool,
    archived: bool,
    locale: str | None,
) -> dict[str, Any]:
    """Build the create body for ``create_from_values`` and its async twin.

    Generates a code per value and checks the codes before anything is sent.

    Returns:
        The ``ReferenceList`` wire payload.
    """
    code_to_labels: dict[str, list[str]] = {}
    items: list[dict[str, Any]] = []
    for index, value in enumerate(values):
        item_label = str(value)
        code = _generated_reference_code(item_label, strategy=code_strategy, index=index)
        code_to_labels.setdefault(code, []).append(item_label)
        items.append({"code": code, "label": item_label})
    _ensure_reference_codes_are_usable(
        code_to_labels,
        max_code_length=max_code_length,
    )
    payload = _create_payload(
        name,
        items,
        label=label,
        description=description,
        max_code_length=max_code_length,
        alphabetical_sort=alphabetical_sort,
        archived=archived,
        locale=locale,
    )
    return _with_default_label(payload, locale)


def _payload_from_mapping(
    name: str,
    items: Mapping[str, str],
    *,
    label: str | None,
    description: str | None,
    max_code_length: int,
    alphabetical_sort: bool,
    archived: bool,
    locale: str | None,
) -> dict[str, Any]:
    """Build the create body for ``create_from_mapping`` and its async twin.

    Checks the codes before anything is sent.

    Returns:
        The ``ReferenceList`` wire payload.
    """
    code_to_labels = {str(code): [str(item_label)] for code, item_label in items.items()}
    _ensure_reference_codes_are_usable(
        code_to_labels,
        max_code_length=max_code_length,
    )
    payload = _create_payload(
        name,
        [{"code": str(code), "label": str(item_label)} for code, item_label in items.items()],
        label=label,
        description=description,
        max_code_length=max_code_length,
        alphabetical_sort=alphabetical_sort,
        archived=archived,
        locale=locale,
    )
    return _with_default_label(payload, locale)


def _with_default_label(payload: dict[str, Any], locale: str | None) -> dict[str, Any]:
    # The builders have always labelled a list without a label with its name.
    if locale is not None and "label" not in payload:
        payload["localizedLabels"] = [{"localeCd": locale, "label": payload["name"]}]
    return payload


def _validation_result(
    values: list[Any], lookup: Mapping[str, str], *, case_sensitive: bool
) -> ReferenceListValidationResult:
    """Check values against a ``to_lookup`` mapping; shared by both validate twins.

    Returns:
        The missing and duplicate inputs.
    """
    valid_values = {
        _normalize_reference_value(value, case_sensitive=case_sensitive) for value in lookup
    }
    counts: dict[str, int] = {}
    originals: dict[str, Any] = {}
    for value in values:
        normalized = _normalize_reference_value(value, case_sensitive=case_sensitive)
        counts[normalized] = counts.get(normalized, 0) + 1
        originals.setdefault(normalized, value)

    missing = tuple(
        ReferenceListValidationIssue(value=originals[normalized])
        for normalized in counts
        if normalized not in valid_values
    )
    duplicates = tuple(
        ReferenceListValidationIssue(
            value=originals[normalized],
            count=count,
        )
        for normalized, count in counts.items()
        if count > 1
    )
    return ReferenceListValidationResult(
        valid=not missing and not duplicates,
        checked_count=len(values),
        missing=missing,
        duplicates=duplicates,
    )


def _with_metadata(
    snapshot: ReferenceList, changes: Mapping[str, Any], locale: str | None
) -> ReferenceList:
    """Return a copy of ``snapshot`` with the metadata ``changes`` applied."""
    payload = snapshot.to_dict()
    locales = _Locales(payload, locale)
    targets = {
        name: locales.of_text(payload, name) for name in _LOCALIZED_TEXT_KEYS if name in changes
    }
    for name, value in changes.items():
        if name in targets:
            _set_localized_text(payload, name, value, targets[name])
        else:
            payload[_METADATA_WIRE_NAMES.get(name, name)] = value
    if payload.get("alphabeticalSort"):
        payload["items"] = [{**item, "displayIndex": 0} for item in payload.get("items") or ()]
    return ReferenceList.from_dict(payload)


def _copied(snapshot: ReferenceList) -> ReferenceList:
    """Return an independent copy of a generated reference list.

    ``copy.deepcopy`` would duplicate the generated ``UNSET`` sentinel, which the
    models compare by identity, so the copy goes through the wire form.
    """
    return ReferenceList.from_dict(snapshot.to_dict())

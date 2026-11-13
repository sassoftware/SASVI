# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Result wrappers for document-domain manager methods.

Comment, attachment, and relationship managers used to leak raw
openapi-generated models, which type every field ``X | Unset``. That kills IDE
autocomplete and produces ugly reprs in notebooks. These handwritten wrappers
expose the same data with clean ``X | None`` field types and a ``.raw`` escape
hatch back to the generated model.

Pattern matches :class:`sasvi.search.results.Vertex` /
:class:`~sasvi.search.results.Edge` etc. Every wrapper has:

* per-field ``@property`` accessors returning ``X | None``
* ``.raw`` typed escape hatch
* ``.to_dict()`` JSON-serializable snapshot
* readable ``__repr__``
"""

from __future__ import annotations

import datetime as _datetime
from collections.abc import Mapping
from typing import Any, cast
from uuid import UUID

from .._generated.datahub.models.action import Action as _GeneratedAction
from .._generated.datahub.models.action_items_item import ActionItemsItem
from .._generated.datahub.models.action_summary import ActionSummary as _GeneratedActionSummary
from .._generated.datahub.models.child_version import ChildVersion as _GeneratedChildVersion
from .._generated.datahub.models.child_version_summary import (
    ChildVersionSummary as _GeneratedChildVersionSummary,
)
from .._generated.datahub.models.comment import Comment as _GeneratedComment
from .._generated.datahub.models.comment_category_summary import CommentCategorySummary
from .._generated.datahub.models.comment_user import CommentUser
from .._generated.datahub.models.field_value import FieldValue as _GeneratedFieldValue
from .._generated.datahub.models.file import File as _GeneratedAttachmentFile
from .._generated.datahub.models.file_properties import FileProperties
from .._generated.datahub.models.historyinfo import Historyinfo
from .._generated.datahub.models.relationship_link import (
    RelationshipLink as _GeneratedRelationshipLink,
)
from .._generated.datahub.models.relationship_link_field_values import (
    RelationshipLinkFieldValues,
)
from .._generated.datahub.models.restricted_fields import RestrictedFields
from .._generated.datahub.models.sas_link import SasLink
from .._generated.datahub.models.sheet import Sheet as _GeneratedSheet
from .._generated.datahub.models.sheet_cell import SheetCell
from .._generated.datahub.models.sheet_type import SheetType
from .._generated.datahub.models.version import Version as _GeneratedVersion
from .._generated.datahub.models.version_summary import VersionSummary as _GeneratedVersionSummary
from .._generated.datahub.models.version_value import VersionValue as _GeneratedVersionValue
from .._typing import JsonObject
from ..handles import (
    RawBackedHandle,
    raw_bool,
    raw_get,
    raw_int,
    raw_str,
    raw_to_python,
    unset_to_none,
)


def _datetime_or_none(value: object) -> _datetime.datetime | None:
    return value if isinstance(value, _datetime.datetime) else None


# ---------------------------------------------------------------------------
# CommentRecord — wraps the generated Comment model
# ---------------------------------------------------------------------------


class CommentRecord:
    """Normalized comment record returned by ``Document.comments.list()``."""

    __slots__ = ("_raw",)

    def __init__(self, raw: _GeneratedComment) -> None:
        """Wrap a generated ``Comment`` model.

        Args:
            raw: The generated Data Hub ``Comment`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedComment:
        """The underlying generated SAS ``Comment`` model."""
        return cast(_GeneratedComment, object.__getattribute__(self, "_raw"))

    @property
    def id(self) -> int | None:
        """Numeric identifier of the comment within the document."""
        return unset_to_none(self.raw.id)

    @property
    def category(self) -> str | None:
        """Comment category (e.g. ``"GENERAL"``)."""
        return unset_to_none(self.raw.category)

    @property
    def author(self) -> CommentUser | None:
        """User who authored the comment."""
        return unset_to_none(self.raw.author)

    @property
    def author_name(self) -> str | None:
        """Display name of the comment's author (``None`` when unknown)."""
        author = unset_to_none(self.raw.author)
        return raw_str(author, "name") if author is not None else None

    @property
    def author_id(self) -> str | None:
        """Identifier of the comment's author (``None`` when unknown)."""
        author = unset_to_none(self.raw.author)
        return raw_str(author, "id") if author is not None else None

    @property
    def create_date(self) -> _datetime.datetime | None:
        """Timestamp when the comment was created."""
        return unset_to_none(self.raw.create_date)

    @property
    def last_updated_at(self) -> _datetime.datetime | None:
        """Timestamp when the comment was last edited."""
        return unset_to_none(self.raw.last_updated_at)

    @property
    def last_updated_by(self) -> str | None:
        """User who last edited the comment."""
        return unset_to_none(self.raw.last_updated_by)

    @property
    def detail(self) -> str | None:
        """The comment's text body."""
        return unset_to_none(self.raw.detail)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the comment."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __eq__(self, other: object) -> bool:
        """Compare two comment records by identifier."""
        if not isinstance(other, CommentRecord):
            return NotImplemented
        # A record without an id compared equal to every other id-less
        # record of its kind, so two such comments collapsed into one in a set.
        if self.id is None or other.id is None:
            return self is other
        return self.id == other.id

    def __hash__(self) -> int:
        """Hash the comment record by its identifier."""
        return hash(self.id) if self.id is not None else object.__hash__(self)

    def __repr__(self) -> str:
        """Return a readable representation with id, category, and detail."""
        return f"CommentRecord(id={self.id}, category={self.category!r}, detail={self.detail!r})"


# ---------------------------------------------------------------------------
# AttachmentRecord — wraps the generated File model
# ---------------------------------------------------------------------------


class AttachmentRecord:
    """Normalized attachment record returned by ``Document.attachments.list()``."""

    __slots__ = ("_raw",)

    def __init__(self, raw: _GeneratedAttachmentFile) -> None:
        """Wrap a generated ``File`` model.

        Args:
            raw: The generated Data Hub ``File`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedAttachmentFile:
        """The underlying generated SAS ``File`` model."""
        return cast(_GeneratedAttachmentFile, object.__getattribute__(self, "_raw"))

    @property
    def id(self) -> UUID | None:
        """Unique identifier of the attachment file."""
        return unset_to_none(self.raw.id)

    @property
    def name(self) -> str | None:
        """Current display name of the attachment."""
        return unset_to_none(self.raw.name)

    @property
    def original_name(self) -> str | None:
        """Original file name captured when the attachment was uploaded."""
        return unset_to_none(self.raw.original_name)

    @property
    def category(self) -> str | None:
        """VI file category assigned to the attachment."""
        return unset_to_none(self.raw.category)

    @property
    def location(self) -> str | None:
        """Storage location (managed-folder path/URI) of the attachment."""
        return unset_to_none(self.raw.location)

    @property
    def type_name(self) -> str | None:
        """Attachment type (generated model calls this ``type_``)."""
        return unset_to_none(self.raw.type_)

    @property
    def size(self) -> int | None:
        """Size of the attachment content in bytes."""
        return unset_to_none(self.raw.size)

    @property
    def description(self) -> str | None:
        """Free-text description of the attachment."""
        return unset_to_none(self.raw.description)

    @property
    def properties(self) -> FileProperties | None:
        """Additional file metadata properties."""
        return unset_to_none(self.raw.properties)

    def properties_dict(self) -> dict[str, object]:
        """Return the file metadata properties as a plain dictionary.

        Returns:
            The ``properties`` payload converted to built-in Python types, or
            an empty dictionary when the attachment carries none.
        """
        value = raw_to_python(unset_to_none(self.raw.properties))
        return dict(value) if isinstance(value, Mapping) else {}

    @property
    def links(self) -> list[SasLink]:
        """Hypermedia links for the attachment (empty when none)."""
        value = unset_to_none(self.raw.links)
        return list(value) if value is not None else []

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the attachment."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __eq__(self, other: object) -> bool:
        """Compare two attachment records by identifier."""
        if not isinstance(other, AttachmentRecord):
            return NotImplemented
        if self.id is None or other.id is None:
            return self is other
        return self.id == other.id

    def __hash__(self) -> int:
        """Hash the attachment record by its identifier."""
        return hash(self.id) if self.id is not None else object.__hash__(self)

    def __repr__(self) -> str:
        """Return a readable representation with id, name, and size."""
        return f"AttachmentRecord(id={self.id}, name={self.name!r}, size={self.size})"


# ---------------------------------------------------------------------------
# RelationshipLinkRecord — wraps the generated RelationshipLink model
# ---------------------------------------------------------------------------


class RelationshipLinkRecord:
    """Normalized relationship-link record returned by ``Document.relationships``."""

    __slots__ = ("_raw",)

    def __init__(self, raw: _GeneratedRelationshipLink) -> None:
        """Wrap a generated ``RelationshipLink`` model.

        Args:
            raw: The generated Data Hub ``RelationshipLink`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedRelationshipLink:
        """The underlying generated SAS ``RelationshipLink`` model."""
        return cast(_GeneratedRelationshipLink, object.__getattribute__(self, "_raw"))

    @property
    def id(self) -> str | None:
        """Unique identifier of the relationship link."""
        return unset_to_none(self.raw.id)

    @property
    def relationship_type_name(self) -> str | None:
        """Name of the relationship type this link instantiates."""
        return unset_to_none(self.raw.relationship_type_name)

    @property
    def relationship_type_version(self) -> int | None:
        """Schema version of the relationship type."""
        return unset_to_none(self.raw.relationship_type_version)

    @property
    def relationship_type_label(self) -> str | None:
        """Human-readable label of the relationship type."""
        return unset_to_none(self.raw.relationship_type_label)

    @property
    def qualified_type_name(self) -> str | None:
        """Fully qualified relationship type name."""
        return unset_to_none(self.raw.qualified_type_name)

    @property
    def from_object_type_name(self) -> str | None:
        """Entity type name of the link's source document."""
        return unset_to_none(self.raw.from_object_type_name)

    @property
    def from_object_type_version(self) -> int | None:
        """Schema version of the source document's entity type."""
        return unset_to_none(self.raw.from_object_type_version)

    @property
    def from_object_id(self) -> str | None:
        """Document identifier of the link's source object."""
        return unset_to_none(self.raw.from_object_id)

    @property
    def from_object_display_label(self) -> str | None:
        """Display label of the link's source document."""
        return unset_to_none(self.raw.from_object_display_label)

    @property
    def to_object_type_name(self) -> str | None:
        """Entity type name of the link's target document."""
        return unset_to_none(self.raw.to_object_type_name)

    @property
    def to_object_type_version(self) -> int | None:
        """Schema version of the target document's entity type."""
        return unset_to_none(self.raw.to_object_type_version)

    @property
    def to_object_id(self) -> str | None:
        """Document identifier of the link's target object."""
        return unset_to_none(self.raw.to_object_id)

    @property
    def to_object_display_label(self) -> str | None:
        """Display label of the link's target document."""
        return unset_to_none(self.raw.to_object_display_label)

    @property
    def valid_from(self) -> _datetime.datetime | None:
        """Start of the link's validity interval."""
        return unset_to_none(self.raw.valid_from)

    @property
    def valid_to(self) -> _datetime.datetime | None:
        """End of the link's validity interval."""
        return unset_to_none(self.raw.valid_to)

    @property
    def field_values(self) -> RelationshipLinkFieldValues | None:
        """Custom field values carried on the relationship link."""
        return unset_to_none(self.raw.field_values)

    def field_values_dict(self) -> dict[str, object]:
        """Return the link's custom field values as a plain dictionary.

        Returns:
            Field values keyed by relationship field name, converted to
            built-in Python types; empty when the link carries none.
        """
        value = raw_to_python(unset_to_none(self.raw.field_values))
        return dict(value) if isinstance(value, Mapping) else {}

    def other_end(self, document_type: str, document_id: str) -> tuple[str, str] | None:
        """Return the endpoint opposite to the given document.

        Args:
            document_type: Entity type name of the document you hold.
            document_id: Identifier of the document you hold.

        Returns:
            ``(type_name, document_id)`` of the other endpoint, or ``None``
            when the given document is not an endpoint of this link or the
            opposite endpoint is incomplete.
        """
        from_type, from_id = self.from_object_type_name, self.from_object_id
        to_type, to_id = self.to_object_type_name, self.to_object_id
        if (from_type, from_id) == (document_type, document_id):
            return (to_type, to_id) if to_type is not None and to_id is not None else None
        if (to_type, to_id) == (document_type, document_id):
            return (from_type, from_id) if from_type is not None and from_id is not None else None
        return None

    @property
    def restricted_fields(self) -> RestrictedFields | None:
        """Fields on the link the caller is not authorized to read."""
        return unset_to_none(self.raw.restricted_fields)

    @property
    def created_at(self) -> _datetime.datetime | None:
        """Timestamp when the relationship link was created."""
        return unset_to_none(self.raw.created_at)

    @property
    def last_updated_at(self) -> _datetime.datetime | None:
        """Timestamp when the relationship link was last updated."""
        return unset_to_none(self.raw.last_updated_at)

    @property
    def type_name(self) -> str | None:
        """SAND-side flat link type (generated model calls this ``type_``)."""
        return unset_to_none(self.raw.type_)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the relationship link."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __eq__(self, other: object) -> bool:
        """Compare two relationship-link records by identifier."""
        if not isinstance(other, RelationshipLinkRecord):
            return NotImplemented
        if self.id is None or other.id is None:
            return self is other
        return self.id == other.id

    def __hash__(self) -> int:
        """Hash the relationship-link record by its identifier."""
        return hash(self.id) if self.id is not None else object.__hash__(self)

    def __repr__(self) -> str:
        """Return a readable representation with id, type, and endpoints."""
        return (
            f"RelationshipLinkRecord(id={self.id!r}, "
            f"type={self.relationship_type_name!r}, "
            f"from={self.from_object_id!r}, to={self.to_object_id!r})"
        )


# ---------------------------------------------------------------------------
# SheetRecord — wraps the generated Sheet model
# ---------------------------------------------------------------------------


class SheetRecord:
    """Normalized sheet record returned by sheet-listing methods."""

    __slots__ = ("_raw",)

    def __init__(self, raw: _GeneratedSheet) -> None:
        """Wrap a generated ``Sheet`` model.

        Args:
            raw: The generated Data Hub ``Sheet`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedSheet:
        """The underlying generated SAS ``Sheet`` model."""
        return cast(_GeneratedSheet, object.__getattribute__(self, "_raw"))

    @property
    def id(self) -> int | None:
        """Numeric identifier of the sheet."""
        return unset_to_none(self.raw.id)

    @property
    def name(self) -> str | None:
        """Display name of the sheet tab."""
        return unset_to_none(self.raw.name)

    @property
    def tab_order(self) -> int | None:
        """Ordinal position of the sheet among the document's tabs."""
        return unset_to_none(self.raw.tab_order)

    @property
    def sheet_type(self) -> SheetType | None:
        """Generated model calls this ``type_``."""
        return unset_to_none(self.raw.type_)

    @property
    def cells(self) -> list[SheetCell]:
        """Cells laid out on the sheet (empty when none)."""
        value = unset_to_none(self.raw.cells)
        return list(value) if value is not None else []

    @property
    def last_modified(self) -> _datetime.datetime | None:
        """Timestamp when the sheet was last modified."""
        return unset_to_none(self.raw.last_modified)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the sheet."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __eq__(self, other: object) -> bool:
        """Compare two sheet records by identifier."""
        if not isinstance(other, SheetRecord):
            return NotImplemented
        if self.id is None or other.id is None:
            return self is other
        return self.id == other.id

    def __hash__(self) -> int:
        """Hash the sheet record by its identifier."""
        return hash(self.id) if self.id is not None else object.__hash__(self)

    def __repr__(self) -> str:
        """Return a readable representation with id, name, and cell count."""
        return f"SheetRecord(id={self.id}, name={self.name!r}, cells={len(self.cells)})"


# ---------------------------------------------------------------------------
# Version history records — shared by documents, child documents, and links
# ---------------------------------------------------------------------------


class _VersionFieldsMixin(RawBackedHandle):
    """Properties common to every version-history payload."""

    @property
    def type_name(self) -> str | None:
        """Entity or relationship type name of the versioned object."""
        return raw_str(self.raw, "type_name")

    @property
    def id(self) -> str | None:
        """Identifier of the versioned object."""
        return raw_str(self.raw, "id")

    @property
    def version(self) -> str | None:
        """Version identifier as the server reports it (a numeric string)."""
        return raw_str(self.raw, "version")

    @property
    def version_number(self) -> int | None:
        """Version identifier parsed as an integer (``None`` when not numeric)."""
        value = self.version
        if value is None:
            return None
        try:
            return int(value)
        except ValueError:
            return None

    @property
    def display_label(self) -> str | None:
        """Display label of the object at this version."""
        return raw_str(self.raw, "display_label")

    @property
    def operation(self) -> str | None:
        """Operation that produced this version; see ``sasvi.types.VersionOperation``."""
        return raw_str(self.raw, "operation")

    @property
    def created_by(self) -> str | None:
        """User who produced this version."""
        return raw_str(self.raw, "created_by")

    @property
    def created_at(self) -> _datetime.datetime | None:
        """Timestamp when this version was produced."""
        return _datetime_or_none(raw_get(self.raw, "created_at"))

    def _identity(self) -> tuple[str | None, str | None, str | None]:
        return (self.type_name, self.id, self.version)


class _ChildVersionFieldsMixin(_VersionFieldsMixin):
    """Version properties plus the parent-document coordinates of a child version."""

    @property
    def parent_type_name(self) -> str | None:
        """Entity type name of the parent document."""
        return raw_str(self.raw, "parent_type_name")

    @property
    def parent_id(self) -> str | None:
        """Identifier of the parent document."""
        return raw_str(self.raw, "parent_id")

    @property
    def parent_version(self) -> str | None:
        """Parent-document version this child version was captured under."""
        return raw_str(self.raw, "parent_version")


class VersionValueRecord(RawBackedHandle):
    """One field's value in a historical version, with its previous value."""

    __slots__ = ("_raw",)
    _hidden_raw_keys = frozenset({"fieldRestriction", "previousValueFieldRestriction"})

    def __init__(self, raw: _GeneratedVersionValue) -> None:
        """Wrap a generated ``VersionValue`` model.

        Args:
            raw: The generated Data Hub ``VersionValue`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedVersionValue:
        """The underlying generated SAS ``VersionValue`` model."""
        return cast(_GeneratedVersionValue, object.__getattribute__(self, "_raw"))

    @property
    def name(self) -> str | None:
        """VI field name."""
        return raw_str(self.raw, "name")

    @property
    def label(self) -> str | None:
        """Display label of the field."""
        return raw_str(self.raw, "label")

    @property
    def value(self) -> object | None:
        """Field value at this version, as plain Python data."""
        return raw_to_python(unset_to_none(self.raw.value))

    @property
    def previous_value(self) -> object | None:
        """Field value at the preceding version, as plain Python data."""
        return raw_to_python(unset_to_none(self.raw.previous_version_value))

    @property
    def value_type(self) -> str | None:
        """Field data type reported by the server (generated model calls it ``type_``)."""
        return raw_str(self.raw, "type_")

    @property
    def changed(self) -> bool:
        """Whether the value differs from the preceding version."""
        return raw_bool(self.raw, "value_changed", default=False)

    @property
    def masked(self) -> bool:
        """Whether the value is masked for the calling user."""
        restriction = raw_get(self.raw, "field_restriction")
        return restriction is not None and raw_get(restriction, "masked") is not None

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot without the field-restriction noise."""
        return cast(JsonObject, self._curated_raw_dict())

    def __eq__(self, other: object) -> bool:
        """Compare two version values by field name."""
        if not isinstance(other, VersionValueRecord):
            return NotImplemented
        return self.name == other.name

    def __hash__(self) -> int:
        """Hash the version value by field name."""
        return hash(self.name)

    def __repr__(self) -> str:
        """Return a readable representation with name, value, and change flag."""
        return (
            f"VersionValueRecord(name={self.name!r}, value={self.value!r}, changed={self.changed})"
        )


class _VersionValuesMixin(RawBackedHandle):
    """Value accessors shared by full document and child versions."""

    @property
    def values(self) -> list[VersionValueRecord]:
        """Every field value captured in this version."""
        items = unset_to_none(cast(Any, self.raw).values)
        return [VersionValueRecord(item) for item in items] if items is not None else []

    @property
    def changed_values(self) -> list[VersionValueRecord]:
        """Only the field values that changed in this version."""
        return [item for item in self.values if item.changed]

    def value_of(self, name: str) -> VersionValueRecord | None:
        """Return the value record for one field.

        Args:
            name: VI field name to look up.

        Returns:
            The matching value record, or ``None`` when the version has none.
        """
        for item in self.values:
            if item.name == name:
                return item
        return None


class VersionSummaryRecord(_VersionFieldsMixin):
    """One entry of a document's or link's version history."""

    __slots__ = ("_raw",)
    _hidden_raw_keys = frozenset({"links"})

    def __init__(self, raw: _GeneratedVersionSummary) -> None:
        """Wrap a generated ``VersionSummary`` model.

        Args:
            raw: The generated Data Hub ``VersionSummary`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedVersionSummary:
        """The underlying generated SAS ``VersionSummary`` model."""
        return cast(_GeneratedVersionSummary, object.__getattribute__(self, "_raw"))

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot without hypermedia links."""
        return cast(JsonObject, self._curated_raw_dict())

    def __eq__(self, other: object) -> bool:
        """Compare two version summaries by type, id, and version."""
        if not isinstance(other, VersionSummaryRecord):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        """Hash the version summary by type, id, and version."""
        return hash(self._identity())

    def __repr__(self) -> str:
        """Return a readable representation with id, version, and operation."""
        return (
            f"VersionSummaryRecord(id={self.id!r}, version={self.version!r}, "
            f"operation={self.operation!r}, created_at={self.created_at!r})"
        )


class VersionRecord(_VersionFieldsMixin, _VersionValuesMixin):
    """One full historical version of a document or link, with field values."""

    __slots__ = ("_raw",)
    _hidden_raw_keys = frozenset({"links"})

    def __init__(self, raw: _GeneratedVersion) -> None:
        """Wrap a generated ``Version`` model.

        Args:
            raw: The generated Data Hub ``Version`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedVersion:
        """The underlying generated SAS ``Version`` model."""
        return cast(_GeneratedVersion, object.__getattribute__(self, "_raw"))

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot without hypermedia links."""
        return cast(JsonObject, self._curated_raw_dict())

    def __eq__(self, other: object) -> bool:
        """Compare two versions by type, id, and version."""
        if not isinstance(other, VersionRecord):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        """Hash the version by type, id, and version."""
        return hash(self._identity())

    def __repr__(self) -> str:
        """Return a readable representation with id, version, and value count."""
        return (
            f"VersionRecord(id={self.id!r}, version={self.version!r}, "
            f"operation={self.operation!r}, values={len(self.values)})"
        )


class ChildVersionSummaryRecord(_ChildVersionFieldsMixin):
    """One entry of a child document's version history."""

    __slots__ = ("_raw",)
    _hidden_raw_keys = frozenset({"links"})

    def __init__(self, raw: _GeneratedChildVersionSummary) -> None:
        """Wrap a generated ``ChildVersionSummary`` model.

        Args:
            raw: The generated Data Hub ``ChildVersionSummary`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedChildVersionSummary:
        """The underlying generated SAS ``ChildVersionSummary`` model."""
        return cast(_GeneratedChildVersionSummary, object.__getattribute__(self, "_raw"))

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot without hypermedia links."""
        return cast(JsonObject, self._curated_raw_dict())

    def __eq__(self, other: object) -> bool:
        """Compare two child version summaries by type, id, and version."""
        if not isinstance(other, ChildVersionSummaryRecord):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        """Hash the child version summary by type, id, and version."""
        return hash(self._identity())

    def __repr__(self) -> str:
        """Return a readable representation with id, version, and parent version."""
        return (
            f"ChildVersionSummaryRecord(id={self.id!r}, version={self.version!r}, "
            f"operation={self.operation!r}, parent_version={self.parent_version!r})"
        )


class ChildVersionRecord(_ChildVersionFieldsMixin, _VersionValuesMixin):
    """One full historical version of a child document, with field values."""

    __slots__ = ("_raw",)
    _hidden_raw_keys = frozenset({"links"})

    def __init__(self, raw: _GeneratedChildVersion) -> None:
        """Wrap a generated ``ChildVersion`` model.

        Args:
            raw: The generated Data Hub ``ChildVersion`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedChildVersion:
        """The underlying generated SAS ``ChildVersion`` model."""
        return cast(_GeneratedChildVersion, object.__getattribute__(self, "_raw"))

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot without hypermedia links."""
        return cast(JsonObject, self._curated_raw_dict())

    def __eq__(self, other: object) -> bool:
        """Compare two child versions by type, id, and version."""
        if not isinstance(other, ChildVersionRecord):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        """Hash the child version by type, id, and version."""
        return hash(self._identity())

    def __repr__(self) -> str:
        """Return a readable representation with id, version, and value count."""
        return (
            f"ChildVersionRecord(id={self.id!r}, version={self.version!r}, "
            f"parent_version={self.parent_version!r}, values={len(self.values)})"
        )


class HistoryInfoRecord(RawBackedHandle):
    """Additional history information attached to one document version.

    Records that a related item (an insight, a workspace, a file) changed as
    part of the version rather than a field of the document itself.
    """

    __slots__ = ("_raw",)

    def __init__(self, raw: Historyinfo) -> None:
        """Wrap a generated ``Historyinfo`` model.

        Args:
            raw: The generated Data Hub ``Historyinfo`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> Historyinfo:
        """The underlying generated SAS ``Historyinfo`` model."""
        return cast(Historyinfo, object.__getattribute__(self, "_raw"))

    @property
    def history_info_id(self) -> int | None:
        """Identifier of this history entry."""
        return raw_int(self.raw, "history_info_id")

    @property
    def item_ref_id(self) -> str | None:
        """Identifier of the related item that changed."""
        return raw_str(self.raw, "item_ref_id")

    @property
    def item_type(self) -> str | None:
        """Kind of related item that changed (for example a sheet type)."""
        return raw_str(self.raw, "item_type")

    @property
    def item_label(self) -> str | None:
        """Display label of the related item."""
        return raw_str(self.raw, "item_label")

    @property
    def operation(self) -> str | None:
        """Operation applied to the related item; see ``sasvi.types.VersionOperation``."""
        return raw_str(self.raw, "operation")

    @property
    def owner_type(self) -> str | None:
        """Entity type name of the owning document."""
        return raw_str(self.raw, "owner_type")

    @property
    def owner_id(self) -> str | None:
        """Identifier of the owning document."""
        return raw_str(self.raw, "owner_id")

    @property
    def owner_version(self) -> str | None:
        """Version of the owning document this entry belongs to."""
        return raw_str(self.raw, "owner_version")

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the history entry."""
        return cast(JsonObject, self._curated_raw_dict())

    def __eq__(self, other: object) -> bool:
        """Compare two history entries by identifier."""
        if not isinstance(other, HistoryInfoRecord):
            return NotImplemented
        return self.history_info_id == other.history_info_id

    def __hash__(self) -> int:
        """Hash the history entry by identifier."""
        return hash(self.history_info_id)

    def __repr__(self) -> str:
        """Return a readable representation with id, item type, and operation."""
        return (
            f"HistoryInfoRecord(history_info_id={self.history_info_id!r}, "
            f"item_type={self.item_type!r}, operation={self.operation!r})"
        )


# ---------------------------------------------------------------------------
# Action history records — shared by documents and links
# ---------------------------------------------------------------------------


class _ActionFieldsMixin(RawBackedHandle):
    """Properties common to action-history summaries and full actions."""

    @property
    def action_id(self) -> str | None:
        """Identifier of the recorded action."""
        return raw_str(self.raw, "action_id")

    @property
    def action(self) -> str | None:
        """Human-readable description of the action."""
        return raw_str(self.raw, "action")

    @property
    def action_type(self) -> str | None:
        """Action category; one of ``sasvi.types.ActionType``."""
        return raw_str(self.raw, "action_type")

    @property
    def object_type(self) -> str | None:
        """Entity or relationship type name of the acted-on object."""
        return raw_str(self.raw, "object_type")

    @property
    def object_id(self) -> str | None:
        """Identifier of the acted-on object."""
        return raw_str(self.raw, "object_id")

    @property
    def object_version(self) -> str | None:
        """Object version the action produced (a numeric string)."""
        return raw_str(self.raw, "object_version")

    @property
    def created_by(self) -> str | None:
        """User who performed the action."""
        return raw_str(self.raw, "created_by")

    @property
    def created_at(self) -> _datetime.datetime | None:
        """Timestamp when the action was performed."""
        return _datetime_or_none(raw_get(self.raw, "created_at"))

    def _identity(self) -> tuple[str | None, str | None, str | None]:
        return (self.action_id, self.object_type, self.object_id)


class ActionSummaryRecord(_ActionFieldsMixin):
    """One entry of a document's or link's action history."""

    __slots__ = ("_raw",)
    _hidden_raw_keys = frozenset({"links", "version"})

    def __init__(self, raw: _GeneratedActionSummary) -> None:
        """Wrap a generated ``ActionSummary`` model.

        Args:
            raw: The generated Data Hub ``ActionSummary`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedActionSummary:
        """The underlying generated SAS ``ActionSummary`` model."""
        return cast(_GeneratedActionSummary, object.__getattribute__(self, "_raw"))

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot without links and payload version."""
        return cast(JsonObject, self._curated_raw_dict())

    def __eq__(self, other: object) -> bool:
        """Compare two action summaries by action id and object."""
        if not isinstance(other, ActionSummaryRecord):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        """Hash the action summary by action id and object."""
        return hash(self._identity())

    def __repr__(self) -> str:
        """Return a readable representation with id, type, and timestamp."""
        return (
            f"ActionSummaryRecord(action_id={self.action_id!r}, "
            f"action_type={self.action_type!r}, created_at={self.created_at!r})"
        )


class ActionItemRecord(RawBackedHandle):
    """One detail block of a full action (a table of changed values, for example).

    The server declares no schema for these blocks beyond a ``@type``
    discriminator, so the record exposes the discriminator and label and hands
    the rest over through :meth:`to_dict`. Records compare by identity.
    """

    __slots__ = ("_raw",)

    def __init__(self, raw: ActionItemsItem) -> None:
        """Wrap a generated ``ActionItemsItem`` model.

        Args:
            raw: The generated Data Hub ``ActionItemsItem`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> ActionItemsItem:
        """The underlying generated SAS ``ActionItemsItem`` model."""
        return cast(ActionItemsItem, object.__getattribute__(self, "_raw"))

    @property
    def kind(self) -> str | None:
        """The block's ``@type`` discriminator (for example ``"tableItem"``)."""
        return raw_str(self.raw.additional_properties, "@type", "type")

    @property
    def label(self) -> str | None:
        """Display label of the block, when the server provides one."""
        return raw_str(self.raw.additional_properties, "label", "title", "action")

    def to_dict(self) -> JsonObject:
        """Return the whole block as JSON-serializable data."""
        return cast(JsonObject, self._curated_raw_dict())

    def __repr__(self) -> str:
        """Return a readable representation with kind and label."""
        return f"ActionItemRecord(kind={self.kind!r}, label={self.label!r})"


class ActionRecord(_ActionFieldsMixin):
    """One full action-history entry with its detail blocks."""

    __slots__ = ("_raw",)
    _hidden_raw_keys = frozenset({"links", "version"})

    def __init__(self, raw: _GeneratedAction) -> None:
        """Wrap a generated ``Action`` model.

        Args:
            raw: The generated Data Hub ``Action`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> _GeneratedAction:
        """The underlying generated SAS ``Action`` model."""
        return cast(_GeneratedAction, object.__getattribute__(self, "_raw"))

    @property
    def items(self) -> list[ActionItemRecord]:
        """Detail blocks attached to the action (empty when none)."""
        items = unset_to_none(self.raw.items)
        return [ActionItemRecord(item) for item in items] if items is not None else []

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot without links and payload version."""
        return cast(JsonObject, self._curated_raw_dict())

    def __eq__(self, other: object) -> bool:
        """Compare two actions by action id and object."""
        if not isinstance(other, ActionRecord):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        """Hash the action by action id and object."""
        return hash(self._identity())

    def __repr__(self) -> str:
        """Return a readable representation with id, type, and item count."""
        return (
            f"ActionRecord(action_id={self.action_id!r}, "
            f"action_type={self.action_type!r}, items={len(self.items)})"
        )


# ---------------------------------------------------------------------------
# FieldHistoryRecord — wraps the generated FieldValue model
# ---------------------------------------------------------------------------


class FieldHistoryRecord(RawBackedHandle):
    """One field's value at a specific historical version."""

    __slots__ = ("_raw", "_version")

    def __init__(self, raw: _GeneratedFieldValue, *, version: int) -> None:
        """Wrap a generated ``FieldValue`` model for one historical version.

        Args:
            raw: The generated Data Hub ``FieldValue`` model to wrap.
            version: Historical version number the value was read from.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_version", version)

    @property
    def raw(self) -> _GeneratedFieldValue:
        """The underlying generated SAS ``FieldValue`` model."""
        return cast(_GeneratedFieldValue, object.__getattribute__(self, "_raw"))

    @property
    def field_name(self) -> str:
        """VI field name the value belongs to."""
        return self.raw.field_name

    @property
    def value(self) -> object | None:
        """The historical value, as plain Python data (the wire key is ``raw``)."""
        return raw_to_python(self.raw.additional_properties.get("raw"))

    @property
    def version(self) -> int:
        """Historical version number the value was read from."""
        return cast(int, object.__getattribute__(self, "_version"))

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot including the version number."""
        payload = self._curated_raw_dict()
        result: JsonObject = dict(payload) if isinstance(payload, dict) else {}
        result["version"] = self.version
        return result

    def __eq__(self, other: object) -> bool:
        """Compare two field-history records by field name and version."""
        if not isinstance(other, FieldHistoryRecord):
            return NotImplemented
        return (self.field_name, self.version) == (other.field_name, other.version)

    def __hash__(self) -> int:
        """Hash the field-history record by field name and version."""
        return hash((self.field_name, self.version))

    def __repr__(self) -> str:
        """Return a readable representation with field name, version, and value."""
        return (
            f"FieldHistoryRecord(field_name={self.field_name!r}, "
            f"version={self.version}, value={self.value!r})"
        )


# ---------------------------------------------------------------------------
# CommentCategoryRecord — wraps the generated CommentCategorySummary model
# ---------------------------------------------------------------------------


class CommentCategoryRecord(RawBackedHandle):
    """Comment count for one category on a document."""

    __slots__ = ("_raw",)

    def __init__(self, raw: CommentCategorySummary) -> None:
        """Wrap a generated ``CommentCategorySummary`` model.

        Args:
            raw: The generated Data Hub ``CommentCategorySummary`` model to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> CommentCategorySummary:
        """The underlying generated SAS ``CommentCategorySummary`` model."""
        return cast(CommentCategorySummary, object.__getattribute__(self, "_raw"))

    @property
    def category(self) -> str | None:
        """Comment category code (for example ``"GENERAL"``)."""
        return raw_str(self.raw, "category")

    @property
    def count(self) -> int:
        """Number of comments in the category (``0`` when unreported)."""
        return raw_int(self.raw, "count", default=0)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the category count."""
        return cast(JsonObject, self._curated_raw_dict())

    def __eq__(self, other: object) -> bool:
        """Compare two category records by category code."""
        if not isinstance(other, CommentCategoryRecord):
            return NotImplemented
        return self.category == other.category

    def __hash__(self) -> int:
        """Hash the category record by category code."""
        return hash(self.category)

    def __repr__(self) -> str:
        """Return a readable representation with category and count."""
        return f"CommentCategoryRecord(category={self.category!r}, count={self.count})"


__all__ = [
    "ActionItemRecord",
    "ActionRecord",
    "ActionSummaryRecord",
    "AttachmentRecord",
    "ChildVersionRecord",
    "ChildVersionSummaryRecord",
    "CommentCategoryRecord",
    "CommentRecord",
    "FieldHistoryRecord",
    "HistoryInfoRecord",
    "RelationshipLinkRecord",
    "SheetRecord",
    "VersionRecord",
    "VersionSummaryRecord",
    "VersionValueRecord",
]

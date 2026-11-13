# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Typed aliases for the sasvi SDK.

This module exports two kinds of types:

1. **Literal/Enum aliases for closed-set strings** used across the SDK
   (workflow states, disposition codes, sheet types, geo relations, etc.).
   These are the recommended way to type your code instead of bare ``str``::

       from sasvi.types import SheetType, ProductivityCode

       def disposition(code: ProductivityCode) -> None: ...

   The aliases describe what the API spec lists, and a tenant can be ahead of
   the spec. A value read from a response can therefore be a string outside
   the ``Literal`` at runtime: the SDK passes it through unchanged and logs it
   once at WARNING instead of failing the whole response. Give every
   ``match`` or ``if`` chain over such a value a default branch.

2. **Sub-modules of generated wire types and models** (``alerts``, ``datahub``,
   ``sand``, ``workflows``, ``files``, ``folders``, ``transport``). Each exposes the
   :data:`UNSET` sentinel and the other generated openapi helpers (``Response``,
   ``File``) for advanced callers that need to construct wire payloads by hand.
   ``alerts``, ``datahub``, ``sand`` and ``workflows`` also export every generated
   model of their service, and a model is imported the first time it is named::

       from sasvi.types.sand import SearchRequest

   In ``datahub``, ``File`` is the upload payload, and the generated model that
   describes a stored file is ``FileModel``. Prefer the curated types in the
   parent ``sasvi`` namespace whenever possible.
"""
# A value outside a ``Literal`` alias failed the whole response.

from __future__ import annotations

from typing import Any, Literal, TypeAlias

from .._typing import JsonObject, JsonScalar, JsonValue

# ---------------------------------------------------------------------------
# JSON value aliases
# ---------------------------------------------------------------------------

# Imported above. This module used to define its own three aliases, with
# ``JsonObject`` as ``dict[str, Any]``, while every public method is annotated
# with the ``sasvi._typing`` ones. A caller who annotated with the public name got
# a type that disagreed with what the SDK returns. They are the same objects
# now. The scalar includes ``date``, ``datetime`` and ``Decimal`` because the SDK
# hands field values back deserialized, so these describe SDK values, not raw
# JSON text.

# ---------------------------------------------------------------------------
# Workflow
# ---------------------------------------------------------------------------

WorkflowState: TypeAlias = Literal[
    "RUNNING",
    "SUSPENDED",
    "COMPLETE",
    "CANCELED",
]
"""Canonical workflow-instance state codes.

Note: the upstream service may emit ``"CANCELLED"`` (British spelling); the SDK
normalizes to ``"CANCELED"`` at the boundary.
"""

WorkflowListView: TypeAlias = Literal["active", "completed", "all"]
"""Client-side filter applied to ``WorkflowsService.list``."""

WorkflowVariableType: TypeAlias = Literal[
    "BOOLEAN",
    "DATE",
    "DOUBLE",
    "DURATION",
    "FLOAT",
    "INTEGER",
    "JSON",
    "LONG",
    "NUMERIC",
    "REFERENCE_DATA",
    "SMALLINT",
    "STRING",
    "TIMESTAMP",
    "USER_GROUP",
]
"""Declared data types of a user-defined workflow process variable.

Mirrors the generated ``VariableRepType`` set used by
``WorkflowVariableDefinition.type``.
"""

WorkflowClientApplication: TypeAlias = Literal["desktop", "mobile"]
"""Values of the ``VI-Client-Application`` header sent by batch task claims."""

# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------

ProductivityCode: TypeAlias = Literal[
    "PRODUCTIVE",
    "NON_PRODUCTIVE",
    "INDETERMINATE",
]
"""Productivity rating values returned by VI scenario disposition workflows."""

AlertActionType: TypeAlias = Literal[
    "CHECKOUT",
    "CHECKIN",
    "OPEN",
    "ESCALATE",
    "REACTIVATE",
]
"""Common alert-action verbs accepted by ``Alert.perform_action``.

The actual catalog is tenant-configurable; pass any string at the type level if
your tenant defines additional actions.
"""

# ---------------------------------------------------------------------------
# Documents / sheets / fields
# ---------------------------------------------------------------------------

SheetType: TypeAlias = Literal["NOTESHEET", "WORKSHEET"]
"""Discriminator between insight sheets (``NOTESHEET``) and workspaces."""

EntityTypeMode: TypeAlias = Literal["SOURCE", "MANAGED"]
"""Whether a document's entity type is externally sourced or VI-managed."""

CommentCategory: TypeAlias = Literal[
    "GENERAL",
    "PROGRESS",
    "TRIAGE",
]
"""Document comment categories. Default is ``GENERAL``."""

BulkUpsertMode: TypeAlias = Literal["plain", "masked"]
"""Bulk upsert mode. ``masked`` activates restricted and PII handling."""

FieldValue: TypeAlias = "str | int | float | bool | list[Any] | dict[str, Any] | None"
"""Type alias for any value stored in a VI document field."""

ActionType: TypeAlias = Literal[
    "COMMENT_CREATE",
    "COMMENT_EDIT",
    "DOCUMENT_CREATE",
    "DOCUMENT_DELETE",
    "DOCUMENT_EDIT",
    "DOCUMENT_UNKNOWN",
    "FILE_DELETE",
    "FILE_UPLOAD",
    "OBJECT_LINK_EDIT",
    "OBJECT_LINK_UNKNOWN",
    "OBJECT_LINKED",
    "OBJECT_UNLINKED",
    "RELATIONSHIP_CREATE",
    "RELATIONSHIP_DELETE",
    "RELATIONSHIP_EDIT",
    "RELATIONSHIP_UNKNOWN",
]
"""Data Hub action-history entry types.

Accepted by ``document.history.actions(action_type=...)`` and the
relationship-link ``actions(...)`` readers, one value or a sequence of values.
Mirrors the closed set the Data Hub spec declares for ``actionType``.
"""

VersionOperation: TypeAlias = Literal["create", "delete", "update", "unknown", "unchanged"]
"""Operation recorded on a document or link version-history entry."""

# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

QueryLanguage: TypeAlias = Literal["lucene", "sas"]
"""Query-language discriminator for ``Q.text(language=...)``."""

SearchMode: TypeAlias = Literal["standard", "synonym", "phonetic"]
"""SAND text-query mode for ``Q.text(modes=...)``, ``Q.safe_text`` and ``Search.text``."""

GeoRelation: TypeAlias = Literal[
    "contains",
    "disjoint",
    "intersects",
    "within",
]
"""Spatial relationship operator for geo-shape filters."""

FacetMode: TypeAlias = Literal["filter", "post"]
"""Facet computation mode."""

SortDirection: TypeAlias = Literal["asc", "desc"]
"""Sort direction for ordered list/search results."""

DateAccuracy: TypeAlias = Literal[
    "second",
    "minute",
    "hour",
    "day",
    "month",
    "year",
]
"""Date-range accuracy bucket for ``F.date(...)`` filters."""

# ---------------------------------------------------------------------------
# Reference lists
# ---------------------------------------------------------------------------

ReferenceLookupKey: TypeAlias = Literal["code", "label"]
"""Key used by ``ReferenceListRecord.to_lookup`` / ``validate_values``."""

ReferenceCodeStrategy: TypeAlias = Literal[
    "label",
    "lower",
    "numeric",
    "upper_slug",
]
"""Strategy for synthesizing a reference-list item code from a label."""

# ---------------------------------------------------------------------------
# Admin / config
# ---------------------------------------------------------------------------

ConfigComponent: TypeAlias = Literal["sand", "alerts"]
"""Configuration sub-system identifier for export/import bundles."""

IndexingTaskType: TypeAlias = Literal[
    "LOAD_DOCUMENT",
    "LOAD_LINK",
    "LOAD_TRANSACTION",
    "DELETE_INDEX",
]
"""Task types of a Data Hub ``SEARCH_INDEX_LOADER`` job.

``LOAD_DOCUMENT`` indexes one entity type, ``LOAD_LINK`` one relationship type
(scoped by its ``fromObjectName``), ``LOAD_TRANSACTION`` one transaction type.
``DELETE_INDEX`` is listed for completeness; the SDK never builds it.
"""

IndexingMode: TypeAlias = Literal["full", "incremental", "scoped"]
"""How an ``IndexingRequest`` selects what to index.

``full`` re-indexes everything, ``incremental`` indexes changes since a
timestamp, ``scoped`` indexes only the listed entity, relationship and
transaction types.
"""

IndexAdminOperation: TypeAlias = Literal["makeIndexSearchable", "refreshConfiguration"]
"""Operation names accepted by SAND ``POST /admin/operations``."""

AsyncJobStatus: TypeAlias = Literal[
    "cancelled",
    "completed",
    "failed",
    "invalid",
    "pending",
    "reverted",
    "running",
]
"""Lifecycle states of a Data Hub async job (``JobStatus`` in the spec)."""

# ---------------------------------------------------------------------------
# Sub-modules of generated wire types and models.
# ---------------------------------------------------------------------------

# The docstring promised ``files``, ``folders`` and ``transport`` too, but
# ``sasvi.types.files.UNSET`` raised AttributeError until something else imported
# the sub-module.
from . import alerts, datahub, files, folders, sand, transport, workflows  # noqa: E402

__all__ = [
    # Sub-modules of generated wire types and models.
    "alerts",
    "datahub",
    "files",
    "folders",
    "sand",
    "transport",
    "workflows",
    # JSON value aliases.
    "JsonObject",
    "JsonScalar",
    "JsonValue",
    # Workflow.
    "WorkflowClientApplication",
    "WorkflowListView",
    "WorkflowState",
    "WorkflowVariableType",
    # Alerts.
    "AlertActionType",
    "ProductivityCode",
    # Documents / sheets / fields.
    "ActionType",
    "BulkUpsertMode",
    "CommentCategory",
    "EntityTypeMode",
    "FieldValue",
    "SheetType",
    "VersionOperation",
    # Search.
    "DateAccuracy",
    "FacetMode",
    "GeoRelation",
    "QueryLanguage",
    "SearchMode",
    "SortDirection",
    # Reference lists.
    "ReferenceCodeStrategy",
    "ReferenceLookupKey",
    # Admin / config.
    "AsyncJobStatus",
    "ConfigComponent",
    "IndexAdminOperation",
    "IndexingMode",
    "IndexingTaskType",
]

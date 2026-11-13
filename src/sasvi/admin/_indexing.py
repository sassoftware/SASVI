# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Search indexing administration: start index jobs and manage SAND indices.

Available as ``client.admin.indexing``. Two services back it:

- The Data Hub async-job endpoint ``POST /admin/asyncJobs`` starts a
  ``SEARCH_INDEX_LOADER`` job (full, incremental or scoped). This is the only
  job endpoint with a published OpenAPI specification. Job **status** and
  **cancel** live on endpoints SAS has not published (the job monitor and the
  indexer service), so the SDK does not call them: :class:`IndexingJob` has no
  ``refresh()``, and progress is read on the Visual Investigator admin *Jobs*
  page. ``client.documents.submit_async_job`` stays the generic escape hatch.
- The SAND index endpoints ``POST /admin/indices``, ``GET /admin/indices/{type}``,
  ``GET /admin/indices/version`` and ``POST /admin/operations`` create index
  generations, look them up, report the index format and switch the searchable
  generation. ``DELETE /admin/indices`` and ``DELETE /admin/indices/{type}``
  are deliberately raw-only on ``client.api.sand``.

The re-index recipe from the SAND specification ("Use Case Five"): create an
unsearchable index generation (``ensure_indices(searchable=False)``), load it
(``start_full()``), then promote it (``make_searchable()``), which also deletes
the older generations.
"""

from __future__ import annotations

import builtins
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any, cast

import httpx2

from .._errors_build import http_status_error as _http_status_error
from .._errors_build import malformed_success_error as _malformed_success_error
from .._generated.datahub.models.job import Job
from .._generated.datahub.models.task import Task
from .._generated.sand import errors as _sand_errors
from .._generated.sand.models.index import Index
from .._generated.sand.models.index_collection import IndexCollection
from .._generated.sand.models.operation_request import OperationRequest
from .._generated.sand.models.operation_request_parameters_for_make_index_searchable import (
    OperationRequestParametersForMakeIndexSearchable,
)
from .._generated.sand.models.operation_request_parameters_for_refresh_configuration import (
    OperationRequestParametersForRefreshConfiguration,
)
from .._generated.sand.models.operation_response import OperationResponse
from .._generated.sand.types import UNSET as SAND_UNSET
from .._generated_reply import generated_reply, generated_reply_async
from .._job_handle import JobHandle
from .._runtime import _call_timeout
from .._service_utils import collection_items
from .._typing import JsonObject
from ..api._namespace import _LazyOp
from ..errors import (
    AdminNotFoundError,
    AdminOperationError,
)
from ..handles import RawBackedHandle, raw_bool, raw_get, raw_int, raw_str, raw_to_python
from ..types import IndexAdminOperation, IndexingMode
from ._base import _AdminServiceBase, _iso, _require_payload, _resolve_body
from ._transport import _positive_seconds

if TYPE_CHECKING:
    from .._generated.sand.api.administration import admin_operation as _admin_operation_op
    from .._generated.sand.api.index import create_index as _create_index_op
    from .._generated.sand.api.index import create_indices as _create_indices_op
else:
    # Imported on first use, so building a client loads none of them.
    _admin_operation_op = _LazyOp("sasvi._generated.sand.api.administration.admin_operation")
    _create_index_op = _LazyOp("sasvi._generated.sand.api.index.create_index")
    _create_indices_op = _LazyOp("sasvi._generated.sand.api.index.create_indices")

if TYPE_CHECKING:
    from ..api import DatahubAPI, SandAPI

DEFAULT_INDEX_OPERATION_TIMEOUT_SECONDS = 300.0
"""Per-call read timeout for ``POST /admin/operations``.

``refreshConfiguration`` compares every configured type against the live
index even in status-only mode (46 s on a mid-sized tenant, live-verified) and
``makeIndexSearchable`` deletes whole index generations, so both outlive the
client-wide default the way the transport export does. The budget is bounded by
``SVIConfig.request_deadline_seconds`` when that is set.
"""

_ERROR_TEXT_MAX_CHARS = 512

logger = logging.getLogger(__name__)

SEARCH_INDEX_LOADER = "SEARCH_INDEX_LOADER"
DEFAULT_INDEXING_JOB_NAME = "Data indexing"

_MODES: frozenset[str] = frozenset({"full", "incremental", "scoped"})


def _clean_name(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AdminOperationError(
            f"{label} must be a non-empty string; got {value!r}",
            remediation=f"Pass the {label} exactly as it appears in the VI configuration.",
        )
    return value.strip()


def _name_tuple(values: Sequence[str] | str | None, *, label: str) -> tuple[str, ...]:
    if values is None:
        return ()
    if isinstance(values, str):
        values = (values,)
    return tuple(_clean_name(item, label=label) for item in values)


@dataclass(frozen=True, slots=True)
class RelationshipIndexTarget:
    """One relationship type to index, scoped by the entity it starts from.

    Attributes:
        name: The relationship type name (``LOAD_LINK`` task ``name``).
        from_entity: The entity type on the *from* side of the relationship
            (``fromObjectName`` on the task).
    """

    name: str
    from_entity: str

    def __post_init__(self) -> None:
        """Validate that both names are non-empty strings."""
        object.__setattr__(self, "name", _clean_name(self.name, label="relationship name"))
        object.__setattr__(
            self, "from_entity", _clean_name(self.from_entity, label="relationship from_entity")
        )

    @classmethod
    def coerce(
        cls, value: RelationshipIndexTarget | tuple[str, str] | Mapping[str, str]
    ) -> RelationshipIndexTarget:
        """Lift a ``(name, from_entity)`` tuple or mapping into a target.

        Args:
            value: A ``RelationshipIndexTarget``, a two-tuple of
                ``(name, from_entity)``, or a mapping with those keys.

        Returns:
            The target.

        Raises:
            AdminOperationError: When ``value`` has neither shape.
        """
        if isinstance(value, RelationshipIndexTarget):
            return value
        if isinstance(value, Mapping):
            return cls(name=value.get("name", ""), from_entity=value.get("from_entity", ""))
        if isinstance(value, tuple) and len(value) == 2:
            return cls(name=value[0], from_entity=value[1])
        raise AdminOperationError(
            f"Expected RelationshipIndexTarget or (name, from_entity); got {value!r}"
        )

    def to_dict(self) -> JsonObject:
        """Return ``{"name": ..., "from_entity": ...}``."""
        return {"name": self.name, "from_entity": self.from_entity}


@dataclass(frozen=True, slots=True)
class IndexingRequest:
    """A ``SEARCH_INDEX_LOADER`` job definition.

    Build one through :meth:`full`, :meth:`incremental` or :meth:`scoped`
    rather than the constructor; the constructor validates the same rules but
    takes every field explicitly.

    Attributes:
        mode: ``full``, ``incremental`` or ``scoped``.
        since: Lower bound of the incremental window (aware ``datetime``).
            Required for ``incremental``, forbidden otherwise.
        entities: Entity type names to index (``LOAD_DOCUMENT`` tasks).
        relationships: Relationship types to index (``LOAD_LINK`` tasks).
        transactions: Transaction type names to index (``LOAD_TRANSACTION``).
        index_associated_objects: Whether objects associated with the listed
            targets are indexed too. ``False`` removes that scoping. Does not
            apply to ``full`` mode, where it must stay ``True``.
        name: Job name shown on the VI Jobs page.
        description: Optional job description.
        tags: Optional job tags.
        version: Job representation version (``1``).
    """

    mode: IndexingMode
    since: datetime | None = None
    entities: tuple[str, ...] = ()
    relationships: tuple[RelationshipIndexTarget, ...] = ()
    transactions: tuple[str, ...] = ()
    index_associated_objects: bool = True
    name: str = DEFAULT_INDEXING_JOB_NAME
    description: str | None = None
    tags: tuple[str, ...] = ()
    version: int = 1

    def __post_init__(self) -> None:
        """Normalize sequences and validate the mode-specific rules.

        Raises:
            AdminOperationError: For an unknown mode, a naive ``since``, an
                incremental request without ``since`` (or ``since`` on another
                mode), a scoped request without targets, blank names, or
                ``index_associated_objects=False`` on a full request.
        """
        if self.mode not in _MODES:
            raise AdminOperationError(
                f"Unknown indexing mode {self.mode!r}",
                remediation="Use IndexingRequest.full(), .incremental(...) or .scoped(...).",
            )
        object.__setattr__(self, "entities", _name_tuple(self.entities, label="entity name"))
        object.__setattr__(
            self,
            "relationships",
            tuple(RelationshipIndexTarget.coerce(item) for item in self.relationships),
        )
        object.__setattr__(
            self, "transactions", _name_tuple(self.transactions, label="transaction name")
        )
        object.__setattr__(self, "tags", _name_tuple(self.tags, label="tag"))
        object.__setattr__(self, "name", _clean_name(self.name, label="job name"))
        if self.since is not None:
            if not isinstance(self.since, datetime):
                raise AdminOperationError(
                    f"since must be a datetime; got {type(self.since).__name__}"
                )
            # A naive datetime serializes without an offset, so the
            # server reads it in its own zone and the incremental window
            # silently shifts by the operator's UTC offset, skipping or
            # re-indexing hours of changes. Refuse it up front.
            if self.since.tzinfo is None or self.since.utcoffset() is None:
                raise AdminOperationError(
                    "since must be an aware datetime (it has no UTC offset)",
                    remediation="Pass e.g. datetime(2026, 1, 1, tzinfo=timezone.utc) or "
                    "datetime.now(timezone.utc) - timedelta(hours=1).",
                )
        if self.mode == "incremental" and self.since is None:
            raise AdminOperationError(
                "An incremental indexing request needs since=",
                remediation="Pass the aware datetime the incremental window starts at.",
            )
        if self.mode != "incremental" and self.since is not None:
            raise AdminOperationError(
                f"since= only applies to incremental indexing, not {self.mode}",
                remediation="Use IndexingRequest.incremental(since=...).",
            )
        if self.mode == "scoped" and self.targets_count == 0:
            raise AdminOperationError(
                "A scoped indexing request needs at least one entity, relationship "
                "or transaction target",
                remediation="Pass entities=, relationships= and/or transactions=, "
                "or use IndexingRequest.full().",
            )
        if self.mode == "full" and not self.index_associated_objects:
            raise AdminOperationError(
                "index_associated_objects=False does not apply to a full index job",
                remediation="Drop the flag, or use IndexingRequest.scoped(...) for a "
                "targeted load.",
            )

    @classmethod
    def full(
        cls,
        *,
        name: str = DEFAULT_INDEXING_JOB_NAME,
        description: str | None = None,
        tags: Sequence[str] = (),
    ) -> IndexingRequest:
        """Build a full re-index request (every type, no tasks).

        Args:
            name: Job name.
            description: Optional job description.
            tags: Optional job tags.

        Returns:
            The request.
        """
        return cls(mode="full", name=name, description=description, tags=tuple(tags))

    @classmethod
    def incremental(
        cls,
        *,
        since: datetime,
        entities: Sequence[str] = (),
        relationships: Sequence[RelationshipIndexTarget | tuple[str, str]] = (),
        transactions: Sequence[str] = (),
        index_associated_objects: bool = True,
        name: str = DEFAULT_INDEXING_JOB_NAME,
        description: str | None = None,
        tags: Sequence[str] = (),
    ) -> IndexingRequest:
        """Build an incremental request indexing changes made since ``since``.

        Args:
            since: Aware ``datetime`` the window starts at.
            entities: Entity type names to index; empty means every type.
            relationships: Relationship targets as ``RelationshipIndexTarget``
                or ``(name, from_entity)`` tuples.
            transactions: Transaction type names to index.
            index_associated_objects: Whether associated objects are indexed.
            name: Job name.
            description: Optional job description.
            tags: Optional job tags.

        Returns:
            The request.

        Raises:
            AdminOperationError: When ``since`` is naive or a name is blank.
        """
        return cls(
            mode="incremental",
            since=since,
            entities=tuple(entities),
            relationships=tuple(RelationshipIndexTarget.coerce(item) for item in relationships),
            transactions=tuple(transactions),
            index_associated_objects=index_associated_objects,
            name=name,
            description=description,
            tags=tuple(tags),
        )

    @classmethod
    def scoped(
        cls,
        *,
        entities: Sequence[str] = (),
        relationships: Sequence[RelationshipIndexTarget | tuple[str, str]] = (),
        transactions: Sequence[str] = (),
        index_associated_objects: bool = True,
        name: str = DEFAULT_INDEXING_JOB_NAME,
        description: str | None = None,
        tags: Sequence[str] = (),
    ) -> IndexingRequest:
        """Build a request that indexes only the listed types.

        Args:
            entities: Entity type names to index.
            relationships: Relationship targets as ``RelationshipIndexTarget``
                or ``(name, from_entity)`` tuples.
            transactions: Transaction type names to index.
            index_associated_objects: ``False`` indexes only the listed
                objects; ``True`` (the server default) also indexes objects
                associated with them.
            name: Job name.
            description: Optional job description.
            tags: Optional job tags.

        Returns:
            The request.

        Raises:
            AdminOperationError: When no target is given or a name is blank.
        """
        return cls(
            mode="scoped",
            entities=tuple(entities),
            relationships=tuple(RelationshipIndexTarget.coerce(item) for item in relationships),
            transactions=tuple(transactions),
            index_associated_objects=index_associated_objects,
            name=name,
            description=description,
            tags=tuple(tags),
        )

    @property
    def targets_count(self) -> int:
        """How many entity, relationship and transaction targets the request lists."""
        return len(self.entities) + len(self.relationships) + len(self.transactions)

    def tasks(self) -> builtins.list[JsonObject]:
        """Return the job tasks in wire shape.

        One ``LOAD_DOCUMENT`` task per entity, one ``LOAD_LINK`` task per
        relationship (with ``fromObjectName``) and one ``LOAD_TRANSACTION``
        task per transaction type. Every task carries the ``name`` the
        generated ``Task`` model requires, spelled ``<type>:<object name>``.
        """
        tasks: builtins.list[JsonObject] = []
        for entity in self.entities:
            tasks.append({
                "version": 1,
                "name": f"LOAD_DOCUMENT:{entity}",
                "parameters": {"type": "LOAD_DOCUMENT", "name": entity},
            })
        for relationship in self.relationships:
            tasks.append({
                "version": 1,
                "name": f"LOAD_LINK:{relationship.name}",
                "parameters": {
                    "type": "LOAD_LINK",
                    "name": relationship.name,
                    "fromObjectName": relationship.from_entity,
                },
            })
        for transaction in self.transactions:
            tasks.append({
                "version": 1,
                "name": f"LOAD_TRANSACTION:{transaction}",
                "parameters": {"type": "LOAD_TRANSACTION", "name": transaction},
            })
        return tasks

    def to_payload(self) -> JsonObject:
        """Return the ``Job`` wire payload for ``POST /admin/asyncJobs``.

        Lists and booleans stay JSON lists and booleans (the spec examples
        send ``filters`` as an array and ``indexAssociatedObjects`` as a
        boolean); ``None`` fields are omitted.
        """
        parameters: JsonObject = {"type": SEARCH_INDEX_LOADER}
        if self.mode != "full" and not self.index_associated_objects:
            parameters["indexAssociatedObjects"] = False
        if self.since is not None:
            parameters["filters"] = [{"type": "incrementalLoad", "startTime": _iso(self.since)}]
        payload: JsonObject = {"version": self.version, "name": self.name}
        if self.description is not None:
            payload["description"] = self.description
        if self.tags:
            payload["tags"] = list(self.tags)
        payload["parameters"] = parameters
        tasks = self.tasks()
        if tasks:
            payload["tasks"] = tasks
        return payload

    def to_dict(self) -> JsonObject:
        """Return a constructor-shaped snapshot of the request."""
        return {
            "mode": self.mode,
            "since": _iso(self.since) if self.since is not None else None,
            "entities": list(self.entities),
            "relationships": [item.to_dict() for item in self.relationships],
            "transactions": list(self.transactions),
            "index_associated_objects": self.index_associated_objects,
            "name": self.name,
            "description": self.description,
            "tags": list(self.tags),
            "version": self.version,
        }

    def raw_dict(self) -> JsonObject:
        """Return the wire payload (alias of :meth:`to_payload`)."""
        return self.to_payload()


def _json_object(response: httpx2.Response, *, action: str) -> dict[str, Any]:
    try:
        payload = response.json()
    except ValueError as exc:
        raise AdminOperationError(
            f"SAND {action} returned a non-JSON body",
            status_code=response.status_code,
            raw=response.content,
        ) from exc
    if not isinstance(payload, Mapping):
        raise AdminOperationError(
            f"SAND {action} returned an unexpected payload",
            status_code=response.status_code,
            raw=payload,
        )
    return dict(payload)


def _operation_error(response: httpx2.Response, action: str) -> AdminOperationError:
    """Map a failed ``POST /admin/operations`` response onto the admin family.

    Shares the one error-body parser in :mod:`sasvi.errors`.
    """
    return cast(
        AdminOperationError,
        _http_status_error(
            "admin",
            f"SAND {action}",
            status_code=response.status_code,
            content=response.content,
        ),
    )


def _optional_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str) and value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


@dataclass(frozen=True, slots=True)
class IndexingTaskStatus:
    """One task of an indexing job as the server reported it at submission.

    Attributes:
        name: Task name.
        task_type: Task type (``LOAD_DOCUMENT``, ``LOAD_LINK``, ...).
        object_name: The entity, relationship or transaction type the task loads.
        status: Task status, when reported.
        message: Task message, when reported.
    """

    name: str | None
    task_type: str | None
    object_name: str | None
    status: str | None
    message: str | None

    @classmethod
    def from_task(cls, task: Task | Mapping[str, Any]) -> IndexingTaskStatus:
        """Build a status from a generated ``Task`` or its mapping form.

        Args:
            task: Generated ``Task`` model or a mapping with the same keys.

        Returns:
            The task status.
        """
        # Task parameters are a free-form generated map, so read them as
        # plain data rather than through attribute lookup.
        data = raw_to_python(task)
        if not isinstance(data, Mapping):
            data = {}
        parameters = data.get("parameters")
        if not isinstance(parameters, Mapping):
            parameters = {}
        return cls(
            name=raw_str(data, "name"),
            task_type=raw_str(parameters, "type"),
            object_name=raw_str(parameters, "name"),
            status=raw_str(data, "status"),
            message=raw_str(data, "message"),
        )

    def to_dict(self) -> JsonObject:
        """Return the status as a plain dict."""
        return {
            "name": self.name,
            "task_type": self.task_type,
            "object_name": self.object_name,
            "status": self.status,
            "message": self.message,
        }


class IndexingJob(JobHandle):
    """An indexing job as returned by ``POST /admin/asyncJobs``.

    Carries the submission response only. There is no ``refresh()``: job
    status and cancel are served by endpoints without a published
    specification, which the SDK does not call. Follow progress on the VI
    admin Jobs page.

    Args:
        raw: The generated ``Job`` model or a mapping with the same fields.
        request: The :class:`IndexingRequest` that produced the job, when the
            job was started from one.
    """

    def __init__(self, raw: Job | Mapping[str, Any], *, request: IndexingRequest | None = None):
        """Wrap the submission payload and remember the originating request.

        Args:
            raw: The generated ``Job`` model or a mapping with the same fields.
            request: The originating :class:`IndexingRequest`, if any.
        """
        super().__init__(raw)
        object.__setattr__(self, "_request", request)

    def __repr__(self) -> str:
        """Return a readable representation with id, status and task count."""
        return (
            f"IndexingJob(id={self.id!r}, status={self.status!r}, "
            f"name={self.name!r}, tasks={len(self.tasks)})"
        )

    @property
    def request(self) -> IndexingRequest | None:
        """The request this job was started from, or ``None`` for a raw body."""
        return cast(IndexingRequest | None, object.__getattribute__(self, "_request"))

    @property
    def tasks(self) -> builtins.list[IndexingTaskStatus]:
        """The job's tasks as the server echoed them at submission."""
        tasks = raw_get(self.raw, "tasks")
        if not isinstance(tasks, list):
            return []
        return [IndexingTaskStatus.from_task(task) for task in tasks]

    @property
    def started_at(self) -> datetime | None:
        """When the job started, when the server reported it."""
        return _optional_datetime(raw_get(self.raw, "started_at", "startedAt"))

    @property
    def ended_at(self) -> datetime | None:
        """When the job ended, when the server reported it."""
        return _optional_datetime(raw_get(self.raw, "ended_at", "endedAt"))

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the job."""
        started_at = self.started_at
        ended_at = self.ended_at
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "message": self.message,
            "started_by": self.started_by,
            "started_at": _iso(started_at) if started_at is not None else None,
            "ended_at": _iso(ended_at) if ended_at is not None else None,
            "tasks": [task.to_dict() for task in self.tasks],
            "request": self.request.to_dict() if self.request is not None else None,
        }


class SearchIndex(RawBackedHandle):
    """One SAND index generation for a type (``Index`` in the SAND spec).

    Args:
        raw: The generated ``Index`` model or a mapping with the same fields.
    """

    _hidden_raw_keys = frozenset({"links"})

    def __init__(self, raw: Any) -> None:
        """Wrap a generated ``Index`` payload.

        Args:
            raw: The generated ``Index`` model or a mapping with the same fields.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a readable representation with type and index name."""
        return f"SearchIndex(type_name={self.type_name!r}, name={self.name!r})"

    @property
    def type_name(self) -> str | None:
        """The SAND type the index belongs to."""
        return raw_str(self.raw, "type_", "type")

    @property
    def name(self) -> str | None:
        """The physical index name."""
        return raw_str(self.raw, "name")

    @property
    def version(self) -> int | None:
        """The representation version."""
        return raw_int(self.raw, "version")

    def to_dict(self) -> JsonObject:
        """Return ``{"type_name": ..., "name": ..., "version": ...}``."""
        return {"type_name": self.type_name, "name": self.name, "version": self.version}


@dataclass(frozen=True, slots=True)
class IndexFormatVersion:
    """The index format SAND supports and whether existing indices need an upgrade.

    Attributes:
        index_format_version: The supported index format version.
        upgrade_required: Whether the tenant's indices need to be upgraded
            (re-indexed) to that format.
    """

    index_format_version: int | None
    upgrade_required: bool | None

    @classmethod
    def from_raw(cls, raw: Any) -> IndexFormatVersion:
        """Build from the generated ``IndexFormatUpgradeResponse`` or a mapping.

        Args:
            raw: Generated response model or mapping.

        Returns:
            The format version record.
        """
        return cls(
            index_format_version=raw_int(raw, "index_format_version", "indexFormatVersion"),
            upgrade_required=raw_bool(raw, "upgrade_required", "upgradeRequired"),
        )

    def to_dict(self) -> JsonObject:
        """Return the record as a plain dict."""
        return {
            "index_format_version": self.index_format_version,
            "upgrade_required": self.upgrade_required,
        }


@dataclass(frozen=True, slots=True)
class TypeIndexStatus:
    """Configuration status of one type as reported by ``refreshConfiguration``.

    Attributes:
        type_name: The SAND type.
        refresh_required: Whether the cached configuration differs from the
            stored one.
        reindex_required: Whether the stored configuration needs a re-index.
    """

    type_name: str
    refresh_required: bool | None
    reindex_required: bool | None

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot."""
        return {
            "type_name": self.type_name,
            "refresh_required": self.refresh_required,
            "reindex_required": self.reindex_required,
        }


def _optional_flag(mapping: Mapping[str, Any], *names: str) -> bool | None:
    for name in names:
        value = mapping.get(name)
        if isinstance(value, bool):
            return value
    return None


def _any_flag(statuses: Sequence[TypeIndexStatus], attribute: str) -> bool | None:
    flags = [getattr(status, attribute) for status in statuses]
    known = [flag for flag in flags if flag is not None]
    if not known:
        return None
    return any(known)


@dataclass(frozen=True, slots=True)
class IndexOperationResult:
    """Outcome of a SAND ``POST /admin/operations`` call.

    The server echoes neither the request parameters nor a single status for
    an all-types ``refreshConfiguration`` (live-verified): ``results`` is then
    keyed by type. ``type_name`` and ``status_only`` therefore come from the
    request when the response omits them, and the two flags aggregate over
    ``by_type`` (``True`` when any type needs it, ``False`` when none does,
    ``None`` when the server reported nothing).

    Attributes:
        operation: The operation performed.
        type_name: The type the operation targeted, or ``None`` for all types.
        status_only: For ``refreshConfiguration``, whether only the status was
            reported (no refresh performed).
        refresh_required: Whether the cached configuration differs from the
            stored one (``refreshConfiguration`` only).
        reindex_required: Whether the stored configuration needs a re-index
            (``refreshConfiguration`` only).
        by_type: Per-type statuses when the operation covered several types.
        raw: The generated ``OperationResponse`` model.
    """

    operation: str | None
    type_name: str | None
    status_only: bool | None
    refresh_required: bool | None
    reindex_required: bool | None
    by_type: tuple[TypeIndexStatus, ...] = ()
    raw: Any = None

    @classmethod
    def from_raw(cls, raw: Any, *, request: OperationRequest | None = None) -> IndexOperationResult:
        """Build from the generated ``OperationResponse`` or a mapping.

        Args:
            raw: Generated response model or mapping.
            request: The request that produced the response; supplies the
                target type and ``status_only`` when the server omits them.

        Returns:
            The operation result.
        """
        data = raw_to_python(raw)
        payload: Mapping[str, Any] = data if isinstance(data, Mapping) else {}
        # The server echoes `type` but not `statusOnly` (live-verified 2026-09-13),
        # so the request's parameters fill whatever the response leaves out.
        parameters: dict[str, Any] = {}
        if request is not None:
            requested = request.to_dict().get("parameters")
            if isinstance(requested, Mapping):
                parameters.update(cast(Mapping[str, Any], requested))
        if isinstance(payload.get("parameters"), Mapping):
            parameters.update(cast(Mapping[str, Any], payload["parameters"]))

        results = payload.get("results")
        by_type: tuple[TypeIndexStatus, ...] = ()
        refresh_required: bool | None = None
        reindex_required: bool | None = None
        if isinstance(results, Mapping):
            if "refreshRequired" in results or "reindexRequired" in results:
                refresh_required = _optional_flag(results, "refreshRequired", "refresh_required")
                reindex_required = _optional_flag(results, "reindexRequired", "reindex_required")
            else:
                by_type = tuple(
                    TypeIndexStatus(
                        type_name=str(name),
                        refresh_required=_optional_flag(status, "refreshRequired"),
                        reindex_required=_optional_flag(status, "reindexRequired"),
                    )
                    for name, status in results.items()
                    if isinstance(status, Mapping)
                )
                refresh_required = _any_flag(by_type, "refresh_required")
                reindex_required = _any_flag(by_type, "reindex_required")

        operation = payload.get("operation")
        if operation is None and request is not None:
            operation = request.to_dict().get("operation")
        type_name = parameters.get("type")
        status_only = parameters.get("statusOnly")
        return cls(
            operation=str(operation) if operation is not None else None,
            type_name=str(type_name) if type_name is not None else None,
            status_only=status_only if isinstance(status_only, bool) else None,
            refresh_required=refresh_required,
            reindex_required=reindex_required,
            by_type=by_type,
            raw=raw,
        )

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable summary."""
        return {
            "operation": self.operation,
            "type_name": self.type_name,
            "status_only": self.status_only,
            "refresh_required": self.refresh_required,
            "reindex_required": self.reindex_required,
            "by_type": [status.to_dict() for status in self.by_type],
        }

    def raw_dict(self) -> JsonObject:
        """Return the full server response as plain data."""
        raw = raw_to_python(self.raw)
        return cast(JsonObject, raw) if isinstance(raw, dict) else {"value": raw}


class _DatahubCalls(_AdminServiceBase):
    """Typed calls to the Data Hub facade for :class:`IndexingService`."""

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: DatahubAPI


class _SandCalls(_AdminServiceBase):
    """Typed calls to the SAND facade for :class:`IndexingService`."""

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: SandAPI


class IndexingService:
    """Start search-index jobs and manage SAND index generations.

    Available as ``client.admin.indexing``. See the module docstring for what
    is and is not wrapped.

    Args:
        datahub_api: Generated Data Hub API namespace.
        sand_api: Generated SAND API namespace.
    """

    def __init__(self, *, datahub_api: Any, sand_api: Any) -> None:
        """Bind the service to the generated Data Hub and SAND namespaces.

        Args:
            datahub_api: Generated Data Hub API namespace.
            sand_api: Generated SAND API namespace.
        """
        self._datahub = _DatahubCalls(api=datahub_api)
        self._sand = _SandCalls(api=sand_api)

    def __repr__(self) -> str:
        """Return a debug representation."""
        return "IndexingService()"

    # --- jobs ---------------------------------------------------------------

    @staticmethod
    def _job_body(request: IndexingRequest | None, body: Any) -> Job:
        payload = _resolve_body(spec=request, body=body, noun="indexing request")
        if isinstance(payload, Job):
            return payload
        if not isinstance(payload, Mapping):
            raise AdminOperationError(
                f"body must be a Job model or a mapping; got {type(payload).__name__}"
            )
        try:
            return Job.from_dict(payload)
        except (KeyError, TypeError, ValueError) as exc:
            raise AdminOperationError(
                f"Indexing job body is not a valid Job payload: {exc}",
                remediation="A job needs version, parameters and, per task, version, "
                "name and parameters.",
            ) from exc

    def start(
        self, *, request: IndexingRequest | None = None, body: Any | None = None
    ) -> IndexingJob:
        """Start an indexing job through ``POST /admin/asyncJobs?new=true``.

        Args:
            request: Typed job definition. See :class:`IndexingRequest`.
            body: Advanced escape hatch: a raw ``Job`` mapping or generated
                model, sent as is. Mutually exclusive with ``request``.

        Returns:
            The submitted job. It has no ``refresh()``; watch the VI Jobs page.

        Raises:
            AdminOperationError: When both or neither argument is given, the
                body is not a valid job, or the server rejects the job.
        """
        job = self._job_body(request, body)
        result = self._datahub._invoke(self._datahub._api.create_async_job, body=job, new="true")
        return IndexingJob(
            _require_payload(result, action="Starting the indexing job"), request=request
        )

    async def start_async(
        self, *, request: IndexingRequest | None = None, body: Any | None = None
    ) -> IndexingJob:
        """Async variant of :meth:`start`.

        Args:
            request: Typed job definition.
            body: Raw ``Job`` mapping or generated model, mutually exclusive
                with ``request``.

        Returns:
            The submitted job.

        Raises:
            AdminOperationError: As for :meth:`start`.
        """
        job = self._job_body(request, body)
        result = await self._datahub._invoke_async(
            self._datahub._api.create_async_job_async, body=job, new="true"
        )
        return IndexingJob(
            _require_payload(result, action="Starting the indexing job"), request=request
        )

    def start_full(
        self,
        *,
        name: str = DEFAULT_INDEXING_JOB_NAME,
        description: str | None = None,
        tags: Sequence[str] = (),
    ) -> IndexingJob:
        """Start a full re-index of every type.

        Args:
            name: Job name.
            description: Optional job description.
            tags: Optional job tags.

        Returns:
            The submitted job.

        Raises:
            AdminOperationError: When the server rejects the job.
        """
        return self.start(
            request=IndexingRequest.full(name=name, description=description, tags=tags)
        )

    async def start_full_async(
        self,
        *,
        name: str = DEFAULT_INDEXING_JOB_NAME,
        description: str | None = None,
        tags: Sequence[str] = (),
    ) -> IndexingJob:
        """Async variant of :meth:`start_full`.

        Args:
            name: Job name.
            description: Optional job description.
            tags: Optional job tags.

        Returns:
            The submitted job.

        Raises:
            AdminOperationError: When the server rejects the job.
        """
        return await self.start_async(
            request=IndexingRequest.full(name=name, description=description, tags=tags)
        )

    def start_incremental(
        self,
        *,
        since: datetime,
        entities: Sequence[str] = (),
        relationships: Sequence[RelationshipIndexTarget | tuple[str, str]] = (),
        transactions: Sequence[str] = (),
        index_associated_objects: bool = True,
        name: str = DEFAULT_INDEXING_JOB_NAME,
        description: str | None = None,
        tags: Sequence[str] = (),
    ) -> IndexingJob:
        """Start an incremental index of changes since ``since``.

        Args:
            since: Aware ``datetime`` the window starts at.
            entities: Entity type names to index; empty means every type.
            relationships: Relationship targets (``RelationshipIndexTarget``
                or ``(name, from_entity)`` tuples).
            transactions: Transaction type names to index.
            index_associated_objects: Whether associated objects are indexed.
            name: Job name.
            description: Optional job description.
            tags: Optional job tags.

        Returns:
            The submitted job.

        Raises:
            AdminOperationError: When ``since`` is naive, a name is blank, or
                the server rejects the job.
        """
        return self.start(
            request=IndexingRequest.incremental(
                since=since,
                entities=entities,
                relationships=relationships,
                transactions=transactions,
                index_associated_objects=index_associated_objects,
                name=name,
                description=description,
                tags=tags,
            )
        )

    async def start_incremental_async(
        self,
        *,
        since: datetime,
        entities: Sequence[str] = (),
        relationships: Sequence[RelationshipIndexTarget | tuple[str, str]] = (),
        transactions: Sequence[str] = (),
        index_associated_objects: bool = True,
        name: str = DEFAULT_INDEXING_JOB_NAME,
        description: str | None = None,
        tags: Sequence[str] = (),
    ) -> IndexingJob:
        """Async variant of :meth:`start_incremental`.

        Args:
            since: Aware ``datetime`` the window starts at.
            entities: Entity type names to index.
            relationships: Relationship targets.
            transactions: Transaction type names to index.
            index_associated_objects: Whether associated objects are indexed.
            name: Job name.
            description: Optional job description.
            tags: Optional job tags.

        Returns:
            The submitted job.

        Raises:
            AdminOperationError: As for :meth:`start_incremental`.
        """
        return await self.start_async(
            request=IndexingRequest.incremental(
                since=since,
                entities=entities,
                relationships=relationships,
                transactions=transactions,
                index_associated_objects=index_associated_objects,
                name=name,
                description=description,
                tags=tags,
            )
        )

    def start_for(
        self,
        *,
        entities: Sequence[str] = (),
        relationships: Sequence[RelationshipIndexTarget | tuple[str, str]] = (),
        transactions: Sequence[str] = (),
        index_associated_objects: bool = True,
        name: str = DEFAULT_INDEXING_JOB_NAME,
        description: str | None = None,
        tags: Sequence[str] = (),
    ) -> IndexingJob:
        """Start a scoped index of only the listed types.

        Args:
            entities: Entity type names to index.
            relationships: Relationship targets (``RelationshipIndexTarget``
                or ``(name, from_entity)`` tuples).
            transactions: Transaction type names to index.
            index_associated_objects: ``False`` indexes only the listed
                objects, not the objects associated with them.
            name: Job name.
            description: Optional job description.
            tags: Optional job tags.

        Returns:
            The submitted job.

        Raises:
            AdminOperationError: When no target is given, a name is blank, or
                the server rejects the job.
        """
        return self.start(
            request=IndexingRequest.scoped(
                entities=entities,
                relationships=relationships,
                transactions=transactions,
                index_associated_objects=index_associated_objects,
                name=name,
                description=description,
                tags=tags,
            )
        )

    async def start_for_async(
        self,
        *,
        entities: Sequence[str] = (),
        relationships: Sequence[RelationshipIndexTarget | tuple[str, str]] = (),
        transactions: Sequence[str] = (),
        index_associated_objects: bool = True,
        name: str = DEFAULT_INDEXING_JOB_NAME,
        description: str | None = None,
        tags: Sequence[str] = (),
    ) -> IndexingJob:
        """Async variant of :meth:`start_for`.

        Args:
            entities: Entity type names to index.
            relationships: Relationship targets.
            transactions: Transaction type names to index.
            index_associated_objects: Whether associated objects are indexed.
            name: Job name.
            description: Optional job description.
            tags: Optional job tags.

        Returns:
            The submitted job.

        Raises:
            AdminOperationError: As for :meth:`start_for`.
        """
        return await self.start_async(
            request=IndexingRequest.scoped(
                entities=entities,
                relationships=relationships,
                transactions=transactions,
                index_associated_objects=index_associated_objects,
                name=name,
                description=description,
                tags=tags,
            )
        )

    # --- indices ------------------------------------------------------------

    @staticmethod
    def _indices_from(result: Any, *, limit: int) -> builtins.list[SearchIndex]:
        items = collection_items(result)
        if len(items) >= limit:
            # POST /admin/indices *creates* an index generation per
            # type and only pages its response. Looping start/limit to "get
            # the rest" would issue another creating POST per page, so the
            # call is made exactly once and a full page is reported instead.
            logger.warning(
                "ensure_indices returned %s indices, which fills the requested limit; "
                "the response may be truncated. Re-run with a larger limit= instead of "
                "paging, because POST /admin/indices creates indices on every call.",
                len(items),
            )
        return [SearchIndex(item) for item in items]

    def ensure_indices(
        self,
        *,
        searchable: bool = True,
        limit: int = 1000,
        timeout: float = DEFAULT_INDEX_OPERATION_TIMEOUT_SECONDS,
    ) -> builtins.list[SearchIndex]:
        """Ensure every type has an index, creating missing ones (``POST /admin/indices``).

        With ``searchable=False`` a new, not-yet-searchable generation is
        created for every type; that is the first step of a re-index. This
        method never pages: the endpoint creates indices on every call.

        Args:
            searchable: Whether created indices are searchable at once.
            limit: Maximum number of indices in the single response. A full
                page is logged as a WARNING.
            timeout: Read budget in seconds for this call. Creating a
                generation for every type outlives the client-wide default on
                a populated tenant (87 types timed out live, 2026-09-13).

        Returns:
            The indices the server reported.

        Raises:
            AdminOperationError: When ``limit`` is not positive or the server
                rejects the call.
            ValueError: When ``timeout`` is not a positive number.
        """
        # A full single page was returned without a word, so a truncated list looked
        # complete.
        if limit <= 0:
            raise AdminOperationError("limit must be greater than 0")
        # The SAND index and synonym writes ran beside the generated
        # bindings. Through those bindings, a status they do not model (SAND's
        # 201, or a 500 when raise_on_unexpected_status is off) parses to None,
        # and a failed write would read as success. The reply's status and body
        # are therefore checked here, never the parsed model.
        client = self._sand_generated_client()
        with _call_timeout(_positive_seconds("timeout", timeout)):
            reply = generated_reply(
                lambda: _create_indices_op.sync_detailed(
                    client=client, start=0, limit=limit, searchable=searchable
                ),
                _sand_errors,
            )
        return self._indices_from(self._indices_result(reply.as_response()), limit=limit)

    async def ensure_indices_async(
        self,
        *,
        searchable: bool = True,
        limit: int = 1000,
        timeout: float = DEFAULT_INDEX_OPERATION_TIMEOUT_SECONDS,
    ) -> builtins.list[SearchIndex]:
        """Async variant of :meth:`ensure_indices`.

        Args:
            searchable: Whether created indices are searchable at once.
            limit: Maximum number of indices in the single response.
            timeout: Read budget in seconds for this call.

        Returns:
            The indices the server reported.

        Raises:
            AdminOperationError: When ``limit`` is not positive or the server
                rejects the call.
            ValueError: When ``timeout`` is not a positive number.
        """
        if limit <= 0:
            raise AdminOperationError("limit must be greater than 0")
        client = self._sand_generated_client()
        with _call_timeout(_positive_seconds("timeout", timeout)):
            reply = await generated_reply_async(
                lambda: _create_indices_op.asyncio_detailed(
                    client=client, start=0, limit=limit, searchable=searchable
                ),
                _sand_errors,
            )
        return self._indices_from(self._indices_result(reply.as_response()), limit=limit)

    def ensure_index(
        self,
        *,
        type_name: str,
        searchable: bool = True,
        timeout: float = DEFAULT_INDEX_OPERATION_TIMEOUT_SECONDS,
    ) -> SearchIndex:
        """Ensure one type has an index (``POST /admin/indices/{type}``).

        Args:
            type_name: The SAND type name.
            searchable: Whether a created index is searchable at once.
            timeout: Read budget in seconds for this call.

        Returns:
            The index the server reported.

        Raises:
            AdminNotFoundError: When the type does not exist.
            AdminOperationError: When the server rejects the call.
            ValueError: When ``timeout`` is not a positive number.
        """
        client = self._sand_generated_client()
        with _call_timeout(_positive_seconds("timeout", timeout)):
            reply = generated_reply(
                lambda: _create_index_op.sync_detailed(
                    type_name, client=client, searchable=searchable
                ),
                _sand_errors,
            )
        return self._index_result(reply.as_response(), type_name=type_name)

    async def ensure_index_async(
        self,
        *,
        type_name: str,
        searchable: bool = True,
        timeout: float = DEFAULT_INDEX_OPERATION_TIMEOUT_SECONDS,
    ) -> SearchIndex:
        """Async variant of :meth:`ensure_index`.

        Args:
            type_name: The SAND type name.
            searchable: Whether a created index is searchable at once.
            timeout: Read budget in seconds for this call.

        Returns:
            The index the server reported.

        Raises:
            AdminNotFoundError: When the type does not exist.
            AdminOperationError: When the server rejects the call.
            ValueError: When ``timeout`` is not a positive number.
        """
        client = self._sand_generated_client()
        with _call_timeout(_positive_seconds("timeout", timeout)):
            reply = await generated_reply_async(
                lambda: _create_index_op.asyncio_detailed(
                    type_name, client=client, searchable=searchable
                ),
                _sand_errors,
            )
        return self._index_result(reply.as_response(), type_name=type_name)

    @staticmethod
    def _indices_result(response: httpx2.Response) -> IndexCollection:
        if response.status_code not in {200, 201}:
            raise _operation_error(response, "ensuring the indices")
        # A 200 whose object did not fit the collection model escaped as
        # a generated-model TypeError after the index-creating POST had run.
        try:
            return IndexCollection.from_dict(_json_object(response, action="ensuring the indices"))
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise _malformed_success_error(
                "admin",
                "ensuring the indices",
                status_code=response.status_code,
                content=response.content,
            ) from exc

    @staticmethod
    def _index_result(response: httpx2.Response, *, type_name: str) -> SearchIndex:
        action = f"Ensuring the index of {type_name!r}"
        if response.status_code == 404:
            raise AdminNotFoundError(
                f"The SAND type {type_name!r} was not found",
                status_code=404,
                raw=response.text[:_ERROR_TEXT_MAX_CHARS],
            )
        if response.status_code not in {200, 201}:
            raise _operation_error(response, action)
        return SearchIndex(Index.from_dict(_json_object(response, action=action)))

    @staticmethod
    def _operation_request(
        operation: IndexAdminOperation,
        parameters: (
            OperationRequestParametersForMakeIndexSearchable
            | OperationRequestParametersForRefreshConfiguration
        ),
    ) -> OperationRequest:
        return OperationRequest(version=1, operation=operation, parameters=parameters)

    def _sand_generated_client(self) -> Any:
        generated = getattr(self._sand._api, "_client", None)
        if generated is None:
            raise AdminOperationError(
                "SAND admin operations need the generated SAND client",
                remediation="Build the client with SVIClient so client.api.sand exists.",
            )
        return generated

    @staticmethod
    def _operation_result(
        response: httpx2.Response, *, action: str, request: OperationRequest
    ) -> IndexOperationResult:
        if response.status_code != 200:
            raise _operation_error(response, action)
        try:
            payload = response.json()
        except ValueError as exc:
            raise AdminOperationError(
                f"SAND {action} returned a non-JSON body",
                status_code=response.status_code,
                raw=response.content,
            ) from exc
        if not isinstance(payload, Mapping):
            raise AdminOperationError(
                f"SAND {action} returned an unexpected payload",
                status_code=response.status_code,
                raw=payload,
            )
        try:
            parsed = OperationResponse.from_dict(dict(payload))
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            # Same gap as `_indices_result`.
            raise _malformed_success_error(
                "admin",
                f"SAND {action}",
                status_code=response.status_code,
                content=response.content,
            ) from exc
        return IndexOperationResult.from_raw(parsed, request=request)

    def _run_operation(
        self, body: OperationRequest, *, action: str, timeout: float
    ) -> IndexOperationResult:
        client = self._sand_generated_client()
        with _call_timeout(_positive_seconds("timeout", timeout)):
            reply = generated_reply(
                lambda: _admin_operation_op.sync_detailed(client=client, body=body), _sand_errors
            )
        return self._operation_result(reply.as_response(), action=action, request=body)

    async def _run_operation_async(
        self, body: OperationRequest, *, action: str, timeout: float
    ) -> IndexOperationResult:
        client = self._sand_generated_client()
        with _call_timeout(_positive_seconds("timeout", timeout)):
            reply = await generated_reply_async(
                lambda: _admin_operation_op.asyncio_detailed(client=client, body=body),
                _sand_errors,
            )
        return self._operation_result(reply.as_response(), action=action, request=body)

    @staticmethod
    def _make_searchable_body(type_name: str | None) -> OperationRequest:
        return IndexingService._operation_request(
            "makeIndexSearchable",
            OperationRequestParametersForMakeIndexSearchable(
                type_=type_name if type_name is not None else SAND_UNSET
            ),
        )

    @staticmethod
    def _refresh_body(type_name: str | None, status_only: bool, wait: bool) -> OperationRequest:
        return IndexingService._operation_request(
            "refreshConfiguration",
            OperationRequestParametersForRefreshConfiguration(
                type_=type_name if type_name is not None else SAND_UNSET,
                status_only=status_only,
                wait_for_refresh=wait,
            ),
        )

    def make_searchable(
        self,
        *,
        type_name: str | None = None,
        timeout: float = DEFAULT_INDEX_OPERATION_TIMEOUT_SECONDS,
    ) -> IndexOperationResult:
        """Promote the newest index generation and delete the older ones.

        Runs the SAND ``makeIndexSearchable`` operation. Older generations of
        the type (or of every type) are deleted; run it only after the new
        generation has been loaded.

        Args:
            type_name: The type to promote, or ``None`` for every type.
            timeout: Per-call read timeout in seconds; the swap outlives the
                client-wide default on large tenants.

        Returns:
            The operation result.

        Raises:
            AdminNotFoundError: When ``type_name`` is not a configured type.
            AdminOperationError: When the server rejects the operation.
            ValueError: When ``timeout`` is not a positive number.
        """
        return self._run_operation(
            self._make_searchable_body(type_name), action="makeIndexSearchable", timeout=timeout
        )

    async def make_searchable_async(
        self,
        *,
        type_name: str | None = None,
        timeout: float = DEFAULT_INDEX_OPERATION_TIMEOUT_SECONDS,
    ) -> IndexOperationResult:
        """Async variant of :meth:`make_searchable`.

        Args:
            type_name: The type to promote, or ``None`` for every type.
            timeout: Per-call read timeout in seconds.

        Returns:
            The operation result.

        Raises:
            AdminNotFoundError: When ``type_name`` is not a configured type.
            AdminOperationError: When the server rejects the operation.
            ValueError: When ``timeout`` is not a positive number.
        """
        return await self._run_operation_async(
            self._make_searchable_body(type_name), action="makeIndexSearchable", timeout=timeout
        )

    def refresh_configuration(
        self,
        *,
        type_name: str | None = None,
        status_only: bool = False,
        wait: bool = False,
        timeout: float = DEFAULT_INDEX_OPERATION_TIMEOUT_SECONDS,
    ) -> IndexOperationResult:
        """Refresh SAND's cached configuration, or only report whether it is stale.

        ``status_only`` is always sent explicitly because the server default
        (``true``) is the opposite of this method's default. Even a status-only
        call compares every configured type against its index, which takes
        tens of seconds on a mid-sized tenant; pass ``type_name`` to narrow it.

        Args:
            type_name: The type to refresh, or ``None`` for every type.
            status_only: ``True`` reports ``refresh_required`` /
                ``reindex_required`` without refreshing.
            wait: Whether the server waits for index operations to apply
                before answering.
            timeout: Per-call read timeout in seconds.

        Returns:
            The operation result.

        Raises:
            AdminNotFoundError: When ``type_name`` is not a configured type.
            AdminOperationError: When the server rejects the operation.
            ValueError: When ``timeout`` is not a positive number.
        """
        return self._run_operation(
            self._refresh_body(type_name, status_only, wait),
            action="refreshConfiguration",
            timeout=timeout,
        )

    async def refresh_configuration_async(
        self,
        *,
        type_name: str | None = None,
        status_only: bool = False,
        wait: bool = False,
        timeout: float = DEFAULT_INDEX_OPERATION_TIMEOUT_SECONDS,
    ) -> IndexOperationResult:
        """Async variant of :meth:`refresh_configuration`.

        Args:
            type_name: The type to refresh, or ``None`` for every type.
            status_only: Report status without refreshing.
            wait: Whether the server waits for index operations to apply.
            timeout: Per-call read timeout in seconds.

        Returns:
            The operation result.

        Raises:
            AdminNotFoundError: When ``type_name`` is not a configured type.
            AdminOperationError: When the server rejects the operation.
            ValueError: When ``timeout`` is not a positive number.
        """
        return await self._run_operation_async(
            self._refresh_body(type_name, status_only, wait),
            action="refreshConfiguration",
            timeout=timeout,
        )

    def index_name(self, *, type_name: str) -> SearchIndex | None:
        """Look up the searchable index of one type (``GET /admin/indices/{type}``).

        Args:
            type_name: The SAND type name.

        Returns:
            The index, or ``None`` when the type has none or does not exist.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        result = self._sand._invoke_or_none(self._sand._api.get_index_name, type_=type_name)
        return SearchIndex(result) if result is not None else None

    async def index_name_async(self, *, type_name: str) -> SearchIndex | None:
        """Async variant of :meth:`index_name`.

        Args:
            type_name: The SAND type name.

        Returns:
            The index, or ``None`` when the type has none or does not exist.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        result = await self._sand._invoke_or_none_async(
            self._sand._api.get_index_name_async, type_=type_name
        )
        return SearchIndex(result) if result is not None else None

    def format_version(self) -> IndexFormatVersion:
        """Report the index format SAND supports (``GET /admin/indices/version``).

        Returns:
            The format version and whether an upgrade is required.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        result = self._sand._invoke(self._sand._api.get_index_format_version)
        return IndexFormatVersion.from_raw(_require_payload(result, action="Index format version"))

    async def format_version_async(self) -> IndexFormatVersion:
        """Async variant of :meth:`format_version`.

        Returns:
            The format version and whether an upgrade is required.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        result = await self._sand._invoke_async(self._sand._api.get_index_format_version_async)
        return IndexFormatVersion.from_raw(_require_payload(result, action="Index format version"))


__all__ = [
    "DEFAULT_INDEXING_JOB_NAME",
    "SEARCH_INDEX_LOADER",
    "IndexFormatVersion",
    "IndexOperationResult",
    "TypeIndexStatus",
    "IndexingJob",
    "IndexingRequest",
    "IndexingService",
    "IndexingTaskStatus",
    "RelationshipIndexTarget",
    "SearchIndex",
]

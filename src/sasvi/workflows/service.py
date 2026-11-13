# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Handwritten service layer for SAS Visual Investigator workflows.

Wraps the generated Workflows API with curated handles for workflow
definitions, runtime process instances, tasks, and their actions. Workflow
processes model a review lifecycle over an entity document: a definition is
started against a target document, which produces an instance whose tasks
users claim, act on, and complete until the process reaches a terminal state.
"""

from __future__ import annotations

import builtins
import logging
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
from typing import TYPE_CHECKING, Any, Literal, cast

from .._filters import filter_eq
from .._generated.workflows.models.action_rep import ActionRep
from .._generated.workflows.models.selection_rep import SelectionRep
from .._generated.workflows.models.workflow_instance_context_rep import (
    WorkflowInstanceContextRep,
)
from .._generated.workflows.models.workflow_instance_context_rep_variables import (
    WorkflowInstanceContextRepVariables,
)
from .._generated.workflows.models.workflow_rep import WorkflowRep
from .._generated.workflows.models.workflow_task_rep import WorkflowTaskRep
from .._generated.workflows.types import UNSET, Unset
from .._protocols import DocumentHandleProtocol, DocumentLookupProtocol, PreparedUpdateProtocol
from .._runtime import no_retry
from .._service_utils import (
    Page,
    bind_page,
    collection_items,
    paginate,
    paginate_async,
    pythonize,
)
from .._typing import JsonObject, JsonValue
from ..api import WorkflowsAPI
from ..errors import (
    MalformedResponseError,
    SVIError,
    WorkflowDocumentUpdateError,
    WorkflowNotFoundError,
    WorkflowOperationError,
    ensure_workflows_success,
)
from ..handles import RawBackedHandle, raw_get, raw_int, raw_str, raw_to_python
from ..types import WorkflowClientApplication, WorkflowVariableType
from ..values import serialize_user_group_value

if TYPE_CHECKING:
    # sasvi.documents imports this module to list a document's tasks. A
    # module-level import back made the two packages one import cycle, held
    # apart by function-level imports on the documents side.
    from .._document_runtime_core import JsonPatchOperation
    from ..documents import Document

logger = logging.getLogger(__name__)

WorkflowListFilter = Literal["active", "all", "completed"]

# The selection endpoints (``PUT /processes/suspended/selected`` and friends)
# accept at most this many resource keys per request.
_SELECTION_LIMIT = 100
# The process collection filter for the ``completed`` list view.
_COMPLETED_PROCESS_FILTER = "eq(state,'COMPLETE')"


@dataclass(frozen=True, slots=True)
class WorkflowDocumentRef:
    """Reference to a workflow target document by type and id."""

    entity_type_name: str
    document_id: str

    @classmethod
    def from_document(cls, document: Document | DocumentHandleProtocol) -> WorkflowDocumentRef:
        """Build a workflow document reference from a bound document.

        Args:
            document: Bound document to reference.

        Returns:
            Workflow document reference using the document type and id.
        """
        return cls(entity_type_name=document.document_type, document_id=document.document_id)

    def to_dict(self) -> dict[str, str]:
        """Return the workflow payload shape used for lightweight document refs."""
        return {
            "entity_type_name": self.entity_type_name,
            "document_id": self.document_id,
        }


@dataclass(frozen=True, slots=True)
class WorkflowVariableDefinition:
    """One user-defined process variable declared on a workflow definition.

    Args:
        name: Machine name the workflow model references.
        type: Declared data type; one of :data:`sasvi.types.WorkflowVariableType`.
        label: Optional human-readable label.
        default_value: Optional default applied when a process starts without
            an explicit value.
        id: Optional identifier of an existing variable; omit for new ones.
        is_entity: Whether the variable is bound to a field on the target
            entity document.

    Raises:
        WorkflowOperationError: When ``name`` or ``type`` is empty.
    """

    name: str
    type: WorkflowVariableType | str
    label: str | None = None
    default_value: JsonValue | None = None
    id: str | None = None
    is_entity: bool = False

    def __post_init__(self) -> None:
        """Reject blank names and types before they reach the wire."""
        if not self.name or not self.name.strip():
            raise WorkflowOperationError("WorkflowVariableDefinition.name must not be empty")
        if not self.type or not str(self.type).strip():
            raise WorkflowOperationError("WorkflowVariableDefinition.type must not be empty")

    def to_dict(self) -> JsonObject:
        """Return the constructor-shaped snapshot of the variable definition."""
        return {
            "name": self.name,
            "type": self.type,
            "label": self.label,
            "default_value": self.default_value,
            "id": self.id,
            "is_entity": self.is_entity,
        }

    def raw_dict(self) -> JsonObject:
        """Return the ``VariableRep`` wire shape, omitting unset fields."""
        payload: JsonObject = {
            "name": self.name,
            "type": self.type,
            "isEntity": self.is_entity,
        }
        if self.label is not None:
            payload["label"] = self.label
        if self.default_value is not None:
            payload["defaultValue"] = self.default_value
        if self.id is not None:
            payload["id"] = self.id
        return payload


@dataclass(frozen=True, slots=True)
class WorkflowDefinitionUpdate:
    """Partial patch applied to a fetched workflow definition before ``PUT``.

    Every field defaults to ``None``, which means "keep the current value".
    Changing anything other than ``label``, ``description``, ``enabled`` or
    ``use_for_auto_start`` makes the server create a new definition version.

    Args:
        label: New display label.
        description: New descriptive text.
        enabled: Whether the definition may start new processes.
        use_for_auto_start: Whether the definition is eligible for automatic
            starts.
        start_on_new_entity_instance: Whether a process starts automatically
            when a new entity document is created.
        xml_model: Replacement BPMN XML model.
        graphical_model: Replacement graphical model payload.
        variables: Replacement set of user-defined process variables; replaces
            ``userDefinedProcessVariables`` wholesale.
    """

    label: str | None = None
    description: str | None = None
    enabled: bool | None = None
    use_for_auto_start: bool | None = None
    start_on_new_entity_instance: bool | None = None
    xml_model: str | None = None
    graphical_model: str | None = None
    variables: Sequence[WorkflowVariableDefinition] | None = None

    def is_empty(self) -> bool:
        """Return whether no field was set, in which case there is nothing to send."""
        return all(
            value is None
            for value in (
                self.label,
                self.description,
                self.enabled,
                self.use_for_auto_start,
                self.start_on_new_entity_instance,
                self.xml_model,
                self.graphical_model,
                self.variables,
            )
        )

    def to_dict(self) -> JsonObject:
        """Return the constructor-shaped snapshot of the update."""
        return {
            "label": self.label,
            "description": self.description,
            "enabled": self.enabled,
            "use_for_auto_start": self.use_for_auto_start,
            "start_on_new_entity_instance": self.start_on_new_entity_instance,
            "xml_model": self.xml_model,
            "graphical_model": self.graphical_model,
            "variables": (
                None if self.variables is None else [item.to_dict() for item in self.variables]
            ),
        }

    def raw_dict(self) -> JsonObject:
        """Return the camelCase ``workflowRep`` fields this update overrides."""
        payload: JsonObject = {}
        if self.label is not None:
            payload["label"] = self.label
        if self.description is not None:
            payload["description"] = self.description
        if self.enabled is not None:
            payload["enabled"] = self.enabled
        if self.use_for_auto_start is not None:
            payload["useForAutoStart"] = self.use_for_auto_start
        if self.start_on_new_entity_instance is not None:
            payload["startOnNewEntityInstance"] = self.start_on_new_entity_instance
        if self.xml_model is not None:
            payload["xmlModel"] = self.xml_model
        if self.graphical_model is not None:
            payload["graphicalModel"] = self.graphical_model
        if self.variables is not None:
            payload["userDefinedProcessVariables"] = [item.raw_dict() for item in self.variables]
        return payload


#: The only fetched fields a ``PUT /workflows/{id}`` body may carry (live-verified
#: 2026-09-13): the service answers 400 to ``name``, ``entityName``, ``entityId``,
#: ``entityLabel``, ``workflowVersion`` and the four audit fields even when they
#: are unchanged, and it creates a new version whenever ``graphicalModel``,
#: ``xmlModel`` or process variables are present, even when identical.
_DEFINITION_UPDATE_BASE_KEYS = (
    "id",
    "label",
    "description",
    "solutionName",
    "enabled",
    "useForAutoStart",
)


def _apply_definition_update(current: object, changes: WorkflowDefinitionUpdate) -> WorkflowRep:
    """Merge a partial update onto a fetched definition and rebuild the wire model.

    The body is the spec's ``updateWorkflowRequest`` shape (identity plus the
    version-neutral fields) with the changed fields laid over it, so an
    unchanged model or variable set is never re-sent and the service does not
    mint a version the caller did not ask for.
    """
    if isinstance(current, WorkflowRep):
        snapshot = current.to_dict()
    else:
        snapshot = cast(dict[str, Any], raw_to_python(current))
    payload = {key: snapshot[key] for key in _DEFINITION_UPDATE_BASE_KEYS if key in snapshot}
    payload.update(changes.raw_dict())
    return WorkflowRep.from_dict(payload)


#: Numeric timestamps below this are epoch seconds, at or above it epoch
#: milliseconds. 10**11 seconds is the year 5138 and 10**11 milliseconds is
#: March 1973, so no realistic timestamp is ambiguous under this rule.
_EPOCH_SECONDS_LIMIT = 10**11


def _http_date(value: object) -> str | None:
    """Render a ``last_updated_at`` value as the ``If-Unmodified-Since`` header.

    The spec types the header as epoch milliseconds, but the service rejects
    that form (``"... is not a valid date"``, live-verified 2026-09-13) and
    only accepts an RFC 7231 HTTP-date, which has second precision. The value
    is floored to the second: the service compares at that precision, so the
    floor of the fetched timestamp still matches the stored one while any
    later edit fails the precondition.

    Accepts an aware or naive ``datetime`` (naive is UTC, as the service
    reports), an RFC 2822 / HTTP-date string (``GMT`` or a numeric offset
    such as ``+0200``), an ISO-8601 string (``Z`` tolerated), or a number.
    Numbers (and all-digit strings) below ``10**11`` are epoch seconds; larger
    ones are epoch milliseconds.

    Returns:
        The HTTP-date string, or ``None`` only when ``value`` is ``None``.

    Raises:
        WorkflowOperationError: When ``value`` is present but cannot be read as
            a timestamp.
    """
    millis = _epoch_millis(value)
    if millis is None:
        return None
    moment = datetime.fromtimestamp(millis // 1000, tz=timezone.utc)
    return format_datetime(moment, usegmt=True)


def _epoch_millis(value: object) -> int | None:
    """Coerce a ``lastUpdatedAt`` value into epoch milliseconds.

    See :func:`_http_date` for the accepted shapes and the seconds/milliseconds
    rule. ``None`` yields ``None``.

    Raises:
        WorkflowOperationError: When ``value`` is present but cannot be read as
            a timestamp.
    """
    if value is None:
        return None
    # An unreadable explicit precondition used to become None, and
    # update() then derived a fresh one from the current snapshot, so the
    # caller's stale read silently overwrote a concurrent edit. Refuse instead.
    if isinstance(value, bool):
        raise WorkflowOperationError(
            f"if_unmodified_since must be a datetime, date string or number, got {value!r}"
        )
    if isinstance(value, (int, float)):
        number = int(value)
        return number * 1000 if abs(number) < _EPOCH_SECONDS_LIMIT else number
    if isinstance(value, str):
        text = value.strip()
        if text.isdigit():
            return _epoch_millis(int(text))
        parsed: datetime | None = None
        if text:
            try:
                parsed = parsedate_to_datetime(text)
            except (TypeError, ValueError, IndexError):
                try:
                    parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
                except ValueError:
                    parsed = None
        if parsed is None:
            raise WorkflowOperationError(
                f"if_unmodified_since {value!r} is not an RFC 2822/HTTP-date or ISO-8601 "
                "timestamp; no request was sent"
            )
        value = parsed
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return int(value.timestamp() * 1000)
    raise WorkflowOperationError(
        f"if_unmodified_since must be a datetime, date string or number, got {type(value).__name__}"
    )


def _selection_chunks(ids: Sequence[str], *, label: str) -> list[SelectionRep]:
    """Validate a list of resource ids and slice it into selection bodies.

    Order is preserved and duplicates are kept: the caller's list is sent as
    given, one ``SelectionRep`` per chunk. Every id is checked before any
    request is issued so a bad entry fails the call without side effects.

    Args:
        ids: Resource identifiers (process or task ids).
        label: Parameter name used in error messages.

    Raises:
        WorkflowOperationError: When ``ids`` is a bare string or any element is
            not a non-empty ``str``.
    """
    if isinstance(ids, str):
        raise WorkflowOperationError(f"{label} must be a sequence of ids, not a single string")
    normalized: list[str] = []
    for index, value in enumerate(ids):
        if not isinstance(value, str) or not value:
            raise WorkflowOperationError(
                f"{label}[{index}] must be a non-empty str, got {value!r}; no request was sent"
            )
        normalized.append(value)
    # The selection endpoints reject bodies with more than 100 resources
    # and fail the whole batch, so an oversized list would do nothing at all.
    # Slice at the documented cap so every id is sent in a request that can
    # succeed.
    return [
        SelectionRep(resources=normalized[offset : offset + _SELECTION_LIMIT], version=1)
        for offset in range(0, len(normalized), _SELECTION_LIMIT)
    ]


def _chunk_failure(
    exc: WorkflowOperationError,
    *,
    operation: str,
    chunks: Sequence[SelectionRep],
    index: int,
) -> WorkflowOperationError:
    """Rebuild a chunk's error, same class, with how much was already applied."""
    sizes = [len(cast(list[str], chunk.resources)) for chunk in chunks]
    applied = sum(sizes[:index])
    note = (
        f"{operation}: chunk {index + 1} of {len(chunks)} failed; {applied} of {sum(sizes)} "
        f"ids in {index} earlier chunk(s) were already applied and are not rolled back"
    )
    return type(exc)(
        f"{exc} ({note})",
        status_code=exc.status_code,
        error_code=exc.error_code,
        details=exc.details,
        remediation=exc.remediation,
        raw=exc.raw,
    )


def _send_chunks(
    ids: Sequence[str],
    *,
    label: str,
    operation: str,
    send: Callable[[SelectionRep], object],
) -> None:
    """Send validated selection chunks in order, reporting partial progress on failure.

    Raises:
        WorkflowOperationError: When validation fails (nothing sent) or a
            chunk fails; the message names the already-applied id count.
        WorkflowNotFoundError: When a chunk fails with 404.
        WorkflowStateError: When a chunk fails with 409 or 412.
    """
    chunks = _selection_chunks(ids, label=label)
    for index, selection in enumerate(chunks):
        try:
            ensure_workflows_success(send(selection))
        except WorkflowOperationError as exc:
            raise _chunk_failure(exc, operation=operation, chunks=chunks, index=index) from exc


async def _send_chunks_async(
    ids: Sequence[str],
    *,
    label: str,
    operation: str,
    send: Callable[[SelectionRep], Awaitable[object]],
) -> None:
    """Async twin of :func:`_send_chunks`.

    Raises:
        WorkflowOperationError: When validation fails (nothing sent) or a
            chunk fails; the message names the already-applied id count.
        WorkflowNotFoundError: When a chunk fails with 404.
        WorkflowStateError: When a chunk fails with 409 or 412.
    """
    chunks = _selection_chunks(ids, label=label)
    for index, selection in enumerate(chunks):
        try:
            ensure_workflows_success(await send(selection))
        except WorkflowOperationError as exc:
            raise _chunk_failure(exc, operation=operation, chunks=chunks, index=index) from exc


def _combine_workflow_filters(*parts: str | None) -> str | None:
    """Combine filter expressions with ``and(...)``, ignoring ``None`` parts."""
    present = [part for part in parts if part]
    if not present:
        return None
    if len(present) == 1:
        return present[0]
    return f"and({','.join(present)})"


def _filter_eq(field_name: str, value: str) -> str:
    return filter_eq(field_name, value)


def _override_action_variables(
    variables: Any,
    overrides: Mapping[str, Any] | None,
) -> list[dict[str, Any]]:
    if not isinstance(variables, list):
        return []
    normalized = [
        cast(dict[str, Any], item if isinstance(item, dict) else raw_to_python(item))
        for item in variables
    ]
    if not overrides:
        return normalized
    for item in normalized:
        variable_name = cast(str | None, item.get("name") or item.get("id"))
        if variable_name is not None and variable_name in overrides:
            value = overrides[variable_name]
            if item.get("type") == "USER_GROUP" or item.get("type_") == "USER_GROUP":
                item["value"] = serialize_user_group_value(value)
            else:
                item["value"] = value
    return normalized


def _workflow_action_payload(
    action: object,
    *,
    entity_field_values: Mapping[str, Any] | None = None,
    process_variable_values: Mapping[str, Any] | None = None,
) -> ActionRep:
    """Build the action body for a task completion.

    The result is always an ``ActionRep``. The completion endpoint serializes
    its body only when it is one (``if isinstance(body, ActionRep)``), so every
    other shape this accepts -- a curated handle, a plain dict -- used to travel
    as far as the request and then be dropped, sending an empty body and losing
    the caller's overrides without a word.

    Args:
        action: The action to send, as a curated handle, a generated model, or
            a raw mapping.
        entity_field_values: Entity-field variable overrides to apply.
        process_variable_values: Process-variable overrides to apply.

    Returns:
        The action as an ``ActionRep``, with any overrides applied.

    Raises:
        WorkflowOperationError: If ``action`` is not a shape that can be sent.
    """
    if not entity_field_values and not process_variable_values:
        return _as_action_rep(action)

    payload = cast(dict[str, Any], raw_to_python(action))
    payload["entityFieldVariables"] = _override_action_variables(
        payload.get("entityFieldVariables", []),
        entity_field_values,
    )
    payload["processVariables"] = _override_action_variables(
        payload.get("processVariables", []),
        process_variable_values,
    )
    return ActionRep.from_dict(payload)


def _as_action_rep(action: object) -> ActionRep:
    """Coerce an accepted action shape into the model the endpoint serializes.

    Args:
        action: A curated handle, a generated ``ActionRep``, or a raw mapping.

    Returns:
        The equivalent ``ActionRep``.

    Raises:
        WorkflowOperationError: If ``action`` is none of those shapes.
    """
    if isinstance(action, WorkflowTaskAction):
        action = action.raw
    if isinstance(action, ActionRep):
        return action
    if isinstance(action, Mapping):
        return ActionRep.from_dict(dict(action))
    raise WorkflowOperationError(
        "action must be a WorkflowTaskAction, a generated ActionRep, or a mapping; "
        f"got {type(action).__name__}"
    )


@dataclass
class WorkflowVariable(RawBackedHandle):
    """Curated workflow variable wrapper."""

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"defaultValueResource"})

    _raw: Any

    @property
    def id(self) -> str | None:
        """The workflow variable's unique identifier."""
        return raw_str(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The variable's machine name as referenced by the workflow definition."""
        return raw_str(self.raw, "name")

    @property
    def label(self) -> str | None:
        """The variable's human-readable display label."""
        return raw_str(self.raw, "label")

    @property
    def type(self) -> str | None:
        """The variable's declared data type (e.g. ``"STRING"``, ``"USER_GROUP"``)."""
        # The generated ``VariableRep`` exposes the reserved name as ``type_``;
        # try both so real models (snake ``type_``) and mappings (``type``) work.
        return raw_str(self.raw, "type", "type_")

    @property
    def is_entity(self) -> bool:
        """Whether the variable is bound to a field on the target entity document."""
        return bool(raw_get(self.raw, "isEntity", "is_entity", default=False))

    @property
    def default_value(self) -> object | None:
        """The variable's default value applied when a process starts without one."""
        return cast(object | None, pythonize(raw_get(self.raw, "defaultValue", "default_value")))

    def __repr__(self) -> str:
        """Return a concise developer representation with id, name, label, and type."""
        return (
            "WorkflowVariable("
            f"id={self.id!r}, name={self.name!r}, label={self.label!r}, type={self.type!r})"
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the workflow variable."""
        return {
            "id": self.id,
            "name": self.name,
            "label": self.label,
            "type": self.type,
            "is_entity": self.is_entity,
            "default_value": cast(JsonValue, self.default_value),
        }


@dataclass
class WorkflowTaskActionVariable(RawBackedHandle):
    """Curated workflow action variable wrapper."""

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"defaultValueResource", "valueResource"})

    _raw: Any
    source: str

    @property
    def id(self) -> str | None:
        """The action variable's unique identifier."""
        return raw_str(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The variable's machine name used when supplying override values."""
        return raw_str(self.raw, "name")

    @property
    def label(self) -> str | None:
        """The variable's human-readable prompt label shown to the acting user."""
        return raw_str(self.raw, "label")

    @property
    def type(self) -> str | None:
        """The variable's declared data type (e.g. ``"STRING"``, ``"USER_GROUP"``)."""
        return raw_str(self.raw, "type", "type_")

    @property
    def value(self) -> object | None:
        """The value currently carried on the action payload for this variable."""
        return pythonize(raw_get(self.raw, "value"))

    @property
    def default_value(self) -> object | None:
        """The variable's default value applied when no explicit value is supplied."""
        return pythonize(raw_get(self.raw, "defaultValue", "default_value"))

    @property
    def constraining_list_name(self) -> str | None:
        """Name of the reference list that constrains this variable's allowed values."""
        return raw_str(self.raw, "constrainingListName", "constraining_list_name")

    @property
    def verify_value_is_set(self) -> bool:
        """Whether the workflow requires a non-empty value before the action runs."""
        return bool(raw_get(self.raw, "verifyValueIsSet", "verify_value_is_set", default=False))

    @property
    def allow_multiple_selections(self) -> bool:
        """Whether the variable accepts multiple values from its constraining list."""
        return bool(
            raw_get(
                self.raw,
                "allowMultipleSelections",
                "allow_multiple_selections",
                default=False,
            )
        )

    @property
    def set_to_null(self) -> bool:
        """Whether completing the action deliberately clears this variable's value."""
        return bool(raw_get(self.raw, "setToNull", "set_to_null", default=False))

    @property
    def required(self) -> bool:
        """Whether the caller must supply a value before completing the action.

        True when the workflow verifies the value is set, or when neither a
        value nor a default is present and the variable is not being nulled.
        """
        return self.verify_value_is_set or (
            self.value in (None, "") and self.default_value in (None, "") and not self.set_to_null
        )

    def __repr__(self) -> str:
        """Return a developer representation summarizing name, type, and value state."""
        details = [
            f"name={self.name!r}",
            f"label={self.label!r}",
            f"type={self.type!r}",
            f"source={self.source!r}",
        ]
        if self.value not in (None, ""):
            details.append(f"value={self.value!r}")
        if self.required:
            details.append("required=True")
        return f"WorkflowTaskActionVariable({', '.join(details)})"

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the action variable."""
        payload = cast(JsonObject, self._curated_raw_dict())
        payload["source"] = self.source
        payload["required"] = self.required
        return payload


@dataclass
class WorkflowTaskAction(RawBackedHandle):
    """Curated workflow task action wrapper."""

    _raw_attr = "_raw"

    _raw: Any

    @property
    def id(self) -> str | None:
        """The action's unique identifier."""
        return raw_str(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The action's display name (e.g. ``"Approve"``, ``"Reject"``)."""
        return raw_str(self.raw, "name")

    @property
    def disabled(self) -> bool:
        """Whether the action is currently disabled and cannot be taken."""
        return bool(raw_get(self.raw, "disabled", default=False))

    @property
    def entity_field_variables(self) -> list[WorkflowTaskActionVariable]:
        """Action variables that write back to fields on the target entity document."""
        variables = raw_get(self.raw, "entityFieldVariables", "entity_field_variables", default=[])
        if not isinstance(variables, list):
            return []
        return [WorkflowTaskActionVariable(_raw=item, source="entity_field") for item in variables]

    @property
    def process_variables(self) -> list[WorkflowTaskActionVariable]:
        """Action variables scoped to the workflow process rather than the document."""
        variables = raw_get(self.raw, "processVariables", "process_variables", default=[])
        if not isinstance(variables, list):
            return []
        return [
            WorkflowTaskActionVariable(_raw=item, source="process_variable") for item in variables
        ]

    @property
    def variables(self) -> list[WorkflowTaskActionVariable]:
        """All action variables, both entity-field and process-scoped."""
        return [*self.entity_field_variables, *self.process_variables]

    @property
    def required_inputs(self) -> list[WorkflowTaskActionVariable]:
        """Action variables that require a value before the action can complete."""
        return [variable for variable in self.variables if variable.required]

    @property
    def required_action_variables(self) -> list[WorkflowTaskActionVariable]:
        """Action variables missing values in the action payload itself."""
        return self.required_inputs

    @property
    def page_prompt_names(self) -> list[str]:
        """Names of the prompt pages the UI presents when taking this action."""
        defaults = raw_get(self.raw, "pagePrompt", "page_prompt", default={})
        if isinstance(defaults, dict):
            pages = defaults.get("defaults", [])
        else:
            pages = raw_get(defaults, "defaults", default=[])
        if not isinstance(pages, list):
            return []
        return [
            cast(str, raw_get(page, "name")) for page in pages if raw_get(page, "name") is not None
        ]

    def __repr__(self) -> str:
        """Return a developer representation summarizing the action and its inputs."""
        details = [f"id={self.id!r}", f"name={self.name!r}"]
        if self.disabled:
            details.append("disabled=True")
        details.append(f"entity_fields={len(self.entity_field_variables)}")
        details.append(f"process_variables={len(self.process_variables)}")
        if self.required_inputs:
            details.append(f"required_inputs={len(self.required_inputs)}")
        if self.page_prompt_names:
            details.append(f"page_prompts={self.page_prompt_names!r}")
        return f"WorkflowTaskAction({', '.join(details)})"

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the task action."""
        return cast(JsonObject, self.raw_dict())


@dataclass
class WorkflowDefinition(RawBackedHandle):
    """Curated workflow definition wrapper.

    Definitions returned by ``client.workflows.definitions`` are bound to the
    API and can :meth:`start` processes and :meth:`refresh` themselves. A
    definition built directly from a payload (``WorkflowDefinition(raw)``) is a
    read-only view.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links", "resourceStrings", "graphicalModel"})

    _raw: Any
    _workflows_api: WorkflowsAPI | None = field(default=None, repr=False, compare=False)
    _documents: DocumentLookupProtocol | None = field(default=None, repr=False, compare=False)

    @property
    def id(self) -> str | None:
        """The workflow definition's unique identifier."""
        return raw_str(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The definition's machine name used to start processes."""
        return raw_str(self.raw, "name")

    @property
    def label(self) -> str | None:
        """The definition's human-readable display label."""
        return raw_str(self.raw, "label")

    @property
    def description(self) -> str | None:
        """The definition's descriptive text, if configured."""
        return raw_str(self.raw, "description")

    @property
    def entity_name(self) -> str | None:
        """Machine name of the entity type this workflow runs against."""
        return raw_str(self.raw, "entity_name", "entityName")

    @property
    def entity_label(self) -> str | None:
        """Display label of the entity type this workflow runs against."""
        return raw_str(self.raw, "entity_label", "entityLabel")

    @property
    def version(self) -> int | None:
        """The definition's version number."""
        return raw_int(self.raw, "version")

    @property
    def enabled(self) -> bool:
        """Whether the definition is enabled and available to start new processes."""
        return bool(raw_get(self.raw, "enabled", default=False))

    @property
    def created_at(self) -> str | None:
        """ISO-8601 timestamp of when the definition was created."""
        # Timestamp fields arrive as datetime from the generated models, so
        # narrow with raw_get + cast (raw_str would filter a non-str datetime).
        return cast(str | None, raw_get(self.raw, "created_at", "createdAt"))

    @property
    def updated_at(self) -> str | None:
        """ISO-8601 timestamp of the definition's most recent update."""
        return cast(str | None, raw_get(self.raw, "updated_at", "lastUpdatedAt", "last_updated_at"))

    @property
    def solution_name(self) -> str | None:
        """Machine name of the VI solution that owns this workflow definition."""
        return raw_str(self.raw, "solution_name", "solutionName")

    @property
    def solution_label(self) -> str | None:
        """Display label of the VI solution that owns this workflow definition."""
        return raw_str(self.raw, "solution_label", "solutionLabel")

    @property
    def workflow_version(self) -> int | None:
        """Version of the workflow model; bumps whenever the model itself changes."""
        return raw_int(self.raw, "workflow_version", "workflowVersion")

    @property
    def entity_id(self) -> int | None:
        """Numeric identifier of the entity type this workflow runs against."""
        return raw_int(self.raw, "entity_id", "entityId")

    @property
    def use_for_auto_start(self) -> bool:
        """Whether the definition is eligible for automatic starts."""
        return bool(raw_get(self.raw, "use_for_auto_start", "useForAutoStart", default=False))

    @property
    def start_on_new_entity_instance(self) -> bool:
        """Whether a process starts automatically when a new entity document is created."""
        return bool(
            raw_get(
                self.raw,
                "start_on_new_entity_instance",
                "startOnNewEntityInstance",
                default=False,
            )
        )

    @property
    def created_by(self) -> str | None:
        """User id who created the definition."""
        return raw_str(self.raw, "created_by", "createdBy")

    @property
    def updated_by(self) -> str | None:
        """User id who most recently updated the definition."""
        return raw_str(self.raw, "last_updated_by", "lastUpdatedBy", "updated_by", "updatedBy")

    @property
    def xml_model(self) -> str | None:
        """The BPMN XML model; only present when fetched with ``include_xml_model=True``."""
        return raw_str(self.raw, "xml_model", "xmlModel")

    @property
    def entity_defined_variable_names(self) -> builtins.list[str]:
        """Names of the process variables the target entity type contributes."""
        names = raw_get(
            self.raw,
            "entity_defined_process_variables",
            "entityDefinedProcessVariables",
            default=[],
        )
        if not isinstance(names, list):
            return []
        return [name for name in names if isinstance(name, str)]

    @property
    def variables(self) -> builtins.list[WorkflowVariable]:
        """User-defined process variables declared by this workflow definition."""
        raw_variables = raw_get(
            self.raw,
            "user_defined_process_variables",
            "userDefinedProcessVariables",
            default=[],
        )
        if not isinstance(raw_variables, list):
            return []
        return [WorkflowVariable(item) for item in raw_variables]

    def __repr__(self) -> str:
        """Return a developer representation summarizing the definition's identity."""
        return (
            "WorkflowDefinition("
            f"id={self.id!r}, name={self.name!r}, label={self.label!r}, "
            f"entity_name={self.entity_name!r}, enabled={self.enabled!r})"
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the workflow definition.

        The XML model is deliberately left out; read it from :attr:`xml_model`
        or :meth:`raw_dict` when the definition was fetched with it.
        """
        return {
            "id": self.id,
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "entity_name": self.entity_name,
            "entity_label": self.entity_label,
            "entity_id": self.entity_id,
            "version": self.version,
            "workflow_version": self.workflow_version,
            "enabled": self.enabled,
            "use_for_auto_start": self.use_for_auto_start,
            "start_on_new_entity_instance": self.start_on_new_entity_instance,
            "created_at": self.created_at,
            "created_by": self.created_by,
            "updated_at": self.updated_at,
            "updated_by": self.updated_by,
            "solution_name": self.solution_name,
            "solution_label": self.solution_label,
            "entity_defined_variable_names": list(self.entity_defined_variable_names),
            "variables": [item.to_dict() for item in self.variables],
        }

    def _require_binding(self) -> tuple[WorkflowsAPI, str]:
        if self._workflows_api is None:
            raise WorkflowOperationError(
                "WorkflowDefinition is not bound to a client; fetch it through "
                "client.workflows.definitions to start processes or refresh it"
            )
        if self.id is None:
            raise WorkflowOperationError("WorkflowDefinition has no id")
        return self._workflows_api, self.id

    def start(
        self,
        *,
        document_ref: Document | WorkflowDocumentRef | tuple[str, str] | None = None,
        document_id: str | None = None,
        variables: Mapping[str, Any] | WorkflowInstanceContextRepVariables | None = None,
        body: Any | None = None,
    ) -> WorkflowInstance:
        """Start a workflow process from this definition by id.

        Args:
            document_ref: Bound document, ``WorkflowDocumentRef``, or
                ``(entity_type_name, document_id)`` tuple for the workflow
                target.
            document_id: Workflow target id; the entity type comes from this
                definition.
            variables: Optional workflow instance variables for the started
                process.
            body: Advanced escape hatch for raw workflow context payloads.

        Returns:
            The created workflow instance wrapper.

        Raises:
            WorkflowOperationError: When the definition is unbound or has no
                id; when ``body`` is combined with the structured arguments;
                when both ``document_ref`` and ``document_id`` are given; when
                the target's entity type does not match this definition; when
                ``document_id`` is used but the definition declares no entity
                type; or when no target is provided at all.
            WorkflowNotFoundError: When the definition no longer exists.
            WorkflowStateError: When the service rejects the start because of
                the target's current state.
        """
        api, definition_id = self._require_binding()
        _reject_body_with_structured_start(body, document_ref, document_id, variables)
        if body is None:
            body = _build_start_context(
                self,
                document_ref=document_ref,
                document_id=document_id,
                variables=variables,
            )
        return _start_process(
            api,
            workflow_id=definition_id,
            workflow_name=None,
            body=body,
            documents=self._documents,
        )

    async def start_async(
        self,
        *,
        document_ref: Document | WorkflowDocumentRef | tuple[str, str] | None = None,
        document_id: str | None = None,
        variables: Mapping[str, Any] | WorkflowInstanceContextRepVariables | None = None,
        body: Any | None = None,
    ) -> WorkflowInstance:
        """Asynchronously start a workflow process from this definition by id.

        Args:
            document_ref: Bound document, ``WorkflowDocumentRef``, or
                ``(entity_type_name, document_id)`` tuple for the workflow
                target.
            document_id: Workflow target id; the entity type comes from this
                definition.
            variables: Optional workflow instance variables for the started
                process.
            body: Advanced escape hatch for raw workflow context payloads.

        Returns:
            The created workflow instance wrapper.

        Raises:
            WorkflowOperationError: When the definition is unbound or has no
                id; when ``body`` is combined with the structured arguments;
                when both ``document_ref`` and ``document_id`` are given; when
                the target's entity type does not match this definition; when
                ``document_id`` is used but the definition declares no entity
                type; or when no target is provided at all.
            WorkflowNotFoundError: When the definition no longer exists.
            WorkflowStateError: When the service rejects the start because of
                the target's current state.
        """
        api, definition_id = self._require_binding()
        _reject_body_with_structured_start(body, document_ref, document_id, variables)
        if body is None:
            body = _build_start_context(
                self,
                document_ref=document_ref,
                document_id=document_id,
                variables=variables,
            )
        return await _start_process_async(
            api,
            workflow_id=definition_id,
            workflow_name=None,
            body=body,
            documents=self._documents,
        )

    def refresh(self) -> WorkflowDefinition:
        """Reload the definition from the workflow service.

        The XML model is requested again when the current snapshot carries one.

        Returns:
            This definition, updated in place.

        Raises:
            WorkflowOperationError: When the definition is unbound or has no id.
            WorkflowNotFoundError: When the definition no longer exists.
        """
        api, definition_id = self._require_binding()
        refreshed = ensure_workflows_success(
            api.get_workflow(
                workflow_id=definition_id,
                include_xml_model=self.xml_model is not None,
            ),
            missing_is_none=True,
        )
        if refreshed is None:
            raise WorkflowNotFoundError(f"Workflow definition {definition_id} was not found")
        self._raw = refreshed
        return self

    async def refresh_async(self) -> WorkflowDefinition:
        """Asynchronously reload the definition from the workflow service.

        The XML model is requested again when the current snapshot carries one.

        Returns:
            This definition, updated in place.

        Raises:
            WorkflowOperationError: When the definition is unbound or has no id.
            WorkflowNotFoundError: When the definition no longer exists.
        """
        api, definition_id = self._require_binding()
        refreshed = ensure_workflows_success(
            await api.get_workflow_async(
                workflow_id=definition_id,
                include_xml_model=self.xml_model is not None,
            ),
            missing_is_none=True,
        )
        if refreshed is None:
            raise WorkflowNotFoundError(f"Workflow definition {definition_id} was not found")
        self._raw = refreshed
        return self


class WorkflowDefinitionsService:
    """Workflow definition catalog: listing, lookup, revisions, update and delete.

    Mounted as ``client.workflows.definitions`` and, for the configuration
    view, as ``client.admin.workflows``. Both are stateless views over the
    same API. Definitions are authored in the VI designer; this service edits
    and versions existing ones but the API offers no create operation.

    Args:
        workflows_api: Generated Workflows API namespace used for definition
            operations.
        documents: Optional bound document collection handed to started
            instances so their tasks can update documents.
    """

    def __init__(
        self,
        *,
        workflows_api: WorkflowsAPI,
        documents: DocumentLookupProtocol | None = None,
    ) -> None:
        """Bind the service to a generated Workflows API namespace.

        Args:
            workflows_api: Generated Workflows API namespace used for definition
                operations.
            documents: Optional bound document collection handed to started
                instances so their tasks can update documents.
        """
        self._workflows_api = workflows_api
        self._documents = documents

    _documents: DocumentLookupProtocol | None

    def _bind(self, item: object) -> WorkflowDefinition:
        return WorkflowDefinition(
            item,
            _workflows_api=self._workflows_api,
            _documents=self._documents,
        )

    def list(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        filter: str | None = None,
    ) -> builtins.list[WorkflowDefinition]:
        """List workflow definitions available in the tenant.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of definitions to return.
            filter: Optional raw workflow-service filter expression, for
                example ``eq(entityName,'investigation')``.

        Returns:
            Bound workflow definition wrappers.
        """
        return self._list_page(start=start, limit=limit, filter=filter).items

    def _list_page(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        filter: str | None = None,
    ) -> Page[WorkflowDefinition]:
        """Fetch one page of definitions, keeping the server's reported count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of definitions to return.
            filter: Optional raw workflow-service filter expression.

        Returns:
            One page of bound definitions with the server's total.
        """
        # The public list bound straight to a list, so the collection
        # envelope -- and with it the server's own count -- never reached the
        # paginator. A page the server clamped short then ended the walk.
        kwargs: dict[str, Any] = {"start": start, "limit": limit}
        if filter is not None:
            kwargs["filter_"] = filter
        result = ensure_workflows_success(self._workflows_api.get_workflows(**kwargs))
        return bind_page(result, self._bind)

    async def list_async(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        filter: str | None = None,
    ) -> builtins.list[WorkflowDefinition]:
        """Asynchronously list workflow definitions available in the tenant.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of definitions to return.
            filter: Optional raw workflow-service filter expression, for
                example ``eq(entityName,'investigation')``.

        Returns:
            Bound workflow definition wrappers.
        """
        return (await self._list_page_async(start=start, limit=limit, filter=filter)).items

    async def _list_page_async(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        filter: str | None = None,
    ) -> Page[WorkflowDefinition]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of definitions to return.
            filter: Optional raw workflow-service filter expression.

        Returns:
            One page of bound definitions with the server's total.
        """
        kwargs: dict[str, Any] = {"start": start, "limit": limit}
        if filter is not None:
            kwargs["filter_"] = filter
        result = ensure_workflows_success(await self._workflows_api.get_workflows_async(**kwargs))
        return bind_page(result, self._bind)

    def list_all(
        self,
        *,
        batch_size: int = 100,
        filter: str | None = None,
    ) -> builtins.list[WorkflowDefinition]:
        """List all workflow definitions by paging until the service is exhausted.

        Args:
            batch_size: Page size used for each generated API request.
            filter: Optional raw workflow-service filter expression.

        Returns:
            Bound workflow definition wrappers.

        Raises:
            WorkflowOperationError: When ``batch_size`` is not greater than 0.
        """
        if batch_size <= 0:
            raise WorkflowOperationError("batch_size must be greater than 0")

        # Route through the shared progress-capped paginator so a server
        # that ignores `start` cannot spin this loop forever / exhaust memory.
        return list(
            paginate(
                lambda start, limit: self._list_page(start=start, limit=limit, filter=filter),
                page_size=batch_size,
                id_of=lambda record: record.id,
                label="Workflow definition listing",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        filter: str | None = None,
    ) -> builtins.list[WorkflowDefinition]:
        """Asynchronously list all workflow definitions by paging exhaustively.

        Args:
            batch_size: Page size used for each generated API request.
            filter: Optional raw workflow-service filter expression.

        Returns:
            Bound workflow definition wrappers.

        Raises:
            WorkflowOperationError: When ``batch_size`` is not greater than 0.
        """
        if batch_size <= 0:
            raise WorkflowOperationError("batch_size must be greater than 0")

        # Async parity for the progress-capped paginator.
        return [
            record
            async for record in paginate_async(
                lambda start, limit: self._list_page_async(start=start, limit=limit, filter=filter),
                page_size=batch_size,
                id_of=lambda record: record.id,
                label="Workflow definition listing",
            )
        ]

    def get(
        self,
        *,
        definition_id: str,
        include_xml_model: bool = False,
    ) -> WorkflowDefinition | None:
        """Fetch one workflow definition by id.

        Args:
            definition_id: Workflow definition identifier.
            include_xml_model: Whether to include the BPMN XML model in the
                response (exposed as :attr:`WorkflowDefinition.xml_model`).

        Returns:
            The bound definition, or ``None`` when it does not exist.
        """
        result = ensure_workflows_success(
            self._workflows_api.get_workflow(
                workflow_id=definition_id,
                include_xml_model=include_xml_model,
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        return self._bind(result)

    async def get_async(
        self,
        *,
        definition_id: str,
        include_xml_model: bool = False,
    ) -> WorkflowDefinition | None:
        """Asynchronously fetch one workflow definition by id.

        Args:
            definition_id: Workflow definition identifier.
            include_xml_model: Whether to include the BPMN XML model in the
                response (exposed as :attr:`WorkflowDefinition.xml_model`).

        Returns:
            The bound definition, or ``None`` when it does not exist.
        """
        result = ensure_workflows_success(
            await self._workflows_api.get_workflow_async(
                workflow_id=definition_id,
                include_xml_model=include_xml_model,
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        return self._bind(result)

    def get_by_name(self, *, name: str) -> WorkflowDefinition | None:
        """Fetch the current workflow definition with an exact machine name.

        Args:
            name: Workflow definition machine name (``definition.name``).

        Returns:
            The bound definition, or ``None`` when no definition has that name.

        Raises:
            WorkflowOperationError: When ``name`` is empty.
        """
        if not name:
            raise WorkflowOperationError("Workflow definition name must not be empty")
        result = ensure_workflows_success(
            self._workflows_api.get_workflows(filter_=_filter_eq("name", name), limit=20)
        )
        for item in collection_items(result):
            if raw_get(item, "name") == name:
                return self._bind(item)
        return None

    async def get_by_name_async(self, *, name: str) -> WorkflowDefinition | None:
        """Asynchronously fetch the current workflow definition with an exact name.

        Args:
            name: Workflow definition machine name (``definition.name``).

        Returns:
            The bound definition, or ``None`` when no definition has that name.

        Raises:
            WorkflowOperationError: When ``name`` is empty.
        """
        if not name:
            raise WorkflowOperationError("Workflow definition name must not be empty")
        result = ensure_workflows_success(
            await self._workflows_api.get_workflows_async(
                filter_=_filter_eq("name", name),
                limit=20,
            )
        )
        for item in collection_items(result):
            if raw_get(item, "name") == name:
                return self._bind(item)
        return None

    @staticmethod
    def _validate_update_inputs(
        *,
        changes: WorkflowDefinitionUpdate | None,
        body: Any | None,
    ) -> None:
        if (changes is None) == (body is None):
            raise WorkflowOperationError(
                "Provide exactly one of changes=WorkflowDefinitionUpdate(...) or body=..."
            )
        if changes is not None and changes.is_empty():
            raise WorkflowOperationError(
                "WorkflowDefinitionUpdate has no changes; set at least one field"
            )

    @staticmethod
    def _raw_update_body(body: Any) -> WorkflowRep:
        if isinstance(body, WorkflowRep):
            return body
        if isinstance(body, Mapping):
            return WorkflowRep.from_dict(dict(body))
        raise WorkflowOperationError("Workflow definition body must be a WorkflowRep or a dict")

    def update(
        self,
        *,
        definition_id: str,
        changes: WorkflowDefinitionUpdate | None = None,
        if_unmodified_since: datetime | str | int | None = None,
        body: Any | None = None,
    ) -> WorkflowDefinition:
        """Update a workflow definition with a partial patch or a raw body.

        With ``changes`` the current definition is fetched, the patch laid
        over its identity and version-neutral fields, and the result sent with
        ``PUT``. The server creates a new definition version (new ``id``, higher
        ``workflow_version``) whenever ``xml_model``, ``graphical_model`` or
        ``variables`` are given, even when identical; label, description,
        enabled and use-for-auto-start changes keep the version. When
        ``if_unmodified_since`` is omitted it is derived from the fetched
        ``last_updated_at`` so a concurrent edit fails with a conflict instead
        of being overwritten. Only the latest version can be updated.

        Args:
            definition_id: Workflow definition identifier.
            changes: Partial update merged onto the fetched definition.
            if_unmodified_since: Explicit ``If-Unmodified-Since`` precondition,
                normally the ``last_updated_at`` you read; a ``datetime``, an
                ISO-8601 or RFC 2822/HTTP-date string, or an epoch number
                (below ``10**11`` it is seconds, otherwise milliseconds). Sent
                as an HTTP-date (second precision) because the service rejects
                the spec's integer form. Overrides the derived value.
            body: Advanced escape hatch: a full ``WorkflowRep`` or camelCase
                dict sent as is, without fetching the current definition.

        Returns:
            The bound definition returned by the service.

        Raises:
            WorkflowOperationError: When both or neither of ``changes`` and
                ``body`` are given, when ``if_unmodified_since`` cannot be read
                as a timestamp, when ``changes`` is empty, when ``body`` is
                not a ``WorkflowRep`` or dict, or when the service answers 428
                because no precondition was sent with ``body``.
            WorkflowNotFoundError: When the definition does not exist.
            WorkflowStateError: When the precondition failed (HTTP 412) because
                the definition changed since it was read.
        """
        self._validate_update_inputs(changes=changes, body=body)
        precondition = _http_date(if_unmodified_since)
        if changes is not None:
            current = ensure_workflows_success(
                self._workflows_api.get_workflow(workflow_id=definition_id),
                missing_is_none=True,
            )
            if current is None:
                raise WorkflowNotFoundError(f"Workflow definition {definition_id} was not found")
            payload = _apply_definition_update(current, changes)
            if precondition is None:
                # Without If-Unmodified-Since the PUT is last-writer-wins
                # and silently overwrites an edit made between our GET and PUT.
                # Derive the precondition from the snapshot we merged onto so a
                # concurrent change fails with 412 instead.
                precondition = _http_date(raw_get(current, "last_updated_at", "lastUpdatedAt"))
        else:
            payload = self._raw_update_body(body)
        # The PUT ran with missing_is_none=True, so a 404 became None
        # and a hand-built WorkflowNotFoundError with status_code None, no
        # details and no server message replaced the typed one every other
        # write raises.
        updated = ensure_workflows_success(
            self._workflows_api.update_workflow(
                workflow_id=definition_id,
                body=payload,
                # The generated binding types the header as int and str()s it;
                # the HTTP-date string passes through untouched.
                if_unmodified_since=cast(Any, precondition) if precondition is not None else UNSET,
            )
        )
        if updated is None:
            raise WorkflowOperationError(
                f"Workflow definition {definition_id} update returned no body"
            )
        return self._bind(updated)

    async def update_async(
        self,
        *,
        definition_id: str,
        changes: WorkflowDefinitionUpdate | None = None,
        if_unmodified_since: datetime | str | int | None = None,
        body: Any | None = None,
    ) -> WorkflowDefinition:
        """Asynchronously update a workflow definition with a patch or a raw body.

        See :meth:`update` for the versioning and precondition semantics.

        Args:
            definition_id: Workflow definition identifier.
            changes: Partial update merged onto the fetched definition.
            if_unmodified_since: Explicit ``If-Unmodified-Since`` precondition,
                normally the ``last_updated_at`` you read; a ``datetime``, an
                ISO-8601 or RFC 2822/HTTP-date string, or an epoch number
                (below ``10**11`` it is seconds, otherwise milliseconds). Sent
                as an HTTP-date (second precision) because the service rejects
                the spec's integer form. Overrides the derived value.
            body: Advanced escape hatch: a full ``WorkflowRep`` or camelCase
                dict sent as is, without fetching the current definition.

        Returns:
            The bound definition returned by the service.

        Raises:
            WorkflowOperationError: When both or neither of ``changes`` and
                ``body`` are given, when ``if_unmodified_since`` cannot be read
                as a timestamp, when ``changes`` is empty, when ``body`` is
                not a ``WorkflowRep`` or dict, or when the service answers 428
                because no precondition was sent with ``body``.
            WorkflowNotFoundError: When the definition does not exist.
            WorkflowStateError: When the precondition failed (HTTP 412) because
                the definition changed since it was read.
        """
        self._validate_update_inputs(changes=changes, body=body)
        precondition = _http_date(if_unmodified_since)
        if changes is not None:
            current = ensure_workflows_success(
                await self._workflows_api.get_workflow_async(workflow_id=definition_id),
                missing_is_none=True,
            )
            if current is None:
                raise WorkflowNotFoundError(f"Workflow definition {definition_id} was not found")
            payload = _apply_definition_update(current, changes)
            if precondition is None:
                # Async parity for the derived precondition.
                precondition = _http_date(raw_get(current, "last_updated_at", "lastUpdatedAt"))
        else:
            payload = self._raw_update_body(body)
        # See update().
        updated = ensure_workflows_success(
            await self._workflows_api.update_workflow_async(
                workflow_id=definition_id,
                body=payload,
                # The generated binding types the header as int and str()s it;
                # the HTTP-date string passes through untouched.
                if_unmodified_since=cast(Any, precondition) if precondition is not None else UNSET,
            )
        )
        if updated is None:
            raise WorkflowOperationError(
                f"Workflow definition {definition_id} update returned no body"
            )
        return self._bind(updated)

    def delete(self, *, definition_id: str) -> None:
        """Delete a workflow definition by id.

        Args:
            definition_id: Workflow definition identifier.

        Raises:
            WorkflowNotFoundError: When the definition does not exist.
            WorkflowStateError: When the service refuses because processes
                still depend on the definition.
            WorkflowOperationError: When the service rejects the delete for any
                other reason.
        """
        ensure_workflows_success(self._workflows_api.delete_workflow(workflow_id=definition_id))

    async def delete_async(self, *, definition_id: str) -> None:
        """Asynchronously delete a workflow definition by id.

        Args:
            definition_id: Workflow definition identifier.

        Raises:
            WorkflowNotFoundError: When the definition does not exist.
            WorkflowStateError: When the service refuses because processes
                still depend on the definition.
            WorkflowOperationError: When the service rejects the delete for any
                other reason.
        """
        ensure_workflows_success(
            await self._workflows_api.delete_workflow_async(workflow_id=definition_id)
        )

    def revisions(
        self,
        *,
        name: str | None = None,
        start: int = 0,
        limit: int = 20,
        sort_by: str = "workflowVersion:descending",
        filter: str | None = None,
    ) -> builtins.list[WorkflowDefinition]:
        """List stored revisions of workflow definitions.

        Revisions are keyed by ``name`` rather than by definition id: every
        revision of one workflow shares the name and carries its own id, so an
        id would select a single revision rather than the family.

        Args:
            name: Restrict to revisions of the workflow with this machine name.
            start: Zero-based page offset.
            limit: Maximum number of revisions to return.
            sort_by: Server sort expression.
            filter: Optional raw filter expression combined with ``name``
                through ``and(...)``.

        Returns:
            Bound workflow definition wrappers, one per revision.
        """
        return self._revisions_page(
            name=name, start=start, limit=limit, sort_by=sort_by, filter=filter
        ).items

    def _revisions_page(
        self,
        *,
        name: str | None = None,
        start: int = 0,
        limit: int = 20,
        sort_by: str = "workflowVersion:descending",
        filter: str | None = None,
    ) -> Page[WorkflowDefinition]:
        """Fetch one page of revisions, keeping the server's reported count.

        Args:
            name: Restrict to revisions of the workflow with this machine name.
            start: Zero-based page offset.
            limit: Maximum number of revisions to return.
            sort_by: Server sort expression.
            filter: Optional raw filter expression combined with ``name``.

        Returns:
            One page of bound revisions with the server's total.
        """
        # The public revision list bound straight to a list, so the
        # server's own count never reached the paginator and a clamped page
        # ended the walk.
        kwargs: dict[str, Any] = {"start": start, "limit": limit, "sort_by": sort_by}
        combined = _combine_workflow_filters(
            _filter_eq("name", name) if name is not None else None,
            filter,
        )
        if combined is not None:
            kwargs["filter_"] = combined
        result = ensure_workflows_success(self._workflows_api.get_workflow_revisions(**kwargs))
        return bind_page(result, self._bind)

    async def revisions_async(
        self,
        *,
        name: str | None = None,
        start: int = 0,
        limit: int = 20,
        sort_by: str = "workflowVersion:descending",
        filter: str | None = None,
    ) -> builtins.list[WorkflowDefinition]:
        """Asynchronously list stored revisions of workflow definitions.

        See :meth:`revisions` for why revisions are keyed by ``name``.

        Args:
            name: Restrict to revisions of the workflow with this machine name.
            start: Zero-based page offset.
            limit: Maximum number of revisions to return.
            sort_by: Server sort expression.
            filter: Optional raw filter expression combined with ``name``
                through ``and(...)``.

        Returns:
            Bound workflow definition wrappers, one per revision.
        """
        return (
            await self._revisions_page_async(
                name=name, start=start, limit=limit, sort_by=sort_by, filter=filter
            )
        ).items

    async def _revisions_page_async(
        self,
        *,
        name: str | None = None,
        start: int = 0,
        limit: int = 20,
        sort_by: str = "workflowVersion:descending",
        filter: str | None = None,
    ) -> Page[WorkflowDefinition]:
        """Async variant of :meth:`_revisions_page`.

        Args:
            name: Restrict to revisions of the workflow with this machine name.
            start: Zero-based page offset.
            limit: Maximum number of revisions to return.
            sort_by: Server sort expression.
            filter: Optional raw filter expression combined with ``name``.

        Returns:
            One page of bound revisions with the server's total.
        """
        kwargs: dict[str, Any] = {"start": start, "limit": limit, "sort_by": sort_by}
        combined = _combine_workflow_filters(
            _filter_eq("name", name) if name is not None else None,
            filter,
        )
        if combined is not None:
            kwargs["filter_"] = combined
        result = ensure_workflows_success(
            await self._workflows_api.get_workflow_revisions_async(**kwargs)
        )
        return bind_page(result, self._bind)

    def revisions_all(
        self,
        *,
        name: str | None = None,
        batch_size: int = 100,
        sort_by: str = "workflowVersion:descending",
        filter: str | None = None,
    ) -> builtins.list[WorkflowDefinition]:
        """List every stored revision by paging until the service is exhausted.

        Args:
            name: Restrict to revisions of the workflow with this machine name.
            batch_size: Page size used for each generated API request.
            sort_by: Server sort expression.
            filter: Optional raw filter expression combined with ``name``.

        Returns:
            Bound workflow definition wrappers, one per revision.

        Raises:
            WorkflowOperationError: When ``batch_size`` is not greater than 0.
        """
        if batch_size <= 0:
            raise WorkflowOperationError("batch_size must be greater than 0")

        # Progress-capped paginator; revisions share a name, so page
        # identity is the revision id.
        return list(
            paginate(
                lambda start, limit: self._revisions_page(
                    name=name,
                    start=start,
                    limit=limit,
                    sort_by=sort_by,
                    filter=filter,
                ),
                page_size=batch_size,
                id_of=lambda record: record.id,
                label="Workflow revision listing",
            )
        )

    async def revisions_all_async(
        self,
        *,
        name: str | None = None,
        batch_size: int = 100,
        sort_by: str = "workflowVersion:descending",
        filter: str | None = None,
    ) -> builtins.list[WorkflowDefinition]:
        """Asynchronously list every stored revision, paging exhaustively.

        Args:
            name: Restrict to revisions of the workflow with this machine name.
            batch_size: Page size used for each generated API request.
            sort_by: Server sort expression.
            filter: Optional raw filter expression combined with ``name``.

        Returns:
            Bound workflow definition wrappers, one per revision.

        Raises:
            WorkflowOperationError: When ``batch_size`` is not greater than 0.
        """
        if batch_size <= 0:
            raise WorkflowOperationError("batch_size must be greater than 0")

        # Async parity for the progress-capped paginator.
        return [
            record
            async for record in paginate_async(
                lambda start, limit: self._revisions_page_async(
                    name=name,
                    start=start,
                    limit=limit,
                    sort_by=sort_by,
                    filter=filter,
                ),
                page_size=batch_size,
                id_of=lambda record: record.id,
                label="Workflow revision listing",
            )
        ]

    def revision(
        self,
        *,
        revision_id: str,
        include_xml_model: bool = False,
    ) -> WorkflowDefinition | None:
        """Fetch one stored workflow revision by its id.

        Args:
            revision_id: Identifier of the revision (each revision has its own
                definition id; see :meth:`revisions`).
            include_xml_model: Whether to include the BPMN XML model.

        Returns:
            The bound revision, or ``None`` when it does not exist.
        """
        result = ensure_workflows_success(
            self._workflows_api.get_workflow_revision(
                workflow_id=revision_id,
                include_xml_model=include_xml_model,
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        return self._bind(result)

    async def revision_async(
        self,
        *,
        revision_id: str,
        include_xml_model: bool = False,
    ) -> WorkflowDefinition | None:
        """Asynchronously fetch one stored workflow revision by its id.

        Args:
            revision_id: Identifier of the revision (each revision has its own
                definition id; see :meth:`revisions`).
            include_xml_model: Whether to include the BPMN XML model.

        Returns:
            The bound revision, or ``None`` when it does not exist.
        """
        result = ensure_workflows_success(
            await self._workflows_api.get_workflow_revision_async(
                workflow_id=revision_id,
                include_xml_model=include_xml_model,
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        return self._bind(result)


def _normalize_workflow_contexts(body: Any) -> list[WorkflowInstanceContextRep]:
    if isinstance(body, list):
        normalized: list[WorkflowInstanceContextRep] = []
        for item in body:
            if isinstance(item, WorkflowInstanceContextRep):
                normalized.append(item)
                continue
            if isinstance(item, dict):
                normalized.append(_workflow_context_from_mapping(item))
                continue
            raise WorkflowOperationError(
                "Workflow process body items must be WorkflowInstanceContextRep or dict"
            )
        return normalized
    if isinstance(body, WorkflowInstanceContextRep):
        return [body]
    if isinstance(body, dict):
        return [_workflow_context_from_mapping(body)]
    raise WorkflowOperationError(
        "Workflow process body must be a dict, WorkflowInstanceContextRep, or list of those"
    )


def _normalize_workflow_variables(
    variables: Mapping[str, Any] | WorkflowInstanceContextRepVariables | None,
) -> WorkflowInstanceContextRepVariables | Any:
    if variables is None:
        return UNSET
    if isinstance(variables, WorkflowInstanceContextRepVariables):
        return variables
    return WorkflowInstanceContextRepVariables.from_dict(dict(variables))


def _normalize_workflow_document_ref(
    value: Document | WorkflowDocumentRef | tuple[str, str],
) -> WorkflowDocumentRef:
    if isinstance(value, WorkflowDocumentRef):
        return value
    if isinstance(value, DocumentHandleProtocol):
        return WorkflowDocumentRef.from_document(value)
    if (
        isinstance(value, tuple)
        and len(value) == 2
        and isinstance(value[0], str)
        and isinstance(value[1], str)
    ):
        return WorkflowDocumentRef(entity_type_name=value[0], document_id=value[1])
    raise WorkflowOperationError(
        "document_ref must be a Document, WorkflowDocumentRef, or (entity_type_name, document_id)"
    )


def _workflow_context_from_mapping(body: dict[str, Any]) -> WorkflowInstanceContextRep:
    payload = dict(body)
    variables_raw = payload.pop("variables", None)
    entity_instance_id = payload.pop(
        "entityInstanceId",
        payload.pop(
            "entity_instance_id",
            payload.pop("documentId", payload.pop("document_id", UNSET)),
        ),
    )
    entity_name = payload.pop("entityName", payload.pop("entity_name", UNSET))
    entity_name = payload.pop("entityTypeName", payload.pop("entity_type_name", entity_name))
    variables: WorkflowInstanceContextRepVariables | Unset = UNSET
    if isinstance(variables_raw, WorkflowInstanceContextRepVariables):
        variables = variables_raw
    elif isinstance(variables_raw, dict):
        variables = WorkflowInstanceContextRepVariables.from_dict(variables_raw)
    context = WorkflowInstanceContextRep(
        entity_instance_id=entity_instance_id,
        variables=variables,
    )
    if entity_name is not UNSET:
        context.additional_properties["entityTypeName"] = entity_name
    context.additional_properties.update(payload)
    return context


def _unwrap_workflow_process(created: Any) -> Any:
    items = getattr(created, "items", UNSET)
    if items is not UNSET and isinstance(items, list):
        if not items:
            raise WorkflowOperationError("Workflow start returned no process instances")
        return items[0]
    return created


@dataclass
class WorkflowHistoryEntry(RawBackedHandle):
    """Normalized view of one workflow history record."""

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links"})

    _raw: Any

    @property
    def id(self) -> str | None:
        """The history record's unique identifier."""
        return raw_str(self.raw, "id")

    @property
    def process_instance_id(self) -> str | None:
        """Identifier of the workflow process instance this record belongs to."""
        return raw_str(self.raw, "processInstanceId", "process_instance_id")

    @property
    def task_name(self) -> str | None:
        """Name of the task that was acted on in this history record."""
        return raw_str(self.raw, "name", "taskName", "task_name")

    @property
    def action(self) -> str | None:
        """Name of the action taken (e.g. ``"Approve"``) that produced this record."""
        return raw_str(self.raw, "action")

    @property
    def started_at(self) -> str | None:
        """ISO-8601 timestamp of when the task became active."""
        return cast(str | None, raw_get(self.raw, "startedAt", "started_at"))

    @property
    def completed_at(self) -> str | None:
        """ISO-8601 timestamp of when the task was completed."""
        return cast(str | None, raw_get(self.raw, "completedAt", "completed_at"))

    @property
    def assignee(self) -> str | None:
        """User id who was assigned the task at the time it was acted on."""
        return raw_str(self.raw, "assignee")

    @property
    def entity_instance_id(self) -> str | None:
        """Identifier of the target entity document this process runs against."""
        return raw_str(self.raw, "entityInstanceId", "entity_instance_id")

    @property
    def workflow_name(self) -> str | None:
        """Name of the workflow definition this history record belongs to."""
        return raw_str(self.raw, "workflowName", "workflow_name")

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the history entry."""
        return {
            "id": self.id,
            "process_instance_id": self.process_instance_id,
            "task_name": self.task_name,
            "action": self.action,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "assignee": self.assignee,
            "entity_instance_id": self.entity_instance_id,
            "workflow_name": self.workflow_name,
        }


class WorkflowTask(RawBackedHandle):
    """Bound workflow task with convenience methods for common task actions.

    Args:
        workflows_api: Generated Workflows API namespace used for task actions.
        raw: Generated workflow-task payload.
        documents: Optional bound document collection used for document updates.
        current_username: Optional username used when auto-resolving task claims.
    """

    def __init__(
        self,
        *,
        workflows_api: WorkflowsAPI,
        raw: WorkflowTaskRep,
        documents: DocumentLookupProtocol | None = None,
        current_username: str | None = None,
    ) -> None:
        """Bind a workflow task snapshot to the API and optional collaborators.

        Args:
            workflows_api: Generated Workflows API namespace used for task actions.
            raw: Generated workflow-task payload.
            documents: Optional bound document collection used for document
                updates during task completion.
            current_username: Optional username used when auto-resolving task
                claims.
        """
        object.__setattr__(self, "_workflows_api", workflows_api)
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_documents", documents)
        object.__setattr__(self, "_current_username", current_username)

    _workflows_api: WorkflowsAPI
    _raw: WorkflowTaskRep
    _documents: DocumentLookupProtocol | None
    _current_username: str | None

    def __repr__(self) -> str:
        """Return a developer representation with the task id, name, and assignee."""
        return f"WorkflowTask(id={self.id!r}, name={self.name!r}, assignee={self.assignee!r})"

    def __setattr__(self, name: str, value: Any) -> None:
        """Reject public attribute assignment to keep task mutation explicit.

        Private (underscore-prefixed) attributes are set normally; any public
        assignment raises ``AttributeError`` to steer callers toward the
        explicit ``assign``/``claim``/``release`` methods instead of silent
        autosave.
        """
        if name.startswith("_"):
            object.__setattr__(self, name, value)
            return
        raise AttributeError(
            f"{name!r} is not autosavable on WorkflowTask. "
            "Call task.assign(...) / task.claim(...) / task.release() explicitly."
        )

    @property
    def id(self) -> str | None:
        """The task's unique identifier."""
        return raw_str(self.raw, "id")

    @property
    def name(self) -> str | None:
        """The task's display name within the workflow process."""
        return raw_str(self.raw, "name")

    @property
    def assignee(self) -> str | None:
        """User id the task is currently claimed by, or ``None`` when unassigned."""
        return raw_str(self.raw, "assignee")

    @property
    def description(self) -> str | None:
        """The task's descriptive text, if configured."""
        return raw_str(self.raw, "description")

    @property
    def process_instance_id(self) -> str | None:
        """Identifier of the workflow process instance that owns this task."""
        return raw_str(self.raw, "processInstanceId", "process_instance_id")

    @property
    def workflow_instance_id(self) -> str | None:
        """Alias for :attr:`process_instance_id` in workflow-instance terms."""
        return self.process_instance_id

    @property
    def entity_instance_id(self) -> str | None:
        """Identifier of the target entity document the task acts on."""
        return raw_str(self.raw, "entityInstanceId", "entity_instance_id")

    @property
    def entity_name(self) -> str | None:
        """Machine name of the entity type the task's target document belongs to."""
        return raw_str(self.raw, "entityName", "entity_name")

    @property
    def workflow_name(self) -> str | None:
        """Name of the workflow definition this task belongs to."""
        return raw_str(self.raw, "workflowName", "workflow_name")

    @property
    def actions(self) -> list[WorkflowTaskAction]:
        """The actions available to complete this task (e.g. approve, reject)."""
        raw_actions = raw_get(self.raw, "actions", default=[])
        if not isinstance(raw_actions, list):
            return []
        return [WorkflowTaskAction(_raw=item) for item in raw_actions]

    def action(self, name: str) -> WorkflowTaskAction:
        """Look up one workflow task action by its display name.

        Args:
            name: Action name (e.g. ``"Approve"``, ``"Reject"``).

        Returns:
            The matching ``WorkflowTaskAction``.

        Raises:
            WorkflowOperationError: When no action with this name exists.
        """
        for action in self.actions:
            if action.name == name:
                return action
        available = [a.name for a in self.actions]
        raise WorkflowOperationError(
            f"No action named {name!r} on this task; available: {available}"
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the task."""
        return {
            "id": self.id,
            "name": self.name,
            "assignee": self.assignee,
            "description": self.description,
            "process_instance_id": self.process_instance_id,
            "entity_instance_id": self.entity_instance_id,
            "workflow_name": self.workflow_name,
            "actions": [action.to_dict() for action in self.actions],
        }

    def refresh(self) -> WorkflowTask:
        """Reload the task from the workflow service.

        Raises:
            WorkflowOperationError: When the task has no id.
            WorkflowNotFoundError: When the task no longer exists on the server.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowTask has no id")
        refreshed = ensure_workflows_success(
            self._workflows_api.get_workflow_task(task_id=self.id),
            missing_is_none=True,
        )
        if refreshed is None:
            # A definition refresh raised WorkflowNotFoundError for a
            # missing resource while task and instance refreshes raised the
            # plain base class, so a NotFoundError catch missed two of the three.
            raise WorkflowNotFoundError(f"Workflow task {self.id} was not found")
        object.__setattr__(self, "_raw", cast(WorkflowTaskRep, refreshed))
        return self

    async def refresh_async(self) -> WorkflowTask:
        """Asynchronously reload the task from the workflow service.

        Raises:
            WorkflowOperationError: When the task has no id.
            WorkflowNotFoundError: When the task no longer exists on the server.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowTask has no id")
        refreshed = ensure_workflows_success(
            await self._workflows_api.get_workflow_task_async(task_id=self.id),
            missing_is_none=True,
        )
        if refreshed is None:
            # See refresh().
            raise WorkflowNotFoundError(f"Workflow task {self.id} was not found")
        object.__setattr__(self, "_raw", cast(WorkflowTaskRep, refreshed))
        return self

    def _local_claim_assignee(self, assignee: str | None) -> str | None:
        """Resolve the assignee from what is already in hand, or ``None``.

        Args:
            assignee: Explicit assignee supplied by the caller.

        Returns:
            The assignee to claim for, or ``None`` when the task has to be
            re-read to find one.

        Raises:
            WorkflowOperationError: When the task has no id.
        """
        if assignee:
            return assignee
        if self.assignee:
            return self.assignee
        if self._current_username:
            return self._current_username
        if self.id is None:
            raise WorkflowOperationError("WorkflowTask has no id")
        return None

    def _assignee_from_refetch(self, current: object | None) -> str:
        """Pull the assignee out of a re-read task, or explain why there is none.

        Args:
            current: The re-read task payload, or ``None`` when it is gone.

        Returns:
            The task's current assignee.

        Raises:
            WorkflowOperationError: When the task no longer exists, or carries
                no assignee to claim for.
        """
        if current is None:
            raise WorkflowOperationError(f"Workflow task {self.id} was not found")
        object.__setattr__(self, "_raw", cast(WorkflowTaskRep, current))
        current_assignee = raw_str(current, "assignee")
        if current_assignee:
            return current_assignee
        raise WorkflowOperationError(
            "Workflow claim requires an assignee. Pass claim(assignee=...) or configure "
            "SASVI_USERNAME when using username/password authentication."
        )

    def _resolve_claim_assignee(self, assignee: str | None) -> str:
        local = self._local_claim_assignee(assignee)
        if local is not None:
            return local
        # _local_claim_assignee raises when self.id is None, so it is a str here.
        task_id = cast(str, self.id)
        return self._assignee_from_refetch(
            ensure_workflows_success(
                self._workflows_api.get_workflow_task(task_id=task_id),
                missing_is_none=True,
            )
        )

    async def _resolve_claim_assignee_async(self, assignee: str | None) -> str:
        """Resolve the assignee for a claim without leaving the event loop.

        ``claim_async`` called the sync resolver, and evaluated it
        *before* its first await, so a task with no local assignee ran a
        blocking ``get_workflow_task`` on the event-loop thread. The document
        path had the same defect.

        Args:
            assignee: Explicit assignee supplied by the caller.

        Returns:
            The assignee to claim for.

        Raises:
            WorkflowOperationError: When the task has no id, no longer exists,
                or carries no assignee to claim for.
        """
        local = self._local_claim_assignee(assignee)
        if local is not None:
            return local
        task_id = cast(str, self.id)
        return self._assignee_from_refetch(
            ensure_workflows_success(
                await self._workflows_api.get_workflow_task_async(task_id=task_id),
                missing_is_none=True,
            )
        )

    def _claim_with_assignee(self, assignee: str) -> WorkflowTask:
        if self.id is None:
            raise WorkflowOperationError("WorkflowTask has no id")
        ensure_workflows_success(
            self._workflows_api.update_claim_workflow_task(
                task_id=self.id,
                body=WorkflowTaskRep(assignee=assignee),
            )
        )
        return self.refresh()

    async def _claim_with_assignee_async(self, assignee: str) -> WorkflowTask:
        if self.id is None:
            raise WorkflowOperationError("WorkflowTask has no id")
        ensure_workflows_success(
            await self._workflows_api.update_claim_workflow_task_async(
                task_id=self.id,
                body=WorkflowTaskRep(assignee=assignee),
            )
        )
        return await self.refresh_async()

    def claim(self, *, assignee: str | None = None) -> WorkflowTask:
        """Claim the task and refresh the snapshot.

        Args:
            assignee: Optional explicit user id to claim the task for. When
                omitted, the SDK falls back to the task assignee or configured
                username when available.

        Raises:
            WorkflowOperationError: When the task has no id, or when no assignee
                can be resolved (no argument, task assignee, or configured
                username).
        """
        return self._claim_with_assignee(self._resolve_claim_assignee(assignee))

    async def claim_async(self, *, assignee: str | None = None) -> WorkflowTask:
        """Asynchronously claim the task and refresh the snapshot.

        Args:
            assignee: Optional explicit user id to claim the task for. When
                omitted, the SDK falls back to the task assignee or configured
                username when available.

        Raises:
            WorkflowOperationError: When the task has no id, or when no assignee
                can be resolved (no argument, task assignee, or configured
                username).
        """
        return await self._claim_with_assignee_async(
            await self._resolve_claim_assignee_async(assignee)
        )

    def assign(self, assignee: str) -> WorkflowTask:
        """Assign the task to a specific user id.

        Args:
            assignee: Target user identifier expected by the workflow service.

        Returns:
            The updated bound task.

        Raises:
            WorkflowOperationError: When the task has no id.
        """
        return self._claim_with_assignee(assignee)

    async def assign_async(self, assignee: str) -> WorkflowTask:
        """Asynchronously assign the task to a specific user id.

        Args:
            assignee: Target user identifier expected by the workflow service.

        Returns:
            The updated bound task.

        Raises:
            WorkflowOperationError: When the task has no id.
        """
        return await self._claim_with_assignee_async(assignee)

    def release(self, *, administrator: bool = False) -> WorkflowTask:
        """Release the task claim and refresh the snapshot.

        Args:
            administrator: When ``True``, use the administrator release endpoint
                that can release another user's claim.

        Raises:
            WorkflowOperationError: When the task has no id.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowTask has no id")
        if administrator:
            ensure_workflows_success(
                self._workflows_api.update_claim_released_by_administrator_workflow_task(
                    task_id=self.id,
                )
            )
        else:
            ensure_workflows_success(
                self._workflows_api.update_claim_released_workflow_task(task_id=self.id)
            )
        return self.refresh()

    async def release_async(self, *, administrator: bool = False) -> WorkflowTask:
        """Asynchronously release the task claim and refresh the snapshot.

        Args:
            administrator: When ``True``, use the administrator release endpoint
                that can release another user's claim.

        Raises:
            WorkflowOperationError: When the task has no id.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowTask has no id")
        if administrator:
            api = self._workflows_api
            ensure_workflows_success(
                await api.update_claim_released_by_administrator_workflow_task_async(
                    task_id=self.id,
                )
            )
        else:
            ensure_workflows_success(
                await self._workflows_api.update_claim_released_workflow_task_async(task_id=self.id)
            )
        return await self.refresh_async()

    def _resolve_action(
        self, action: WorkflowTaskAction | ActionRep | Mapping[str, JsonValue] | str
    ) -> object:
        """Turn an action name into the task's own action.

        Args:
            action: The ``action=`` argument of :meth:`complete`.

        Returns:
            The matching ``WorkflowTaskAction`` for a name, otherwise ``action``
            unchanged.

        Raises:
            WorkflowOperationError: When no action on this task has that name.
        """
        # ``action`` was annotated ``object``, so a type checker accepted
        # anything, and the natural ``complete(action="Approve")`` was refused
        # at runtime with "got str". A name resolves here, before any request.
        if isinstance(action, str):
            return self.action(action)
        return action

    def _completion_target_ids(self) -> tuple[DocumentLookupProtocol, str, str]:
        """Return what locates the document a completion writes to.

        Returns:
            The bound document collection, the entity type name and the
            document id.

        Raises:
            WorkflowOperationError: When no document collection is bound, or
                the task lacks its entity name or instance id.
        """
        if self._documents is None:
            raise WorkflowOperationError(
                "Document field updates require WorkflowsService(documents=...) support"
            )
        if self.entity_name is None or self.entity_instance_id is None:
            raise WorkflowOperationError(
                "Workflow task is missing entity_name or entity_instance_id"
            )
        return self._documents, self.entity_name, self.entity_instance_id

    def _found_completion_target(self, target: Document | None) -> Document:
        """Refuse a completion whose target document does not exist.

        Args:
            target: Result of the document lookup.

        Returns:
            The target document.

        Raises:
            WorkflowOperationError: When the lookup found nothing.
        """
        if target is None:
            raise WorkflowOperationError(
                f"Target document {self.entity_name}/{self.entity_instance_id} was not found"
            )
        return target

    def _document_update_error(self, cause: SVIError) -> WorkflowDocumentUpdateError:
        """Build the error for a document update that failed after completion.

        Args:
            cause: The failure raised by the document update.

        Returns:
            The error to raise, carrying the completed task and the target.
        """
        return WorkflowDocumentUpdateError(
            f"Workflow task {self.id} is complete, but updating document "
            f"{self.entity_name}/{self.entity_instance_id} failed: {cause}. "
            "Do not retry complete(); retry the document update.",
            task_id=self.id,
            document_type=self.entity_name,
            document_id=self.entity_instance_id,
            status_code=cause.status_code,
            details=cause.details,
        )

    def complete(
        self,
        *,
        action: WorkflowTaskAction | ActionRep | Mapping[str, JsonValue] | str,
        document_field_values: Mapping[str, Any] | None = None,
        prompt_field_values: Mapping[str, Any] | None = None,
        entity_field_values: Mapping[str, Any] | None = None,
        process_variable_values: Mapping[str, Any] | None = None,
    ) -> WorkflowTask:
        """Complete the task using one of its advertised workflow actions.

        Args:
            action: The action to take: a ``WorkflowTaskAction`` from
                ``task.actions``, the action's display name (looked up with
                :meth:`action`), a generated ``ActionRep``, or a raw mapping.
            document_field_values: Optional updates written to the underlying
                entity document after the workflow action completes. The field
                names are validated before the completion is sent.
            prompt_field_values: Backward-compatible alias for
                ``document_field_values``.
            entity_field_values: Optional action `entityFieldVariables`
                overrides keyed by variable name or id.
            process_variable_values: Optional action `processVariables`
                overrides keyed by variable name or id.

        Returns:
            The refreshed bound task when still retrievable. When the completed
            task is gone from the server, or its body cannot be read, the
            snapshot from before the completion is returned and a WARNING is
            logged on the ``sasvi.workflows.service`` logger.

        Raises:
            WorkflowOperationError: When the task has no id; when ``action``
                names no action on this task, or is not a shape that can be
                sent; when both ``document_field_values`` and
                ``prompt_field_values`` are supplied; when document field updates
                are requested without a bound document collection; when the task
                lacks the entity name or instance id needed to locate the target;
                or when the target document cannot be found. All of these are raised before the
                completion is sent, so the task is still open.
            DocumentRuntimeError: When a field is unknown or not writable, or
                the entity type is SOURCE. Raised before the completion is sent.
            WorkflowDocumentUpdateError: When the task completed and the
                document update then failed. Do not retry ``complete()``, retry
                the document update.
            WorkflowOperationError: When the completion was accepted but reading
                the task back failed for a reason other than the task being
                gone, for example a 5xx or 403. The task is complete; do not
                retry ``complete()``.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowTask has no id")
        if document_field_values and prompt_field_values:
            raise WorkflowOperationError(
                "Use either document_field_values or prompt_field_values, not both"
            )
        field_values = document_field_values or prompt_field_values
        # Completion cannot be undone, and the PUT used to go first. A
        # missing document collection, a task without entity ids, a missing
        # target or an unknown field then read as "completion failed" although
        # the task was complete, and the caller's retry got 404. Everything
        # that can fail without changing state now fails before the PUT.
        body = _workflow_action_payload(
            self._resolve_action(action),
            entity_field_values=entity_field_values,
            process_variable_values=process_variable_values,
        )
        target: Document | None = None
        prepared: PreparedUpdateProtocol | None = None
        operations: Sequence[JsonPatchOperation] | None = None
        if field_values:
            documents, entity_name, document_id = self._completion_target_ids()
            target = self._found_completion_target(
                documents.get(entity_type_name=entity_name, document_id=document_id)
            )
            # A named two-step update on the handle, not a reach into
            # ``target._runtime``, so this module needs no Document import.
            if isinstance(target, PreparedUpdateProtocol):
                prepared = target
                operations = prepared.prepare_update(field_values)
        # Completing a task changes workflow state and carries no
        # If-Match, so the conditional-write guard cannot see it. When
        # the server applied it and the response was lost, the default PUT retry
        # sent it again, the task was gone, and the caller got a definitive
        # WorkflowNotFoundError for a completion that had succeeded.
        with no_retry():
            ensure_workflows_success(
                self._workflows_api.update_complete_workflow_task(task_id=self.id, body=body)
            )
        if target is not None and field_values:
            try:
                if prepared is not None and operations is not None:
                    prepared.apply_update(operations)
                else:
                    target.update(dict(field_values))
            except SVIError as exc:
                raise self._document_update_error(exc) from exc
        try:
            return self.refresh()
        except (WorkflowNotFoundError, MalformedResponseError) as exc:
            # This caught every WorkflowOperationError, so a 500 or 403
            # on the read-back returned the pre-completion snapshot with no log
            # line, and a caller branching on it acted on stale state. Only a
            # task that is gone (the expected outcome of completing it) or an
            # unreadable body is tolerated, and the log says so.
            self._warn_stale_after_completion(exc)
            return self

    async def complete_async(
        self,
        *,
        action: WorkflowTaskAction | ActionRep | Mapping[str, JsonValue] | str,
        document_field_values: Mapping[str, Any] | None = None,
        prompt_field_values: Mapping[str, Any] | None = None,
        entity_field_values: Mapping[str, Any] | None = None,
        process_variable_values: Mapping[str, Any] | None = None,
    ) -> WorkflowTask:
        """Asynchronously complete the task using one of its advertised actions.

        Args:
            action: The action to take: a ``WorkflowTaskAction`` from
                ``task.actions``, the action's display name (looked up with
                :meth:`action`), a generated ``ActionRep``, or a raw mapping.
            document_field_values: Optional updates written to the underlying
                entity document after the workflow action completes. The field
                names are validated before the completion is sent.
            prompt_field_values: Backward-compatible alias for
                ``document_field_values``.
            entity_field_values: Optional action `entityFieldVariables`
                overrides keyed by variable name or id.
            process_variable_values: Optional action `processVariables`
                overrides keyed by variable name or id.

        Returns:
            The refreshed bound task when still retrievable. When the completed
            task is gone from the server, or its body cannot be read, the
            snapshot from before the completion is returned and a WARNING is
            logged on the ``sasvi.workflows.service`` logger.

        Raises:
            WorkflowOperationError: When the task has no id; when ``action``
                names no action on this task, or is not a shape that can be
                sent; when both ``document_field_values`` and
                ``prompt_field_values`` are supplied; when document field updates
                are requested without a bound document collection; when the task
                lacks the entity name or instance id needed to locate the target;
                or when the target document cannot be found. All of these are raised before the
                completion is sent, so the task is still open.
            DocumentRuntimeError: When a field is unknown or not writable, or
                the entity type is SOURCE. Raised before the completion is sent.
            WorkflowDocumentUpdateError: When the task completed and the
                document update then failed. Do not retry ``complete()``, retry
                the document update.
            WorkflowOperationError: When the completion was accepted but reading
                the task back failed for a reason other than the task being
                gone, for example a 5xx or 403. The task is complete; do not
                retry ``complete()``.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowTask has no id")
        if document_field_values and prompt_field_values:
            raise WorkflowOperationError(
                "Use either document_field_values or prompt_field_values, not both"
            )
        field_values = document_field_values or prompt_field_values
        # See the sync twin. Every check that changes no state runs
        # before the completion PUT.
        body = _workflow_action_payload(
            self._resolve_action(action),
            entity_field_values=entity_field_values,
            process_variable_values=process_variable_values,
        )
        target: Document | None = None
        prepared: PreparedUpdateProtocol | None = None
        operations: Sequence[JsonPatchOperation] | None = None
        if field_values:
            # This used the sync documents.get() and the sync
            # update(), which is an entity-type read, a lock, a PATCH and an
            # unlock -- about five blocking round trips on the event-loop
            # thread, inside a coroutine. The document path had the same defect.
            documents, entity_name, document_id = self._completion_target_ids()
            target = self._found_completion_target(
                await documents.get_async(entity_type_name=entity_name, document_id=document_id)
            )
            # A named two-step update on the handle, not a reach into
            # ``target._runtime``, so this module needs no Document import.
            if isinstance(target, PreparedUpdateProtocol):
                prepared = target
                operations = await prepared.prepare_update_async(field_values)
        # See the sync twin. The scope is a ContextVar, so it covers this
        # task's request only.
        with no_retry():
            ensure_workflows_success(
                await self._workflows_api.update_complete_workflow_task_async(
                    task_id=self.id, body=body
                )
            )
        if target is not None and field_values:
            try:
                if prepared is not None and operations is not None:
                    await prepared.apply_update_async(operations)
                else:
                    await target.update_async(dict(field_values))
            except SVIError as exc:
                raise self._document_update_error(exc) from exc
        try:
            return await self.refresh_async()
        except (WorkflowNotFoundError, MalformedResponseError) as exc:
            # See the sync twin.
            self._warn_stale_after_completion(exc)
            return self

    def _warn_stale_after_completion(self, exc: Exception) -> None:
        """Log that ``complete`` returns the pre-completion snapshot.

        Args:
            exc: The error the read-back raised.
        """
        logger.warning(
            "Workflow task %s was completed, but reading it back failed (%s: %s); "
            "the returned task is the snapshot from before the completion.",
            self.id,
            type(exc).__name__,
            exc,
        )


class WorkflowTasksService:
    """Runtime task service under `client.workflows.tasks`.

    Args:
        workflows_api: Generated Workflows API namespace used for task operations.
        documents: Optional bound document collection used for task completion helpers.
        current_username: Optional username used when auto-resolving task claims.
    """

    def __init__(
        self,
        *,
        workflows_api: WorkflowsAPI,
        documents: DocumentLookupProtocol | None = None,
        current_username: str | None = None,
    ) -> None:
        """Bind the task service to a generated Workflows API namespace.

        Args:
            workflows_api: Generated Workflows API namespace used for task
                operations.
            documents: Optional bound document collection used for task
                completion helpers.
            current_username: Optional username used when auto-resolving task
                claims.
        """
        self._workflows_api = workflows_api
        self._documents = documents
        self._current_username = current_username

    _documents: DocumentLookupProtocol | None
    _current_username: str | None

    def list(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        include_only_workable_tasks: bool = True,
        filter: str | None = None,
    ) -> builtins.list[WorkflowTask]:
        """List runtime tasks with optional raw filter expression.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of tasks to return.
            include_only_workable_tasks: Whether to omit non-workable tasks.
            filter: Optional raw workflow-service filter expression.

        Returns:
            Bound workflow task wrappers.
        """
        return self._list_page(
            start=start,
            limit=limit,
            include_only_workable_tasks=include_only_workable_tasks,
            filter=filter,
        ).items

    def _bind_task(self, item: object) -> WorkflowTask:
        """Bind one raw task payload into a task wrapper.

        Args:
            item: Raw task payload from a collection page.

        Returns:
            The bound task wrapper.
        """
        return WorkflowTask(
            workflows_api=self._workflows_api,
            raw=cast(WorkflowTaskRep, item),
            documents=self._documents,
            current_username=self._current_username,
        )

    def _list_page(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        include_only_workable_tasks: bool = True,
        filter: str | None = None,
    ) -> Page[WorkflowTask]:
        """Fetch one page of tasks, keeping the server's reported count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of tasks to return.
            include_only_workable_tasks: Whether to omit non-workable tasks.
            filter: Optional raw workflow-service filter expression.

        Returns:
            One page of bound tasks with the server's total.
        """
        # The public task list bound straight to a list, so the server's
        # own count never reached the paginator and a clamped page ended the
        # walk short of the tasks the tenant actually had.
        result = ensure_workflows_success(
            self._workflows_api.get_workflow_tasks(
                start=start,
                limit=limit,
                include_only_workable_tasks=include_only_workable_tasks,
                filter_=filter if filter is not None else UNSET,
            )
        )
        return bind_page(result, self._bind_task)

    async def list_async(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        include_only_workable_tasks: bool = True,
        filter: str | None = None,
    ) -> builtins.list[WorkflowTask]:
        """Asynchronously list runtime tasks with optional filter expression.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of tasks to return.
            include_only_workable_tasks: Whether to omit non-workable tasks.
            filter: Optional raw workflow-service filter expression.

        Returns:
            Bound workflow task wrappers.
        """
        return (
            await self._list_page_async(
                start=start,
                limit=limit,
                include_only_workable_tasks=include_only_workable_tasks,
                filter=filter,
            )
        ).items

    async def _list_page_async(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        include_only_workable_tasks: bool = True,
        filter: str | None = None,
    ) -> Page[WorkflowTask]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of tasks to return.
            include_only_workable_tasks: Whether to omit non-workable tasks.
            filter: Optional raw workflow-service filter expression.

        Returns:
            One page of bound tasks with the server's total.
        """
        result = ensure_workflows_success(
            await self._workflows_api.get_workflow_tasks_async(
                start=start,
                limit=limit,
                include_only_workable_tasks=include_only_workable_tasks,
                filter_=filter if filter is not None else UNSET,
            )
        )
        return bind_page(result, self._bind_task)

    def list_all(
        self,
        *,
        batch_size: int = 100,
        include_only_workable_tasks: bool = True,
        filter: str | None = None,
    ) -> builtins.list[WorkflowTask]:
        """List all runtime tasks by paging until the service is exhausted.

        Args:
            batch_size: Page size used for each generated API request.
            include_only_workable_tasks: Whether to omit non-workable tasks.
            filter: Optional generated Workflows filter expression.

        Returns:
            Bound workflow task wrappers.

        Raises:
            WorkflowOperationError: When ``batch_size`` is not greater than 0.
        """
        if batch_size <= 0:
            raise WorkflowOperationError("batch_size must be greater than 0")

        # Route through the shared progress-capped paginator.
        return list(
            paginate(
                lambda start, limit: self._list_page(
                    start=start,
                    limit=limit,
                    include_only_workable_tasks=include_only_workable_tasks,
                    filter=filter,
                ),
                page_size=batch_size,
                id_of=lambda task: task.id,
                label="Workflow task listing",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        include_only_workable_tasks: bool = True,
        filter: str | None = None,
    ) -> builtins.list[WorkflowTask]:
        """Asynchronously list all runtime tasks, paging exhaustively.

        Args:
            batch_size: Page size used for each generated API request.
            include_only_workable_tasks: Whether to omit non-workable tasks.
            filter: Optional generated Workflows filter expression.

        Returns:
            Bound workflow task wrappers.

        Raises:
            WorkflowOperationError: When ``batch_size`` is not greater than 0.
        """
        if batch_size <= 0:
            raise WorkflowOperationError("batch_size must be greater than 0")

        # Async parity for the progress-capped paginator.
        return [
            task
            async for task in paginate_async(
                lambda start, limit: self._list_page_async(
                    start=start,
                    limit=limit,
                    include_only_workable_tasks=include_only_workable_tasks,
                    filter=filter,
                ),
                page_size=batch_size,
                id_of=lambda task: task.id,
                label="Workflow task listing",
            )
        ]

    def get(self, *, task_id: str) -> WorkflowTask | None:
        """Fetch one workflow task by id.

        Args:
            task_id: Workflow task identifier.

        Returns:
            The bound task, or ``None`` when it does not exist.
        """
        result = ensure_workflows_success(
            self._workflows_api.get_workflow_task(task_id=task_id),
            missing_is_none=True,
        )
        if result is None:
            return None
        return WorkflowTask(
            workflows_api=self._workflows_api,
            raw=cast(WorkflowTaskRep, result),
            documents=self._documents,
            current_username=self._current_username,
        )

    async def get_async(self, *, task_id: str) -> WorkflowTask | None:
        """Asynchronously fetch one workflow task by id.

        Args:
            task_id: Workflow task identifier.

        Returns:
            The bound task, or ``None`` when it does not exist.
        """
        result = ensure_workflows_success(
            await self._workflows_api.get_workflow_task_async(task_id=task_id),
            missing_is_none=True,
        )
        if result is None:
            return None
        return WorkflowTask(
            workflows_api=self._workflows_api,
            raw=cast(WorkflowTaskRep, result),
            documents=self._documents,
            current_username=self._current_username,
        )

    def claim_many(
        self,
        *,
        task_ids: Sequence[str],
        assignee: str,
        client_application: WorkflowClientApplication = "desktop",
    ) -> None:
        """Claim several tasks for one user in batches of 100.

        The ids are validated up front, then sent in order in chunks of at most
        100 per request (the selection endpoint's cap). An empty list issues no
        request. The endpoint reports no per-item outcome, so this returns
        nothing. Unlike ``WorkflowTask.claim``, no assignee is resolved
        automatically.

        Args:
            task_ids: Workflow task identifiers.
            assignee: User id to claim the tasks for.
            client_application: ``VI-Client-Application`` header value
                (``"desktop"`` or ``"mobile"``).

        Raises:
            WorkflowOperationError: When ``assignee`` is empty or any id is not
                a non-empty ``str`` (no request is sent), or when the service
                rejects a chunk for a reason other than not-found or state.
            WorkflowNotFoundError: When a task in a chunk does not exist.
            WorkflowStateError: When a task in a chunk cannot be claimed.
        """
        if not assignee:
            raise WorkflowOperationError("claim_many requires a non-empty assignee")
        _send_chunks(
            task_ids,
            label="task_ids",
            operation="claim_many",
            send=lambda selection: self._workflows_api.claim_workflow_tasks_selected(
                body=selection,
                assignee=assignee,
                vi_client_application=client_application,
            ),
        )

    async def claim_many_async(
        self,
        *,
        task_ids: Sequence[str],
        assignee: str,
        client_application: WorkflowClientApplication = "desktop",
    ) -> None:
        """Asynchronously claim several tasks for one user in batches of 100.

        See :meth:`claim_many` for the chunking contract.

        Args:
            task_ids: Workflow task identifiers.
            assignee: User id to claim the tasks for.
            client_application: ``VI-Client-Application`` header value
                (``"desktop"`` or ``"mobile"``).

        Raises:
            WorkflowOperationError: When ``assignee`` is empty or any id is not
                a non-empty ``str`` (no request is sent), or when the service
                rejects a chunk for a reason other than not-found or state.
            WorkflowNotFoundError: When a task in a chunk does not exist.
            WorkflowStateError: When a task in a chunk cannot be claimed.
        """
        if not assignee:
            raise WorkflowOperationError("claim_many requires a non-empty assignee")
        await _send_chunks_async(
            task_ids,
            label="task_ids",
            operation="claim_many",
            send=lambda selection: self._workflows_api.claim_workflow_tasks_selected_async(
                body=selection,
                assignee=assignee,
                vi_client_application=client_application,
            ),
        )

    def release_many(self, *, task_ids: Sequence[str], administrator: bool = False) -> None:
        """Release the claims on several tasks in batches of 100.

        See :meth:`claim_many` for the chunking contract.

        Args:
            task_ids: Workflow task identifiers.
            administrator: When ``True``, use the administrator release
                endpoint that can release other users' claims.

        Raises:
            WorkflowOperationError: When any id is not a non-empty ``str`` (no
                request is sent), or when the service rejects a chunk for a
                reason other than not-found or state.
            WorkflowNotFoundError: When a task in a chunk does not exist.
            WorkflowStateError: When a task in a chunk cannot be released.
        """
        api = self._workflows_api
        send = (
            api.claim_released_workflow_tasks_by_administrator_selected
            if administrator
            else api.claim_released_workflow_tasks_selected
        )
        _send_chunks(
            task_ids,
            label="task_ids",
            operation="release_many",
            send=lambda selection: send(body=selection),
        )

    async def release_many_async(
        self, *, task_ids: Sequence[str], administrator: bool = False
    ) -> None:
        """Asynchronously release the claims on several tasks in batches of 100.

        See :meth:`claim_many` for the chunking contract.

        Args:
            task_ids: Workflow task identifiers.
            administrator: When ``True``, use the administrator release
                endpoint that can release other users' claims.

        Raises:
            WorkflowOperationError: When any id is not a non-empty ``str`` (no
                request is sent), or when the service rejects a chunk for a
                reason other than not-found or state.
            WorkflowNotFoundError: When a task in a chunk does not exist.
            WorkflowStateError: When a task in a chunk cannot be released.
        """
        api = self._workflows_api
        send = (
            api.claim_released_workflow_tasks_by_administrator_selected_async
            if administrator
            else api.claim_released_workflow_tasks_selected_async
        )
        await _send_chunks_async(
            task_ids,
            label="task_ids",
            operation="release_many",
            send=lambda selection: send(body=selection),
        )


class WorkflowInstance(RawBackedHandle):
    """Curated runtime workflow instance wrapper.

    Args:
        workflows_api: Generated Workflows API namespace used for instance operations.
        raw: Generated or normalized workflow-instance payload.
        documents: Optional bound document collection used for hydration helpers.
        current_username: Optional username handed to the instance's tasks for
            auto-resolving claims.
    """

    _hidden_raw_keys = frozenset({"links"})

    def __init__(
        self,
        *,
        workflows_api: WorkflowsAPI,
        raw: Any,
        documents: DocumentLookupProtocol | None = None,
        current_username: str | None = None,
    ) -> None:
        """Bind a workflow instance snapshot to the API and optional collaborators.

        Args:
            workflows_api: Generated Workflows API namespace used for instance
                operations.
            raw: Generated or normalized workflow-instance payload.
            documents: Optional bound document collection used for hydration
                helpers.
            current_username: Optional username handed to the instance's tasks
                for auto-resolving claims.
        """
        object.__setattr__(self, "_workflows_api", workflows_api)
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_documents", documents)
        # A task listed through current_tasks() had no username, so
        # claim() without an assignee failed on it while the same task from
        # tasks.get() or document.current_tasks() claimed for the configured user.
        object.__setattr__(self, "_current_username", current_username)

    _workflows_api: WorkflowsAPI
    _raw: Any
    _documents: DocumentLookupProtocol | None
    _current_username: str | None

    @property
    def id(self) -> str | None:
        """The workflow process instance's unique identifier."""
        value = raw_get(self.raw, "id", "processInstanceId", "process_id")
        return cast(str | None, value if isinstance(value, str) and value else None)

    @property
    def workflow_name(self) -> str | None:
        """Name of the workflow definition this instance was started from."""
        return raw_str(self.raw, "workflowName", "workflow_name")

    @property
    def workflow_definition_id(self) -> str | None:
        """Identifier of the workflow definition this instance was started from."""
        return raw_str(self.raw, "workflowDefinitionId", "workflow_definition_id")

    @property
    def workflow_version(self) -> int | None:
        """Version of the workflow definition this instance is running."""
        return raw_int(self.raw, "workflowVersion", "workflow_version")

    @property
    def entity_name(self) -> str | None:
        """Machine name of the entity type the target document belongs to."""
        return raw_str(self.raw, "entityName", "entity_name")

    @property
    def entity_instance_id(self) -> str | None:
        """Identifier of the target entity document this process runs against."""
        return raw_str(self.raw, "entityInstanceId", "entity_instance_id")

    @property
    def entity_instance_label(self) -> str | None:
        """Human-readable label of the target entity document."""
        return raw_str(self.raw, "entityInstanceLabel", "entity_instance_label")

    @property
    def started_at(self) -> str | None:
        """ISO-8601 timestamp of when the process instance started."""
        return cast(str | None, raw_get(self.raw, "startedAt", "started_at"))

    @property
    def completed_at(self) -> str | None:
        """ISO-8601 timestamp of when the process instance completed, if it has."""
        return cast(str | None, raw_get(self.raw, "completedAt", "completed_at"))

    @property
    def started_by(self) -> str | None:
        """User id who started the process instance."""
        return raw_str(self.raw, "startedBy", "started_by")

    @property
    def state(self) -> str | None:
        """The instance's current state code (e.g. ``"RUNNING"``, ``"COMPLETE"``)."""
        return raw_str(self.raw, "state", "status")

    @property
    def complete_reason(self) -> str | None:
        """Reason the process reached its terminal state, if recorded."""
        return raw_str(self.raw, "completeReason", "complete_reason")

    @property
    def is_suspended(self) -> bool:
        """Whether the process instance is currently suspended."""
        return bool(raw_get(self.raw, "isSuspended", "is_suspended", default=False))

    @property
    def is_active(self) -> bool:
        """Whether the instance is still running (state is running or suspended)."""
        return self.state in {"RUNNING", "SUSPENDED"}

    @property
    def is_completed(self) -> bool:
        """Whether the instance has reached the completed terminal state."""
        return self.state == "COMPLETE"

    @property
    def is_canceled(self) -> bool:
        """Whether the instance was canceled before completing."""
        return self.state in {"CANCELED", "CANCELLED"}

    def __repr__(self) -> str:
        """Return a developer representation with the instance id, name, and state."""
        return (
            "WorkflowInstance("
            f"id={self.id!r}, workflow_name={self.workflow_name!r}, state={self.state!r})"
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the workflow instance."""
        return {
            "id": self.id,
            "workflow_name": self.workflow_name,
            "workflow_definition_id": self.workflow_definition_id,
            "workflow_version": self.workflow_version,
            "entity_name": self.entity_name,
            "entity_instance_id": self.entity_instance_id,
            "entity_instance_label": self.entity_instance_label,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "started_by": self.started_by,
            "state": self.state,
            "complete_reason": self.complete_reason,
            "is_suspended": self.is_suspended,
            "is_active": self.is_active,
            "is_completed": self.is_completed,
            "is_canceled": self.is_canceled,
        }

    def refresh(self) -> WorkflowInstance:
        """Reload the workflow instance from the workflow service.

        Raises:
            WorkflowOperationError: When the instance has no id.
            WorkflowNotFoundError: When the process no longer exists on the
                server.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowInstance has no id")
        refreshed = ensure_workflows_success(
            self._workflows_api.get_workflow_process(process_id=self.id),
            missing_is_none=True,
        )
        if refreshed is None:
            # The same not-found error class on every handle's refresh.
            raise WorkflowNotFoundError(f"Workflow instance {self.id} was not found")
        object.__setattr__(self, "_raw", refreshed)
        return self

    async def refresh_async(self) -> WorkflowInstance:
        """Asynchronously reload the workflow instance from the workflow service.

        Raises:
            WorkflowOperationError: When the instance has no id.
            WorkflowNotFoundError: When the process no longer exists on the
                server.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowInstance has no id")
        refreshed = ensure_workflows_success(
            await self._workflows_api.get_workflow_process_async(process_id=self.id),
            missing_is_none=True,
        )
        if refreshed is None:
            # See refresh().
            raise WorkflowNotFoundError(f"Workflow instance {self.id} was not found")
        object.__setattr__(self, "_raw", refreshed)
        return self

    def current_tasks(
        self,
        *,
        include_only_workable_tasks: bool = False,
    ) -> builtins.list[WorkflowTask]:
        """List every current task that belongs to this workflow instance.

        Pages through the service until it is exhausted, so a process whose
        parallel branches or group assignments fan out past one page is
        listed in full.

        Args:
            include_only_workable_tasks: Whether to omit non-workable tasks.

        Returns:
            Bound workflow task wrappers for this instance.

        Raises:
            IncompleteListingError: When the listing stops advancing or hits
                the page cap before the service is exhausted.
        """
        if self.id is None:
            return []
        service = WorkflowTasksService(
            workflows_api=self._workflows_api,
            documents=self._documents,
            current_username=self._current_username,
        )
        # This read one default page of 20 and returned it as the
        # instance's tasks, with nothing saying more existed.
        return service.list_all(
            include_only_workable_tasks=include_only_workable_tasks,
            filter=_filter_eq("processInstanceId", self.id),
        )

    async def current_tasks_async(
        self,
        *,
        include_only_workable_tasks: bool = False,
    ) -> builtins.list[WorkflowTask]:
        """Asynchronously list every current task that belongs to this instance.

        See :meth:`current_tasks`: the listing pages until the service is
        exhausted.

        Args:
            include_only_workable_tasks: Whether to omit non-workable tasks.

        Returns:
            Bound workflow task wrappers for this instance.

        Raises:
            IncompleteListingError: When the listing stops advancing or hits
                the page cap before the service is exhausted.
        """
        # An instance from ``get_async`` could only list its tasks with
        # the sync method, a blocking GET on the event loop thread.
        if self.id is None:
            return []
        service = WorkflowTasksService(
            workflows_api=self._workflows_api,
            documents=self._documents,
            current_username=self._current_username,
        )
        # See the sync twin.
        return await service.list_all_async(
            include_only_workable_tasks=include_only_workable_tasks,
            filter=_filter_eq("processInstanceId", self.id),
        )

    def history(self, *, start: int = 0, limit: int = 50) -> builtins.list[WorkflowHistoryEntry]:
        """List workflow-history entries for this instance.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of history entries to return.

        Returns:
            Normalized workflow history entries.
        """
        if self.id is None:
            return []
        result = ensure_workflows_success(
            self._workflows_api.get_workflow_processes_history(
                start=start,
                limit=limit,
                filter_=_filter_eq("processInstanceId", self.id),
            )
        )
        return [WorkflowHistoryEntry(item) for item in collection_items(result)]

    async def history_async(
        self, *, start: int = 0, limit: int = 50
    ) -> builtins.list[WorkflowHistoryEntry]:
        """Asynchronously list workflow-history entries for this instance.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of history entries to return.

        Returns:
            Normalized workflow history entries.
        """
        if self.id is None:
            return []
        result = ensure_workflows_success(
            await self._workflows_api.get_workflow_processes_history_async(
                start=start,
                limit=limit,
                filter_=_filter_eq("processInstanceId", self.id),
            )
        )
        return [WorkflowHistoryEntry(item) for item in collection_items(result)]

    def cancel(self) -> None:
        """Cancel this workflow instance.

        Raises:
            WorkflowOperationError: When the instance has no id, or when the
                service rejects the request for a reason other than
                not-found or state.
            WorkflowNotFoundError: When the process no longer exists.
            WorkflowStateError: When the process cannot be canceled in its
                current state.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowInstance has no id")
        ensure_workflows_success(self._workflows_api.delete_workflow_process(process_id=self.id))

    async def cancel_async(self) -> None:
        """Asynchronously cancel this workflow instance.

        Raises:
            WorkflowOperationError: When the instance has no id, or when the
                service rejects the request for a reason other than
                not-found or state.
            WorkflowNotFoundError: When the process no longer exists.
            WorkflowStateError: When the process cannot be canceled in its
                current state.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowInstance has no id")
        ensure_workflows_success(
            await self._workflows_api.delete_workflow_process_async(process_id=self.id)
        )

    def suspend(self) -> WorkflowInstance:
        """Suspend this workflow instance and refresh the snapshot.

        Returns:
            This instance, refreshed; ``is_suspended`` reflects the new state.

        Raises:
            WorkflowOperationError: When the instance has no id.
            WorkflowNotFoundError: When the process no longer exists.
            WorkflowStateError: When the process cannot be suspended in its
                current state.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowInstance has no id")
        ensure_workflows_success(
            self._workflows_api.update_suspend_workflow_process(process_id=self.id)
        )
        return self.refresh()

    async def suspend_async(self) -> WorkflowInstance:
        """Asynchronously suspend this workflow instance and refresh the snapshot.

        Returns:
            This instance, refreshed; ``is_suspended`` reflects the new state.

        Raises:
            WorkflowOperationError: When the instance has no id.
            WorkflowNotFoundError: When the process no longer exists.
            WorkflowStateError: When the process cannot be suspended in its
                current state.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowInstance has no id")
        ensure_workflows_success(
            await self._workflows_api.update_suspend_workflow_process_async(process_id=self.id)
        )
        return await self.refresh_async()

    def resume(self) -> WorkflowInstance:
        """Resume this suspended workflow instance and refresh the snapshot.

        Returns:
            This instance, refreshed; ``is_suspended`` reflects the new state.

        Raises:
            WorkflowOperationError: When the instance has no id.
            WorkflowNotFoundError: When the process no longer exists.
            WorkflowStateError: When the process is not suspended.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowInstance has no id")
        ensure_workflows_success(
            self._workflows_api.update_resume_workflow_process(process_id=self.id)
        )
        return self.refresh()

    async def resume_async(self) -> WorkflowInstance:
        """Asynchronously resume this suspended workflow instance and refresh it.

        Returns:
            This instance, refreshed; ``is_suspended`` reflects the new state.

        Raises:
            WorkflowOperationError: When the instance has no id.
            WorkflowNotFoundError: When the process no longer exists.
            WorkflowStateError: When the process is not suspended.
        """
        if self.id is None:
            raise WorkflowOperationError("WorkflowInstance has no id")
        ensure_workflows_success(
            await self._workflows_api.update_resume_workflow_process_async(process_id=self.id)
        )
        return await self.refresh_async()


def _bind_instance(
    workflows_api: WorkflowsAPI,
    raw: Any,
    *,
    documents: DocumentLookupProtocol | None = None,
    current_username: str | None = None,
) -> WorkflowInstance:
    return WorkflowInstance(
        workflows_api=workflows_api,
        raw=raw,
        documents=documents,
        current_username=current_username,
    )


def _reject_body_with_structured_start(
    body: Any | None,
    document_ref: object,
    document_id: object,
    variables: object,
) -> None:
    if body is not None and any(
        value is not None for value in (document_ref, document_id, variables)
    ):
        raise WorkflowOperationError(
            "Use either body or document_ref/document_id/variables when starting a workflow"
        )


def _build_start_context(
    definition: WorkflowDefinition,
    *,
    document_ref: Document | WorkflowDocumentRef | tuple[str, str] | None,
    document_id: str | None,
    variables: Mapping[str, Any] | WorkflowInstanceContextRepVariables | None,
) -> dict[str, Any]:
    """Resolve the start target against a definition and build the context body.

    Raises:
        WorkflowOperationError: When both ``document_ref`` and ``document_id``
            are given, when the target's entity type does not match the
            definition, when ``document_id`` is used but the definition declares
            no entity type, or when no target is given.
    """
    workflow_name = definition.name
    resolved_ref: WorkflowDocumentRef
    if document_ref is not None and document_id is not None:
        raise WorkflowOperationError("Use either document_ref or document_id, not both")
    if document_ref is not None:
        resolved_ref = _normalize_workflow_document_ref(document_ref)
        if (
            definition.entity_name is not None
            and resolved_ref.entity_type_name != definition.entity_name
        ):
            raise WorkflowOperationError(
                f"Workflow {workflow_name!r} targets {definition.entity_name!r}, "
                f"not {resolved_ref.entity_type_name!r}"
            )
    elif document_id is not None:
        if definition.entity_name is None:
            raise WorkflowOperationError(
                f"Workflow definition {workflow_name!r} does not declare an entity type"
            )
        resolved_ref = WorkflowDocumentRef(
            entity_type_name=definition.entity_name,
            document_id=document_id,
        )
    else:
        raise WorkflowOperationError("Workflow start requires document_ref, document_id, or body")
    body: dict[str, Any] = {
        "entityTypeName": resolved_ref.entity_type_name,
        "documentId": resolved_ref.document_id,
    }
    if variables is not None:
        body["variables"] = _normalize_workflow_variables(variables).to_dict()
    return body


def _start_process(
    workflows_api: WorkflowsAPI,
    *,
    workflow_id: str | None,
    workflow_name: str | None,
    body: Any,
    documents: DocumentLookupProtocol | None,
    current_username: str | None = None,
) -> WorkflowInstance:
    """Issue the start request (by id when given, else by name) and bind the result."""
    contexts = _normalize_workflow_contexts(body)
    if workflow_id is not None:
        created = ensure_workflows_success(
            workflows_api.start_workflow_process(workflow_id=workflow_id, body=contexts)
        )
    elif workflow_name is not None:
        created = ensure_workflows_success(
            workflows_api.start_workflow_process_by_name(
                workflow_name=workflow_name,
                body=contexts,
            )
        )
    else:
        raise WorkflowOperationError(
            "Provide exactly one of workflow_name or definition_id when starting a workflow"
        )
    # Pass documents= (as get()/list() do) so tasks on the returned instance
    # can perform document-field updates instead of raising.
    return _bind_instance(
        workflows_api,
        _unwrap_workflow_process(created),
        documents=documents,
        current_username=current_username,
    )


async def _start_process_async(
    workflows_api: WorkflowsAPI,
    *,
    workflow_id: str | None,
    workflow_name: str | None,
    body: Any,
    documents: DocumentLookupProtocol | None,
    current_username: str | None = None,
) -> WorkflowInstance:
    """Async twin of :func:`_start_process`."""
    contexts = _normalize_workflow_contexts(body)
    if workflow_id is not None:
        created = ensure_workflows_success(
            await workflows_api.start_workflow_process_async(
                workflow_id=workflow_id,
                body=contexts,
            )
        )
    elif workflow_name is not None:
        created = ensure_workflows_success(
            await workflows_api.start_workflow_process_by_name_async(
                workflow_name=workflow_name,
                body=contexts,
            )
        )
    else:
        raise WorkflowOperationError(
            "Provide exactly one of workflow_name or definition_id when starting a workflow"
        )
    return _bind_instance(
        workflows_api,
        _unwrap_workflow_process(created),
        documents=documents,
        current_username=current_username,
    )


class WorkflowsService:
    """Runtime service for workflow instances and workflow tasks.

    Args:
        workflows_api: Generated Workflows API namespace used for runtime operations.
        documents: Optional bound document collection used for hydration helpers.
        current_username: Optional username used when auto-resolving task claims.
    """

    def __init__(
        self,
        *,
        workflows_api: WorkflowsAPI,
        documents: DocumentLookupProtocol | None = None,
        current_username: str | None = None,
    ) -> None:
        """Bind the runtime service and construct its nested task service.

        Args:
            workflows_api: Generated Workflows API namespace used for runtime
                operations.
            documents: Optional bound document collection used for hydration
                helpers.
            current_username: Optional username used when auto-resolving task
                claims.
        """
        self._workflows_api = workflows_api
        self._documents = documents
        self._current_username = current_username
        self.tasks = WorkflowTasksService(
            workflows_api=workflows_api,
            documents=documents,
            current_username=current_username,
        )
        self.definitions = WorkflowDefinitionsService(
            workflows_api=workflows_api,
            documents=documents,
        )

    _documents: DocumentLookupProtocol | None
    _current_username: str | None
    definitions: WorkflowDefinitionsService

    def _workflow_definition(self, workflow_name: str) -> WorkflowDefinition:
        definition = self.definitions.get_by_name(name=workflow_name)
        if definition is None:
            raise WorkflowNotFoundError(f"Workflow definition {workflow_name!r} was not found")
        return definition

    async def _workflow_definition_async(self, workflow_name: str) -> WorkflowDefinition:
        definition = await self.definitions.get_by_name_async(name=workflow_name)
        if definition is None:
            raise WorkflowNotFoundError(f"Workflow definition {workflow_name!r} was not found")
        return definition

    def _workflow_definition_by_id(self, definition_id: str) -> WorkflowDefinition:
        definition = self.definitions.get(definition_id=definition_id)
        if definition is None:
            raise WorkflowNotFoundError(f"Workflow definition {definition_id} was not found")
        return definition

    async def _workflow_definition_by_id_async(self, definition_id: str) -> WorkflowDefinition:
        definition = await self.definitions.get_async(definition_id=definition_id)
        if definition is None:
            raise WorkflowNotFoundError(f"Workflow definition {definition_id} was not found")
        return definition

    @staticmethod
    def _require_one_selector(workflow_name: str | None, definition_id: str | None) -> None:
        if (workflow_name is None) == (definition_id is None):
            raise WorkflowOperationError(
                "Provide exactly one of workflow_name or definition_id when starting a workflow"
            )

    def list(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        filter: WorkflowListFilter = "active",
    ) -> builtins.list[WorkflowInstance]:
        """List workflow instances for one runtime view.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of instances to return.
            filter: ``"active"``, ``"all"``, or ``"completed"``.

        Returns:
            Bound workflow instance wrappers.

        Raises:
            WorkflowOperationError: When ``filter`` is not one of ``"active"``,
                ``"all"``, or ``"completed"``.
        """
        return self._list_page(start=start, limit=limit, filter=filter).items

    def _list_page(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        filter: WorkflowListFilter = "active",
    ) -> Page[WorkflowInstance]:
        """Fetch one page of instances, keeping the server's reported count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of instances to return.
            filter: ``"active"``, ``"all"``, or ``"completed"``.

        Returns:
            One page of bound instances. ``total`` carries the server's count.

        Raises:
            WorkflowOperationError: When ``filter`` is not one of ``"active"``,
                ``"all"``, or ``"completed"``.
        """
        # These branches bound straight to a list, so the collection
        # envelope -- and the server's own count with it -- never reached the
        # paginator, and a page the server clamped short ended the walk.
        if filter == "active":
            result = ensure_workflows_success(
                self._workflows_api.get_active_workflow_processes(start=start, limit=limit)
            )
            return bind_page(result, self._bind_instance)
        if filter == "all":
            result = ensure_workflows_success(
                self._workflows_api.get_workflow_processes(start=start, limit=limit)
            )
            return bind_page(result, self._bind_instance)
        if filter == "completed":
            # This view was rebuilt from process history with
            # removeCancelledProcesses=true. The history holds rows for running
            # processes too, so every running process came back as COMPLETE, and
            # some tenants answer that flag with a 500 data error. The process
            # collection filtered on state carries the server's own state and count.
            result = ensure_workflows_success(
                self._workflows_api.get_workflow_processes(
                    start=start, limit=limit, filter_=_COMPLETED_PROCESS_FILTER
                )
            )
            return bind_page(result, self._bind_instance)
        raise WorkflowOperationError(
            "Workflow list filter must be one of: 'active', 'all', 'completed'"
        )

    def _bind_instance(self, item: object) -> WorkflowInstance:
        """Bind one raw process payload into an instance wrapper.

        Args:
            item: Raw process payload from a collection page.

        Returns:
            The bound instance wrapper.
        """
        return _bind_instance(
            self._workflows_api,
            item,
            documents=self._documents,
            current_username=self._current_username,
        )

    async def list_async(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        filter: WorkflowListFilter = "active",
    ) -> builtins.list[WorkflowInstance]:
        """Asynchronously list workflow instances for one runtime view.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of instances to return.
            filter: ``"active"``, ``"all"``, or ``"completed"``.

        Returns:
            Bound workflow instance wrappers.

        Raises:
            WorkflowOperationError: When ``filter`` is not one of ``"active"``,
                ``"all"``, or ``"completed"``.
        """
        return (await self._list_page_async(start=start, limit=limit, filter=filter)).items

    async def _list_page_async(
        self,
        *,
        start: int = 0,
        limit: int = 20,
        filter: WorkflowListFilter = "active",
    ) -> Page[WorkflowInstance]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of instances to return.
            filter: ``"active"``, ``"all"``, or ``"completed"``.

        Returns:
            One page of bound instances, with the server's total.

        Raises:
            WorkflowOperationError: When ``filter`` is not one of ``"active"``,
                ``"all"``, or ``"completed"``.
        """
        if filter == "active":
            result = ensure_workflows_success(
                await self._workflows_api.get_active_workflow_processes_async(
                    start=start, limit=limit
                )
            )
            return bind_page(result, self._bind_instance)
        if filter == "all":
            result = ensure_workflows_success(
                await self._workflows_api.get_workflow_processes_async(start=start, limit=limit)
            )
            return bind_page(result, self._bind_instance)
        if filter == "completed":
            # Async parity for the state-filtered completed view.
            result = ensure_workflows_success(
                await self._workflows_api.get_workflow_processes_async(
                    start=start, limit=limit, filter_=_COMPLETED_PROCESS_FILTER
                )
            )
            return bind_page(result, self._bind_instance)
        raise WorkflowOperationError(
            "Workflow list filter must be one of: 'active', 'all', 'completed'"
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        filter: WorkflowListFilter = "active",
    ) -> builtins.list[WorkflowInstance]:
        """List all workflow instances for one runtime view.

        Args:
            batch_size: Page size used for each generated API request.
            filter: Runtime view to page through: active, all, or completed.

        Returns:
            Bound workflow instance wrappers.

        Raises:
            WorkflowOperationError: When ``batch_size`` is not greater than 0.
        """
        if batch_size <= 0:
            raise WorkflowOperationError("batch_size must be greater than 0")

        # This loop had neither a page cap nor a repeat
        # guard, so a server that ignored `start` spun it forever while the
        # accumulator grew.
        return list(
            paginate(
                lambda start, limit: self._list_page(start=start, limit=limit, filter=filter),
                page_size=batch_size,
                id_of=lambda instance: instance.id,
                label="workflow instances",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        filter: WorkflowListFilter = "active",
    ) -> builtins.list[WorkflowInstance]:
        """Asynchronously list all workflow instances for one runtime view.

        Args:
            batch_size: Page size used for each generated API request.
            filter: Runtime view to page through: active, all, or completed.

        Returns:
            Bound workflow instance wrappers.

        Raises:
            WorkflowOperationError: When ``batch_size`` is not greater than 0.
        """
        if batch_size <= 0:
            raise WorkflowOperationError("batch_size must be greater than 0")

        # Async parity for the missing progress guards.
        async def fetch(start: int, limit: int) -> Page[WorkflowInstance]:
            return await self._list_page_async(start=start, limit=limit, filter=filter)

        return [
            instance
            async for instance in paginate_async(
                fetch,
                page_size=batch_size,
                id_of=lambda instance: instance.id,
                label="workflow instances",
            )
        ]

    def get(self, *, instance_id: str) -> WorkflowInstance | None:
        """Fetch one workflow instance by process id.

        Args:
            instance_id: Workflow process instance identifier.

        Returns:
            The bound workflow instance, or ``None`` when it does not exist.
        """
        result = ensure_workflows_success(
            self._workflows_api.get_workflow_process(process_id=instance_id),
            missing_is_none=True,
        )
        if result is None:
            return None
        return _bind_instance(
            self._workflows_api,
            result,
            documents=self._documents,
            current_username=self._current_username,
        )

    async def get_async(self, *, instance_id: str) -> WorkflowInstance | None:
        """Asynchronously fetch one workflow instance by process id.

        Args:
            instance_id: Workflow process instance identifier.

        Returns:
            The bound workflow instance, or ``None`` when it does not exist.
        """
        result = ensure_workflows_success(
            await self._workflows_api.get_workflow_process_async(process_id=instance_id),
            missing_is_none=True,
        )
        if result is None:
            return None
        return _bind_instance(
            self._workflows_api,
            result,
            documents=self._documents,
            current_username=self._current_username,
        )

    def cancel(self, *, instance_id: str) -> None:
        """Cancel one workflow instance by process id.

        Args:
            instance_id: Workflow process instance identifier.

        Raises:
            WorkflowNotFoundError: When the process does not exist.
            WorkflowStateError: When the process cannot be canceled in its
                current state.
            WorkflowOperationError: When the service rejects the request for
                any other reason.
        """
        ensure_workflows_success(
            self._workflows_api.delete_workflow_process(process_id=instance_id)
        )

    async def cancel_async(self, *, instance_id: str) -> None:
        """Asynchronously cancel one workflow instance by process id.

        Args:
            instance_id: Workflow process instance identifier.

        Raises:
            WorkflowNotFoundError: When the process does not exist.
            WorkflowStateError: When the process cannot be canceled in its
                current state.
            WorkflowOperationError: When the service rejects the request for
                any other reason.
        """
        ensure_workflows_success(
            await self._workflows_api.delete_workflow_process_async(process_id=instance_id)
        )

    def suspend(self, *, instance_id: str) -> None:
        """Suspend one workflow instance by process id.

        Args:
            instance_id: Workflow process instance identifier.

        Raises:
            WorkflowNotFoundError: When the process does not exist.
            WorkflowStateError: When the process cannot be suspended in its
                current state.
            WorkflowOperationError: When the service rejects the request for
                any other reason.
        """
        ensure_workflows_success(
            self._workflows_api.update_suspend_workflow_process(process_id=instance_id)
        )

    async def suspend_async(self, *, instance_id: str) -> None:
        """Asynchronously suspend one workflow instance by process id.

        Args:
            instance_id: Workflow process instance identifier.

        Raises:
            WorkflowNotFoundError: When the process does not exist.
            WorkflowStateError: When the process cannot be suspended in its
                current state.
            WorkflowOperationError: When the service rejects the request for
                any other reason.
        """
        ensure_workflows_success(
            await self._workflows_api.update_suspend_workflow_process_async(process_id=instance_id)
        )

    def resume(self, *, instance_id: str) -> None:
        """Resume one suspended workflow instance by process id.

        Args:
            instance_id: Workflow process instance identifier.

        Raises:
            WorkflowNotFoundError: When the process does not exist.
            WorkflowStateError: When the process is not suspended.
            WorkflowOperationError: When the service rejects the request for
                any other reason.
        """
        ensure_workflows_success(
            self._workflows_api.update_resume_workflow_process(process_id=instance_id)
        )

    async def resume_async(self, *, instance_id: str) -> None:
        """Asynchronously resume one suspended workflow instance by process id.

        Args:
            instance_id: Workflow process instance identifier.

        Raises:
            WorkflowNotFoundError: When the process does not exist.
            WorkflowStateError: When the process is not suspended.
            WorkflowOperationError: When the service rejects the request for
                any other reason.
        """
        ensure_workflows_success(
            await self._workflows_api.update_resume_workflow_process_async(process_id=instance_id)
        )

    def suspend_many(self, *, instance_ids: Sequence[str]) -> None:
        """Suspend several workflow instances in batches of 100.

        The ids are validated up front, then sent in order in chunks of at most
        100 per request (the selection endpoint's cap). Duplicates are sent as
        given. An empty list issues no request. The endpoint reports no
        per-item outcome, so this returns nothing; a failing chunk raises and
        earlier chunks stay applied.

        Args:
            instance_ids: Workflow process instance identifiers.

        Raises:
            WorkflowOperationError: When any id is not a non-empty ``str`` (no
                request is sent), or when the service rejects a chunk for a
                reason other than not-found or state.
            WorkflowNotFoundError: When a process in a chunk does not exist.
            WorkflowStateError: When a process in a chunk cannot be suspended.
        """
        api = self._workflows_api
        _send_chunks(
            instance_ids,
            label="instance_ids",
            operation="suspend_many",
            send=lambda selection: api.suspend_workflow_processes_selected(body=selection),
        )

    async def suspend_many_async(self, *, instance_ids: Sequence[str]) -> None:
        """Asynchronously suspend several workflow instances in batches of 100.

        See :meth:`suspend_many` for the chunking contract.

        Args:
            instance_ids: Workflow process instance identifiers.

        Raises:
            WorkflowOperationError: When any id is not a non-empty ``str`` (no
                request is sent), or when the service rejects a chunk for a
                reason other than not-found or state.
            WorkflowNotFoundError: When a process in a chunk does not exist.
            WorkflowStateError: When a process in a chunk cannot be suspended.
        """
        api = self._workflows_api
        await _send_chunks_async(
            instance_ids,
            label="instance_ids",
            operation="suspend_many",
            send=lambda selection: api.suspend_workflow_processes_selected_async(body=selection),
        )

    def resume_many(self, *, instance_ids: Sequence[str]) -> None:
        """Resume several suspended workflow instances in batches of 100.

        See :meth:`suspend_many` for the chunking contract.

        Args:
            instance_ids: Workflow process instance identifiers.

        Raises:
            WorkflowOperationError: When any id is not a non-empty ``str`` (no
                request is sent), or when the service rejects a chunk for a
                reason other than not-found or state.
            WorkflowNotFoundError: When a process in a chunk does not exist.
            WorkflowStateError: When a process in a chunk is not suspended.
        """
        api = self._workflows_api
        _send_chunks(
            instance_ids,
            label="instance_ids",
            operation="resume_many",
            send=lambda selection: api.resume_workflow_processes_selected(body=selection),
        )

    async def resume_many_async(self, *, instance_ids: Sequence[str]) -> None:
        """Asynchronously resume several suspended instances in batches of 100.

        See :meth:`suspend_many` for the chunking contract.

        Args:
            instance_ids: Workflow process instance identifiers.

        Raises:
            WorkflowOperationError: When any id is not a non-empty ``str`` (no
                request is sent), or when the service rejects a chunk for a
                reason other than not-found or state.
            WorkflowNotFoundError: When a process in a chunk does not exist.
            WorkflowStateError: When a process in a chunk is not suspended.
        """
        api = self._workflows_api
        await _send_chunks_async(
            instance_ids,
            label="instance_ids",
            operation="resume_many",
            send=lambda selection: api.resume_workflow_processes_selected_async(body=selection),
        )

    def cancel_many(self, *, instance_ids: Sequence[str]) -> None:
        """Cancel several workflow instances in batches of 100.

        See :meth:`suspend_many` for the chunking contract. Cancellation is
        irreversible.

        Args:
            instance_ids: Workflow process instance identifiers.

        Raises:
            WorkflowOperationError: When any id is not a non-empty ``str`` (no
                request is sent), or when the service rejects a chunk for a
                reason other than not-found or state.
            WorkflowNotFoundError: When a process in a chunk does not exist.
            WorkflowStateError: When a process in a chunk cannot be canceled.
        """
        api = self._workflows_api
        _send_chunks(
            instance_ids,
            label="instance_ids",
            operation="cancel_many",
            send=lambda selection: api.delete_workflow_processes_selected(body=selection),
        )

    async def cancel_many_async(self, *, instance_ids: Sequence[str]) -> None:
        """Asynchronously cancel several workflow instances in batches of 100.

        See :meth:`suspend_many` for the chunking contract. Cancellation is
        irreversible.

        Args:
            instance_ids: Workflow process instance identifiers.

        Raises:
            WorkflowOperationError: When any id is not a non-empty ``str`` (no
                request is sent), or when the service rejects a chunk for a
                reason other than not-found or state.
            WorkflowNotFoundError: When a process in a chunk does not exist.
            WorkflowStateError: When a process in a chunk cannot be canceled.
        """
        api = self._workflows_api
        await _send_chunks_async(
            instance_ids,
            label="instance_ids",
            operation="cancel_many",
            send=lambda selection: api.delete_workflow_processes_selected_async(body=selection),
        )

    def start(
        self,
        *,
        workflow_name: str | None = None,
        definition_id: str | None = None,
        document_ref: Document | WorkflowDocumentRef | tuple[str, str] | None = None,
        document_id: str | None = None,
        variables: Mapping[str, Any] | WorkflowInstanceContextRepVariables | None = None,
        body: Any | None = None,
    ) -> WorkflowInstance:
        """Start a workflow process by definition name or definition id.

        Args:
            workflow_name: Workflow definition name; resolves the current
                definition with that name.
            definition_id: Workflow definition identifier; starts that exact
                definition (a specific revision when the id is a revision id).
            document_ref: Bound document, ``WorkflowDocumentRef``, or
                ``(entity_type_name, document_id)`` tuple for the workflow
                target.
            document_id: Workflow target id when the workflow definition already
                implies the entity type.
            variables: Optional workflow instance variables for the started
                process.
            body: Advanced escape hatch for raw workflow context payloads.

        Returns:
            The created workflow instance wrapper.

        Raises:
            WorkflowOperationError: When neither or both of ``workflow_name``
                and ``definition_id`` are given; when ``body`` is combined with
                any of ``document_ref``/``document_id``/``variables``; when
                both ``document_ref`` and ``document_id`` are given; when the
                resolved document's entity type does not match the workflow
                definition; when ``document_id`` is used but the definition
                declares no entity type; or when none of ``document_ref``,
                ``document_id``, or ``body`` is provided.
            WorkflowNotFoundError: When the workflow definition cannot be found.
            WorkflowStateError: When the service rejects the start because of
                the target's current state.
        """
        self._require_one_selector(workflow_name, definition_id)
        _reject_body_with_structured_start(body, document_ref, document_id, variables)
        if body is None:
            if definition_id is not None:
                definition = self._workflow_definition_by_id(definition_id)
            else:
                definition = self._workflow_definition(cast(str, workflow_name))
            body = _build_start_context(
                definition,
                document_ref=document_ref,
                document_id=document_id,
                variables=variables,
            )
        return _start_process(
            self._workflows_api,
            workflow_id=definition_id,
            workflow_name=workflow_name,
            body=body,
            documents=self._documents,
            current_username=self._current_username,
        )

    async def start_async(
        self,
        *,
        workflow_name: str | None = None,
        definition_id: str | None = None,
        document_ref: Document | WorkflowDocumentRef | tuple[str, str] | None = None,
        document_id: str | None = None,
        variables: Mapping[str, Any] | WorkflowInstanceContextRepVariables | None = None,
        body: Any | None = None,
    ) -> WorkflowInstance:
        """Asynchronously start a workflow process by definition name or id.

        See :meth:`start` for full argument semantics. This async sibling shares
        the same normalization logic; only the API calls are awaited.

        Args:
            workflow_name: Workflow definition name; resolves the current
                definition with that name.
            definition_id: Workflow definition identifier; starts that exact
                definition (a specific revision when the id is a revision id).
            document_ref: Bound document, ``WorkflowDocumentRef``, or
                ``(entity_type_name, document_id)`` tuple for the workflow
                target.
            document_id: Workflow target id when the workflow definition already
                implies the entity type.
            variables: Optional workflow instance variables for the started
                process.
            body: Advanced escape hatch for raw workflow context payloads.

        Returns:
            The created workflow instance wrapper.

        Raises:
            WorkflowOperationError: When neither or both of ``workflow_name``
                and ``definition_id`` are given; when ``body`` is combined with
                any of ``document_ref``/``document_id``/``variables``; when
                both ``document_ref`` and ``document_id`` are given; when the
                resolved document's entity type does not match the workflow
                definition; when ``document_id`` is used but the definition
                declares no entity type; or when none of ``document_ref``,
                ``document_id``, or ``body`` is provided.
            WorkflowNotFoundError: When the workflow definition cannot be found.
            WorkflowStateError: When the service rejects the start because of
                the target's current state.
        """
        self._require_one_selector(workflow_name, definition_id)
        _reject_body_with_structured_start(body, document_ref, document_id, variables)
        if body is None:
            if definition_id is not None:
                definition = await self._workflow_definition_by_id_async(definition_id)
            else:
                definition = await self._workflow_definition_async(cast(str, workflow_name))
            body = _build_start_context(
                definition,
                document_ref=document_ref,
                document_id=document_id,
                variables=variables,
            )
        return await _start_process_async(
            self._workflows_api,
            workflow_id=definition_id,
            workflow_name=workflow_name,
            body=body,
            documents=self._documents,
            current_username=self._current_username,
        )

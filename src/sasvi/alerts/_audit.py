# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The alert audit trail: history actions, action types and versions.

Holds :class:`AlertAuditManager`, reached as ``alert.audit``, and the records
it returns: :class:`AlertHistoryAction`, :class:`AlertHistoryActionDetail`,
:class:`AlertHistoryActionType` and :class:`AlertVersionSummary`.
"""

from __future__ import annotations

import builtins
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Final, cast

from .._generated.alerts.models.alert_version_summary_rep import AlertVersionSummaryRep
from .._generated.alerts.models.history_action_type import HistoryActionType
from .._generated.alerts.types import UNSET
from .._service_utils import (
    Page,
    bind_page,
    collection_items,
    paginate,
    paginate_async,
)
from .._typing import JsonObject, JsonValue
from ..api import AlertsAPI
from ..errors import (
    AlertOperationError,
    ensure_alerts_success,
)
from ..handles import (
    RawBackedHandle,
    raw_get,
    raw_int,
    raw_list,
    raw_str,
    raw_to_python,
)

if TYPE_CHECKING:
    pass
_HISTORY_ACTION_ACCEPT_ITEM: Final = "application/vnd.sas.investigate.action+json"
_HISTORY_ACTION_TYPE_ACCEPT_ITEM: Final = "application/vnd.sas.investigate.action.type"
#: The surrogate key of a history action is not shown in the published example;
#: read every spelling the service is known to use, camelCase first.
_HISTORY_ACTION_SK_KEYS = ("alertActionSk", "alert_action_sk", "actionSk", "id")


def _as_plain_mapping(value: Any) -> dict[str, Any]:
    """Return a raw item as a plain dictionary so keys read uniformly.

    ``GET /alerts/{id}/history/actions`` is typed as one ``DetailedHistoryAction``
    while the body is a collection; its items arrive as camelCase dictionaries
    kept in ``additional_properties``, whereas the detail endpoint returns a
    generated model whose ``to_dict()`` re-emits the same camelCase keys.
    Normalising both to a dictionary lets the record read camelCase first and
    the schema's names second.
    """
    if isinstance(value, Mapping):
        return dict(value)
    converted = raw_to_python(value)
    if isinstance(converted, dict):
        return converted
    return {}


def _nested_str(
    raw: Mapping[str, Any], container_names: tuple[str, ...], *names: str
) -> str | None:
    container = raw_get(raw, *container_names)
    if container is None:
        return None
    return raw_str(container, *names)


def _flatten_history_cell(cell: Any) -> JsonValue:
    if isinstance(cell, Mapping):
        if "value" in cell:
            return cast(JsonValue, cell["value"])
        if set(cell) == {"type"}:
            # A typed cell with no value is an empty field (live: {"type": "STRING"}).
            return None
        return cast(JsonValue, dict(cell))
    return cast(JsonValue, cell)


def _action_sk_from_links(data: Mapping[str, Any]) -> str | None:
    """Read the surrogate key from the ``self`` link of a history action item."""
    links = raw_list(data, "links") or []
    for link in links:
        if not isinstance(link, Mapping) or link.get("rel") != "self":
            continue
        href = link.get("href") or link.get("uri")
        if not isinstance(href, str):
            continue
        marker = "/history/actions/"
        if marker not in href:
            continue
        candidate = href.rsplit(marker, 1)[1].split("?", 1)[0].strip("/")
        if candidate.isdigit():
            return candidate
    return None


def _coerce_action_sk(action_sk: int | str) -> int:
    if isinstance(action_sk, bool):
        raise AlertOperationError("action_sk must be an integer surrogate key")
    if isinstance(action_sk, int):
        return action_sk
    candidate = action_sk.strip()
    if not candidate or not candidate.lstrip("-").isdigit():
        raise AlertOperationError(f"action_sk must be an integer surrogate key, got {action_sk!r}")
    return int(candidate)


def _history_action_identity(action: AlertHistoryAction) -> object:
    return (action.action_sk, action.created_at, action.action_type)


class AlertHistoryActionDetail(RawBackedHandle):
    """One detail block of an alert history action, such as a table of changed values.

    The payload comes from a history action's ``items`` or ``details`` list and
    looks like::

        {"type": "tableItem", "action": ..., "headings": [...], "rows": [...]}

    Args:
        raw: Detail block payload.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links"})
    _data: dict[str, Any]

    def __init__(self, raw: Any) -> None:
        """Wrap one detail block of a history action.

        Args:
            raw: Detail block payload as a mapping or generated model.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_data", _as_plain_mapping(raw))

    def __repr__(self) -> str:
        """Return a concise representation keyed on kind and title."""
        return f"AlertHistoryActionDetail(kind={self.kind!r}, title={self.title!r})"

    @property
    def kind(self) -> str | None:
        """The block's discriminator, for example ``"tableItem"``."""
        return raw_str(self._data, "type", "@type", "type_")

    @property
    def title(self) -> str | None:
        """The block's display title (the service's ``action`` text)."""
        return raw_str(self._data, "action", "label", "title")

    @property
    def headings(self) -> builtins.list[str]:
        """Column headings of a tabular block, in display order."""
        headings = raw_list(self._data, "headings") or []
        return [
            item if isinstance(item, str) else str(item) for item in headings if item is not None
        ]

    @property
    def rows(self) -> builtins.list[builtins.list[JsonValue]]:
        """Rows of a tabular block with each cell flattened to its value."""
        rows = raw_list(self._data, "rows") or []
        return [
            [_flatten_history_cell(cell) for cell in row] for row in rows if isinstance(row, list)
        ]

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the detail block."""
        return {
            "kind": self.kind,
            "title": self.title,
            "headings": cast(JsonValue, self.headings),
            "rows": cast(JsonValue, self.rows),
        }


class AlertHistoryAction(RawBackedHandle):
    """One entry of the alert-service audit trail of an alert.

    Args:
        raw: History action payload, either a collection item from
            ``GET /alerts/{id}/history/actions`` or the generated
            ``DetailedHistoryAction`` from the by-key endpoint.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links"})
    _data: dict[str, Any]

    def __init__(self, raw: Any) -> None:
        """Wrap one history action payload.

        Args:
            raw: History action payload as a mapping or generated model.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_data", _as_plain_mapping(raw))

    def __repr__(self) -> str:
        """Return a concise representation keyed on key, type, user, and time."""
        return (
            "AlertHistoryAction("
            f"action_sk={self.action_sk!r}, "
            f"action_type={self.action_type!r}, "
            f"created_by={self.created_by!r}, "
            f"created_at={self.created_at!r})"
        )

    @property
    def action_sk(self) -> str | None:
        """The action's surrogate key, usable with ``alert.audit.action(action_sk=...)``.

        VI 11.1 does not put the key in the item body (live-verified on
        2026-09-13); it only appears as the last segment of the ``self`` link
        (``.../history/actions/{sk}``), so the link is read when no key field
        is present. Actions without a detail record (``CHECKOUT``/``CHECKIN``
        rows carry neither links nor items) have no key, and ``None`` here
        means there is nothing more to fetch for them.
        """
        value = raw_get(self._data, *_HISTORY_ACTION_SK_KEYS)
        if value is None or isinstance(value, bool):
            return _action_sk_from_links(self._data)
        if isinstance(value, int | str):
            return str(value)
        return None

    @property
    def action_type(self) -> str | None:
        """The action type code, for example ``"CHECKOUT"`` or ``"DISPOSITION"``."""
        value = raw_str(self._data, "actionType", "action_type")
        if value is not None:
            return value
        return _nested_str(self._data, ("type", "type_"), "name")

    @property
    def action(self) -> str | None:
        """The human-readable description of the action."""
        value = raw_str(self._data, "action", "localizedMessage", "localized_message")
        if value is not None:
            return value
        return _nested_str(self._data, ("type", "type_"), "label")

    @property
    def object_type(self) -> str | None:
        """The type of the object the action was performed on."""
        return raw_str(
            self._data, "objectType", "object_type", "objectTypeLabel", "object_type_label"
        )

    @property
    def object_id(self) -> str | None:
        """The identifier of the object the action was performed on."""
        return raw_str(self._data, "objectId", "object_id")

    @property
    def object_version(self) -> int | None:
        """The object version the action produced, when reported."""
        value = raw_get(self._data, "objectVersion", "object_version")
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.strip().lstrip("-").isdigit():
            return int(value.strip())
        return None

    @property
    def created_by(self) -> str | None:
        """The user who performed the action."""
        return raw_str(self._data, "createdBy", "created_by", "user")

    @property
    def created_at(self) -> str | None:
        """The timestamp the action was recorded at."""
        return raw_str(self._data, "createdAt", "created_at", "timestamp")

    @property
    def details(self) -> builtins.list[AlertHistoryActionDetail]:
        """Detail blocks describing what the action changed."""
        items = raw_list(self._data, "items", "details") or []
        return [AlertHistoryActionDetail(item) for item in items if isinstance(item, Mapping)]

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the history action."""
        return {
            "action_sk": self.action_sk,
            "action_type": self.action_type,
            "action": self.action,
            "object_type": self.object_type,
            "object_id": self.object_id,
            "object_version": self.object_version,
            "created_by": self.created_by,
            "created_at": self.created_at,
            "details": [detail.to_dict() for detail in self.details],
        }


class AlertHistoryActionType(RawBackedHandle):
    """One action type the alert-service audit trail can contain.

    Args:
        raw: Generated ``HistoryActionType`` payload or an equivalent mapping.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links"})

    def __init__(self, raw: HistoryActionType | Mapping[str, Any]) -> None:
        """Wrap one history action type payload.

        Args:
            raw: Generated ``HistoryActionType`` payload or an equivalent mapping.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a concise representation keyed on name and label."""
        return f"AlertHistoryActionType(name={self.name!r}, label={self.label!r})"

    @property
    def name(self) -> str | None:
        """The action type code passed to ``alert.audit.actions(action_type=...)``."""
        # Live items carry ``actionType`` (kept in the generated model's
        # ``additional_properties``), so read through a plain mapping.
        return raw_str(_as_plain_mapping(self.raw), "name", "actionType", "action_type")

    @property
    def label(self) -> str | None:
        """The display label of the action type."""
        return raw_str(
            _as_plain_mapping(self.raw), "label", "localizedMessage", "localized_message"
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the action type."""
        return {"name": self.name, "label": self.label}


class AlertVersionSummary(RawBackedHandle):
    """Summary of one version of an alert as kept by the Alerts service.

    Args:
        raw: Generated ``AlertVersionSummaryRep`` payload or an equivalent mapping.
    """

    _raw_attr = "_raw"
    _hidden_raw_keys = frozenset({"links"})

    def __init__(self, raw: AlertVersionSummaryRep | Mapping[str, Any]) -> None:
        """Wrap one alert version summary payload.

        Args:
            raw: Generated ``AlertVersionSummaryRep`` payload or an equivalent
                mapping.
        """
        object.__setattr__(self, "_raw", raw)

    def __repr__(self) -> str:
        """Return a concise representation keyed on alert, version, and status."""
        return (
            "AlertVersionSummary("
            f"alert_id={self.alert_id!r}, "
            f"version={self.version!r}, "
            f"status_id={self.status_id!r})"
        )

    @property
    def alert_id(self) -> str | None:
        """The identifier of the alert this version belongs to."""
        return raw_str(self.raw, "alert_id", "alertId")

    @property
    def version(self) -> int | None:
        """The version number of the alert."""
        value = raw_get(self.raw, "alert_version", "alertVersion")
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, float) and value.is_integer():
            return int(value)
        return None

    @property
    def status_id(self) -> str | None:
        """The alert status identifier at this version."""
        return raw_str(self.raw, "version_status_id", "versionStatusId")

    @property
    def created_at(self) -> str | None:
        """The timestamp this version was created at."""
        return raw_str(self.raw, "version_creation_time_stamp", "versionCreationTimeStamp")

    @property
    def disposition_id(self) -> str | None:
        """The disposition identifier recorded at this version."""
        return raw_str(self.raw, "version_disposition_id", "versionDispositionId")

    @property
    def resolution_code(self) -> str | None:
        """The disposition resolution code recorded at this version."""
        return raw_str(
            self.raw,
            "version_disposition_resolution_code",
            "versionDispositionResolutionCode",
        )

    @property
    def score(self) -> int | None:
        """The alert score at this version."""
        return raw_int(self.raw, "version_score", "versionScore")

    @property
    def updated_at(self) -> str | None:
        """The timestamp this version was last updated at."""
        return raw_str(self.raw, "version_last_update_time_stamp", "versionLastUpdateTimeStamp")

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the version summary."""
        return {
            "alert_id": self.alert_id,
            "version": self.version,
            "status_id": self.status_id,
            "created_at": self.created_at,
            "disposition_id": self.disposition_id,
            "resolution_code": self.resolution_code,
            "score": self.score,
            "updated_at": self.updated_at,
        }


class AlertAuditManager:
    """Alert-service audit trail of one alert: history actions, action types, and versions.

    This is the trail the Alerts service keeps for an alert (check-outs,
    assignments, dispositions, scenario ratings). The inherited
    ``alert.history`` manager reports the Data Hub document trail of the
    ``alerts`` record instead; the two are different services with different
    records.

    Args:
        alerts_api: Generated Alerts API namespace used for the calls.
        alert_id: Identifier of the alert whose trail is read.
    """

    def __init__(self, *, alerts_api: AlertsAPI, alert_id: str) -> None:
        """Bind the manager to one alert.

        Args:
            alerts_api: Generated Alerts API namespace used for the calls.
            alert_id: Identifier of the alert whose trail is read.
        """
        self._alerts_api = alerts_api
        self._alert_id = alert_id

    def __repr__(self) -> str:
        """Return a representation naming the alert and the entry points."""
        return (
            "AlertAuditManager("
            f"alert_id={self._alert_id!r}, "
            "call .actions(), .actions_all(), .action(...), .action_types() or "
            ".versions(); alert-service audit trail; see alert.history for the "
            "Data Hub document trail)"
        )

    def actions(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        action_type: str | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[AlertHistoryAction]:
        """List one page of the alert's history actions.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: Optional action type code to keep (see
                :meth:`action_types`).
            sort_by: Alerts API sort expression.

        Returns:
            History actions on the page, newest first by default.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request.
        """
        return self._actions_page(
            start=start, limit=limit, action_type=action_type, sort_by=sort_by
        ).items

    def _actions_page(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        action_type: str | None = None,
        sort_by: str = "createdAt:descending",
    ) -> Page[AlertHistoryAction]:
        """Fetch one page of history actions, keeping the service's count.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: Optional action type code to keep.
            sort_by: Alerts API sort expression.

        Returns:
            One page of history actions with the Alerts service's own count.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request.
        """
        # The exhaustive walk was handed a bare list, so it never saw the
        # Alerts service's own count and stopped on the first page the service
        # clamped short of the requested limit.
        result = ensure_alerts_success(
            self._alerts_api.get_base_summarized_history_actions(
                alert_id=self._alert_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                action_type=action_type if action_type is not None else UNSET,
                accept_item=_HISTORY_ACTION_ACCEPT_ITEM,
            )
        )
        return bind_page(result, AlertHistoryAction)

    async def actions_async(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        action_type: str | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[AlertHistoryAction]:
        """Asynchronously list one page of the alert's history actions.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: Optional action type code to keep (see
                :meth:`action_types`).
            sort_by: Alerts API sort expression.

        Returns:
            History actions on the page, newest first by default.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request.
        """
        return (
            await self._actions_page_async(
                start=start, limit=limit, action_type=action_type, sort_by=sort_by
            )
        ).items

    async def _actions_page_async(
        self,
        *,
        start: int = 0,
        limit: int = 10,
        action_type: str | None = None,
        sort_by: str = "createdAt:descending",
    ) -> Page[AlertHistoryAction]:
        """Async variant of :meth:`_actions_page`.

        Args:
            start: Zero-based page offset.
            limit: Maximum number of actions to return.
            action_type: Optional action type code to keep.
            sort_by: Alerts API sort expression.

        Returns:
            One page of history actions with the Alerts service's own count.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request.
        """
        result = ensure_alerts_success(
            await self._alerts_api.get_base_summarized_history_actions_async(
                alert_id=self._alert_id,
                start=start,
                limit=limit,
                sort_by=sort_by,
                action_type=action_type if action_type is not None else UNSET,
                accept_item=_HISTORY_ACTION_ACCEPT_ITEM,
            )
        )
        return bind_page(result, AlertHistoryAction)

    def actions_all(
        self,
        *,
        batch_size: int = 100,
        action_type: str | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[AlertHistoryAction]:
        """List the alert's whole history, paging until the service is exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            action_type: Optional action type code to keep.
            sort_by: Alerts API sort expression.

        Returns:
            Every matching history action.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If ``batch_size`` is not greater than 0 or the
                Alerts service rejects a page.
        """
        if batch_size <= 0:
            raise AlertOperationError("batch_size must be greater than 0")
        return list(
            paginate(
                lambda start, limit: self._actions_page(
                    start=start,
                    limit=limit,
                    action_type=action_type,
                    sort_by=sort_by,
                ),
                page_size=batch_size,
                id_of=_history_action_identity,
                label="alert history actions",
            )
        )

    async def actions_all_async(
        self,
        *,
        batch_size: int = 100,
        action_type: str | None = None,
        sort_by: str = "createdAt:descending",
    ) -> builtins.list[AlertHistoryAction]:
        """Asynchronously list the alert's whole history, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            action_type: Optional action type code to keep.
            sort_by: Alerts API sort expression.

        Returns:
            Every matching history action.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If ``batch_size`` is not greater than 0 or the
                Alerts service rejects a page.
        """
        if batch_size <= 0:
            raise AlertOperationError("batch_size must be greater than 0")

        async def _page(start: int, limit: int) -> Page[AlertHistoryAction]:
            return await self._actions_page_async(
                start=start,
                limit=limit,
                action_type=action_type,
                sort_by=sort_by,
            )

        return [
            item
            async for item in paginate_async(
                _page,
                page_size=batch_size,
                id_of=_history_action_identity,
                label="alert history actions",
            )
        ]

    def action(self, *, action_sk: int | str) -> AlertHistoryAction | None:
        """Fetch one history action with its detail blocks.

        Args:
            action_sk: The action's surrogate key, as reported by
                :attr:`AlertHistoryAction.action_sk`.

        Returns:
            The detailed action, or ``None`` when no action has that key.

        Raises:
            AlertOperationError: If ``action_sk`` is not an integer key or the
                Alerts service rejects the request.
        """
        result = ensure_alerts_success(
            self._alerts_api.get_detailed_history_action(
                alert_id=self._alert_id,
                alert_action_sk=_coerce_action_sk(action_sk),
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        return AlertHistoryAction(result)

    async def action_async(self, *, action_sk: int | str) -> AlertHistoryAction | None:
        """Asynchronously fetch one history action with its detail blocks.

        Args:
            action_sk: The action's surrogate key, as reported by
                :attr:`AlertHistoryAction.action_sk`.

        Returns:
            The detailed action, or ``None`` when no action has that key.

        Raises:
            AlertOperationError: If ``action_sk`` is not an integer key or the
                Alerts service rejects the request.
        """
        result = ensure_alerts_success(
            await self._alerts_api.get_detailed_history_action_async(
                alert_id=self._alert_id,
                alert_action_sk=_coerce_action_sk(action_sk),
            ),
            missing_is_none=True,
        )
        if result is None:
            return None
        return AlertHistoryAction(result)

    def action_types(self) -> builtins.list[AlertHistoryActionType]:
        """List the action types the alert's history can contain.

        Returns:
            Action types with their codes and labels.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request.
        """
        result = ensure_alerts_success(
            self._alerts_api.get_base_history_action_types(
                alert_id=self._alert_id,
                accept_item=_HISTORY_ACTION_TYPE_ACCEPT_ITEM,
            )
        )
        return [AlertHistoryActionType(cast(Any, item)) for item in collection_items(result)]

    async def action_types_async(self) -> builtins.list[AlertHistoryActionType]:
        """Asynchronously list the action types the alert's history can contain.

        Returns:
            Action types with their codes and labels.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request.
        """
        result = ensure_alerts_success(
            await self._alerts_api.get_base_history_action_types_async(
                alert_id=self._alert_id,
                accept_item=_HISTORY_ACTION_TYPE_ACCEPT_ITEM,
            )
        )
        return [AlertHistoryActionType(cast(Any, item)) for item in collection_items(result)]

    def versions(self) -> builtins.list[AlertVersionSummary]:
        """List the alert's version summaries as kept by the Alerts service.

        Returns:
            One summary per alert version.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request.
        """
        result = ensure_alerts_success(
            self._alerts_api.get_alert_version_summaries(alert_id=self._alert_id)
        )
        return [AlertVersionSummary(cast(Any, item)) for item in collection_items(result)]

    async def versions_async(self) -> builtins.list[AlertVersionSummary]:
        """Asynchronously list the alert's version summaries.

        Returns:
            One summary per alert version.

        Raises:
            AlertNotFoundError: If the alert does not exist.
            AlertOperationError: If the Alerts service rejects the request.
        """
        result = ensure_alerts_success(
            await self._alerts_api.get_alert_version_summaries_async(alert_id=self._alert_id)
        )
        return [AlertVersionSummary(cast(Any, item)) for item in collection_items(result)]

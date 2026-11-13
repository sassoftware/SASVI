# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alert dispositions: the per-event input, the request, and the result.

Holds :class:`AlertScenarioDispositionInput`; the rules that fill a disposition
request from the service's template and the caller's inputs, and refuse it
when a prompted input is missing; and the result wrappers
:class:`AlertDispositionResult` and :class:`DispositionResponseRecord`.
"""

# `Alert.disposition` keeps the I/O: it resolves the disposition, fetches the
# request template, calls `_prepare_disposition_request`, and sends the result.
# The rules for what the request carries have one owner, here, and run without
# a client.

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from .._entity_metadata import EntityFieldInfo, serialize_field_values
from .._generated.alerts.models.alert_rep import AlertRep
from .._generated.alerts.models.disposition_request import DispositionRequest
from .._generated.alerts.models.disposition_response_collection_rep import (
    DispositionResponseCollectionRep,
)
from .._generated.alerts.models.disposition_response_rep import DispositionResponseRep
from .._generated.alerts.models.extended_scenario_fired_event_rep import (
    ExtendedScenarioFiredEventRep,
)
from .._generated.alerts.models.scenario_fired_event_disposition_rep import (
    ScenarioFiredEventDispositionRep,
)
from .._generated.alerts.types import UNSET
from .._typing import JsonObject
from ..errors import AlertOperationError, DispositionPromptRequiredError
from ..handles import (
    RawBackedHandle,
    raw_bool,
    raw_get,
    raw_str,
    raw_to_python,
    unset_to_none,
)
from ..values import serialize_user_group_value
from ._records import _as_extended_scenario_fired_event
from ._scenario_events import ScenarioFiredEvent

if TYPE_CHECKING:
    from ._alert import Alert


@dataclass(frozen=True, slots=True)
class AlertScenarioDispositionInput:
    """Python-friendly input for one scenario-fired-event disposition."""

    scenario_fired_event: ScenarioFiredEvent | str
    resolution_code: str
    comment: str | None = None
    reason_code: str | None = None

    @property
    def scenario_fired_event_id(self) -> str:
        """The scenario-fired-event id this disposition targets.

        Raises:
            AlertOperationError: If the input holds a ``ScenarioFiredEvent``
                that has no id.
        """
        value = self.scenario_fired_event
        if isinstance(value, ScenarioFiredEvent):
            if value.id is None:
                raise AlertOperationError("scenario_fired_event must have an id")
            return value.id
        return value

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the disposition input."""
        return {
            "scenario_fired_event": (
                self.scenario_fired_event.to_dict()
                if isinstance(self.scenario_fired_event, ScenarioFiredEvent)
                else self.scenario_fired_event
            ),
            "resolution_code": self.resolution_code,
            "comment": self.comment,
            "reason_code": self.reason_code,
        }

    def raw_dict(self) -> JsonObject:
        """Return the generated payload shape sent to the Alerts service."""
        return cast(JsonObject, raw_to_python(_as_sfe_disposition(self).to_dict()))


_DISPOSITION_PAGE_SIZE = 100
"""Rows requested per page when listing an alert's applicable dispositions."""


def _same_item(item: object) -> Any:
    return item


def _disposition_item_identity(item: Any) -> object:
    return raw_str(item, "alert_disposition_id", "alertDispositionId", "id")


def _normalize_disposition_request(
    payload: DispositionRequest,
) -> DispositionRequest:
    scenario_fired_events = payload.scenario_fired_events
    if scenario_fired_events is not UNSET:
        normalized_events: list[ExtendedScenarioFiredEventRep] = []
        for event in cast(list[ExtendedScenarioFiredEventRep], scenario_fired_events):
            normalized_event = _as_extended_scenario_fired_event(event)
            normalized_events.append(normalized_event)
        payload.scenario_fired_events = normalized_events
    return payload


def _as_sfe_disposition(
    value: (
        AlertScenarioDispositionInput
        | ScenarioFiredEventDispositionRep
        | Mapping[str, Any]
        | tuple[str, str]
        | tuple[str, str, str | None]
        | tuple[str, str, str | None, str | None]
    ),
) -> ScenarioFiredEventDispositionRep:
    if isinstance(value, AlertScenarioDispositionInput):
        return ScenarioFiredEventDispositionRep(
            scenario_fired_event_id=value.scenario_fired_event_id,
            resolution_code=value.resolution_code,
            resolution_comment=value.comment if value.comment is not None else UNSET,
            reason_code=value.reason_code if value.reason_code is not None else UNSET,
        )
    if isinstance(value, ScenarioFiredEventDispositionRep):
        return ScenarioFiredEventDispositionRep.from_dict(value.to_dict())
    if isinstance(value, Mapping):
        return ScenarioFiredEventDispositionRep.from_dict(dict(value))
    if isinstance(value, tuple):
        if len(value) == 2:
            scenario_fired_event_id, resolution_code = value
            resolution_comment = None
            reason_code = None
        elif len(value) == 3:
            scenario_fired_event_id, resolution_code, resolution_comment = value
            reason_code = None
        elif len(value) == 4:
            scenario_fired_event_id, resolution_code, resolution_comment, reason_code = value
        else:
            raise AlertOperationError(
                "scenario_fired_event_dispositions tuples must contain "
                "(scenario_fired_event_id, resolution_code[, resolution_comment[, reason_code]])"
            )
        return ScenarioFiredEventDispositionRep(
            scenario_fired_event_id=scenario_fired_event_id,
            resolution_code=resolution_code,
            resolution_comment=(resolution_comment if resolution_comment is not None else UNSET),
            reason_code=reason_code if reason_code is not None else UNSET,
        )
    raise AlertOperationError(
        "scenario_fired_event_dispositions must contain mappings, tuples, "
        "or ScenarioFiredEventDispositionRep values"
    )


def _derive_sfe_dispositions_from_request(
    payload: DispositionRequest,
) -> list[ScenarioFiredEventDispositionRep]:
    scenario_fired_events = payload.scenario_fired_events
    if scenario_fired_events is UNSET:
        return []
    derived: list[ScenarioFiredEventDispositionRep] = []
    for event in cast(list[ExtendedScenarioFiredEventRep], scenario_fired_events):
        resolution_code = raw_str(
            event,
            "current_disposition_resolution_code",
            "currentDispositionResolutionCode",
        )
        if not resolution_code:
            continue
        resolution_comment = raw_str(
            event,
            "current_disposition_comment",
            "currentDispositionComment",
        )
        reason_code = raw_str(event, "reason_code", "reasonCode")
        derived.append(
            ScenarioFiredEventDispositionRep(
                scenario_fired_event_id=cast(
                    str,
                    raw_get(event, "scenario_fired_event_id", "scenarioFiredEventId"),
                ),
                resolution_code=resolution_code,
                resolution_comment=(
                    resolution_comment if resolution_comment is not None else UNSET
                ),
                reason_code=reason_code if reason_code is not None else UNSET,
            )
        )
    return derived


def _required_sfe_disposition_ids(payload: DispositionRequest) -> list[str]:
    scenario_fired_events = payload.scenario_fired_events
    if scenario_fired_events is UNSET:
        return []
    required_ids: list[str] = []
    for event in cast(list[ExtendedScenarioFiredEventRep], scenario_fired_events):
        event_id = raw_str(event, "scenario_fired_event_id", "scenarioFiredEventId")
        if isinstance(event_id, str) and event_id:
            required_ids.append(event_id)
    return required_ids


def _filter_promptable_scenario_fired_events(payload: DispositionRequest) -> set[str]:
    scenario_fired_events = payload.scenario_fired_events
    if scenario_fired_events is UNSET:
        return set()
    promptable_events: list[ExtendedScenarioFiredEventRep] = []
    promptable_ids: set[str] = set()
    for event in cast(list[ExtendedScenarioFiredEventRep], scenario_fired_events):
        display_flag = raw_get(event, "display_flag", "displayFlag")
        if display_flag is False:
            continue
        event_id = raw_str(event, "scenario_fired_event_id", "scenarioFiredEventId")
        if isinstance(event_id, str) and event_id:
            promptable_ids.add(event_id)
        promptable_events.append(event)
    payload.scenario_fired_events = promptable_events

    scenario_fired_event_dispositions = payload.scenario_fired_event_dispositions
    if scenario_fired_event_dispositions is not UNSET:
        payload.scenario_fired_event_dispositions = [
            item
            for item in cast(
                list[ScenarioFiredEventDispositionRep],
                scenario_fired_event_dispositions,
            )
            if raw_str(item, "scenario_fired_event_id", "scenarioFiredEventId") in promptable_ids
        ]
    return promptable_ids


def _apply_sfe_dispositions_to_request(payload: DispositionRequest) -> None:
    scenario_fired_events = payload.scenario_fired_events
    scenario_fired_event_dispositions = payload.scenario_fired_event_dispositions
    if scenario_fired_events is UNSET or scenario_fired_event_dispositions is UNSET:
        return
    dispositions_by_id: dict[str, ScenarioFiredEventDispositionRep] = {}
    for disposition in cast(
        list[ScenarioFiredEventDispositionRep],
        scenario_fired_event_dispositions,
    ):
        if not isinstance(disposition, ScenarioFiredEventDispositionRep):
            continue
        disposition_id = raw_str(disposition, "scenario_fired_event_id", "scenarioFiredEventId")
        if isinstance(disposition_id, str) and disposition_id:
            dispositions_by_id[disposition_id] = disposition

    for event in cast(list[ExtendedScenarioFiredEventRep], scenario_fired_events):
        event_id = raw_str(event, "scenario_fired_event_id", "scenarioFiredEventId")
        if not isinstance(event_id, str) or not event_id:
            continue
        maybe_disposition = dispositions_by_id.get(event_id)
        if maybe_disposition is None:
            continue
        event.current_disposition_resolution_code = maybe_disposition.resolution_code
        if maybe_disposition.resolution_comment is not UNSET:
            event.current_disposition_comment = maybe_disposition.resolution_comment
        if maybe_disposition.reason_code is not UNSET:
            event.reason_code = maybe_disposition.reason_code


def _ensure_disposition_response_success(result: Any) -> Any:
    if not isinstance(result, DispositionResponseCollectionRep):
        return result
    items = result.items
    if items is UNSET:
        return result
    failures = [
        item
        for item in cast(list[DispositionResponseRep], items)
        if getattr(item, "success", UNSET) is False
    ]
    if not failures:
        return result
    messages = [
        cast(str, item.message)
        for item in failures
        if isinstance(getattr(item, "message", None), str) and cast(str, item.message)
    ]
    raise AlertOperationError(
        " | ".join(messages) or "The alert disposition could not be completed."
    )


def _first_disposition_response_item(result: Any) -> DispositionResponseRep | None:
    if not isinstance(result, DispositionResponseCollectionRep):
        return None
    items = result.items
    if items is UNSET or not items:
        return None
    return cast(DispositionResponseRep, items[0])


def _disposition_document_field_infos(
    payload: DispositionRequest,
) -> dict[str, EntityFieldInfo]:
    raw_validation = payload.additional_properties.get("documentValidation")
    if not isinstance(raw_validation, Mapping):
        return {}
    field_infos: dict[str, EntityFieldInfo] = {}
    for field_name, config in raw_validation.items():
        if not isinstance(field_name, str) or not field_name:
            continue
        if not isinstance(config, Mapping):
            config = {}
        data_type = cast(str | None, config.get("fieldDataType"))
        logical_data_type = "USER_GROUP" if data_type == "USER_GROUP" else None
        field_infos[field_name] = EntityFieldInfo(
            name=field_name,
            data_type=data_type,
            logical_data_type=logical_data_type,
            allow_multiple_selections=bool(config.get("allowMultipleSelections", False)),
            constraining_list_name=cast(str | None, config.get("constrainingListName")),
            additional_properties=dict(config),
        )
    return field_infos


def _looks_like_user_group_value(value: Any) -> bool:
    if hasattr(value, "to_dict") and type(value).__name__ in {"UserRef", "GroupRef"}:
        return True
    if isinstance(value, Mapping):
        identifier = value.get("id")
        selection_type = value.get("type")
        return isinstance(identifier, str) and selection_type in {"user", "group"}
    if isinstance(value, tuple) and len(value) == 2:
        identifier, selection_type = value
        return isinstance(identifier, str) and selection_type in {"user", "group"}
    if isinstance(value, list) and value:
        return all(_looks_like_user_group_value(item) for item in value)
    return False


def _serialize_disposition_document_fields(
    values: Mapping[str, Any],
    *,
    payload: DispositionRequest,
) -> dict[str, Any]:
    field_infos = _disposition_document_field_infos(payload)
    serialized = serialize_field_values(dict(values), field_infos=field_infos)
    for name, value in list(serialized.items()):
        field_info = field_infos.get(name)
        if isinstance(value, Mapping):
            code = value.get("code")
            if (
                isinstance(code, str)
                and code
                and (field_info is None or field_info.data_type == "REFERENCE_DATA")
            ):
                serialized[name] = code
                continue
        elif hasattr(value, "code"):
            code = getattr(value, "code", None)
            if (
                isinstance(code, str)
                and code
                and (field_info is None or field_info.data_type == "REFERENCE_DATA")
            ):
                serialized[name] = code
                continue
        if _looks_like_user_group_value(value):
            serialized[name] = serialize_user_group_value(value)
    return serialized


def _prepare_disposition_request(
    payload: DispositionRequest,
    *,
    resolved_disposition_id: str,
    applicable: Sequence[Any],
    body: Any | None,
    note: str | None,
    reason_code: str | None,
    document_fields: Mapping[str, Any] | None,
    scenario_fired_event_dispositions: Iterable[
        AlertScenarioDispositionInput
        | ScenarioFiredEventDispositionRep
        | Mapping[str, Any]
        | tuple[str, str]
        | tuple[str, str, str | None]
        | tuple[str, str, str | None, str | None]
    ]
    | None,
    modified_override: bool,
) -> DispositionRequest:
    """Fill a disposition request from the caller's inputs and check its prompts.

    Pure: it reads only its arguments and sends nothing. ``Alert.disposition``
    resolves the disposition, fetches the request template (or takes the
    caller's ``body``), calls this, and sends the result.

    Args:
        payload: The request template or the caller's explicit body.
        resolved_disposition_id: The disposition the request applies.
        applicable: The alert's applicable dispositions, to name the chosen one.
        body: The caller's explicit body, or ``None`` when ``payload`` is the
            service's template.
        note: Disposition note for a prompted disposition.
        reason_code: Disposition reason code for a prompted disposition.
        document_fields: Field values for a document-creating disposition.
        scenario_fired_event_dispositions: Per-SFE productivity inputs.
        modified_override: Whether to bypass the optimistic-lock check.

    Returns:
        The request to send.

    Raises:
        DispositionPromptRequiredError: If the disposition prompts for an input
            the call did not supply.
    """
    if payload.disposition_id is UNSET:
        payload.disposition_id = resolved_disposition_id
    payload = _normalize_disposition_request(payload)
    # Wire the previously-dead modified_override onto the request.
    # It was accepted and documented as an optimistic-lock control but
    # never applied, so callers relying on it got no protection change.
    if modified_override:
        payload.modified_override = True
    if note is not None:
        payload.disposition_note = note
    if reason_code is not None:
        payload.disposition_reason_code = reason_code
    if document_fields is not None:
        from .._generated.alerts.models.disposition_request_document_fields import (
            DispositionRequestDocumentFields,
        )

        serialized_document_fields = _serialize_disposition_document_fields(
            document_fields,
            payload=payload,
        )
        payload.document_fields = DispositionRequestDocumentFields.from_dict(
            serialized_document_fields
        )
    if scenario_fired_event_dispositions is not None:
        payload.scenario_fired_event_dispositions = [
            _as_sfe_disposition(item) for item in scenario_fired_event_dispositions
        ]
    if (
        "alertDispositionName" not in payload.additional_properties
        and payload.disposition_id is not UNSET
    ):
        option = next(
            (
                item
                for item in applicable
                if raw_str(item, "alert_disposition_id", "alertDispositionId", "id")
                == resolved_disposition_id
            ),
            None,
        )
        if option is not None:
            payload.additional_properties["alertDispositionName"] = raw_str(
                option, "alert_disposition_name", "alertDispositionName", "name"
            )
    if (
        "relationshipsLabelsNames" not in payload.additional_properties
        and payload.relationships_labels_name is UNSET
    ):
        payload.additional_properties["relationshipsLabelsNames"] = {}
    if payload.workspaces_and_insights_to_copy is UNSET:
        payload.workspaces_and_insights_to_copy = []
    if bool(payload.prompt_for_document) and payload.new_document is UNSET:
        if payload.document_id is UNSET:
            payload.new_document = True
    # Each missing prompt input raised a plain AlertOperationError, one
    # at a time, although the guides promise DispositionPromptRequiredError with
    # every missing keyword in `missing`. Callers that caught it never did.
    missing: list[str] = []
    if bool(payload.prompt_for_note_flag) and not cast(str | None, payload.disposition_note):
        missing.append("note")
    if bool(payload.prompt_for_reason_flag) and not cast(
        str | None, payload.disposition_reason_code
    ):
        missing.append("reason_code")
    if bool(payload.prompt_for_document):
        # The request template lists the prompted fields with blank
        # values, so "the mapping is non-empty" held before the caller
        # passed anything and the blank template was sent; `missing`
        # never named document_fields. The prompt is satisfied by the
        # caller's `document_fields` or by an explicit body that carries
        # them, never by the template itself.
        document_payload = payload.document_fields
        body_has_fields = (
            body is not None
            and document_payload is not UNSET
            and bool(cast(Any, document_payload).additional_properties)
        )
        if not document_fields and not body_has_fields:
            missing.append("document_fields")
    missing_ids: list[str] = []
    if bool(payload.prompt_for_scenario_fired):
        promptable_ids = _filter_promptable_scenario_fired_events(payload)
        if payload.scenario_fired_event_dispositions is UNSET:
            derived_dispositions = _derive_sfe_dispositions_from_request(payload)
            if derived_dispositions:
                payload.scenario_fired_event_dispositions = derived_dispositions
        if (
            payload.scenario_fired_event_dispositions is UNSET
            or not payload.scenario_fired_event_dispositions
        ):
            missing.append("scenario_fired_event_dispositions")
        else:
            required_ids = promptable_ids or set(_required_sfe_disposition_ids(payload))
            provided_ids = {
                cast(
                    str,
                    raw_get(item, "scenario_fired_event_id", "scenarioFiredEventId"),
                )
                for item in payload.scenario_fired_event_dispositions
                if isinstance(raw_get(item, "scenario_fired_event_id", "scenarioFiredEventId"), str)
            }
            missing_ids = sorted(required_ids - provided_ids)
            if missing_ids:
                missing.append("scenario_fired_event_dispositions")
    # A domain that prompts for scenario-event reasons rejects an entry
    # without one ("The reason code "null" is not valid for the domain"), and
    # the Alerts service creates the prompted document before it checks, so a
    # rejected call left an orphaned investigation behind (live, Viya 2026.10).
    missing_reason_ids: list[str] = []
    if bool(payload.prompt_for_scenario_fired) and bool(
        raw_get(payload, "prompt_for_sfe_reason_flag", "promptForSFEReasonFlag", default=False)
    ):
        entries = payload.scenario_fired_event_dispositions
        if entries is UNSET or not entries:
            # Name the reason now, so one retry with every input is enough.
            missing.append("scenario_fired_event_dispositions.reason_code")
        else:
            missing_reason_ids = sorted(
                str(raw_get(item, "scenario_fired_event_id", "scenarioFiredEventId"))
                for item in entries
                if not raw_str(item, "reason_code", "reasonCode")
            )
            if missing_reason_ids:
                missing.append("scenario_fired_event_dispositions.reason_code")
    if missing:
        details = []
        if missing_ids:
            details.append(f"no entry for scenario fired events {', '.join(missing_ids)}")
        if missing_reason_ids:
            details.append(
                f"no reason_code for scenario fired events {', '.join(missing_reason_ids)}"
            )
        detail = f" ({'; '.join(details)})" if details else ""
        raise DispositionPromptRequiredError(
            f"Disposition {resolved_disposition_id!r} requires "
            f"{', '.join(missing)}{detail}; pass them and call disposition() again. "
            "Nothing was sent.",
            disposition_id=resolved_disposition_id,
            missing=missing,
        )
    if bool(payload.prompt_for_scenario_fired):
        _apply_sfe_dispositions_to_request(payload)
    return payload


class DispositionResponseRecord:
    """Normalized view over a SAS ``DispositionResponseRep`` payload.

    Wraps the generated disposition-response item with clean
    ``X | None`` field types so IDE autocomplete works and ``repr()`` is
    readable. Drop down to :attr:`raw` for the typed generated model.
    """

    __slots__ = ("_raw",)

    def __init__(self, raw: DispositionResponseRep) -> None:
        """Wrap a generated disposition-response item.

        Args:
            raw: Generated ``DispositionResponseRep`` payload to wrap.
        """
        object.__setattr__(self, "_raw", raw)

    @property
    def raw(self) -> DispositionResponseRep:
        """The underlying generated SAS ``DispositionResponseRep`` model."""
        return cast(DispositionResponseRep, object.__getattribute__(self, "_raw"))

    @property
    def version(self) -> int | None:
        """The response version reported by the disposition service."""
        return unset_to_none(self.raw.version)

    @property
    def alert(self) -> AlertRep | None:
        """The updated alert representation returned with the disposition response."""
        return unset_to_none(self.raw.alert)

    @property
    def message(self) -> str | None:
        """The service message describing the disposition outcome, if any."""
        return unset_to_none(self.raw.message)

    @property
    def alert_changed(self) -> bool | None:
        """Whether the disposition changed the alert's server-side state."""
        return unset_to_none(self.raw.alert_changed)

    @property
    def success(self) -> bool | None:
        """Whether the disposition was applied successfully."""
        return unset_to_none(self.raw.success)

    @property
    def alert_id(self) -> str | None:
        """The identifier of the alert this disposition response is for."""
        return unset_to_none(self.raw.alert_id)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the disposition response."""
        return cast(JsonObject, raw_to_python(self.raw.to_dict()))

    def __repr__(self) -> str:
        """Return a concise representation of success, alert id, and message."""
        return (
            f"DispositionResponseRecord(success={self.success}, "
            f"alert_id={self.alert_id!r}, message={self.message!r})"
        )


class AlertDispositionResult(RawBackedHandle):
    """Single-alert view over a disposition response collection."""

    def __init__(
        self,
        *,
        raw: Any,
        alert: Alert,
        requested_disposition_id: str | None = None,
    ) -> None:
        """Wrap a disposition-response collection as a single-alert result.

        Args:
            raw: Raw disposition-response payload returned by the Alerts service.
            alert: The bound alert the disposition was applied to.
            requested_disposition_id: The disposition id requested by the caller,
                used as a fallback when the response omits it.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_requested_disposition_id", requested_disposition_id)
        object.__setattr__(self, "_item", _first_disposition_response_item(raw))
        result_alert = alert
        item = cast(DispositionResponseRep | None, getattr(self, "_item", None))
        if item is not None:
            updated_alert = raw_get(item, "alert")
            if isinstance(updated_alert, AlertRep):
                object.__setattr__(result_alert, "_alert_rep", updated_alert)
        object.__setattr__(self, "_alert", result_alert)

    def __repr__(self) -> str:
        """Return a concise representation of the disposition outcome."""
        parts = [f"success={self.success!r}"]
        if self.disposition_id:
            parts.append(f"disposition_id={self.disposition_id!r}")
        if self.alert_id:
            parts.append(f"alert_id={self.alert_id!r}")
        if self.linked_object_type and self.linked_object_id:
            parts.append(f"linked_object={self.linked_object_type}:{self.linked_object_id}")
        return f"AlertDispositionResult({', '.join(parts)})"

    @property
    def item(self) -> DispositionResponseRecord | None:
        """The disposition-response record for this alert, or ``None`` when absent.

        Returns a handwritten :class:`DispositionResponseRecord` wrapper. Drop
        down to ``.raw`` for the generated ``DispositionResponseRep`` model when
        needed.
        """
        raw_item = cast(DispositionResponseRep | None, object.__getattribute__(self, "_item"))
        return DispositionResponseRecord(raw_item) if raw_item is not None else None

    @property
    def alert(self) -> Alert:
        """The bound alert the disposition was applied to."""
        return cast("Alert", object.__getattribute__(self, "_alert"))

    @property
    def success(self) -> bool | None:
        """Whether the disposition was applied successfully."""
        item = self.item
        if item is None:
            return None
        return raw_bool(item, "success")

    @property
    def message(self) -> str | None:
        """The service message describing the disposition outcome, if any."""
        item = self.item
        if item is None:
            return None
        return raw_str(item, "message")

    @property
    def alert_changed(self) -> bool | None:
        """Whether the disposition changed the alert's server-side state."""
        item = self.item
        if item is None:
            return None
        return raw_bool(item, "alert_changed", "alertChanged")

    @property
    def alert_id(self) -> str | None:
        """The identifier of the dispositioned alert."""
        item = self.item
        if item is not None:
            value = raw_get(item, "alert_id", "alertId")
            if isinstance(value, str) and value:
                return value
        return self.alert.alert_id

    @property
    def disposition_id(self) -> str | None:
        """The identifier of the disposition applied to the alert."""
        return self.alert.alert_disposition_id or cast(
            str | None,
            object.__getattribute__(self, "_requested_disposition_id"),
        )

    @property
    def resolution_code(self) -> str | None:
        """The resolution code of the disposition applied to the alert."""
        return self.alert.alert_disposition_resolution_code

    @property
    def reason_code(self) -> str | None:
        """The reason code recorded with the alert's disposition."""
        return self.alert.disposition_reason_code

    @property
    def note(self) -> str | None:
        """The note recorded with the alert's disposition."""
        return self.alert.disposition_note

    @property
    def linked_object_id(self) -> str | None:
        """The document id of the object linked by the disposition, if any."""
        return self.alert.linked_object_id

    @property
    def linked_object_type(self) -> str | None:
        """The entity type of the object linked by the disposition, if any."""
        return self.alert.linked_object_type

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the disposition result."""
        return {
            "success": self.success,
            "message": self.message,
            "alert_changed": self.alert_changed,
            "alert_id": self.alert_id,
            "disposition_id": self.disposition_id,
            "resolution_code": self.resolution_code,
            "reason_code": self.reason_code,
            "note": self.note,
            "linked_object_id": self.linked_object_id,
            "linked_object_type": self.linked_object_type,
            "alert": self.alert.to_dict(),
        }

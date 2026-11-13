# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alert-disposition records/requirements and the ``AlertDispositionsService`` handle."""

from __future__ import annotations

import builtins
import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import TYPE_CHECKING, Any, ClassVar, cast

from .._entity_metadata import EntityFieldInfo
from .._generated.alerts.models.alert_disposition_rep import AlertDispositionRep
from .._generated.alerts.models.disposition_request import DispositionRequest
from .._generated.alerts.types import UNSET
from .._generated.datahub.models.entity_type_field import EntityTypeField
from .._service_utils import (
    Page,
    bind_many,
    bind_one,
    bind_page,
    paginate,
    paginate_async,
    pythonize,
)
from .._typing import JsonObject
from ..errors import (
    AdminConflictError,
    AdminNotFoundError,
    AdminOperationError,
    ensure_alerts_success,
)
from ..handles import RawBackedHandle, raw_get, raw_int, raw_str, raw_to_python
from ..reference_lists import ReferenceListItemRecord, ReferenceListsService
from ._base import (
    _AdminServiceBase,
    _AlertAdminRecord,
    _bind_with_etag,
    _fill_path_id,
    _first_page,
    _given,
    _given_header,
    _resolve_body,
    _TypedInput,
    _update_conflicts,
)
from ._entity_types import EntityTypeFieldRecord, EntityTypesService

if TYPE_CHECKING:
    from ..api import AlertsAPI


@dataclass(frozen=True, slots=True)
class AlertDispositionInput(_TypedInput):
    """Typed input for creating or replacing an alert disposition.

    ``None`` fields are left unset so the server applies its defaults.

    The alert service requires ``alert_disposition_resolution_code`` on a
    create, though its API definition does not say so. The SDK does not pick
    one for you, because the code decides how every alert closed with this
    disposition is reported: ``AlertDispositionsService.create`` refuses a spec
    without it before sending anything.

    Attributes:
        alert_disposition_name: Display name (required).
        alert_disposition_id: Disposition id; filled from the path on
            ``update`` when omitted.
        alert_disposition_description: Descriptive text.
        alert_disposition_resolution_code: Resolution code applied to the
            alert, such as ``PRODUCTIVE``, ``NON_PRODUCTIVE`` or
            ``INDETERMINATE``. Required on ``create``; the server rejects a
            value it does not know.
        auto_close_days: Days after which the alert auto-closes.
        reroute_queue_prompt_flag: Whether to prompt for a reroute queue.
        reroute_queue_id: Queue the alert is rerouted to.
        auto_activate_minutes: Minutes after which the alert reactivates.
        auto_activate_days: Days after which the alert reactivates.
        auto_activate_score: Score that reactivates the alert.
        auto_activate_delta: Score delta that reactivates the alert.
        auto_activate_percent: Score percentage that reactivates the alert.
        rest_url: REST URL invoked on disposition.
        rest_page_template: Page template opened on disposition.
        document_type: Document type created on disposition.
        document_type_id: That document type's id.
        relationship_name: Relationship created to the new document.
        relationship_type_id: That relationship type's id.
        scenario_disposition_prompt_flag: Whether to prompt per scenario.
        grid_display_flag: Whether the disposition shows in the grid.
        display_order: Ordering among dispositions.
        logical_delete_flag: Whether the disposition is soft-deleted.
        prompt_for_note_flag: Whether to prompt for a note.
        generate_comment_flag: Whether a comment is generated.
        comment_template: Template of the generated comment.
        comment_category: Category of the generated comment.
        scenario_productivity_code: Productivity applied to scenarios.
        queues: Queue assignments, as raw mappings.
        prompt_for_reason_flag: Whether to prompt for a reason.
        solution_id: Owning solution id.
        automation_compatible: Whether automation may apply the disposition.
    """

    _rep_class: ClassVar[type[Any]] = AlertDispositionRep

    alert_disposition_name: str
    alert_disposition_id: str | None = None
    alert_disposition_description: str | None = None
    alert_disposition_resolution_code: str | None = None
    auto_close_days: int | None = None
    reroute_queue_prompt_flag: bool | None = None
    reroute_queue_id: str | None = None
    auto_activate_minutes: int | None = None
    auto_activate_days: int | None = None
    auto_activate_score: int | None = None
    auto_activate_delta: int | None = None
    auto_activate_percent: int | None = None
    rest_url: str | None = None
    rest_page_template: str | None = None
    document_type: str | None = None
    document_type_id: int | None = None
    relationship_name: str | None = None
    relationship_type_id: int | None = None
    scenario_disposition_prompt_flag: bool | None = None
    grid_display_flag: bool | None = None
    display_order: int | None = None
    logical_delete_flag: bool | None = None
    prompt_for_note_flag: bool | None = None
    generate_comment_flag: bool | None = None
    comment_template: str | None = None
    comment_category: str | None = None
    scenario_productivity_code: str | None = None
    queues: Sequence[Mapping[str, Any]] | None = None
    prompt_for_reason_flag: bool | None = None
    solution_id: str | None = None
    automation_compatible: bool | None = None

    def to_payload(self) -> AlertDispositionRep:
        """Return the generated ``AlertDispositionRep`` (``None`` fields stay ``UNSET``)."""
        return cast(AlertDispositionRep, _TypedInput.to_payload(self))


logger = logging.getLogger(__name__)


def _require_resolution_code(spec: AlertDispositionInput | None) -> None:
    """Refuse a typed create that leaves the resolution code unset.

    Args:
        spec: The typed input, or ``None`` when the caller sent a raw body.

    Raises:
        AdminOperationError: When ``spec`` has no
            ``alert_disposition_resolution_code``.
    """
    # The service answers 400 to a create without
    # alertDispositionResolutionCode, though the definition does not mark it
    # required. The SDK does not invent one: the code is how every alert closed
    # with this disposition is counted (productive or not), and a guessed value
    # would skew that reporting silently in production.
    if spec is None or spec.alert_disposition_resolution_code:
        return
    raise AdminOperationError(
        f"Alert disposition {spec.alert_disposition_name!r} needs an "
        "alert_disposition_resolution_code; the alert service requires it on a create",
        remediation=(
            "Pass alert_disposition_resolution_code= with the code alerts closed by this "
            "disposition should carry, such as 'PRODUCTIVE', 'NON_PRODUCTIVE' or "
            "'INDETERMINATE'."
        ),
    )


# The audit fields a disposition PUT must echo from the record it replaces.
# The service compares modifiedTimeStamp as a version; the other three ride
# along because a record read back carries them and the live-verified body=
# path sends them too.
_CARRIED_AUDIT_FIELDS: tuple[tuple[str, str], ...] = (
    ("creation_time_stamp", "creationTimeStamp"),
    ("modified_time_stamp", "modifiedTimeStamp"),
    ("created_by", "createdBy"),
    ("modified_by", "modifiedBy"),
)


def _modified_stamp(record: AlertDispositionOption | None) -> str | None:
    """Return a disposition record's ``modifiedTimeStamp``, or ``None``."""
    if record is None:
        return None
    return raw_str(record.raw, "modified_time_stamp", "modifiedTimeStamp")


def _carry_audit_fields(
    payload: AlertDispositionRep,
    current: AlertDispositionOption | None,
    *,
    label: str,
) -> AlertDispositionRep:
    """Copy the server-owned audit fields of ``current`` into a typed PUT body.

    Args:
        payload: The body built from the caller's typed input.
        current: The disposition as just read, or ``None`` when it is gone.
        label: Names the disposition in the error.

    Returns:
        ``payload`` with the audit fields of ``current`` set.

    Raises:
        AdminNotFoundError: When ``current`` is ``None``.
    """
    # PUT /alertDispositions/{id} answers 400 to a body without
    # modifiedTimeStamp and to one whose stamp is not the record's current one,
    # even with force=True (live-verified 2026-10-20). AlertDispositionInput
    # cannot carry the stamp, so every typed update failed. The stamp comes
    # from the read the update is based on and is never refreshed after a
    # refusal: a fresh stamp would overwrite the edit that moved it.
    if current is None:
        raise AdminNotFoundError(
            f"{label} does not exist",
            status_code=404,
            remediation="Check the disposition id; list() shows every disposition.",
        )
    for attribute, wire in _CARRIED_AUDIT_FIELDS:
        value = raw_str(current.raw, attribute, wire)
        if value is not None:
            setattr(payload, attribute, value)
    return payload


def _stale_stamp_conflict(
    exc: AdminOperationError,
    *,
    carried: str | None,
    latest: AlertDispositionOption | None,
    label: str,
) -> AdminConflictError | None:
    """Return the conflict a refused typed update means, or ``None``.

    The service refuses a stale ``modifiedTimeStamp`` with a plain 400. The
    SDK does not read the message text; it reads the record again and calls
    the refusal a conflict when the stamp it carried is no longer the
    record's.

    Args:
        exc: The error the PUT raised.
        carried: The ``modifiedTimeStamp`` the PUT carried.
        latest: The disposition as read after the refusal, or ``None``.
        label: Names the disposition in the error.

    Returns:
        An ``AdminConflictError`` when the record changed since the read the
        update was based on, else ``None``.
    """
    if exc.status_code != 400 or carried is None:
        return None
    if latest is not None and _modified_stamp(latest) == carried:
        return None
    return AdminConflictError(
        f"{label} changed on the server since it was read (its modifiedTimeStamp moved): "
        "fetch it again, reapply the edit and retry.",
        status_code=exc.status_code,
        error_code=exc.error_code,
        details=exc.details,
        raw=exc.raw,
    )


class AlertDispositionOption(_AlertAdminRecord):
    """Curated record for one alert disposition option and its prompt rules."""

    _hidden_raw_keys = frozenset({"links", "commentTemplate"})

    def __init__(
        self,
        raw: Any,
        *,
        alert_id: str | None = None,
        alerts_api: Any | None = None,
        reference_lists_service: ReferenceListsService | None = None,
        entity_types_service: EntityTypesService | None = None,
    ) -> None:
        """Bind the disposition option, optionally scoped to a specific alert.

        Args:
            raw: Generated alert-disposition payload.
            alert_id: Optional id of the alert this option was fetched for,
                enabling alert-specific requirement lookups.
            alerts_api: Optional generated alerts API used for those lookups.
            reference_lists_service: Optional reference-list service for
                resolving reason lists.
            entity_types_service: Optional entity-type service for resolving
                document types.
        """
        super().__init__(raw)
        object.__setattr__(self, "_alert_id", alert_id)
        object.__setattr__(self, "_alerts_api", alerts_api)
        object.__setattr__(self, "_reference_lists_service", reference_lists_service)
        object.__setattr__(self, "_entity_types_service", entity_types_service)
        object.__setattr__(self, "_cached_request", None)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"id={self.id!r}"]
        if self.name:
            parts.append(f"name={self.name!r}")
        if self.resolution_code:
            parts.append(f"resolution_code={self.resolution_code!r}")
        if self.scenario_productivity_code:
            parts.append(f"scenario_productivity={self.scenario_productivity_code!r}")
        return f"AlertDisposition({', '.join(parts)})"

    @property
    def disposition_id(self) -> str | None:
        """The disposition option's identifier."""
        return raw_str(self.raw, "alert_disposition_id", "alertDispositionId", "id")

    @property
    def id(self) -> str | None:
        """The disposition option's identifier (alias for ``disposition_id``)."""
        return self.disposition_id

    @property
    def name(self) -> str | None:
        """The disposition option's programmatic name."""
        return raw_str(self.raw, "alert_disposition_name", "alertDispositionName", "name")

    @property
    def label(self) -> str | None:
        """The disposition option's display label (alias for ``name``)."""
        return self.name

    @property
    def resolution_code(self) -> str | None:
        """The alert resolution code applied when this disposition is chosen."""
        return raw_str(
            self.raw,
            "alert_disposition_resolution_code",
            "alertDispositionResolutionCode",
            "resolutionCode",
        )

    @property
    def scenario_productivity_code(self) -> str | None:
        """The scenario productivity code recorded for this disposition."""
        return raw_str(
            self.raw,
            "scenario_productivity_code",
            "scenarioProductivityCode",
        )

    @property
    def prompt_for_note(self) -> bool:
        """Whether choosing this disposition prompts the analyst for a note."""
        return bool(raw_get(self.raw, "prompt_for_note_flag", "promptForNoteFlag", default=False))

    @property
    def prompt_for_reason(self) -> bool:
        """Whether choosing this disposition prompts the analyst for a reason."""
        return bool(
            raw_get(self.raw, "prompt_for_reason_flag", "promptForReasonFlag", default=False)
        )

    @property
    def scenario_disposition_prompt(self) -> bool:
        """Whether the analyst is prompted to record which scenarios fired."""
        return bool(
            raw_get(
                self.raw,
                "scenario_disposition_prompt_flag",
                "scenarioDispositionPromptFlag",
                default=False,
            )
        )

    @property
    def automation_compatible(self) -> bool:
        """Whether this disposition can be applied by automated processing."""
        return bool(
            raw_get(
                self.raw,
                "automation_compatible",
                "automationCompatible",
                default=False,
            )
        )

    @property
    def reroute_queue_id(self) -> str | None:
        """The id of the queue an alert is rerouted to under this disposition."""
        return raw_str(self.raw, "reroute_queue_id", "rerouteQueueId")

    @property
    def document_type(self) -> str | None:
        """The document type created when this disposition is applied, if any."""
        return raw_str(self.raw, "document_type", "documentType")

    @property
    def comment_category(self) -> str | None:
        """The comment category recorded with this disposition."""
        return raw_str(self.raw, "comment_category", "commentCategory")

    @property
    def display_order(self) -> int | None:
        """The disposition's sort position in the analyst's option list."""
        return raw_int(self.raw, "display_order", "displayOrder")

    @property
    def auto_close_days(self) -> int | None:
        """Days until the disposition closes the alert; 0 closes it at once.

        ``None`` when the disposition does not close the alert. The built-in
        "Suppress Alert" is one: the alert stays ``ACTIVE``.
        """
        return raw_int(self.raw, "auto_close_days", "autoCloseDays")

    @property
    def logical_delete_flag(self) -> bool:
        """Whether the disposition is soft-deleted.

        ``delete`` on the service is a logical delete: the row stays in every
        listing with this flag set, and it keeps blocking the delete of the
        queue its ``reroute_queue_id`` names.
        """
        return bool(raw_get(self.raw, "logical_delete_flag", "logicalDeleteFlag", default=False))

    def _require_alert_context(self) -> tuple[Any, str]:
        alerts_api = cast(Any | None, getattr(self, "_alerts_api", None))
        alert_id = cast(str | None, getattr(self, "_alert_id", None))
        if alerts_api is None or alert_id is None:
            raise AdminOperationError(
                "Alert-specific disposition requirements are only available for options "
                "fetched from alert.disposition_options() or config.alert_dispositions."
                "for_alert(...)."
            )
        return alerts_api, alert_id

    def request(self, *, force_refresh: bool = False) -> DispositionRequest:
        """Fetch the hydrated disposition request for this alert-bound option.

        The first call reads the request and caches it on the option; later
        calls return the cached request unless ``force_refresh`` is set.

        Args:
            force_refresh: Whether to bypass the cached generated request payload.

        Returns:
            The generated disposition-request payload bound to the current alert.

        Raises:
            AdminOperationError: If the option has no id, or is not bound to an
                alert (fetch it via ``alert.disposition_options()`` or
                ``config.alert_dispositions.for_alert(...)``).
            AlertOperationError: If the Alerts service rejects the request read;
                ``AlertNotFoundError`` when it does not know the alert or the
                disposition.
        """
        cached = cast(DispositionRequest | None, getattr(self, "_cached_request", None))
        if cached is not None and not force_refresh:
            return cached
        disposition_id = self.id
        if not disposition_id:
            raise AdminOperationError("Alert disposition option is missing an id")
        alerts_api, alert_id = self._require_alert_context()
        # The same GET that ``alert.disposition()`` wraps in the alert
        # family raised AdminOperationError here, so one ``except
        # AlertOperationError`` did not cover both reads of the same resource.
        request = ensure_alerts_success(
            alerts_api.get_alert_disposition_request(
                disposition_id=disposition_id,
                alert_id=alert_id,
            )
        )
        request = cast(DispositionRequest, request)
        object.__setattr__(self, "_cached_request", request)
        return request

    async def request_async(self, *, force_refresh: bool = False) -> DispositionRequest:
        """Asynchronously fetch the hydrated disposition request for this option.

        Shares the cache with :meth:`request`: the first call of either awaits
        or sends the read, and later calls of either return the cached request
        unless ``force_refresh`` is set.

        Args:
            force_refresh: Whether to bypass the cached generated request payload.

        Returns:
            The generated disposition-request payload bound to the current alert.

        Raises:
            AdminOperationError: If the option has no id, or is not bound to an
                alert (fetch it via ``alert.disposition_options_async()`` or
                ``config.alert_dispositions.for_alert_async(...)``).
            AlertOperationError: If the Alerts service rejects the request read;
                ``AlertNotFoundError`` when it does not know the alert or the
                disposition.
        """
        cached = cast(DispositionRequest | None, getattr(self, "_cached_request", None))
        if cached is not None and not force_refresh:
            return cached
        disposition_id = self.id
        if not disposition_id:
            raise AdminOperationError("Alert disposition option is missing an id")
        alerts_api, alert_id = self._require_alert_context()
        # See request().
        request = ensure_alerts_success(
            await alerts_api.get_alert_disposition_request_async(
                disposition_id=disposition_id,
                alert_id=alert_id,
            )
        )
        request = cast(DispositionRequest, request)
        object.__setattr__(self, "_cached_request", request)
        return request

    def requirements(self) -> AlertDispositionRequirements:
        """Return alert-bound disposition requirements for this option.

        Returns:
            The requirements of the cached (or freshly read) request.

        Raises:
            AdminOperationError: If the option has no id or is not bound to an
                alert.
            AlertOperationError: If the Alerts service rejects the request read.
        """
        return self._requirements_of(self.request())

    async def requirements_async(self) -> AlertDispositionRequirements:
        """Asynchronously return alert-bound disposition requirements for this option.

        Returns:
            The requirements of the cached (or freshly awaited) request.

        Raises:
            AdminOperationError: If the option has no id or is not bound to an
                alert.
            AlertOperationError: If the Alerts service rejects the request read.
        """
        return self._requirements_of(await self.request_async())

    def _requirements_of(self, request: DispositionRequest) -> AlertDispositionRequirements:
        return AlertDispositionRequirements(
            request,
            reference_lists_service=cast(
                ReferenceListsService | None,
                getattr(self, "_reference_lists_service", None),
            ),
            entity_types_service=cast(
                EntityTypesService | None,
                getattr(self, "_entity_types_service", None),
            ),
        )

    def reason_options(self) -> builtins.list[ReferenceListItemRecord]:
        """Return reason-code options for this alert-bound disposition.

        Returns:
            The unarchived items of the request's reason list; empty when it
            names none.

        Raises:
            AdminOperationError: If the option is not bound to an alert, or no
                reference-list service is bound to read the reason list.
            AlertOperationError: If the Alerts service rejects the request read.
        """
        return self.requirements().reason_options()

    async def reason_options_async(self) -> builtins.list[ReferenceListItemRecord]:
        """Asynchronously return reason-code options for this alert-bound disposition.

        Returns:
            The unarchived items of the request's reason list; empty when it
            names none.

        Raises:
            AdminOperationError: If the option is not bound to an alert, or no
                reference-list service is bound to read the reason list.
            AlertOperationError: If the Alerts service rejects the request read.
        """
        return await (await self.requirements_async()).reason_options_async()

    def document_field_requirements(
        self,
    ) -> builtins.list[AlertDispositionDocumentFieldRequirement]:
        """Return prompted document-field requirements for this disposition.

        Returns:
            One requirement per prompted document field.

        Raises:
            AdminOperationError: If the option is not bound to an alert.
            AlertOperationError: If the Alerts service rejects the request read.
        """
        return self.requirements().document_field_requirements()

    async def document_field_requirements_async(
        self,
    ) -> builtins.list[AlertDispositionDocumentFieldRequirement]:
        """Asynchronously return prompted document-field requirements for this disposition.

        Returns:
            One requirement per prompted document field.

        Raises:
            AdminOperationError: If the option is not bound to an alert.
            AlertOperationError: If the Alerts service rejects the request read.
        """
        return await (await self.requirements_async()).document_field_requirements_async()

    def reference_options(
        self,
        field_name: str,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> builtins.list[ReferenceListItemRecord]:
        """Return valid reference-data options for one prompted document field.

        Args:
            field_name: Prompted document field name to resolve.
            parent_code: Optional explicit parent code for cascading metadata.
            field_values: Optional current field values used to infer cascading
                parent codes.

        Returns:
            Reference-list item options valid for the requested field.

        Raises:
            AdminOperationError: If the option is not bound to an alert, or the
                request prompts for no field of that name.
            AlertOperationError: If the Alerts service rejects the request read.
        """
        return self.requirements().reference_options(
            field_name,
            parent_code=parent_code,
            field_values=field_values,
        )

    async def reference_options_async(
        self,
        field_name: str,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> builtins.list[ReferenceListItemRecord]:
        """Asynchronously return valid reference-data options for one prompted field.

        Args:
            field_name: Prompted document field name to resolve.
            parent_code: Optional explicit parent code for cascading metadata.
            field_values: Optional current field values used to infer cascading
                parent codes.

        Returns:
            Reference-list item options valid for the requested field.

        Raises:
            AdminOperationError: If the option is not bound to an alert, or the
                request prompts for no field of that name.
            AlertOperationError: If the Alerts service rejects the request read.
        """
        return await (await self.requirements_async()).reference_options_async(
            field_name,
            parent_code=parent_code,
            field_values=field_values,
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the disposition option."""
        return {
            "id": self.id,
            "name": self.name,
            "label": self.label,
            "resolution_code": self.resolution_code,
            "scenario_productivity_code": self.scenario_productivity_code,
            "prompt_for_note": self.prompt_for_note,
            "prompt_for_reason": self.prompt_for_reason,
            "scenario_disposition_prompt": self.scenario_disposition_prompt,
            "automation_compatible": self.automation_compatible,
            "reroute_queue_id": self.reroute_queue_id,
            "document_type": self.document_type,
            "comment_category": self.comment_category,
            "display_order": self.display_order,
            "auto_close_days": self.auto_close_days,
            "logical_delete_flag": self.logical_delete_flag,
        }


@dataclass(frozen=True, slots=True)
class AlertDispositionDocumentFieldRequirement:
    """One prompted document-field requirement for an alert disposition."""

    name: str
    data_type: str | None = None
    allow_multiple_selections: bool = False
    constraining_list_name: str | None = None
    default_value: Any = None
    required: bool = False
    _reference_lists_service: ReferenceListsService | None = dataclass_field(
        default=None, repr=False, compare=False
    )
    _field_values: Mapping[str, Any] | None = dataclass_field(
        default=None, repr=False, compare=False
    )
    _cascading_reference_data_filter_by_code: str | None = dataclass_field(
        default=None, repr=False, compare=False
    )
    _cascading_reference_data_filter_by_field: str | None = dataclass_field(
        default=None, repr=False, compare=False
    )

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"name={self.name!r}"]
        if self.data_type:
            parts.append(f"data_type={self.data_type!r}")
        if self.required:
            parts.append("required=True")
        if self.constraining_list_name:
            parts.append(f"constraining_list_name={self.constraining_list_name!r}")
        return f"AlertDispositionDocumentFieldRequirement({', '.join(parts)})"

    def reference_options(
        self,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> builtins.list[ReferenceListItemRecord]:
        """Resolve valid reference-data options for this prompted field.

        Args:
            parent_code: Optional explicit parent code for cascading metadata.
            field_values: Optional current field values used to infer cascading
                parent codes.

        Returns:
            Reference-list item options valid for this prompted field.

        Raises:
            AdminOperationError: If no reference-list service is bound to read
                the field's list.
        """
        if self.constraining_list_name is None:
            return []
        return self._as_field().resolve_reference_options(
            parent_code=parent_code,
            field_values=self._merged_field_values(field_values),
        )

    async def reference_options_async(
        self,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> builtins.list[ReferenceListItemRecord]:
        """Asynchronously resolve valid reference-data options for this prompted field.

        Args:
            parent_code: Optional explicit parent code for cascading metadata.
            field_values: Optional current field values used to infer cascading
                parent codes.

        Returns:
            Reference-list item options valid for this prompted field.

        Raises:
            AdminOperationError: If no reference-list service is bound to read
                the field's list.
        """
        if self.constraining_list_name is None:
            return []
        return await self._as_field().resolve_reference_options_async(
            parent_code=parent_code,
            field_values=self._merged_field_values(field_values),
        )

    def _merged_field_values(
        self, field_values: Mapping[str, Any] | None
    ) -> Mapping[str, Any] | None:
        merged_field_values = dict(self._field_values or {})
        if field_values is not None:
            merged_field_values.update(field_values)
        return merged_field_values or None

    def _as_field(self) -> EntityTypeFieldRecord:
        """Build the field record whose reference lookup this requirement reuses."""
        return EntityTypeFieldRecord(
            EntityTypeField.from_dict({
                "name": self.name,
                "dataType": self.data_type,
                "allowMultipleSelections": self.allow_multiple_selections,
                "constrainingListName": self.constraining_list_name,
                "cascadingReferenceDataFilterByCode": (
                    self._cascading_reference_data_filter_by_code
                ),
                "cascadingReferenceDataFilterByField": (
                    self._cascading_reference_data_filter_by_field
                ),
            }),
            reference_lists_service=self._reference_lists_service,
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the field requirement."""
        return {
            "name": self.name,
            "data_type": self.data_type,
            "allow_multiple_selections": self.allow_multiple_selections,
            "constraining_list_name": self.constraining_list_name,
            "default_value": raw_to_python(self.default_value),
            "required": self.required,
        }


class AlertDispositionRequirements(RawBackedHandle):
    """Alert-bound hydrated requirements for one disposition option."""

    def __init__(
        self,
        raw: DispositionRequest,
        *,
        reference_lists_service: ReferenceListsService | None = None,
        entity_types_service: EntityTypesService | None = None,
    ) -> None:
        """Bind hydrated disposition requirements to their resolving services.

        Args:
            raw: Generated ``DispositionRequest`` payload for the alert-bound
                option.
            reference_lists_service: Optional reference-list service used to
                resolve reason and reference options.
            entity_types_service: Optional entity-type service used to resolve
                document-field requirements.
        """
        object.__setattr__(self, "_raw", raw)
        object.__setattr__(self, "_reference_lists_service", reference_lists_service)
        object.__setattr__(self, "_entity_types_service", entity_types_service)

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = [f"disposition_id={self.disposition_id!r}"]
        if self.document_type_name:
            parts.append(f"document_type={self.document_type_name!r}")
        if self.prompt_for_reason:
            parts.append("prompt_for_reason=True")
        if self.prompt_for_document:
            parts.append("prompt_for_document=True")
        if self.prompt_for_scenario_fired:
            parts.append("prompt_for_scenario_fired=True")
        if self.prompt_for_sfe_reason:
            parts.append("prompt_for_sfe_reason=True")
        return f"AlertDispositionRequirements({', '.join(parts)})"

    @property
    def disposition_id(self) -> str | None:
        """The identifier of the disposition option these requirements describe."""
        return raw_str(self.raw, "disposition_id", "dispositionId")

    @property
    def prompt_for_note(self) -> bool:
        """Whether the analyst is prompted for a note when applying the disposition."""
        return bool(raw_get(self.raw, "prompt_for_note_flag", "promptForNoteFlag", default=False))

    @property
    def prompt_for_reason(self) -> bool:
        """Whether the analyst is prompted for a reason code."""
        return bool(
            raw_get(self.raw, "prompt_for_reason_flag", "promptForReasonFlag", default=False)
        )

    @property
    def prompt_for_document(self) -> bool:
        """Whether the analyst is prompted to complete a document."""
        return bool(raw_get(self.raw, "prompt_for_document", "promptForDocument", default=False))

    @property
    def prompt_for_scenario_fired(self) -> bool:
        """Whether the analyst is prompted to record which scenarios fired."""
        return bool(
            raw_get(self.raw, "prompt_for_scenario_fired", "promptForScenarioFired", default=False)
        )

    @property
    def prompt_for_sfe_reason(self) -> bool:
        """Whether each scenario-fired-event disposition needs a reason code.

        When this is ``True``, give every
        :class:`~sasvi.alerts.AlertScenarioDispositionInput` a ``reason_code``
        from :meth:`reason_options`.
        """
        return bool(
            raw_get(self.raw, "prompt_for_sfe_reason_flag", "promptForSFEReasonFlag", default=False)
        )

    @property
    def document_type_name(self) -> str | None:
        """The name of the document type prompted for by this disposition."""
        return raw_str(self.raw, "document_type_name", "documentTypeName")

    @property
    def document_type_label(self) -> str | None:
        """The label of the document type prompted for by this disposition."""
        return raw_str(self.raw, "document_type_label", "documentTypeLabel")

    @property
    def document_template_name(self) -> str | None:
        """The name of the template used to seed the prompted document."""
        return raw_str(self.raw, "document_template_name", "documentTemplateName")

    @property
    def creates_document(self) -> bool:
        """Whether applying this disposition creates a document."""
        return self.prompt_for_document

    @property
    def reason_reference_list_name(self) -> str | None:
        """The name of the reference list supplying reason-code options."""
        return raw_str(
            self.raw,
            "disposition_reason_reference_table_name",
            "dispositionReasonReferenceTableName",
        )

    def reason_options(self) -> builtins.list[ReferenceListItemRecord]:
        """Return valid alert-level reason-code options for this request.

        Archived items are left out: the Alerts service refuses an archived
        code ("The specified disposition code was archived").

        Returns:
            The unarchived items of the request's reason list; empty when it
            names none or the list does not exist.

        Raises:
            AdminOperationError: If no reference-list service is bound.
        """
        if not self.reason_reference_list_name:
            return []
        reference_list = self._reason_lists().get(name=self.reason_reference_list_name)
        if reference_list is None:
            return []
        return [item for item in reference_list.items.list() if not item.archived]

    async def reason_options_async(self) -> builtins.list[ReferenceListItemRecord]:
        """Asynchronously return valid alert-level reason-code options for this request.

        Leaves archived items out, as :meth:`reason_options` does.

        Returns:
            The unarchived items of the request's reason list; empty when it
            names none or the list does not exist.

        Raises:
            AdminOperationError: If no reference-list service is bound.
        """
        if not self.reason_reference_list_name:
            return []
        reference_list = await self._reason_lists().get_async(name=self.reason_reference_list_name)
        if reference_list is None:
            return []
        return [item for item in await reference_list.items.list_async() if not item.archived]

    def _reason_lists(self) -> ReferenceListsService:
        reference_lists_service = cast(
            ReferenceListsService | None,
            getattr(self, "_reference_lists_service", None),
        )
        if reference_lists_service is None:
            raise AdminOperationError("Reason option lookup requires a bound ReferenceListsService")
        return reference_lists_service

    def document_field_requirement(
        self,
        field_name: str,
    ) -> AlertDispositionDocumentFieldRequirement | None:
        """Return one prompted field requirement by VI field name.

        Args:
            field_name: Prompted document field name to resolve.

        Returns:
            The matching requirement, or ``None`` when that field is not prompted.

        Raises:
            AdminOperationError: If the entity-type lookup the requirements need
                fails.
        """
        for item in self.document_field_requirements():
            if item.name == field_name:
                return item
        return None

    async def document_field_requirement_async(
        self,
        field_name: str,
    ) -> AlertDispositionDocumentFieldRequirement | None:
        """Asynchronously return one prompted field requirement by VI field name.

        Args:
            field_name: Prompted document field name to resolve.

        Returns:
            The matching requirement, or ``None`` when that field is not prompted.

        Raises:
            AdminOperationError: If the entity-type lookup the requirements need
                fails.
        """
        for item in await self.document_field_requirements_async():
            if item.name == field_name:
                return item
        return None

    def document_field_requirements(
        self,
    ) -> builtins.list[AlertDispositionDocumentFieldRequirement]:
        """Return prompted document-field requirements with typed metadata.

        When the request lists no prompted field but prompts for a document,
        the required writable fields of its document type are read instead.

        Returns:
            One requirement per prompted document field.

        Raises:
            AdminOperationError: If the entity-type lookup fails.
        """
        validation, current_values, field_names = self._prompted_fields()
        fallback_entity_fields: dict[str, EntityFieldInfo] = {}
        entity_types_service = self._fallback_entity_types(field_names)
        if entity_types_service is not None:
            entity_type = entity_types_service.get(name=cast(str, self.document_type_name))
            fallback_entity_fields = _required_writable_fields(entity_type)
            if entity_type is not None:
                field_names = list(fallback_entity_fields)
        return self._build_field_requirements(
            field_names, validation, current_values, fallback_entity_fields
        )

    async def document_field_requirements_async(
        self,
    ) -> builtins.list[AlertDispositionDocumentFieldRequirement]:
        """Asynchronously return prompted document-field requirements with typed metadata.

        When the request lists no prompted field but prompts for a document,
        the required writable fields of its document type are read instead.

        Returns:
            One requirement per prompted document field.

        Raises:
            AdminOperationError: If the entity-type lookup fails.
        """
        validation, current_values, field_names = self._prompted_fields()
        fallback_entity_fields: dict[str, EntityFieldInfo] = {}
        entity_types_service = self._fallback_entity_types(field_names)
        if entity_types_service is not None:
            entity_type = await entity_types_service.get_async(
                name=cast(str, self.document_type_name)
            )
            fallback_entity_fields = _required_writable_fields(entity_type)
            if entity_type is not None:
                field_names = list(fallback_entity_fields)
        return self._build_field_requirements(
            field_names, validation, current_values, fallback_entity_fields
        )

    def _prompted_fields(
        self,
    ) -> tuple[Mapping[str, Any], Mapping[str, Any], builtins.list[str]]:
        """Return the request's field validation, its current values and the field names."""
        extras = getattr(self.raw, "additional_properties", {})
        raw_validation = (
            extras.get("documentValidation")
            if isinstance(extras, Mapping)
            else raw_get(self.raw, "document_validation", "documentValidation", default={})
        )
        validation = raw_validation if isinstance(raw_validation, Mapping) else {}
        document_fields = raw_get(self.raw, "document_fields", "documentFields", default={})
        current_fields = (
            document_fields.additional_properties
            if hasattr(document_fields, "additional_properties")
            else document_fields
        )
        current_values = current_fields if isinstance(current_fields, Mapping) else {}
        field_names = list(
            dict.fromkeys([
                *(name for name in current_values if isinstance(name, str) and name),
                *(name for name in validation if isinstance(name, str) and name),
            ])
        )
        return validation, current_values, field_names

    def _fallback_entity_types(self, field_names: builtins.list[str]) -> EntityTypesService | None:
        """Return the service to read the document type through, when the fallback applies."""
        if field_names or not self.prompt_for_document or not self.document_type_name:
            return None
        return cast(
            EntityTypesService | None,
            getattr(self, "_entity_types_service", None),
        )

    def _build_field_requirements(
        self,
        field_names: builtins.list[str],
        validation: Mapping[str, Any],
        current_values: Mapping[str, Any],
        fallback_entity_fields: Mapping[str, EntityFieldInfo],
    ) -> builtins.list[AlertDispositionDocumentFieldRequirement]:
        """Build one requirement per field name from the request and the fallback fields."""
        requirements: builtins.list[AlertDispositionDocumentFieldRequirement] = []
        for field_name in field_names:
            config = validation.get(field_name, {})
            config_mapping = config if isinstance(config, Mapping) else {}
            fallback_field = fallback_entity_fields.get(field_name)
            requirements.append(
                AlertDispositionDocumentFieldRequirement(
                    name=field_name,
                    data_type=raw_str(
                        config_mapping,
                        "fieldDataType",
                        "field_data_type",
                        default=(fallback_field.data_type if fallback_field else None),
                    ),
                    allow_multiple_selections=bool(
                        raw_get(
                            config_mapping,
                            "allowMultipleSelections",
                            "allow_multiple_selections",
                            default=(
                                fallback_field.allow_multiple_selections
                                if fallback_field is not None
                                else False
                            ),
                        )
                    ),
                    constraining_list_name=raw_str(
                        config_mapping,
                        "constrainingListName",
                        "constraining_list_name",
                        default=(
                            fallback_field.constraining_list_name
                            if fallback_field is not None
                            else None
                        ),
                    ),
                    default_value=current_values.get(field_name),
                    required=bool(
                        raw_get(
                            config_mapping,
                            "required",
                            default=(
                                field_name in current_values
                                or (fallback_field.required if fallback_field else False)
                            ),
                        )
                    ),
                    _reference_lists_service=cast(
                        ReferenceListsService | None,
                        getattr(self, "_reference_lists_service", None),
                    ),
                    _field_values=cast(Mapping[str, Any], current_values),
                    _cascading_reference_data_filter_by_code=raw_str(
                        config_mapping,
                        "cascadingReferenceDataFilterByCode",
                        "cascading_reference_data_filter_by_code",
                        default=(
                            fallback_field.cascading_reference_data_filter_by_code
                            if fallback_field is not None
                            else None
                        ),
                    ),
                    _cascading_reference_data_filter_by_field=raw_str(
                        config_mapping,
                        "cascadingReferenceDataFilterByField",
                        "cascading_reference_data_filter_by_field",
                        default=(
                            fallback_field.cascading_reference_data_filter_by_field
                            if fallback_field is not None
                            else None
                        ),
                    ),
                )
            )
        return requirements

    def reference_options(
        self,
        field_name: str,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> builtins.list[ReferenceListItemRecord]:
        """Resolve valid reference-data choices for one prompted field.

        Args:
            field_name: Prompted document field name to resolve.
            parent_code: Optional explicit parent code for cascading metadata.
            field_values: Optional current field values used to infer cascading
                parent codes.

        Returns:
            Reference-list item options valid for the requested field.

        Raises:
            AdminOperationError: If the request prompts for no field of that
                name, or no reference-list service is bound.
        """
        requirement = self.document_field_requirement(field_name)
        if requirement is None:
            raise AdminOperationError(
                f"Disposition request does not define a prompted document field {field_name!r}"
            )
        return requirement.reference_options(
            parent_code=parent_code,
            field_values=field_values,
        )

    async def reference_options_async(
        self,
        field_name: str,
        *,
        parent_code: str | None = None,
        field_values: Mapping[str, Any] | None = None,
    ) -> builtins.list[ReferenceListItemRecord]:
        """Asynchronously resolve valid reference-data choices for one prompted field.

        Args:
            field_name: Prompted document field name to resolve.
            parent_code: Optional explicit parent code for cascading metadata.
            field_values: Optional current field values used to infer cascading
                parent codes.

        Returns:
            Reference-list item options valid for the requested field.

        Raises:
            AdminOperationError: If the request prompts for no field of that
                name, or no reference-list service is bound.
        """
        requirement = await self.document_field_requirement_async(field_name)
        if requirement is None:
            raise AdminOperationError(
                f"Disposition request does not define a prompted document field {field_name!r}"
            )
        return await requirement.reference_options_async(
            parent_code=parent_code,
            field_values=field_values,
        )

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the hydrated requirements."""
        return {
            "disposition_id": self.disposition_id,
            "prompt_for_note": self.prompt_for_note,
            "prompt_for_reason": self.prompt_for_reason,
            "prompt_for_document": self.prompt_for_document,
            "prompt_for_scenario_fired": self.prompt_for_scenario_fired,
            "prompt_for_sfe_reason": self.prompt_for_sfe_reason,
            "document_type_name": self.document_type_name,
            "document_type_label": self.document_type_label,
            "document_template_name": self.document_template_name,
            "creates_document": self.creates_document,
            "reason_reference_list_name": self.reason_reference_list_name,
            "document_field_requirements": [
                item.to_dict() for item in self.document_field_requirements()
            ],
        }


def _required_writable_fields(entity_type: Any) -> dict[str, EntityFieldInfo]:
    """Return a document type's required writable fields by name; empty for ``None``."""
    if entity_type is None:
        return {}
    return {
        cast(str, field.name): field
        for field in entity_type.fields(writable_only=True)
        if field.name and field.required
    }


class AlertDispositionsService(_AdminServiceBase):
    """Service for listing alert disposition options and their requirements."""

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def __init__(
        self,
        *,
        api: Any,
        reference_lists_service: ReferenceListsService | None = None,
        entity_types_service: EntityTypesService | None = None,
    ) -> None:
        """Bind the service to its generated API and helper services.

        Args:
            api: Generated Alerts API namespace used for disposition calls.
            reference_lists_service: Optional reference-list service used to
                resolve reason and reference options.
            entity_types_service: Optional entity-type service used to resolve
                document-field requirements.
        """
        super().__init__(api=api)
        self._reference_lists_service = reference_lists_service
        self._entity_types_service = entity_types_service

    def list(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[AlertDispositionOption]:
        """List alert dispositions as curated option records.

        Reads one page. A WARNING is logged when the server reports more
        dispositions than the page holds and neither ``start`` nor ``limit``
        was passed. :meth:`list_all` reads every page.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound records for one page.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return _first_page(
            self._list_page(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="alert dispositions",
            start=start,
            limit=limit,
            reader="list_all()",
        )

    async def list_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[AlertDispositionOption]:
        """Async variant of :meth:`list`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound records for one page.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return _first_page(
            await self._list_page_async(
                start=start,
                limit=limit,
                sort_by=sort_by,
                filter_=filter_,
                accept_item=accept_item,
            ),
            label="alert dispositions",
            start=start,
            limit=limit,
            reader="list_all_async()",
        )

    def _list_page(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[AlertDispositionOption]:
        """Fetch one page, keeping the server's reported collection count.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound records with the server's total.
        """
        # `list()` bound straight to a list, which threw the collection
        # envelope away. Nothing could then tell a caller that the 10 rows in
        # hand were the first page of 37.
        return bind_page(
            self._invoke(
                self._api.get_dispositions_all,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            ),
            AlertDispositionOption,
        )

    async def _list_page_async(
        self,
        *,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> Page[AlertDispositionOption]:
        """Async variant of :meth:`_list_page`.

        Args:
            start: Optional zero-based page offset.
            limit: Optional page size. The server applies its own default,
                10 rows, when omitted.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            One page of bound records with the server's total.
        """
        return bind_page(
            await self._invoke_async(
                self._api.get_dispositions_all_async,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            ),
            AlertDispositionOption,
        )

    def list_all(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[AlertDispositionOption]:
        """List every one of the dispositions, paging until exhausted.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound records across every page.

        Raises:
            AdminOperationError: When ``batch_size`` is not positive or the
                server rejects a page.
            IncompleteListingError: When the server stops advancing or the
                page cap is reached. The offset to resume from is on the error.
        """
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")
        return list(
            paginate(
                lambda start, limit: self._list_page(
                    start=start, limit=limit, sort_by=sort_by, filter_=filter_
                ),
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.id,
                label="alert dispositions",
            )
        )

    async def list_all_async(
        self,
        *,
        batch_size: int = 100,
        max_items: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
    ) -> builtins.list[AlertDispositionOption]:
        """Async variant of :meth:`list_all`.

        Args:
            batch_size: Page size per request; must be greater than 0.
            max_items: Optional ceiling on the number of records returned.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.

        Returns:
            Bound records across every page.

        Raises:
            AdminOperationError: As for :meth:`list_all`.
            IncompleteListingError: As for :meth:`list_all`.
        """
        if batch_size <= 0:
            raise AdminOperationError("batch_size must be greater than 0")

        async def fetch(start: int, limit: int) -> Page[AlertDispositionOption]:
            return await self._list_page_async(
                start=start, limit=limit, sort_by=sort_by, filter_=filter_
            )

        return [
            record
            async for record in paginate_async(
                fetch,
                page_size=batch_size,
                max_items=max_items,
                id_of=lambda record: record.id,
                label="alert dispositions",
            )
        ]

    def get(self, *, disposition_id: str) -> AlertDispositionOption | None:
        """Fetch one alert disposition by id as a curated option record.

        Args:
            disposition_id: Disposition identifier.

        Returns:
            A curated alert-disposition option record, or ``None`` when not
            found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            AlertDispositionOption | None,
            _bind_with_etag(
                self._invoke(
                    self._api.get_alert_disposition_detailed, disposition_id=disposition_id
                ),
                AlertDispositionOption,
            ),
        )

    async def get_async(self, *, disposition_id: str) -> AlertDispositionOption | None:
        """Asynchronously fetch one alert disposition by id as a curated option record.

        Args:
            disposition_id: Disposition identifier.

        Returns:
            A curated alert-disposition option record with ``etag`` set, or
            ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            AlertDispositionOption | None,
            _bind_with_etag(
                await self._invoke_async(
                    self._api.get_alert_disposition_detailed_async, disposition_id=disposition_id
                ),
                AlertDispositionOption,
            ),
        )

    def create(
        self,
        *,
        spec: AlertDispositionInput | None = None,
        body: Any | None = None,
    ) -> AlertDispositionOption | None:
        """Create an alert disposition.

        The service requires a resolution code on a create. A typed ``spec``
        without ``alert_disposition_resolution_code`` is refused before the
        POST; the SDK does not choose one. A raw ``body`` is sent as is.

        Args:
            spec: Typed disposition input.
            body: Advanced escape hatch: a raw or generated
                ``AlertDispositionRep`` payload sent as is. Mutually exclusive
                with ``spec``.

        Returns:
            The created disposition as a curated option record.

        Raises:
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec has no ``alert_disposition_resolution_code``,
                or the server rejects the call.
        """
        _require_resolution_code(spec if body is None else None)
        payload = _resolve_body(spec=spec, body=body, noun="alert disposition")
        return cast(
            AlertDispositionOption | None,
            bind_one(
                self._invoke(self._api.create_disposition, body=payload), AlertDispositionOption
            ),
        )

    async def create_async(
        self,
        *,
        spec: AlertDispositionInput | None = None,
        body: Any | None = None,
    ) -> AlertDispositionOption | None:
        """Asynchronously create an alert disposition.

        Refuses a spec without a resolution code, as :meth:`create` does.

        Args:
            spec: Typed disposition input.
            body: Raw or generated ``AlertDispositionRep`` payload, mutually
                exclusive with ``spec``.

        Returns:
            The created disposition as a curated option record.

        Raises:
            AdminOperationError: As for :meth:`create`.
        """
        _require_resolution_code(spec if body is None else None)
        payload = _resolve_body(spec=spec, body=body, noun="alert disposition")
        return cast(
            AlertDispositionOption | None,
            bind_one(
                await self._invoke_async(self._api.create_disposition_async, body=payload),
                AlertDispositionOption,
            ),
        )

    def update(
        self,
        *,
        disposition_id: str,
        spec: AlertDispositionInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> AlertDispositionOption | None:
        """Replace an alert disposition by id.

        The service treats the record's ``modifiedTimeStamp`` as a version: it
        refuses a PUT whose body lacks it or carries an old one, whatever
        ``If-Match`` says. With ``spec`` the SDK reads the disposition first
        and copies its ``modifiedTimeStamp``, ``creationTimeStamp``,
        ``createdBy`` and ``modifiedBy`` into the body, so callers never pass
        them. When the server refuses that stamp because the record changed
        after the read, the update raises ``AdminConflictError``; the SDK
        does not retry with a fresh stamp. A raw ``body`` is sent as is and
        must carry the stamp itself.

        Pass ``if_match=record.etag`` from the :meth:`get` the edit is based on
        to guard the whole read-modify-write. Without it the read that
        supplies the stamp (or, with ``body``, a read just before the PUT)
        supplies the ETag, which only covers the time between those two
        requests.

        Args:
            disposition_id: Disposition identifier. Filled into
                ``spec.alert_disposition_id`` when the spec leaves it empty.
            spec: Typed replacement.
            body: Advanced escape hatch: a raw or generated
                ``AlertDispositionRep`` payload sent as is. Mutually exclusive
                with ``spec``.
            if_match: ETag the alert disposition must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and skip the ETag check. Logs a
                WARNING. Wins over ``if_match``. A typed update still carries
                the stamp it just read, which the service checks regardless.

        Returns:
            The updated disposition as a curated option record.

        Raises:
            AdminConflictError: When the alert disposition changed since it was
                read: its ETag moved (HTTP 412, or the SDK's own check), the
                server reports a conflict (HTTP 409), or it refused the carried
                ``modifiedTimeStamp`` (HTTP 400) and the record's stamp has
                moved since the read.
            AdminNotFoundError: When a typed update names a disposition that
                does not exist.
            AdminOperationError: When both or neither of ``spec``/``body`` is
                given, the spec carries a different id, or the server rejects
                the call.
        """
        typed = _fill_path_id(spec, field="alert_disposition_id", value=disposition_id)
        payload = _resolve_body(spec=typed, body=body, noun="alert disposition")
        label = f"alert disposition {disposition_id!r}"
        current: AlertDispositionOption | None = None
        if typed is not None:
            current = self.get(disposition_id=disposition_id)
            payload = _carry_audit_fields(payload, current, label=label)
        precondition = self._guarded_if_match(
            label,
            if_match=if_match,
            force=force,
            # The read that supplied the stamp is the one to guard with.
            current=current,
            fetch=lambda: self._invoke(
                self._api.get_alert_disposition_detailed, disposition_id=disposition_id
            ),
        )
        try:
            with _update_conflicts(label):
                return cast(
                    AlertDispositionOption | None,
                    bind_one(
                        self._invoke(
                            self._api.update_alert_dispositions,
                            disposition_id=disposition_id,
                            body=payload,
                            if_match=_given(precondition, UNSET),
                        ),
                        AlertDispositionOption,
                    ),
                )
        except AdminConflictError:
            raise
        except AdminOperationError as exc:
            carried = _modified_stamp(current)
            if current is None or exc.status_code != 400 or carried is None:
                raise
            conflict = _stale_stamp_conflict(
                exc,
                carried=carried,
                latest=self.get(disposition_id=disposition_id),
                label=label,
            )
            if conflict is None:
                raise
            raise conflict from exc

    async def update_async(
        self,
        *,
        disposition_id: str,
        spec: AlertDispositionInput | None = None,
        body: Any | None = None,
        if_match: str | None = None,
        force: bool = False,
    ) -> AlertDispositionOption | None:
        """Asynchronously replace an alert disposition by id.

        Carries the audit fields into a typed body as :meth:`update` does.

        Args:
            disposition_id: Disposition identifier.
            spec: Typed replacement.
            body: Raw or generated ``AlertDispositionRep`` payload, mutually
                exclusive with ``spec``.
            if_match: ETag the alert disposition must still have, from the ``etag`` of the
                record :meth:`get` returned. Read just before the PUT when
                omitted.
            force: Send no ``If-Match`` and skip the ETag check. Logs a
                WARNING. Wins over ``if_match``. A typed update still carries
                the stamp it just read.

        Returns:
            The updated disposition as a curated option record.

        Raises:
            AdminConflictError: As for :meth:`update`, including a refused
                ``modifiedTimeStamp`` on a record that changed since the read.
            AdminNotFoundError: As for :meth:`update`.
            AdminOperationError: As for :meth:`update`.
        """
        typed = _fill_path_id(spec, field="alert_disposition_id", value=disposition_id)
        payload = _resolve_body(spec=typed, body=body, noun="alert disposition")
        label = f"alert disposition {disposition_id!r}"
        current: AlertDispositionOption | None = None
        if typed is not None:
            current = await self.get_async(disposition_id=disposition_id)
            payload = _carry_audit_fields(payload, current, label=label)
        precondition = await self._guarded_if_match_async(
            label,
            if_match=if_match,
            force=force,
            # The read that supplied the stamp is the one to guard with.
            current=current,
            fetch=lambda: self._invoke_async(
                self._api.get_alert_disposition_detailed_async, disposition_id=disposition_id
            ),
        )
        try:
            with _update_conflicts(label):
                return cast(
                    AlertDispositionOption | None,
                    bind_one(
                        await self._invoke_async(
                            self._api.update_alert_dispositions_async,
                            disposition_id=disposition_id,
                            body=payload,
                            if_match=_given(precondition, UNSET),
                        ),
                        AlertDispositionOption,
                    ),
                )
        except AdminConflictError:
            raise
        except AdminOperationError as exc:
            carried = _modified_stamp(current)
            if current is None or exc.status_code != 400 or carried is None:
                raise
            conflict = _stale_stamp_conflict(
                exc,
                carried=carried,
                latest=await self.get_async(disposition_id=disposition_id),
                label=label,
            )
            if conflict is None:
                raise
            raise conflict from exc

    def delete(self, *, disposition_id: str) -> None:
        """Soft-delete an alert disposition by id.

        The alert service performs a logical delete: the disposition stays in
        :meth:`list` with ``logical_delete_flag`` set and keeps blocking the
        delete of the queue its ``reroute_queue_id`` names. To free that
        queue, update the disposition with no ``reroute_queue_id`` first.
        The SDK runs no referential pre-check of its own.

        Args:
            disposition_id: Disposition identifier.

        Raises:
            AdminNotFoundError: When no disposition has that id (HTTP 404).
            AdminConflictError: When the server reports a conflict (HTTP 409).
            AdminOperationError: When the server refuses the delete for any
                other reason (HTTP 400).
        """
        pythonize(self._invoke(self._api.delete_alert_disposition, disposition_id=disposition_id))

    async def delete_async(self, *, disposition_id: str) -> None:
        """Asynchronously soft-delete an alert disposition by id.

        See :meth:`delete` for what a logical delete leaves behind.

        Args:
            disposition_id: Disposition identifier.

        Raises:
            AdminNotFoundError: As for :meth:`delete`.
            AdminConflictError: As for :meth:`delete`.
            AdminOperationError: As for :meth:`delete`.
        """
        pythonize(
            await self._invoke_async(
                self._api.delete_alert_disposition_async, disposition_id=disposition_id
            )
        )

    def for_alert(
        self,
        *,
        alert_id: str,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[AlertDispositionOption]:
        """List dispositions applicable to one alert as curated option records.

        Args:
            alert_id: Alert identifier.
            user_id: Optional user id for filtering.
            start: Optional zero-based page offset.
            limit: Optional maximum number of items to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Curated alert-disposition option records applicable to the alert.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return bind_many(
            self._invoke(
                self._api.get_dispositions_for_alert,
                alert_id=alert_id,
                user_id=user_id if user_id is not None else UNSET,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            ),
            self._option_binder(alert_id),
        )

    async def for_alert_async(
        self,
        *,
        alert_id: str,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[AlertDispositionOption]:
        """Asynchronously list dispositions applicable to one alert.

        Args:
            alert_id: Alert identifier.
            user_id: Optional user id for filtering.
            start: Optional zero-based page offset.
            limit: Optional maximum number of items to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Curated alert-disposition option records applicable to the alert.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return bind_many(
            await self._invoke_async(
                self._api.get_dispositions_for_alert_async,
                alert_id=alert_id,
                user_id=user_id if user_id is not None else UNSET,
                start=start if start is not None else UNSET,
                limit=limit if limit is not None else UNSET,
                sort_by=sort_by if sort_by is not None else UNSET,
                filter_=filter_ if filter_ is not None else UNSET,
                accept_item=_given_header(accept_item, UNSET),
            ),
            self._option_binder(alert_id),
        )

    def _option_binder(self, alert_id: str) -> Callable[[Any], AlertDispositionOption]:
        """Build the binder that scopes each option to ``alert_id``."""
        return lambda item: AlertDispositionOption(
            item,
            alert_id=alert_id,
            alerts_api=self._api,
            reference_lists_service=self._reference_lists_service,
            entity_types_service=self._entity_types_service,
        )

    def for_strategy(
        self,
        *,
        strategy_id: str,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[AlertDispositionOption]:
        """List dispositions applicable to one strategy.

        Args:
            strategy_id: Strategy identifier.
            user_id: Optional user id for filtering.
            start: Optional zero-based page offset.
            limit: Optional maximum number of items to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound alert-disposition option records applicable to the strategy.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            builtins.list[AlertDispositionOption],
            bind_many(
                self._invoke(
                    self._api.get_dispositions_for_strategy,
                    strategy_id=strategy_id,
                    user_id=user_id if user_id is not None else UNSET,
                    start=start if start is not None else UNSET,
                    limit=limit if limit is not None else UNSET,
                    sort_by=sort_by if sort_by is not None else UNSET,
                    filter_=filter_ if filter_ is not None else UNSET,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                AlertDispositionOption,
            ),
        )

    async def for_strategy_async(
        self,
        *,
        strategy_id: str,
        user_id: str | None = None,
        start: int | None = None,
        limit: int | None = None,
        sort_by: str | None = None,
        filter_: str | None = None,
        accept_item: str | None = None,
    ) -> builtins.list[AlertDispositionOption]:
        """Asynchronously list dispositions applicable to one strategy.

        Args:
            strategy_id: Strategy identifier.
            user_id: Optional user id for filtering.
            start: Optional zero-based page offset.
            limit: Optional maximum number of items to return.
            sort_by: Optional sort expression.
            filter_: Optional filter expression.
            accept_item: Optional accept header override.

        Returns:
            Bound alert-disposition option records applicable to the strategy.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return cast(
            builtins.list[AlertDispositionOption],
            bind_many(
                await self._invoke_async(
                    self._api.get_dispositions_for_strategy_async,
                    strategy_id=strategy_id,
                    user_id=user_id if user_id is not None else UNSET,
                    start=start if start is not None else UNSET,
                    limit=limit if limit is not None else UNSET,
                    sort_by=sort_by if sort_by is not None else UNSET,
                    filter_=filter_ if filter_ is not None else UNSET,
                    accept_item=_given_header(accept_item, UNSET),
                ),
                AlertDispositionOption,
            ),
        )

    def perform(self, *, disposition_id: str, body: Any) -> object | None:
        """Perform a disposition action using a raw/generated payload.

        Args:
            disposition_id: Disposition identifier.
            body: Raw or generated perform payload.

        Returns:
            The generated perform response payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke(
                self._api.create_perform_dispositions, disposition_id=disposition_id, body=body
            )
        )

    async def perform_async(self, *, disposition_id: str, body: Any) -> object | None:
        """Asynchronously perform a disposition action using a raw/generated payload.

        Args:
            disposition_id: Disposition identifier.
            body: Raw or generated perform payload.

        Returns:
            The generated perform response payload.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_async(
                self._api.create_perform_dispositions_async,
                disposition_id=disposition_id,
                body=body,
            )
        )

    def request(
        self,
        *,
        disposition_id: str,
        alert_id: str | None = None,
        domain_id: str | None = None,
        alert_id_multiple: str | None = None,
    ) -> object | None:
        """Fetch the service-generated request payload for a disposition flow.

        Args:
            disposition_id: Disposition identifier.
            alert_id: Optional alert identifier.
            domain_id: Optional domain identifier.
            alert_id_multiple: Optional multi-alert identifier payload.

        Returns:
            The generated request payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            self._invoke_or_none(
                self._api.get_alert_disposition_request,
                disposition_id=disposition_id,
                alert_id=alert_id if alert_id is not None else UNSET,
                domain_id=domain_id if domain_id is not None else UNSET,
                alert_id_multiple=[alert_id_multiple] if alert_id_multiple is not None else UNSET,
            )
        )

    async def request_async(
        self,
        *,
        disposition_id: str,
        alert_id: str | None = None,
        domain_id: str | None = None,
        alert_id_multiple: str | None = None,
    ) -> object | None:
        """Asynchronously fetch the service-generated request payload for a disposition flow.

        Args:
            disposition_id: Disposition identifier.
            alert_id: Optional alert identifier.
            domain_id: Optional domain identifier.
            alert_id_multiple: Optional multi-alert identifier payload.

        Returns:
            The generated request payload, or ``None`` when not found.

        Raises:
            AdminOperationError: When the server rejects the call.
        """
        return pythonize(
            await self._invoke_or_none_async(
                self._api.get_alert_disposition_request_async,
                disposition_id=disposition_id,
                alert_id=alert_id if alert_id is not None else UNSET,
                domain_id=domain_id if domain_id is not None else UNSET,
                alert_id_multiple=[alert_id_multiple] if alert_id_multiple is not None else UNSET,
            )
        )

    def create_request(
        self,
        *,
        disposition_id: str,
        domain_id: str,
        body: Any,
    ) -> object | None:
        """Create a disposition request payload for a specific domain.

        Args:
            disposition_id: Disposition identifier.
            domain_id: Domain identifier.
            body: Raw or generated create-request payload.

        Returns:
            The generated request creation payload.
        """
        return pythonize(
            self._invoke(
                self._api.create_for_alert_disposition_request,
                disposition_id=disposition_id,
                domain_id=domain_id,
                body=body,
            )
        )

    async def create_request_async(
        self,
        *,
        disposition_id: str,
        domain_id: str,
        body: Any,
    ) -> object | None:
        """Asynchronously create a disposition request payload for a specific domain.

        Args:
            disposition_id: Disposition identifier.
            domain_id: Domain identifier.
            body: Raw or generated create-request payload.

        Returns:
            The generated request creation payload.
        """
        return pythonize(
            await self._invoke_async(
                self._api.create_for_alert_disposition_request_async,
                disposition_id=disposition_id,
                domain_id=domain_id,
                body=body,
            )
        )

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alerts the live and perf suites create, and how they are closed again.

Alerts are outside every sweep the suites had (``--fresh`` and ``gc`` know the
config plane; the janitor knew documents), so each run left open alerts whose
actionable ``sdt_person`` document the cleanup registry deleted minutes later.
Every alert now goes through :func:`create_managed_alert`, which registers
:func:`resolve_alert` as its cleanup: disposition it until it is no longer
``ACTIVE``, then delete it through the Data Hub when the tenant allows that.
On a tenant whose ``alerts`` entity type is SOURCE (the usual case) the SDK
refuses that delete, and the closed alert is where cleanup ends.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from sasvi.alerts import ScenarioFiredEventInput
from tests.live_fixtures.session import is_managed_token

from .support import CleanupRegistry, is_absence, object_ref

if TYPE_CHECKING:
    from collections.abc import Iterable

    from sasvi.documents import Document

    from .residual import AlertCreateContext

logger = logging.getLogger(__name__)


def resolve_alert(
    client: Any,
    *,
    alert_id: str | None,
    disposition_ids: Iterable[str],
    delete: bool = True,
) -> str | None:
    """Close the alert `alert_id` and, when the tenant allows it, delete it.

    An alert that is no longer ``ACTIVE`` (the test closed it itself) is not
    dispositioned again. Otherwise every id in `disposition_ids` is tried in
    order until the alert reads back as not ``ACTIVE``. An accepted
    disposition does not mean a closed alert: "Suppress Alert" and a
    rerouting disposition both leave it ``ACTIVE``. When no candidate closes
    it, an ``AssertionError`` listing every attempt is raised, never a silent
    return. With `delete`, the dispositioned alert is then
    deleted through the Data Hub unless its entity type is SOURCE, which the
    Data Hub cannot delete; a 403/404 means the tenant does not let this
    user delete alerts and is logged as a WARNING, any other failure is
    raised.

    Returns the disposition id that closed the alert, or ``None`` when it was
    already closed or no longer exists.
    """
    # The suite's cleanup stopped at the first accepted disposition, which on
    # the PI tenant was "Suppress Alert". Fifteen alerts stayed ACTIVE in an
    # analyst queue after their records were deleted, and an alert whose
    # record is gone can never be dispositioned again.
    # The perf helper returned on the first exception, so an alert the
    # benchmark created could stay open with no trace; the live suite had no
    # cleanup at all. Every failure is reported, and nothing is swallowed.
    if not alert_id:
        return None
    alert = client.alerts.get(alert_id=alert_id)
    if alert is None:
        return None
    used: str | None = None
    if _is_active(alert):
        attempts: list[str] = []
        for disposition_id in disposition_ids:
            try:
                alert.disposition(disposition_id=disposition_id)
            except Exception as exc:  # noqa: BLE001 - try the next one; reported below
                attempts.append(f"{disposition_id}: {type(exc).__name__}: {exc}")
                continue
            refreshed = client.alerts.get(alert_id=alert_id)
            if refreshed is None:
                return disposition_id
            alert = refreshed
            if not _is_active(alert):
                used = disposition_id
                break
            attempts.append(f"{disposition_id}: accepted, but the alert is still ACTIVE")
        else:
            raise AssertionError(
                f"Alert {alert_id} is still open; no disposition resolved it:\n"
                + "\n".join(attempts or ["no disposition ids were available"])
            )
    # Alerts are a SOURCE entity type on a standard tenant, which the
    # SDK refuses to delete before any request is sent. Every created alert's
    # cleanup failed on that refusal after it had already closed the alert.
    if delete and alert.fetch_entity_type_mode() == "SOURCE":
        logger.info("alert %s is closed; its SOURCE entity type cannot be deleted", alert_id)
    elif delete:
        try:
            alert.delete()
        except Exception as exc:
            if not is_absence(exc):
                raise
            logger.warning(
                "alert %s was dispositioned but stays in the tenant: this user may not "
                "delete alerts (%s: %s)",
                alert_id,
                type(exc).__name__,
                exc,
            )
    return used


def _is_active(alert: Any) -> bool:
    """True unless the alert reads back with a status other than ``ACTIVE``."""
    status = getattr(alert, "alert_status_id", None)
    return status is None or str(status).upper() == "ACTIVE"


def register_alert_cleanup(
    cleanup: CleanupRegistry,
    client: Any,
    *,
    alert_id: str,
    disposition_ids: Iterable[str],
) -> str:
    """Register :func:`resolve_alert` for `alert_id` and return the cleanup label."""
    label = f"resolve-alert:{alert_id}"
    ids = tuple(disposition_ids)
    cleanup.add(label, lambda: resolve_alert(client, alert_id=alert_id, disposition_ids=ids))
    return label


def create_managed_alert(
    client: Any,
    context: AlertCreateContext,
    actionable_document: Document,
    *,
    score: int,
    trigger_text: str,
    cleanup: CleanupRegistry,
) -> Any:
    """Create an alert on `actionable_document` and register its resolution.

    `trigger_text` must be a managed token (``sdt_token(...)``): the janitor
    reclaims alerts by it and residual discovery skips them by it.
    """
    # Four live tests passed ``sdt_token("alert-...")``, which no
    # managed prefix matches, so neither the janitor nor residual discovery
    # recognised their alerts as the suite's own.
    assert is_managed_token(trigger_text), f"{trigger_text!r} is not a managed token"
    created_event = client.alerts.create(
        domain_id=context.domain_id,
        actionable_entity=actionable_document,
        scenario_fired_events=[
            ScenarioFiredEventInput.for_entity(
                scenario_id=context.scenario_ref,
                entity=(actionable_document.document_type, actionable_document.document_id),
                scenario_name=context.scenario_name or context.scenario_ref,
                score=score,
                recommended_queue_id=context.active_queue_id,
                contributing_objects=[object_ref(actionable_document)],
            )
        ],
        score=score,
        recommended_queue_id=context.active_queue_id,
        alert_trigger_text=trigger_text,
        alert_origin_code="DEFAULT",
        generate_ids=True,
    )
    alert = created_event.alert(wait=True, timeout=20.0, poll_interval=1.0)
    assert alert is not None
    assert alert.document_id is not None
    register_alert_cleanup(
        cleanup, client, alert_id=alert.document_id, disposition_ids=context.disposition_ids
    )
    return alert


__all__ = ["create_managed_alert", "register_alert_cleanup", "resolve_alert"]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live alert tests over residual discovery.

Alert domains/queues/dispositions/scenarios are not API-creatable (see the
deliberate exclusions in ``tests/live_fixtures/manifest.yaml``), so these
tests run on the read-only residual fixtures from ``tests/live/conftest.py``
(``existing_alert``, ``prompted_disposition``, ``alert_create_context``) and
self-guard at test time instead of relying on session-start write probes. On
a tenant with zero alerts every test skips with a machine-readable
``residual-missing:`` reason. The actionable entity for alert-create flows
prefers the manifest's ``sdt_person`` (via ``alert_create_context``).

Every alert a test creates goes through ``alert_hygiene.create_managed_alert``,
which registers its disposition-and-delete cleanup; writes that change an
alert's state (checkout, disposition) run on alerts the suite created, never
on the residual alert.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import pytest

from sasvi import WorkspaceHandle, WorkspaceNode, WorkspaceRelationship
from sasvi._generated.alerts.models.alert_disposition_rep import AlertDispositionRep
from sasvi.alerts import (
    AlertDispositionResult,
    AlertHistoryAction,
    AlertingEvent,
    AlertScenarioDispositionInput,
    AlertScorecard,
    AlertVersionSummary,
    ScenarioFiredEvent,
    ScenarioFiredEventDetail,
)
from sasvi.errors import AdminOperationError, AlertOperationError, DocumentOperationError
from sasvi.insights import InsightCell
from tests import shared_loop

from . import residual
from .alert_hygiene import create_managed_alert
from .support import create_disposition_document_fields

if TYPE_CHECKING:
    from collections.abc import Callable

    from sasvi.documents import Document

logger = logging.getLogger(__name__)

# live-waiver: ContributingObjectInput -- the alert-create path below passes an
# ObjectRef, which the service coerces into this input on the way to the wire;
# the resulting request is what the live test asserts.
# live-waiver: AlertActionsService.perform, AlertDispositionsService.perform,
# AlertDispositionsService.create_request, AlertDispositionsService.create_request_async --
# the raw service entry points take a request body the caller assembled; the
# alert handle's perform_action and disposition below build that body and send
# the same POSTs. The body assembly is pinned offline in tests/test_runtime.py.
# live-waiver: AlertsService.ingest, AlertsService.ingest_async, AlertsService.ingest_preview,
# AlertsService.create_preview -- ingest posts alerting events that the tenant
# routes through a scenario; the shared tenant has no scenario the suite may
# fire, and a preview sends nothing. The payloads are pinned in tests/test_capabilities.py.
# live-waiver: AlertsPackageService.import_package, AlertsPackageService.import_package_job --
# an alert package import rewrites the tenant's alert configuration; no sdt_
# package fixture exists and the import is not undoable. Pinned offline in
# tests/test_admin_service_wrappers.py.
# live-waiver: AlertsPackageService.import_package_async,
# AlertsPackageService.import_package_job_async -- the coroutine twins of the two
# imports above send the same POSTs; pinned offline in tests/test_async_parity_twins.py.
# live-waiver: ScenarioFiredEvent.rate_productivity, ScenarioFiredEvent.rate_productivity_async --
# writes an analyst rating
# onto a scenario-fired event; the rating vocabulary the tenant accepts was not
# readable in the 2026-10 audit fix phase, which had no tenant, so the call is
# pinned offline in tests/test_alerts_coverage.py until a live run can record it.
# The async twin's checkout, rating and check-in are pinned offline in
# tests/test_alert_rate_productivity_checkout.py.
pytestmark = [pytest.mark.live]

#: Stable prefix for skip reasons when a write path turns out unsupported.
NOT_SUPPORTED_PREFIX = "not-supported:"


def _disposition_items(result: object) -> list[dict[str, object]]:
    if isinstance(result, list):
        items: list[dict[str, object]] = []
        for item in result:
            if hasattr(item, "raw_dict"):
                payload = item.raw_dict()
            elif hasattr(item, "to_dict"):
                payload = item.to_dict()
            elif isinstance(item, dict):
                payload = item
            else:
                continue
            if isinstance(payload, dict):
                items.append(payload)
        return items
    if isinstance(result, AlertDispositionRep):
        payload = result.to_dict()
    elif hasattr(result, "to_dict"):
        payload = result.to_dict()
    else:
        return []
    items = payload.get("items")
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def _all_disposition_ids(result: object) -> list[str]:
    ids: list[str] = []
    for item in _disposition_items(result):
        for key in ("alertDispositionId", "id", "dispositionId"):
            value = item.get(key)
            if isinstance(value, str) and value:
                ids.append(value)
                break
    return ids


def _count_actions(alert: Any, action_type: str) -> int:
    return sum(1 for action in alert.audit.actions(limit=100) if action.action_type == action_type)


@pytest.mark.live_read
def test_live_alert_raw_payloads_are_the_models_they_claim(
    live_client: Any, existing_alert: Any
) -> None:
    """`raw` is the document, `alert_raw` is the Alerts-service payload.

    Offline tests build both payloads from fixtures. Only a tenant proves the
    two really are different shapes coming off the wire, which is the reason one
    accessor could not honestly serve both.
    """
    from sasvi._generated.datahub.models.enriched_document import EnrichedDocument
    from sasvi.documents import Document

    # Fetched through the Alerts API, so this one carries an AlertRep.
    alert = live_client.alerts.get(alert_id=existing_alert.document_id)
    assert alert is not None
    assert isinstance(alert, Document)
    assert isinstance(alert.raw, EnrichedDocument)
    assert alert.alert_raw is not None

    # The substitution the Document inheritance promises, against real payloads.
    def entity_of(document: Document) -> Any:
        return document.raw.object_type_name

    assert entity_of(alert) == "alerts"
    assert entity_of(existing_alert) == "alerts"

    alert_keys = alert.alert_raw_dict()
    assert alert_keys is not None
    assert alert_keys["alertId"] == existing_alert.document_id
    # raw_dict follows raw, so it is the document payload, not the alert one.
    assert alert.raw_dict() == alert.raw.to_dict()
    assert alert.raw_dict() != alert_keys

    # Reached through Data Hub alone: no AlertRep, and `raw` is still valid.
    via_documents = live_client.documents.get(
        entity_type_name="alerts", document_id=existing_alert.document_id
    )
    assert via_documents is not None
    assert isinstance(via_documents.raw, EnrichedDocument)


@pytest.mark.live_read
@pytest.mark.smoke
def test_live_existing_alert_read_paths(live_client: Any, existing_alert: Any) -> None:
    reloaded = live_client.alerts.get(alert_id=existing_alert.document_id)
    assert reloaded is not None
    assert reloaded.document_id == existing_alert.document_id
    domain_id = reloaded.fields.get("domain_id")
    queue_id = reloaded.fields.get("queue_id")
    actionable_entity_type = reloaded.fields.get("actionable_entity_type_nm")
    actionable_entity_id = reloaded.fields.get("actionable_entity_id")
    assert isinstance(domain_id, str) and domain_id
    assert isinstance(queue_id, str) and queue_id
    assert isinstance(actionable_entity_type, str) and actionable_entity_type
    assert isinstance(actionable_entity_id, str) and actionable_entity_id

    dispositions = live_client.admin.alert_dispositions.for_alert(
        alert_id=existing_alert.document_id
    )
    disposition_items = _disposition_items(dispositions)
    if not disposition_items:
        # Disposition options are strategy configuration; a tenant whose alert
        # strategy defines none is a capability gap, not an SDK failure. The
        # read paths above have already been asserted.
        pytest.skip("alert has no disposition options configured on this tenant")
    for item in disposition_items:
        assert any(
            isinstance(item.get(key), str) and bool(str(item.get(key)).strip())
            for key in ("alertDispositionId", "id", "dispositionId")
        )
        for label_key in ("name", "label", "alertDispositionNm", "dispositionName"):
            if label_key in item and item[label_key] is not None:
                assert str(item[label_key]).strip()
    assert _all_disposition_ids(dispositions)


@pytest.mark.live_read
def test_live_scenario_fired_event_read_paths(
    live_client: Any, alert_with_scenario_events: Any
) -> None:
    """Read every scenario-fired-event path, on an alert that has some.

    These assertions used to sit inside the two alert read tests, against
    whatever alert the residual discovery happened to pick. Whether any alert
    on a tenant carries scenario-fired events is tenant data, so when this
    tenant's alerts stopped carrying them both tests failed for a reason that
    had nothing to do with the paths they cover. The fixture now finds an alert
    that has them, and skips with a named reason when none does.
    """
    alert = alert_with_scenario_events
    actionable_entity_type = alert.fields.get("actionable_entity_type_nm")
    actionable_entity_id = alert.fields.get("actionable_entity_id")

    events = alert.scenario_fired_events.list(limit=10)
    assert events
    event = alert.scenario_fired_events.get(scenario_fired_event_id=events[0].id)
    assert event is not None

    # The async twins read the same events, options and reasons.
    async_events = shared_loop.run(alert.scenario_fired_events.list_async(limit=10))
    assert [item.id for item in async_events] == [item.id for item in events]
    async_event = shared_loop.run(
        alert.scenario_fired_events.get_async(scenario_fired_event_id=events[0].id)
    )
    assert async_event is not None
    assert async_event.id == event.id
    options = event.productivity_options()
    async_options = shared_loop.run(event.productivity_options_async())
    assert [option.code for option in async_options] == [option.code for option in options]
    assert [item.code for item in shared_loop.run(async_options[0].reasons_async())] == [
        item.code for item in options[0].reasons()
    ]

    refreshed_event = event.refresh()
    assert refreshed_event.id == event.id
    assert refreshed_event.scenario_fired_entity_id is not None
    assert refreshed_event.scenario_fired_entity_type is not None
    assert refreshed_event.score is not None
    assert refreshed_event.scenario_id is not None or refreshed_event.scenario_name is not None

    detail = events[0].details()
    assert isinstance(detail, ScenarioFiredEventDetail)
    assert detail.id == events[0].id
    assert isinstance(events[0].get_replicated_objects(limit=5), list)

    contributors = refreshed_event.get_contributing_objects(limit=10)
    assert contributors is not None
    # Unlike the alert-create tests (which control their contributing
    # document), a discovered alert's contributors may since have been
    # deleted (e.g. an earlier run's cleaned-up actionable document), so
    # shape assertions only apply to the contributors that survive.
    well_formed_contributors = [
        document
        for document in contributors
        if getattr(document, "document_id", None) is not None
        and getattr(document, "document_type", None) is not None
    ]
    matching_contributors = [
        document
        for document in well_formed_contributors
        if getattr(document, "document_type", None) == actionable_entity_type
    ]
    if matching_contributors:
        assert any(
            getattr(document, "document_id", None) == actionable_entity_id
            for document in matching_contributors
        )
    del live_client


@pytest.mark.live_read
def test_live_existing_alert_audit_scorecard_and_events(
    live_client: Any, existing_alert: Any
) -> None:
    """Read the alert-service audit trail, scorecards, SFE details and events.

    Everything here is a GET against the residual alert, so the assertions are
    about shape and identity: a discovered alert may have no history yet. When
    it has, the surrogate key (read from the item's self link) must round-trip
    through the by-key endpoint.
    """
    alert = live_client.alerts.get(alert_id=existing_alert.document_id)
    assert alert is not None

    actions = alert.audit.actions(limit=5)
    assert isinstance(actions, list)
    assert all(isinstance(action, AlertHistoryAction) for action in actions)
    if actions:
        first = actions[0]
        assert first.action_type is not None or first.action is not None
        # VI 11.1 exposes the surrogate key only through the item's self link,
        # and only actions with a detail record carry one: CHECKOUT/CHECKIN
        # rows have neither links nor items (live-verified 2026-09-13). The
        # by-key round trip is asserted on the first keyed action.
        keyed = next((action for action in actions if action.action_sk is not None), None)
        if keyed is not None:
            detailed = alert.audit.action(action_sk=keyed.action_sk)
            assert detailed is not None
            assert detailed.action_sk == keyed.action_sk
            assert detailed.action_type == keyed.action_type

    try:
        action_types = alert.audit.action_types()
    except AlertOperationError as exc:
        # Some tenants answer 500 on /history/actionTypes (live-verified on
        # VI 11.1); the wrapper is still exercised offline.
        logging.getLogger(__name__).warning("actionTypes unavailable on this tenant: %s", exc)
    else:
        assert isinstance(action_types, list)
        assert all(item.name or item.label for item in action_types)

    versions = alert.audit.versions()
    assert versions
    assert isinstance(versions[0], AlertVersionSummary)
    assert versions[0].alert_id == alert.document_id
    assert versions[0].version is not None

    card = alert.scorecard()
    assert isinstance(card, AlertScorecard)
    assert card.score is not None
    for block in card.entity_scenarios:
        for event in block.scenarios:
            assert isinstance(event, ScenarioFiredEvent)

    listed = live_client.alerts.events.list(alert_id=alert.document_id, limit=5)
    assert listed
    assert all(event.alert_id == alert.document_id for event in listed)

    current_event_id = alert.current_alerting_event_id
    assert current_event_id is not None
    current = live_client.alerts.events.get(event_id=current_event_id)
    assert isinstance(current, AlertingEvent)
    assert current.id == current_event_id
    assert isinstance(current.scores(), list)
    assert current.scorecard().score is not None


@pytest.mark.live_data
def test_live_created_alert_reversible_actions(
    live_client: Any,
    alert_create_context: residual.AlertCreateContext,
    actionable_document: Document,
    cleanup_registry: Any,
    sdt_token: Callable[..., str],
) -> None:
    """CHECKOUT then CHECKIN on an alert this test created, each read back.

    This used to run on the residual alert, a real tenant record an analyst may
    be working on. The read-backs are the checkout user on the refreshed alert
    and the audit trail, which gains one CHECKOUT and one CHECKIN row.
    """
    # ``checkout_result is not None`` passed on any 2xx body, and the
    # action landed on a shared alert the suite did not own.
    alert = create_managed_alert(
        live_client,
        alert_create_context,
        actionable_document,
        score=50,
        trigger_text=sdt_token("sdk-live-alert-reversible"),
        cleanup=cleanup_registry,
    )
    checkouts_before = _count_actions(alert, "CHECKOUT")
    checkins_before = _count_actions(alert, "CHECKIN")
    # Self-guarding write probe: a typed rejection is a capability gap.
    try:
        checkout_result = alert.perform_action(action_type="CHECKOUT")
    except AlertOperationError as exc:
        pytest.skip(f"{NOT_SUPPORTED_PREFIX} alert-reversible-actions: {exc}")
    assert checkout_result is not None
    alert.refresh()
    assert alert.checkout_user_id, "CHECKOUT must leave the alert checked out to a user"
    assert _count_actions(alert, "CHECKOUT") == checkouts_before + 1

    checkin_result = alert.perform_action(action_type="CHECKIN")
    assert checkin_result is not None
    alert.refresh()
    assert not alert.checkout_user_id, "CHECKIN must release the checkout"
    assert _count_actions(alert, "CHECKIN") == checkins_before + 1


@pytest.mark.live_data
def test_live_existing_alert_invalid_disposition_raises(
    existing_alert: Any,
    sdt_token: Callable[..., str],
) -> None:
    with pytest.raises(AlertOperationError):
        existing_alert.disposition(disposition_id=f"missing-{sdt_token('disposition')}")
    # The native async twin reads the same listing and refuses before any write.
    with pytest.raises(AlertOperationError):
        shared_loop.run(
            existing_alert.disposition_async(disposition_id=f"missing-{sdt_token('disposition')}")
        )


@pytest.mark.live_data
def test_live_alert_disposition_option_requirements_and_prompted_flow(
    live_client: Any,
    live_settings: Any,
    alert_create_context: residual.AlertCreateContext,
    prompted_disposition: residual.PromptedDisposition,
    actionable_document: Document,
    cleanup_registry: Any,
    sdt_token: Callable[..., str],
) -> None:
    alert = create_managed_alert(
        live_client,
        alert_create_context,
        actionable_document,
        score=75,
        trigger_text=sdt_token("sdk-live-alert-prompted"),
        cleanup=cleanup_registry,
    )
    option = next(
        (
            item
            for item in alert.disposition_options()
            if item.id == prompted_disposition.disposition_id
        ),
        None,
    )
    if option is None:
        pytest.skip(residual.skip_reason("prompted-disposition-option-on-created-alert"))

    try:
        requirements = option.requirements()
        assert option.request() is not None
    except (AlertOperationError, AdminOperationError) as exc:
        # A solution disposition may require a relationship between its target
        # document type and the actionable entity that the sdt_ fixture does not
        # have (PI tenant: "No relationship was found between the entities
        # 'investigation' and 'sdt_person'"). That is tenant shape, not a bug.
        # Any other failure is a real error and must fail the test.
        text = " ".join((str(exc), *exc.details))
        if "No relationship was found" not in text:
            raise
        pytest.skip(f"{NOT_SUPPORTED_PREFIX} prompted-disposition-request: {exc}")
    assert requirements.disposition_id == option.id
    assert requirements.to_dict()["disposition_id"] == option.id
    assert option.to_dict()["id"] == option.id

    reason_options = option.reason_options()
    if requirements.prompt_for_reason:
        assert reason_options
        assert all(item.code for item in reason_options)

    field_requirements = option.document_field_requirements()

    # The async twins send the request read again and resolve the same options.
    assert shared_loop.run(option.request_async(force_refresh=True)) is not None
    async_requirements = shared_loop.run(option.requirements_async())
    assert async_requirements.disposition_id == option.id
    assert [item.code for item in shared_loop.run(option.reason_options_async())] == [
        item.code for item in reason_options
    ]
    assert [item.name for item in shared_loop.run(option.document_field_requirements_async())] == [
        item.name for item in field_requirements
    ]
    document_fields = None
    if requirements.prompt_for_document:
        if field_requirements:
            assert requirements.to_dict()["document_field_requirements"]
            assert all(field.to_dict()["name"] for field in field_requirements)
            document_fields = create_disposition_document_fields(
                requirements,
                username=live_settings.username,
                seed=sdt_token("disposition-doc"),
            )
        elif requirements.document_type_name in (None, "investigation"):
            # The token led the name's tail, and the janitor matches a
            # managed prefix at the start of the label, so these investigations
            # were never reclaimed. The token now opens the name.
            token = sdt_token()
            document_fields = {
                "investigation_name": f"{token} investigation from live alert test",
                "investigation_summary": (
                    "This investigation was created by the live alert prompted disposition test."
                ),
            }
        else:
            pytest.skip(
                f"{NOT_SUPPORTED_PREFIX} prompted-disposition-document-fields "
                f"({requirements.document_type_name}): no field requirements to synthesize"
            )

    if prompted_disposition.reference_field_name is not None:
        reference_options = option.reference_options(prompted_disposition.reference_field_name)
        assert reference_options
        assert all(item.code for item in reference_options)
        async_reference_options = shared_loop.run(
            option.reference_options_async(prompted_disposition.reference_field_name)
        )
        assert [item.code for item in async_reference_options] == [
            item.code for item in reference_options
        ]
    # A domain that prompts for scenario-event reasons refuses an entry without
    # one; the reasons come from the same list as the alert's.
    sfe_reason = None
    if requirements.prompt_for_sfe_reason:
        assert reason_options
        sfe_reason = next(
            (item.code for item in reason_options if str(item.code).lower() == "indeterminate"),
            reason_options[0].code,
        )
    sfe_inputs = [
        AlertScenarioDispositionInput(
            scenario_fired_event=event.id,
            resolution_code="INDETERMINATE",
            comment=(f"Prompted SFE {sdt_token('sfe')}" if index == 0 else None),
            reason_code=sfe_reason,
        )
        for index, event in enumerate(alert.scenario_fired_events.list(limit=20))
        if event.id is not None
    ]

    # A prompted disposition can create a document (an investigation on
    # the PI tenant) and link it to the actionable record. That link made the
    # record's LIFO delete fail with "has relationships to other objects", so
    # the run leaked both. Links that appear after this point are removed, and
    # their other end deleted, before the record's own cleanup runs.
    links_before = {link.id for link in actionable_document.relationships.list()}

    def _drop_disposition_links() -> None:
        for link in actionable_document.relationships.list():
            if link.id in links_before or link.from_object_type_name == "alerts":
                continue
            actionable_document.relationships.remove(relationship_link_id=link.id)
            if link.from_object_type_name and link.from_object_id:
                created = live_client.documents.get(
                    entity_type_name=link.from_object_type_name,
                    document_id=link.from_object_id,
                )
                created.delete()

    cleanup_registry.add(
        f"disposition-links:{actionable_document.document_id}", _drop_disposition_links
    )

    result = alert.disposition(
        disposition_id=option.id,
        note=f"Prompted note {sdt_token('disposition-note')}",
        reason_code=reason_options[0].code if reason_options else None,
        document_fields=document_fields or None,
        scenario_fired_event_dispositions=sfe_inputs or None,
    )
    payload = result.to_dict()
    assert payload["success"] is True
    assert payload["disposition_id"] == option.id
    assert result.alert is alert
    assert result.alert_changed is True
    assert result.alert_id == alert.document_id
    assert result.message
    assert result.raw_dict()["items"][0]["success"] is True

    alert.refresh()
    assert alert.alert_disposition_id == option.id
    assert alert.disposition_time_stamp is not None
    assert alert.disposition_note == result.note
    if reason_options:
        assert alert.disposition_reason_code == reason_options[0].code
    if requirements.prompt_for_document:
        assert result.linked_object_type is not None
        assert result.linked_object_id is not None
        assert alert.linked_object_type == result.linked_object_type
        assert alert.linked_object_id == result.linked_object_id


@pytest.mark.live_data
def test_live_alert_create_and_nested_artifacts(
    live_client: Any,
    alert_create_context: residual.AlertCreateContext,
    actionable_document: Document,
    cleanup_registry: Any,
    sdt_token: Callable[..., str],
) -> None:
    alert = create_managed_alert(
        live_client,
        alert_create_context,
        actionable_document,
        score=100,
        trigger_text=sdt_token("sdk-live-alert"),
        cleanup=cleanup_registry,
    )
    scenario_fired_events = alert.scenario_fired_events.list()
    assert scenario_fired_events
    contributors = scenario_fired_events[0].get_contributing_objects()
    assert any(document.document_id == actionable_document.document_id for document in contributors)

    # The insight and the workspace were created and deleted with no
    # read-back between, and neither was registered for cleanup, so a failure
    # in between left them on the alert and the test proved nothing about them.
    insight = alert.insights.create(
        name=f"Alert Insight {sdt_token('alert-insight')}",
        cells=[InsightCell.text("<p>Alert insight</p>")],
    )
    cleanup_registry.add(
        f"delete-insight:{insight.id}", lambda: alert.insights.delete(insight_id=insight.id)
    )
    assert alert.insights.get(insight_id=insight.id) is not None
    assert any(item.id == insight.id for item in alert.insights.list())
    alert.insights.delete(insight_id=insight.id)
    cleanup_registry.discard(f"delete-insight:{insight.id}")
    assert alert.insights.get(insight_id=insight.id) is None

    workspace = alert.workspaces.create(name=f"Alert Workspace {sdt_token('alert-workspace')}")
    assert isinstance(workspace, WorkspaceHandle)
    cleanup_registry.add(
        f"delete-workspace:{workspace.id}",
        lambda: alert.workspaces.delete(workspace_id=workspace.id),
    )
    assert alert.workspaces.get(workspace_id=workspace.id) is not None
    alert_node = workspace.nodes.add_document(alert, position=(140, 180))
    source_node = workspace.nodes.add_document(actionable_document, position=(320, 180))
    assert isinstance(alert_node, WorkspaceNode)
    try:
        edge = workspace.relationships.add(
            source_id=alert_node.id,
            target_id=source_node.id,
            label="investigates",
        )
        assert isinstance(edge, WorkspaceRelationship)
    except DocumentOperationError:
        # Live-observed server quirk: when a real document link already exists
        # between the two nodes (here the implicit alert->alertedObject link),
        # the server replaces the manual edge with that canonical
        # ``document_link`` relationship, so the manual id never appears on
        # read-back. Connectivity between the nodes is the contract — accept
        # the canonicalized edge, re-raise if the nodes are not linked at all.
        node_ids = {alert_node.id, source_node.id}
        if not any(
            {edge.source_id, edge.target_id} == node_ids for edge in workspace.relationships.list()
        ):
            raise
    assert {node.id for node in workspace.nodes.list()} >= {alert_node.id, source_node.id}
    alert.workspaces.delete(workspace_id=workspace.id)
    cleanup_registry.discard(f"delete-workspace:{workspace.id}")
    assert alert.workspaces.get(workspace_id=workspace.id) is None


@pytest.mark.live_data
def test_live_alert_actions_dispositions_and_sfe_mutations(
    live_client: Any,
    alert_create_context: residual.AlertCreateContext,
    actionable_document: Document,
    cleanup_registry: Any,
    sdt_token: Callable[..., str],
) -> None:
    alert = create_managed_alert(
        live_client,
        alert_create_context,
        actionable_document,
        score=100,
        trigger_text=sdt_token("sdk-live-alert-mutation"),
        cleanup=cleanup_registry,
    )
    try:
        checkout_result = alert.perform_action(action_type="CHECKOUT")
    except AlertOperationError as exc:
        pytest.skip(f"{NOT_SUPPORTED_PREFIX} alert-actions: {exc}")
    assert checkout_result is not None
    # Read the state back instead of trusting a 2xx body.
    assert alert.refresh().checkout_user_id
    checkin_result = alert.perform_action(action_type="CHECKIN")
    assert checkin_result is not None
    assert not alert.refresh().checkout_user_id

    events = alert.scenario_fired_events.list(limit=10)
    assert events
    event = alert.scenario_fired_events.get(scenario_fired_event_id=events[0].id)
    assert event is not None
    refreshed_event = event.refresh()
    assert refreshed_event.id == event.id
    contributors = event.get_contributing_objects(limit=10)
    assert contributors is not None

    disposition_candidates = _all_disposition_ids(
        live_client.admin.alert_dispositions.for_alert(alert_id=alert.document_id)
    )
    if not disposition_candidates:
        disposition_candidates = list(alert_create_context.disposition_ids)
    assert disposition_candidates

    # Self-guarding: which dispositions the test user may apply to an alert on
    # this actionable type is tenant configuration the manifest cannot own
    # (e.g. built-ins scoped to other users, or dispositions that require a
    # Case relationship the entity type lacks). Attempt every candidate and
    # only skip — with the complete per-candidate failure detail — when the
    # tenant rejects them all.
    disposition_result = None
    applied_disposition_id: str | None = None
    rejections: list[str] = []
    for disposition_id in disposition_candidates:
        try:
            disposition_result = alert.disposition(disposition_id=disposition_id)
            applied_disposition_id = disposition_id
            break
        except AlertOperationError as exc:
            rejections.append(f"{disposition_id}: {exc}")
    if disposition_result is None:
        pytest.skip(f"{NOT_SUPPORTED_PREFIX} alert-disposition: " + " | ".join(rejections))
    assert isinstance(disposition_result, AlertDispositionResult)
    assert disposition_result.to_dict()["success"] is True
    # ``success`` alone is the server's word; the refreshed alert must
    # carry the disposition, as the prompted flow already checks.
    alert.refresh()
    assert alert.alert_disposition_id == applied_disposition_id
    assert alert.disposition_time_stamp is not None

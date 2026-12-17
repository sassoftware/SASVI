# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Read-only runtime discovery for capabilities the manifest cannot provision.

Alert domains/queues/dispositions/scenarios, workflow definitions, and the
indexed search corpus are not API-creatable (see the deliberate exclusions in
``tests/live_fixtures/manifest.yaml``), so the unified live suite discovers
them at runtime. Everything here is strictly read-only: the legacy
support-layer write probes (alert CHECKOUT/CHECKIN, child image upload,
child/relationship delete) are intentionally NOT carried over — tests
self-guard at test time instead. A missing capability comes back as
``None``; the fixtures in ``tests/live/conftest.py`` turn that into a
machine-readable skip (``residual-missing: <capability>``).

Adapted from the read half of the pre-manifest ``tests/live/support.py``
internals; kept self-contained (no ``support`` imports).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from sasvi import SVIClient
from sasvi._entity_metadata import EntityFieldInfo
from sasvi.errors import SVIError
from tests.live_fixtures.session import alert_trigger, is_managed_token
from tests.live_fixtures.tiering import TIER_DATA

from .support import is_absence

if TYPE_CHECKING:
    from sasvi.alerts import Alert
    from tests.live_fixtures.session import FixtureMap

logger = logging.getLogger(__name__)

#: Stable prefix for skip reasons when a residual capability is absent.
SKIP_PREFIX = "residual-missing:"

#: Manifest entity preferred as the actionable type for alert-create flows.
PREFERRED_ACTIONABLE_ENTITY = "sdt_person"

#: How many documents a search corpus must provide.
SEARCH_CORPUS_MINIMUM = 2


def skip_reason(capability: str) -> str:
    """Machine-readable skip reason for an absent residual capability."""
    return f"{SKIP_PREFIX} {capability}"


class SearchCorpus(NamedTuple):
    """The documents the search tests run against.

    ``owned`` is True when the session created them in the ``sdt_`` namespace
    and False when they are pre-existing tenant data found by discovery.
    """

    entity_type_name: str
    field_infos: dict[str, EntityFieldInfo]
    document_ids: list[str]
    owned: bool


def owns_search_corpus(tier: int, fixture_map: FixtureMap | None) -> bool:
    """Whether the session must create its own search corpus.

    The search suite wanted two pre-existing documents, and the suite's
    own documents are deleted per test, so on a blank tenant every search
    test skipped and the session exited 0. At tier 2 and above the manifest
    entity is verified, so the session writes two ``sdt_person`` documents
    and the search index is a prerequisite it can test. Tier 1 cannot write
    and keeps the foreign-data fallback.
    """
    if tier < TIER_DATA or fixture_map is None:
        return False
    entity = fixture_map.entities.get(PREFERRED_ACTIONABLE_ENTITY)
    return entity is not None and entity.verified


def indexing_failure_is_fatal(corpus: SearchCorpus) -> bool:
    """Whether an unindexed corpus fails the test instead of skipping it.

    The suite's own documents not becoming searchable means the index is
    broken for the fixture type, which a tier-2 run exists to find. Foreign
    data the suite does not own may be unindexed for reasons outside the
    SDK, so that case stays a named skip.
    """
    return corpus.owned


@dataclass(frozen=True, slots=True)
class PromptedDisposition:
    """An alert disposition that prompts for note/reason/document input."""

    disposition_id: str
    name: str | None
    reason_reference_list_name: str | None
    document_type_name: str | None
    document_field_names: tuple[str, ...]
    reference_field_name: str | None
    prompt_for_note: bool
    prompt_for_reason: bool
    prompt_for_document: bool
    prompt_for_scenario_fired: bool


@dataclass(frozen=True, slots=True)
class AlertCreateContext:
    """Everything needed to create an alert against the tenant."""

    domain_id: str
    active_queue_id: str
    disposition_ids: tuple[str, ...]
    scenario_id: str | None
    scenario_name: str | None
    actionable_entity_type: str

    @property
    def scenario_ref(self) -> str:
        """Scenario identifier to fire events with (id, else name)."""
        return cast(str, self.scenario_id or self.scenario_name)


@dataclass(frozen=True, slots=True)
class WorkflowBinding:
    """First enabled workflow whose bound entity type resolves on the tenant."""

    name: str
    entity_name: str


# ──────────────────────────────────────────────────────────────────────────
# Shared read-only helpers (adapted from tests/live/support.py)
# ──────────────────────────────────────────────────────────────────────────


def field_info_map(fields: object) -> dict[str, EntityFieldInfo]:
    """Normalize an ``EntityFieldCatalog``-like mapping to a plain dict."""
    result: dict[str, EntityFieldInfo] = {}
    for field_info in getattr(fields, "values", lambda: [])():
        if isinstance(field_info, EntityFieldInfo) and field_info.name:
            result[field_info.name] = field_info
    return result


def _document_sort_key(document_id: str) -> tuple[int, str]:
    if document_id.isdigit():
        return (0, f"{int(document_id):020d}")
    return (1, document_id)


def _payload_items(result: object) -> list[dict[str, Any]]:
    if isinstance(result, list):
        items: list[dict[str, Any]] = []
        for item in result:
            if hasattr(item, "to_dict"):
                payload = item.to_dict()
            elif isinstance(item, dict):
                payload = item
            else:
                continue
            if isinstance(payload, dict):
                items.append(payload)
        return items
    if hasattr(result, "to_dict"):
        payload = result.to_dict()
        raw_items = payload.get("items")
        if isinstance(raw_items, list):
            return [item for item in raw_items if isinstance(item, dict)]
        if isinstance(payload, dict):
            return [payload]
    return []


def _alert_disposition_ids(client: SVIClient, *, alert_id: str | None) -> tuple[str, ...]:
    results: list[object] = [client.admin.alert_dispositions.list()]
    if alert_id is not None:
        results.append(client.admin.alert_dispositions.for_alert(alert_id=alert_id))
    ids: list[str] = []
    closing: set[str] = set()
    for result in results:
        for item in _payload_items(result):
            for key in ("alertDispositionId", "id", "dispositionId"):
                value = item.get(key)
                if isinstance(value, str) and value and value not in ids:
                    ids.append(value)
                    if item.get("autoCloseDays", item.get("auto_close_days")) == 0:
                        closing.add(value)
                    break
    # A disposition with autoCloseDays 0 closes the alert at once; one without
    # it ("Suppress Alert", a reroute) leaves the alert ACTIVE. Try closers first.
    return tuple(sorted(ids, key=lambda value: value not in closing))


def _normalized(value: object) -> str:
    return str(value or "").strip().lower()


def _select_active_queue_id(
    client: SVIClient,
    *,
    domain_id: str | None,
    actionable_entity_type: str | None,
) -> str | None:
    if not domain_id:
        return None
    queues = [
        queue
        for queue in client.admin.queues.list_all()
        if getattr(queue, "domain_id", None) == domain_id
        and _normalized(getattr(queue, "queue_status", "")) == "active"
        and isinstance(getattr(queue, "queue_id", None), str)
        and bool(getattr(queue, "queue_id", None))
    ]
    if not queues:
        return None

    actionable = _normalized(actionable_entity_type)
    preferred_tokens: list[str] = []
    if actionable and actionable != "investigation":
        preferred_tokens.append(actionable)
    preferred_tokens.append("investigation")

    def _queue_sort_key(queue: object) -> tuple[str, str]:
        return (str(getattr(queue, "queue_id", "")), str(getattr(queue, "queue_name", "")))

    for token in preferred_tokens:
        matching = sorted(
            (
                queue
                for queue in queues
                if token in _normalized(getattr(queue, "queue_id", None))
                or token in _normalized(getattr(queue, "queue_name", None))
            ),
            key=_queue_sort_key,
        )
        if matching:
            return cast(str, matching[0].queue_id)
    return cast(str, min(queues, key=_queue_sort_key).queue_id)


def _discover_scenario(
    client: SVIClient,
    *,
    domain_id: str | None,
    alert: Alert | None,
) -> tuple[str | None, str | None]:
    """First configured scenario (id, name) for the domain, else the first
    visible scenario-fired event on `alert`."""
    if domain_id is not None:
        # `strategies()` returns a list. This read `getattr(strategies, "items", [])`,
        # which is always `[]` for a list, so the configured-scenario branch never ran.
        strategies = client.admin.domains.strategies(domain_id=domain_id, limit=100)
        for strategy in sorted(strategies, key=lambda item: str(item.strategy_id)):
            if not strategy.strategy_id:
                continue
            scenarios = client.admin.strategies.scenarios(
                strategy_id=strategy.strategy_id, limit=100
            )
            for scenario in sorted(scenarios.items, key=lambda item: str(item.scenario_id)):
                if scenario.scenario_id:
                    return scenario.scenario_id, scenario.scenario_name or None
    if alert is not None:
        visible_event = next(
            (
                event
                for event in alert.scenario_fired_events.list(limit=20)
                if event.display_flag and (event.scenario_id or event.scenario_name)
            ),
            None,
        )
        if visible_event is not None:
            return visible_event.scenario_id, visible_event.scenario_name
    return None, None


# ──────────────────────────────────────────────────────────────────────────
# Discovery entry points (all read-only)
# ──────────────────────────────────────────────────────────────────────────


#: ``run_token`` output under any prefix: ``{prefix}-{%Y%m%d%H%M%S}-{hex6}-{hex6}``.
_RUN_TOKEN_TAIL = re.compile(r"-\d{14}-[0-9a-f]{6}-[0-9a-f]{6}$")


_ALERT_PAGE = 50
_ALERT_PAGES = 6
_ALERT_WANTED = 20


def _is_suite_alert(trigger: str | None) -> bool:
    """Whether `trigger` marks an alert a live or perf run created."""
    # Until the alert tests used managed prefixes their trigger texts
    # read ``alert-reversible-{run}-{hex}``; those leftovers, with their
    # actionable document deleted, sort ahead of the tenant's real alerts.
    return is_managed_token(trigger) or bool(trigger and _RUN_TOKEN_TAIL.search(trigger))


def _list_alerts(client: SVIClient) -> list[Any]:
    # The suite's own leftovers (an alert whose actionable sdt_person
    # was deleted at teardown) could be handed to ``existing_alert`` and
    # ``alert_create_context`` by the next session; a managed trigger text
    # marks them and they are skipped here.
    # Once the suites' leftovers are recognised they can fill the first
    # page on their own, so the listing pages on (bounded) until it has
    # enough of the tenant's own alerts.
    alerts: list[Any] = []
    for page_index in range(_ALERT_PAGES):
        page = client.alerts.list(start=page_index * _ALERT_PAGE, limit=_ALERT_PAGE)
        alerts.extend(
            alert
            for alert in page
            if isinstance(getattr(alert, "document_id", None), str)
            and not _is_suite_alert(alert_trigger(alert))
        )
        if len(page) < _ALERT_PAGE or len(alerts) >= _ALERT_WANTED:
            break
    alerts = alerts[:_ALERT_WANTED]
    alerts.sort(key=lambda alert: cast(str, alert.document_id))
    return alerts


def _prompted_disposition_of(alert: Alert) -> PromptedDisposition | None:
    for option in sorted(alert.disposition_options(), key=lambda item: str(item.id or "")):
        try:
            requirements = option.requirements()
        except SVIError as exc:
            # Only "not found / not yours" means absence; anything else fails.
            if not is_absence(exc):
                raise
            logger.debug("Disposition option %s has no readable requirements: %s", option.id, exc)
            continue
        if not (
            requirements.prompt_for_note
            or requirements.prompt_for_reason
            or requirements.prompt_for_document
            or requirements.prompt_for_scenario_fired
        ):
            continue
        disposition_id = option.id
        if not disposition_id:
            continue
        field_requirements = requirements.document_field_requirements()
        reference_field = next(
            (
                field.name
                for field in field_requirements
                if field.constraining_list_name is not None
            ),
            None,
        )
        return PromptedDisposition(
            disposition_id=disposition_id,
            name=option.name,
            reason_reference_list_name=requirements.reason_reference_list_name,
            document_type_name=requirements.document_type_name,
            document_field_names=tuple(field.name for field in field_requirements),
            reference_field_name=reference_field,
            prompt_for_note=requirements.prompt_for_note,
            prompt_for_reason=requirements.prompt_for_reason,
            prompt_for_document=requirements.prompt_for_document,
            prompt_for_scenario_fired=requirements.prompt_for_scenario_fired,
        )
    return None


def existing_alert(client: SVIClient) -> Alert | None:
    """First existing alert, preferring one that exposes a prompted disposition.

    Mirrors the legacy capability-discovery selection (first alert by
    document id, upgraded to the first prompted-capable candidate) so suites
    sharing a tenant pick the same alert.
    """
    alerts = _list_alerts(client)
    chosen: Alert | None = None
    for candidate in alerts:
        loaded = client.alerts.get(alert_id=cast(str, candidate.document_id))
        if loaded is None:
            continue
        if chosen is None:
            chosen = loaded
        if _prompted_disposition_of(loaded) is not None:
            return loaded
    return chosen


def alert_with_scenario_events(client: SVIClient) -> Alert | None:
    """First existing alert that actually carries scenario-fired events.

    Whether any alert on a tenant has scenario-fired events is a property of
    that tenant's data, not of the SDK. Two read tests asserted the events were
    non-empty on whatever alert :func:`existing_alert` happened to pick, so a
    tenant whose alerts carry none failed them both, for reasons that had
    nothing to do with the paths they were covering.

    Args:
        client: Bound live client.

    Returns:
        An alert with at least one scenario-fired event, or ``None`` when the
        tenant has no such alert.
    """
    for candidate in _list_alerts(client):
        loaded = client.alerts.get(alert_id=cast(str, candidate.document_id))
        if loaded is None:
            continue
        if loaded.scenario_fired_events.list(limit=1):
            return loaded
    return None


def prompted_disposition(client: SVIClient, alert: Alert) -> PromptedDisposition | None:
    """The first prompted disposition option on `alert`, if any."""
    del client  # kept for signature symmetry with the other discovery calls
    return _prompted_disposition_of(alert)


def _preferred_actionable(fixture_map: FixtureMap | None) -> str | None:
    if fixture_map is None:
        return None
    entity = fixture_map.entities.get(PREFERRED_ACTIONABLE_ENTITY)
    if entity is not None and entity.verified:
        return entity.name
    return None


def alert_create_context(
    client: SVIClient,
    fixture_map: FixtureMap | None = None,
) -> AlertCreateContext | None:
    """Domain, active queue, dispositions, scenario, and actionable entity type.

    The actionable entity type prefers the manifest's ``sdt_person`` (when the
    fixture map says it is verified on the tenant) and falls back to the
    discovered alert's actionable type. Returns ``None`` unless every part is
    available.
    """
    alerts = _list_alerts(client)
    if not alerts:
        return None
    base = alerts[0]
    alert_id = cast(str, base.document_id)
    domain_id = str(base.fields.get("domain_id") or "") or None
    discovered_actionable = str(base.fields.get("actionable_entity_type_nm") or "") or None
    actionable = _preferred_actionable(fixture_map) or discovered_actionable
    if domain_id is None or actionable is None:
        return None

    active_queue_id = _select_active_queue_id(
        client,
        domain_id=domain_id,
        actionable_entity_type=actionable,
    )
    disposition_ids = _alert_disposition_ids(client, alert_id=alert_id)
    scenario_id, scenario_name = _discover_scenario(
        client,
        domain_id=domain_id,
        alert=client.alerts.get(alert_id=alert_id),
    )
    if active_queue_id is None or not disposition_ids:
        return None
    if scenario_id is None and scenario_name is None:
        return None
    return AlertCreateContext(
        domain_id=domain_id,
        active_queue_id=active_queue_id,
        disposition_ids=disposition_ids,
        scenario_id=scenario_id,
        scenario_name=scenario_name,
        actionable_entity_type=actionable,
    )


def workflow_binding(client: SVIClient) -> WorkflowBinding | None:
    """First enabled workflow (by name) whose entity type resolves on the tenant."""
    candidates = sorted(
        (
            WorkflowBinding(name=workflow.name, entity_name=workflow.entity_name)
            for workflow in client.admin.workflows.list()
            if getattr(workflow, "enabled", True)
            and isinstance(getattr(workflow, "name", None), str)
            and bool(getattr(workflow, "name", None))
            and isinstance(getattr(workflow, "entity_name", None), str)
            and bool(getattr(workflow, "entity_name", None))
        ),
        key=lambda binding: binding.name,
    )
    resolvable = [
        binding
        for binding in candidates
        if client.admin.entity_types.get(name=binding.entity_name) is not None
    ]
    # Prefer an entity the caller can use on the data plane: a solution tenant
    # reserves most workflow entities for its personas, and a binding whose
    # entity answers "not found or no permission" only ever skips the lifecycle
    # test (live, procurement tenant 2026-09-13: case_investigation vs investigation).
    for binding in resolvable:
        try:
            client.documents.list(entity_type_name=binding.entity_name, limit=1)
        except SVIError as exc:
            if not is_absence(exc):
                raise
            logger.debug("Workflow entity %s is not listable: %s", binding.entity_name, exc)
            continue
        return binding
    return resolvable[0] if resolvable else None


def _corpus_for_type(
    client: SVIClient,
    entity_type_name: str,
    *,
    minimum: int,
) -> list[str] | None:
    try:
        documents = client.documents.list(entity_type_name=entity_type_name, limit=20)
    except SVIError as exc:
        if not is_absence(exc):
            raise
        logger.debug("Entity type %s is not listable: %s", entity_type_name, exc)
        return None
    document_ids: list[str] = []
    for document in sorted(documents, key=lambda item: _document_sort_key(item.document_id)):
        try:
            loaded = client.documents.get(
                entity_type_name=entity_type_name,
                document_id=document.document_id,
            )
        except SVIError as exc:
            if not is_absence(exc):
                raise
            logger.debug(
                "Document %s/%s is not gettable: %s",
                entity_type_name,
                document.document_id,
                exc,
            )
            continue
        if loaded is None:
            continue
        document_ids.append(document.document_id)
        if len(document_ids) == minimum:
            return document_ids
    return None


def search_corpus(
    client: SVIClient,
    fixture_map: FixtureMap | None = None,
    *,
    minimum: int = SEARCH_CORPUS_MINIMUM,
) -> SearchCorpus | None:
    """A corpus of pre-existing documents for the search tests of a tier-1 session.

    Prefers the manifest entities (verified sdt types with existing documents),
    then falls back to the first (by name) top-level listable entity type with
    at least `minimum` gettable documents. Sessions at tier 2 and above create
    their own corpus instead (see :func:`owns_search_corpus`).
    """
    candidates: list[str] = []
    if fixture_map is not None:
        candidates.extend(
            entity.name for entity in fixture_map.entities.values() if entity.verified
        )
    seen = set(candidates)
    fallback = sorted(
        name
        for entity_type in client.admin.entity_types.list()
        if isinstance((name := getattr(entity_type, "name", None)), str)
        and name
        and name not in seen
        and getattr(entity_type, "parent_name", None) is None
    )
    for entity_type_name in [*candidates, *fallback]:
        document_ids = _corpus_for_type(client, entity_type_name, minimum=minimum)
        if document_ids is None:
            continue
        field_infos = field_info_map(client.admin.entity_types.fields(name=entity_type_name))
        return SearchCorpus(entity_type_name, field_infos, document_ids, owned=False)
    return None


__all__ = [
    "PREFERRED_ACTIONABLE_ENTITY",
    "SEARCH_CORPUS_MINIMUM",
    "SKIP_PREFIX",
    "SearchCorpus",
    "AlertCreateContext",
    "PromptedDisposition",
    "WorkflowBinding",
    "alert_create_context",
    "existing_alert",
    "field_info_map",
    "prompted_disposition",
    "indexing_failure_is_fatal",
    "owns_search_corpus",
    "search_corpus",
    "skip_reason",
    "workflow_binding",
]

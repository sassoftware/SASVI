# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live configuration tests, rewired onto the manifest ``sdt_`` namespace.

Metadata discoverability reads the entities/relationships declared in
``tests/live_fixtures/manifest.yaml`` back through the admin metadata surface.
The reference-list mutation cycle runs against a throwaway ``sdt_``-prefixed
list the test creates (and archives at cleanup) itself, so the manifest-owned
lists (``sdt_status``/``sdt_category``) stay convergent — mutating them would
make ``tools/live_provision.py plan`` report drift. Alert-scoped config reads
branch-skip inside the read-breadth test when the tenant has no alert
(alerts are a residual capability, not manifest-provisionable).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from sasvi import TransportArchive
from sasvi._generated.datahub.models.reference_list_item import ReferenceListItem
from sasvi.admin import (
    AlertDispositionInput,
    AlertsConfigurationPackage,
    ConfigDomain,
    ConfigurationBundle,
    ConfigurationImportResult,
    DomainInput,
    EntityTypeSummaryRecord,
    IndexFormatVersion,
    IndexingJob,
    IndexOperationResult,
    LogicExpressionInput,
    QueueInput,
    QueueMetricsRecord,
    SandConfigurationPackage,
    ScenarioRecord,
    StrategyRecord,
    SuppressedScenarioInput,
    TransportImportResult,
)
from sasvi.errors import AdminConflictError, AdminNotFoundError, SVIError
from sasvi.reference_lists import ReferenceListRecord
from sasvi.search import Q
from tests import shared_loop
from tests.live_fixtures._provision.admin.entities import create_entity, delete_entity
from tests.live_fixtures._provision.specs.entity import EntitySpec
from tests.live_fixtures._provision.specs.field import FieldSpec
from tests.live_fixtures.session import FixtureMap
from tests.live_fixtures.tiering import tenant_import_allowed

from .alert_hygiene import create_managed_alert
from .support import eventually, is_absence

pytestmark = [pytest.mark.live]

_EVENT_ITEM_KINDS = {"location", "time", "time_location"}
_ZERO_UUID = "00000000-0000-0000-0000-000000000000"


@pytest.mark.live_read
@pytest.mark.smoke
def test_live_config_metadata_is_discoverable(
    live_client: Any,
    fixture_map: FixtureMap,
) -> None:
    if not fixture_map.verified:
        pytest.skip("manifest namespace not verified on this tenant (tier < 2 session)")

    # Every manifest entity is discoverable through the metadata surface.
    entity_types = live_client.admin.entity_types.list()
    listed_names = {getattr(entity_type, "name", None) for entity_type in entity_types}
    assert set(fixture_map.entities) <= listed_names

    # Every manifest relationship is discoverable as a relationship type.
    relationship_types = live_client.admin.relationship_types.list()
    assert relationship_types
    relationship_names = {getattr(item, "name", None) for item in relationship_types}
    assert set(fixture_map.relationships) <= relationship_names
    async_relationship_types = shared_loop.run(live_client.admin.relationship_types.list_async())
    assert {item.name for item in async_relationship_types} == relationship_names

    for entity in fixture_map.entities.values():
        writable_fields = live_client.admin.entity_types.fields(
            name=entity.name,
            writable_only=True,
        )
        required_fields = live_client.admin.entity_types.fields(
            name=entity.name,
            writable_only=True,
            required_only=True,
        )
        assert writable_fields
        assert set(required_fields) <= set(writable_fields)
        assert all(info.required for info in required_fields.values())
        declared_required = {field.name for field in entity.fields if field.required}
        assert declared_required <= set(required_fields)

        entity_type = live_client.admin.entity_types.get(name=entity.name)
        assert entity_type is not None
        location_items = entity_type.location_items()
        time_items = entity_type.time_items()
        time_location_items = entity_type.time_location_items()
        assert isinstance(location_items, list)
        assert isinstance(time_items, list)
        assert isinstance(time_location_items, list)
        assert isinstance(entity_type.conditions, list)

        # The manifest's declared event items round-trip as SAND date/location
        # items of the right kind (pure-time -> time, pure-location -> location).
        declared_time = sum(1 for event in entity.events if event.has_time)
        declared_location = sum(1 for event in entity.events if event.has_location)
        assert len(time_items) + len(time_location_items) >= declared_time
        assert len(location_items) + len(time_location_items) >= declared_location
        for item in location_items + time_items + time_location_items:
            assert item.to_dict()["kind"] in _EVENT_ITEM_KINDS
        for condition in entity_type.conditions[:1]:
            assert condition.to_dict()["condition_id"]

        # Enum fields resolve their wired reference list to concrete options.
        for field_spec in entity.fields_of_kind("enum"):
            field = entity_type.field(field_spec.name)
            assert field is not None
            assert field.to_dict()["name"] == field_spec.name
            options = field.resolve_reference_options()
            assert options
            async_options = shared_loop.run(field.resolve_reference_options_async())
            assert [item.code for item in async_options] == [item.code for item in options]

    search_types = live_client.admin.search_types.list(limit=5)
    assert search_types
    assert search_types[0].name is not None
    search_type = live_client.admin.search_types.get(name=search_types[0].name)
    assert search_type is not None
    assert search_type.raw_dict()["name"] == search_types[0].name

    # Workflows are a residual capability (not manifest-provisionable), so the
    # list may legitimately be empty; when present the record must round-trip.
    workflows = live_client.admin.workflows.list()
    assert isinstance(workflows, list)
    for workflow in workflows[:1]:
        assert workflow.raw_dict()["name"] == workflow.name
        assert isinstance(workflow.entity_name, str)


@pytest.mark.live_read
def test_live_config_bundle_export_save_load_and_sand_validate(live_client: Any, tmp_path) -> None:
    try:
        bundle = live_client.admin.config.export_bundle()
    except SVIError as exc:
        if not is_absence(exc):  # Only a missing or forbidden endpoint skips
            raise
        pytest.skip(f"Configuration bundle export is not available in this tenant: {exc}")

    assert bundle.components
    assert bundle.to_dict()["components"]
    for component in bundle.components:
        assert component in {"sand", "alerts"}
    assert isinstance(bundle, ConfigurationBundle)
    if bundle.sand is not None:
        assert isinstance(bundle.sand, SandConfigurationPackage)
        assert isinstance(bundle.sand.raw_dict(), dict)
    if bundle.alerts is not None:
        assert isinstance(bundle.alerts, AlertsConfigurationPackage)
        assert bundle.alerts.raw_bytes()

    path = tmp_path / "vi-config.zip"
    bundle.save_zip(path)
    loaded = live_client.admin.config.load_bundle(path)
    assert loaded.components == bundle.components
    assert loaded.to_zip_bytes()

    if loaded.sand is not None:
        try:
            result = live_client.admin.config.import_bundle(
                loaded,
                include=("sand",),
                validate_only=True,
            )
        except SVIError as exc:
            if not is_absence(exc):
                raise
            pytest.skip(f"SAND configuration validation is not available in this tenant: {exc}")
        assert isinstance(result, ConfigurationImportResult)
        assert result.success is True
        assert result.sand is not None
        assert result.to_dict()["components"][0]["component"] == "sand"


# live-waiver: RelationshipTypesService.get_async, RelationshipTypesService.for_entity_type_async,
# RelationshipTypesService.reconstruct_async, ConditionsService.evaluate_async,
# AlertsPackageService.export_package_async, TransactionTypesService.get_async,
# TransactionTypesService.get_by_name_async,
# AlertDispositionRequirements.document_field_requirement_async,
# ReferenceListRecord.item_async, ReferenceListRecord.to_lookup_async,
# ReferenceListRecord.validate_values_async -- no live test reads the sync twin of
# any of these either; each async twin sends its sync twin's request (or reads the
# same loaded items), which tests/test_async_parity_twins.py compares offline.
@pytest.mark.live_read
def test_live_config_bundle_async_export_and_sand_validate(live_client: Any, tmp_path) -> None:
    """The async bundle export and validate-only import do what the sync ones do."""
    config = live_client.admin.config
    try:
        bundle = shared_loop.run(config.export_bundle_async())
    except SVIError as exc:
        if not is_absence(exc):  # Only a missing or forbidden endpoint skips
            raise
        pytest.skip(f"Configuration bundle export is not available in this tenant: {exc}")
    assert bundle.components
    for component in bundle.components:
        assert component in {"sand", "alerts"}

    path = tmp_path / "vi-config-async.zip"
    saved = shared_loop.run(config.export_bundle_zip_async(path, include=bundle.components))
    assert saved.components == bundle.components
    assert config.load_bundle(path).components == bundle.components

    if bundle.sand is not None:
        try:
            result = shared_loop.run(
                config.import_bundle_async(bundle, include=("sand",), validate_only=True)
            )
            from_zip = shared_loop.run(
                config.import_bundle_zip_async(path, include=("sand",), validate_only=True)
            )
        except SVIError as exc:
            if not is_absence(exc):
                raise
            pytest.skip(f"SAND configuration validation is not available in this tenant: {exc}")
        for imported in (result, from_zip):
            assert isinstance(imported, ConfigurationImportResult)
            assert imported.success is True
            assert imported.sand is not None
            assert imported.sand.validated_only is True


@pytest.mark.live_read
def test_live_transport_export_all_round_trips_locally(live_client: Any, tmp_path) -> None:
    """Export the full solution via svi-transport and re-load it from disk.

    ``exportAll`` is a POST but only reads tenant state, so it is tier 1.
    """
    try:
        archive = live_client.admin.config.export_archive()
    except AdminNotFoundError as exc:
        pytest.skip(f"svi-transport is not deployed on this tenant: {exc}")

    assert archive.entry_count > 0
    assert archive.system_version
    assert any(service.startswith("svi-") for service in archive.services)
    assert archive.to_dict()["format"] == "sas-transport"

    path = tmp_path / "full.zip"
    archive.save_zip(path)
    loaded = TransportArchive.from_zip(path)
    assert loaded == archive
    assert loaded.summary() == archive.summary()

    # The streamed export writes the same solution without buffering it.
    streamed = live_client.admin.config.export_archive(to_path=tmp_path / "streamed.zip")
    assert streamed == tmp_path / "streamed.zip"
    assert live_client.admin.config.load_archive(streamed).summary() == archive.summary()


@pytest.mark.live_config
def test_live_tenant_self_import_round_trips(live_client: Any, fixture_map: FixtureMap) -> None:
    """Import the tenant's own transport archive and its own SDK bundle back into it.

    Both imports rewrite configuration providers with no dry run, so the test
    only runs when ``SASVI_TEST_ALLOW_TENANT_IMPORT`` opts the session in; it is
    meant for a disposable tenant. A self-import is the round-trip that proves
    the archive the SDK exports is one the service accepts (live-verified on a
    blank RACE tenant, 2026-09-13: 147 entries, job completed in 74 s).
    """
    if not tenant_import_allowed():
        pytest.skip(
            "tenant-import-disabled: set SASVI_TEST_ALLOW_TENANT_IMPORT=1 on a throwaway tenant"
        )
    try:
        archive = live_client.admin.config.export_archive()
    except AdminNotFoundError as exc:
        pytest.skip(f"svi-transport is not deployed on this tenant: {exc}")

    # Submit without waiting, then re-attach. On a tenant that answers
    # 200 the result is already final and wait_for_import returns it unchanged.
    submitted = live_client.admin.config.import_archive(archive, wait=False, timeout=900.0)
    result = live_client.admin.transport.wait_for_import(submitted, timeout=900.0)
    assert isinstance(result, TransportImportResult)
    assert result.success is True
    assert result.pending is False
    assert result.status_code in {200, 202}
    if result.status_code == 202:
        assert result.job_status == "completed"
    assert result.to_dict()["success"] is True

    bundle = live_client.admin.config.export_bundle()
    imported = live_client.admin.config.import_bundle(bundle, wait_for_refresh=True)
    assert imported.success is True
    assert {component.component for component in imported.components} == set(bundle.components)
    assert all(component.success for component in imported.components)

    # The manifest namespace survives its own round trip.
    entity = next(iter(fixture_map.entities.values()))
    assert live_client.admin.entity_types.get(name=entity.name) is not None


# live-waiver: TransportService.import_all, TransportService.import_all_async -- the
# opt-in self-import above sends the same upload through config.import_archive,
# which wraps import_all; the job polling and result parsing are shared.
# live-waiver: ConfigService.import_bundle_zip -- the self-import above sends the
# bundle through import_bundle; this takes the same bundle as a path or zip bytes
# and sends the same request. A tenant import is opt-in (SASVI_TEST_ALLOW_TENANT_IMPORT) and
# rewrites configuration providers, so one import per session is the limit.
# live-waiver: SandConfigurationPackage.save_json -- writes the package to a local
# path, no request; the bundle test above saves and reloads the zip form.
# live-waiver: TransportService.wait_for_import_async -- shares the wait state, the outcome
# parsing and the origin lock with wait_for_import, which the same self-import exercises live.


@pytest.mark.live_read
def test_live_indexing_read_surface(live_client: Any, fixture_map: FixtureMap) -> None:
    """Index format, the searchable index of a manifest entity, and a status-only refresh."""
    assert isinstance(live_client.admin, ConfigDomain)
    indexing = live_client.admin.indexing

    version = indexing.format_version()
    assert isinstance(version, IndexFormatVersion)
    assert version.index_format_version is not None
    assert version.to_dict()["upgrade_required"] in {True, False}

    assert indexing.index_name(type_name=f"sdt_missing_{_ZERO_UUID[:8]}") is None

    status = indexing.refresh_configuration(status_only=True)
    assert isinstance(status, IndexOperationResult)
    assert status.operation == "refreshConfiguration"
    assert status.status_only is True
    assert status.to_dict()["refresh_required"] in {True, False, None}

    if not fixture_map.verified:
        pytest.skip("manifest namespace not verified on this tenant (tier < 2 session)")
    entity = next(iter(fixture_map.entities.values()))
    index = indexing.index_name(type_name=entity.name)
    assert index is not None
    assert index.type_name == entity.name
    assert index.name
    typed_status = indexing.refresh_configuration(type_name=entity.name, status_only=True)
    assert typed_status.type_name == entity.name


@pytest.fixture()
def reindex_document(
    live_client: Any,
    fixture_map: FixtureMap,
    cleanup_registry: Any,
    entity_field_infos: dict[str, Any],
    sdt_token: Any,
) -> Any:
    """One document of the first manifest entity, so the reindex has something to load."""
    from tests.live import residual

    from .support import create_managed_document

    entity = next(iter(fixture_map.entities.values()))
    if entity.name not in entity_field_infos:
        entity_field_infos[entity.name] = residual.field_info_map(
            live_client.admin.entity_types.fields(name=entity.name)
        )
    return create_managed_document(
        live_client,
        entity_type_name=entity.name,
        field_infos=entity_field_infos[entity.name],
        cleanup=cleanup_registry,
        seed=sdt_token(),
    )


@pytest.mark.live_config
def test_live_reindex_recipe_on_a_manifest_entity(
    live_client: Any, fixture_map: FixtureMap, reindex_document: Any
) -> None:
    """Ensure-unsearchable, scoped start, promote: the SAND "Use Case Five" on ``sdt_person``.

    Scoped to one manifest type so nothing outside the ``sdt_`` namespace is
    touched. There is no published job-status endpoint, so the load is waited
    for until the promoted generation returns the ``reindex_document``.
    """
    entity = next(iter(fixture_map.entities.values()))
    indexing = live_client.admin.indexing
    # Counting every hit of the type compared the reload with deleted
    # documents: a tenant kept returning 20 of them until the reload dropped
    # them, so a correct load of the one live document could never match. Only
    # this document counts, and it must be searchable before the recipe starts.
    search = live_client.search.query(Q.ids((entity.name, reindex_document.document_id)))
    eventually(lambda: search.count() == 1, timeout_seconds=120.0, interval_seconds=3.0)
    before = indexing.index_name(type_name=entity.name)
    assert before is not None

    pending = indexing.ensure_index(type_name=entity.name, searchable=False)
    assert pending.type_name == entity.name
    assert pending.name != before.name

    job = indexing.start_for(entities=[entity.name], name="sdk live reindex")
    assert isinstance(job, IndexingJob)
    assert job.id
    assert job.status is not None
    assert [task.object_name for task in job.tasks] == [entity.name]

    incremental = indexing.start_incremental(
        since=datetime.now(UTC) - timedelta(days=1), entities=[entity.name]
    )
    assert incremental.id and incremental.id != job.id

    promoted = indexing.make_searchable(type_name=entity.name)
    assert promoted.operation == "makeIndexSearchable"
    assert promoted.type_name == entity.name
    after = indexing.index_name(type_name=entity.name)
    assert after is not None
    assert after.name == pending.name

    eventually(lambda: search.count() == 1, timeout_seconds=180.0, interval_seconds=3.0)
    status = indexing.refresh_configuration(type_name=entity.name, status_only=True)
    assert status.status_only is True
    assert status.type_name == entity.name


# live-waiver: IndexingService.start / start_async / start_full / start_full_async and
# IndexingRequest.full -- a full re-index touches every type on the tenant; the scoped and
# incremental starts above share the wire path, pinned in tests/test_admin_indexing.py.
# live-waiver: IndexingService.ensure_indices / ensure_indices_async -- creates a generation for
# every type on the tenant; ensure_index above covers the same request plumbing.
# live-waiver: refresh_configuration(status_only=False) with wait=True -- a full configuration
# refresh across every type; status-only is exercised above.


# live-waiver: get_async, list_page_async, strategies_page_async, scenarios_async,
# queue_metrics_async -- each async twin sends the request of the sync method
# the test below runs on a tenant; tests/test_admin_strategy_reads.py runs both sides.
@pytest.mark.live_read
def test_live_strategy_reads(live_client: Any) -> None:
    """One strategy, counted pages, typed scenarios and today's queue metrics."""
    strategies = live_client.admin.strategies

    page = strategies.list_page(limit=1)
    assert page.total is not None
    assert page.total >= len(page.items)
    assert strategies.get(strategy_id=_ZERO_UUID) is None
    assert strategies.scenarios(strategy_id=_ZERO_UUID).items == []
    assert strategies.queue_metrics(strategy_id=_ZERO_UUID) == []
    if not page.items:
        pytest.skip("residual-missing: the tenant has no alert strategy")

    (listed,) = page.items
    fetched = strategies.get(strategy_id=listed.strategy_id)
    assert isinstance(fetched, StrategyRecord)
    assert fetched.strategy_id == listed.strategy_id
    assert fetched.strategy_name == listed.strategy_name

    if fetched.domain_id is not None:
        in_domain = live_client.admin.domains.strategies_page(domain_id=fetched.domain_id, limit=1)
        assert in_domain.total is not None
        assert in_domain.total >= 1
        assert all(record.domain_id == fetched.domain_id for record in in_domain.items)

    scenarios = strategies.scenarios(strategy_id=fetched.strategy_id, limit=5)
    assert scenarios.total is not None
    for scenario in scenarios.items:
        assert isinstance(scenario, ScenarioRecord)
        assert scenario.scenario_id
        assert scenario.strategy_id == fetched.strategy_id

    today = datetime.now(UTC).date()
    metrics = strategies.queue_metrics(strategy_id=fetched.strategy_id)
    for_date = strategies.queue_metrics(strategy_id=fetched.strategy_id, today=today)
    assert sorted(str(row.queue_id) for row in for_date) == sorted(
        str(row.queue_id) for row in metrics
    )
    for row in metrics:
        assert isinstance(row, QueueMetricsRecord)
        assert row.queue_id
        assert row.active_alerts is not None
        assert row.active_alerts >= 0


@pytest.mark.live_read
def test_live_alert_routing_config_is_listable(live_client: Any) -> None:
    """Suppressed scenarios and logic expressions list (possibly empty) and miss cleanly."""
    suppressed = live_client.admin.suppressed_scenarios.list(limit=5)
    assert isinstance(suppressed, list)
    for record in suppressed[:1]:
        assert record.to_dict()["suppressed_scenario_id"] == record.id
        fetched = live_client.admin.suppressed_scenarios.get(suppressed_scenario_id=record.id)
        assert fetched is not None
    assert live_client.admin.suppressed_scenarios.get(suppressed_scenario_id=_ZERO_UUID) is None

    expressions = live_client.admin.logic_expressions.list(limit=5)
    assert isinstance(expressions, list)
    for record in expressions[:1]:
        assert record.to_dict()["logic_expression_id"] == record.id
        fetched = live_client.admin.logic_expressions.get(logic_expression_id=record.id)
        assert fetched is not None
    assert live_client.admin.logic_expressions.get(logic_expression_id=_ZERO_UUID) is None


@pytest.mark.live_config
def test_live_logic_expression_lifecycle(live_client: Any, cleanup_registry: Any) -> None:
    """Create, replace and delete a logic expression on the first routing rule.

    ``update`` is read-modify-write because the service insists on the audit
    fields being echoed back (live: "modifiedTimeStamp is required").

    This writes outside the ``sdt_`` namespace: the expression hangs off the
    tenant's first routing rule because ``RoutingRulesService`` has no delete,
    so a rule of the suite's own could never be removed again. The expression
    is registered for cleanup and deleted at the end; a run killed between the
    two leaves a ``currentScore EQ 2`` expression on that rule.
    """
    rules = live_client.admin.routing_rules.list()
    if not rules:
        pytest.skip("residual-missing: no routing rule to attach a logic expression to")
    rule_id = rules[0].raw_dict()["routingRuleId"]
    expressions = live_client.admin.logic_expressions
    created = expressions.create(
        spec=LogicExpressionInput(
            routing_rule_id=rule_id,
            property_name="currentScore",
            condition_code="EQ",
            value_text="1",
        )
    )
    assert created.id
    cleanup_registry.add(
        f"delete-logic-expression:{created.id}",
        lambda: expressions.delete(logic_expression_id=created.id),
    )
    assert created.routing_rule_id == rule_id
    assert created.property_name == "currentScore"

    updated = expressions.update(
        logic_expression_id=created.id,
        spec=LogicExpressionInput(
            routing_rule_id=rule_id,
            property_name="currentScore",
            condition_code="EQ",
            value_text="2",
        ),
    )
    assert updated.id == created.id
    assert updated.value_text == "2"
    fetched = expressions.get(logic_expression_id=created.id)
    assert fetched is not None and fetched.value_text == "2"

    expressions.delete(logic_expression_id=created.id)
    cleanup_registry.discard(f"delete-logic-expression:{created.id}")
    assert expressions.get(logic_expression_id=created.id) is None


@pytest.mark.live_config
def test_live_logic_expression_update_honours_if_match(
    live_client: Any, cleanup_registry: Any
) -> None:
    """An update prepared against an older ETag is refused.

    The 2026-09-18 tier-3 run settled what the spec left open: the tenant sends
    an ETag on ``GET /logicExpressions/{id}`` and then accepts a PUT whose
    ``If-Match`` names an older one. So the SDK compares the ETags itself
    before it writes. This test proves that against real ETags: the first
    update must move the ETag, and the second, prepared against the old one,
    must raise without changing the record.

    Writes outside the ``sdt_`` namespace for the same reason as the lifecycle
    test above: routing rules cannot be deleted, so the tenant's first one hosts
    the throwaway expression.
    """
    rules = live_client.admin.routing_rules.list()
    if not rules:
        pytest.skip("residual-missing: no routing rule to attach a logic expression to")
    rule_id = rules[0].raw_dict()["routingRuleId"]
    expressions = live_client.admin.logic_expressions
    spec = LogicExpressionInput(
        routing_rule_id=rule_id, property_name="currentScore", condition_code="EQ", value_text="1"
    )
    created = expressions.create(spec=spec)
    assert created.id
    cleanup_registry.add(
        f"delete-logic-expression:{created.id}",
        lambda: expressions.delete(logic_expression_id=created.id),
    )

    first = expressions.get(logic_expression_id=created.id)
    assert first is not None
    assert first.etag, (
        "the tenant sends no ETag on GET /logicExpressions/{id}: updates are unguarded"
    )

    # The ETag follows modifiedTimeStamp, and an update that writes identical
    # content leaves both alone (probed 2026-09-18), so the edit must change a value.
    changed = LogicExpressionInput(
        routing_rule_id=rule_id, property_name="currentScore", condition_code="EQ", value_text="2"
    )
    expressions.update(logic_expression_id=created.id, spec=changed, if_match=first.etag)
    second = expressions.get(logic_expression_id=created.id)
    assert second is not None
    assert second.etag != first.etag, "a changed record must carry a new ETag"

    with pytest.raises(AdminConflictError):
        # `first.etag` is stale after the update above.
        expressions.update(logic_expression_id=created.id, spec=spec, if_match=first.etag)
    untouched = expressions.get(logic_expression_id=created.id)
    assert untouched is not None
    assert untouched.etag == second.etag, "a refused update must not write"

    expressions.delete(logic_expression_id=created.id)
    cleanup_registry.discard(f"delete-logic-expression:{created.id}")


# live-waiver: SearchTypesService.get_async -- same GET as get, which
# test_live_config_read_breadth reads; the ETag capture is pinned offline in
# tests/test_admin_update_if_match.py.


@pytest.mark.live_config
def test_live_suppressed_scenario_lifecycle(
    live_client: Any,
    alert_create_context: Any,
    actionable_document: Any,
    cleanup_registry: Any,
    sdt_token: Any,
) -> None:
    """Suppress a suite-created alert's scenario for a day, read it back, delete it.

    The suppression used to target the residual alert, a real tenant record; a
    cleanup that failed left one of the tenant's scenarios suppressed for a day.
    """
    # Suppress a scenario on an alert this test created and will close.
    alert = create_managed_alert(
        live_client,
        alert_create_context,
        actionable_document,
        score=60,
        trigger_text=sdt_token("sdk-live-alert-suppress"),
        cleanup=cleanup_registry,
    )
    events = alert.scenario_fired_events.list(limit=1)
    assert events, "a created alert carries the scenario-fired event it was created with"
    event = events[0]
    domain_id = alert.fields.get("domain_id") or alert_create_context.domain_id
    assert isinstance(domain_id, str) and domain_id
    suppressed = live_client.admin.suppressed_scenarios
    spec = SuppressedScenarioInput(
        domain_id=domain_id,
        scenario_id=event.scenario_id,
        scenario_fired_entity_id=event.scenario_fired_entity_id,
        scenario_fired_entity_type=event.scenario_fired_entity_type,
        alert_id=alert.document_id,
        suppression_comment="sdk live suite",
        time_to_restore=datetime.now(UTC) + timedelta(days=1),
    )
    record = suppressed.create(spec=spec)
    assert record.id
    cleanup_registry.add(
        f"delete-suppressed-scenario:{record.id}",
        lambda: suppressed.delete(suppressed_scenario_id=record.id),
    )
    assert record.scenario_id == event.scenario_id
    assert record.suppression_comment == "sdk live suite"
    fetched = suppressed.get(suppressed_scenario_id=record.id)
    assert fetched is not None and fetched.id == record.id
    assert any(item.id == record.id for item in suppressed.list_all())

    suppressed.delete(suppressed_scenario_id=record.id)
    cleanup_registry.discard(f"delete-suppressed-scenario:{record.id}")
    assert suppressed.get(suppressed_scenario_id=record.id) is None


# live-waiver: StrategyInput,
# TriageDefinitionInput, RoutingRuleInput and EnrichmentFieldInput -- pure builders whose spec=
# path yields the same generated model as DomainInput, which the test below sends live;
# tests/test_admin_typed_inputs.py pins the wire shape per input. QueueInput is sent live by
# test_live_typed_queue_input_creates_reads_and_deletes, AlertDispositionInput by
# test_live_typed_disposition_input_creates_reads_and_deletes.


@pytest.mark.live_config
def test_live_typed_domain_input_creates_reads_and_deletes(
    live_client: Any,
    cleanup_registry: Any,
    sdt_token: Any,
) -> None:
    """Create an alert domain from a typed input, read it back and delete it.

    Every typed admin input called zero-argument
    ``super()`` in a slotted dataclass and raised ``TypeError`` on Python 3.11
    to 3.13 before anything was sent; no live test had ever created an admin
    object from one.
    """
    domains = live_client.admin.domains
    # The id used to be ``dom_<run>_<hex>``, outside the ``sdt_`` namespace
    # every sweep is scoped to, so a killed run left a domain nothing reclaimed.
    # ``tools.live_janitor`` deletes ``sdt_`` domains whose token has expired.
    domain_id = f"sdt_{sdt_token('dom')}".replace("-", "_")
    record = domains.create(
        spec=DomainInput(
            domain_id=domain_id,
            domain_name=f"SDT live domain {domain_id[-6:]}",
            domain_description="sdk live suite: typed DomainInput",
            score_aggregation_policy="ALL",
            user_created_domain=True,
        )
    )
    cleanup_registry.add(
        f"delete-domain:{domain_id}",
        lambda: domains.get(domain_id=domain_id) and domains.delete(domain_id=domain_id),
    )
    assert record is not None
    fetched = domains.get(domain_id=domain_id)
    assert fetched is not None
    assert fetched.raw_dict()["domainDescription"] == "sdk live suite: typed DomainInput"

    domains.delete(domain_id=domain_id)
    cleanup_registry.discard(f"delete-domain:{domain_id}")
    assert domains.get(domain_id=domain_id) is None


@pytest.mark.live_config
def test_live_typed_queue_input_creates_reads_and_deletes(
    live_client: Any,
    cleanup_registry: Any,
    sdt_token: Any,
) -> None:
    """Create a queue under a fresh domain from a minimal typed input, read it, delete it.

    The service requires userCreatedQueue, queueStatus, queueSticky and
    strategyId on a create, which the definition does not say, so a typed
    QueueInput naming only its domain was refused with HTTP 400. Queues had
    never been created live before.
    """
    admin = live_client.admin
    # Both ids stay within the service's 36-character limit and the sdt_ namespace.
    domain_id = f"sdt_{sdt_token('dom')}".replace("-", "_")
    queue_id = f"sdt_{sdt_token('q')}".replace("-", "_")
    admin.domains.create(
        spec=DomainInput(
            domain_id=domain_id,
            domain_name=f"SDT live queue domain {domain_id[-6:]}",
            domain_description="sdk live suite: typed QueueInput",
            score_aggregation_policy="ALL",
            user_created_domain=True,
        )
    )
    cleanup_registry.add(
        f"delete-domain:{domain_id}",
        lambda: (
            admin.domains.get(domain_id=domain_id) and admin.domains.delete(domain_id=domain_id)
        ),
    )
    (default_strategy,) = admin.domains.strategies(domain_id=domain_id)

    created = admin.queues.create(
        spec=QueueInput(
            queue_name=f"SDT live queue {domain_id[-6:]}",
            queue_id=queue_id,
            domain_id=domain_id,
            queue_description="sdk live suite: typed QueueInput",
        )
    )
    cleanup_registry.add(
        f"delete-queue:{queue_id}",
        lambda: admin.queues.get(queue_id=queue_id) and admin.queues.delete(queue_id=queue_id),
    )
    assert created is not None and created.queue_id == queue_id

    fetched = admin.queues.get(queue_id=queue_id)
    assert fetched is not None
    assert fetched.domain_id == domain_id
    assert fetched.queue_status == "ACTIVE"
    raw = fetched.raw_dict()
    assert raw["strategyId"] == default_strategy.strategy_id
    assert raw["userCreatedQueue"] is True
    assert raw["queueSticky"] is False
    assert queue_id in {queue.queue_id for queue in admin.domains.queues(domain_id=domain_id)}

    admin.queues.delete(queue_id=queue_id)
    cleanup_registry.discard(f"delete-queue:{queue_id}")
    assert admin.queues.get(queue_id=queue_id) is None
    admin.domains.delete(domain_id=domain_id)
    cleanup_registry.discard(f"delete-domain:{domain_id}")


@pytest.mark.live_config
def test_live_typed_disposition_input_creates_reads_and_deletes(
    live_client: Any,
    cleanup_registry: Any,
    sdt_token: Any,
) -> None:
    """Create a disposition rerouting to a fresh domain's queue, read it, delete all three.

    The service answers the create with 201, which the definition does
    not list, so every successful create raised MalformedResponseError.
    It also requires alertDispositionResolutionCode, so the typed input
    must carry one. Dispositions had never been created live before.
    """
    admin = live_client.admin
    # Ids stay within the service's 36-character limit and the sdt_ namespace. A
    # deleted disposition is only soft-deleted, so its id is never reused.
    domain_id = f"sdt_{sdt_token('dom')}".replace("-", "_")
    queue_id = f"sdt_{sdt_token('q')}".replace("-", "_")
    disposition_id = f"sdt_{sdt_token('ad')}".replace("-", "_")
    admin.domains.create(
        spec=DomainInput(
            domain_id=domain_id,
            domain_name=f"SDT live disposition domain {domain_id[-6:]}",
            domain_description="sdk live suite: typed AlertDispositionInput",
            score_aggregation_policy="ALL",
            user_created_domain=True,
        )
    )
    cleanup_registry.add(
        f"delete-domain:{domain_id}",
        lambda: (
            admin.domains.get(domain_id=domain_id) and admin.domains.delete(domain_id=domain_id)
        ),
    )
    admin.queues.create(
        spec=QueueInput(
            queue_name=f"SDT live disposition queue {domain_id[-6:]}",
            queue_id=queue_id,
            domain_id=domain_id,
        )
    )
    cleanup_registry.add(
        f"delete-queue:{queue_id}",
        lambda: admin.queues.get(queue_id=queue_id) and admin.queues.delete(queue_id=queue_id),
    )

    spec = AlertDispositionInput(
        alert_disposition_name=f"SDT live disposition {disposition_id[-6:]}",
        alert_disposition_id=disposition_id,
        alert_disposition_description="sdk live suite: typed AlertDispositionInput",
        alert_disposition_resolution_code="NON_PRODUCTIVE",
        reroute_queue_id=queue_id,
        prompt_for_note_flag=False,
    )
    created = admin.alert_dispositions.create(spec=spec)

    def _unroute_and_delete() -> None:
        current = admin.alert_dispositions.get(disposition_id=disposition_id)
        if current is None or current.logical_delete_flag:
            return
        # The unroute replaces the record read above through body=, so every
        # other field (and the modifiedTimeStamp the service checks as a
        # version) is sent back unchanged. The typed path is covered below.
        unrouted = {
            key: value
            for key, value in current.raw_dict().items()
            if key not in {"links", "rerouteQueueId"}
        }
        admin.alert_dispositions.update(disposition_id=disposition_id, body=unrouted)
        admin.alert_dispositions.delete(disposition_id=disposition_id)

    cleanup_registry.add(f"delete-disposition:{disposition_id}", _unroute_and_delete)
    assert created is not None
    assert created.id == disposition_id
    assert created.resolution_code == "NON_PRODUCTIVE"

    fetched = admin.alert_dispositions.get(disposition_id=disposition_id)
    assert fetched is not None
    assert fetched.name == spec.alert_disposition_name
    assert fetched.reroute_queue_id == queue_id
    assert fetched.logical_delete_flag is False
    assert disposition_id in {d.id for d in admin.alert_dispositions.list_all()}

    # The documented order: clear the reroute, soft-delete, then the queue frees up.
    _unroute_and_delete()
    cleanup_registry.discard(f"delete-disposition:{disposition_id}")
    deleted = admin.alert_dispositions.get(disposition_id=disposition_id)
    assert deleted is not None and deleted.logical_delete_flag is True
    assert deleted.reroute_queue_id is None
    admin.queues.delete(queue_id=queue_id)
    cleanup_registry.discard(f"delete-queue:{queue_id}")
    admin.domains.delete(domain_id=domain_id)
    cleanup_registry.discard(f"delete-domain:{domain_id}")
    assert admin.domains.get(domain_id=domain_id) is None


@pytest.mark.live_config
def test_live_typed_disposition_update_carries_the_stamp(
    live_client: Any,
    cleanup_registry: Any,
    sdt_token: Any,
) -> None:
    """Update a disposition through AlertDispositionInput, read it back, soft-delete it.

    The PUT refuses a body without the record's current
    modifiedTimeStamp, which AlertDispositionInput cannot carry, so every typed
    update answered 400. The SDK now copies the stamp from its own read.
    """
    admin = live_client.admin
    # Within the 36-character id limit. A soft-deleted id is never reused.
    disposition_id = f"sdt_{sdt_token('adu')}".replace("-", "_")
    name = f"SDT live typed update {disposition_id[-6:]}"
    admin.alert_dispositions.create(
        spec=AlertDispositionInput(
            alert_disposition_name=name,
            alert_disposition_id=disposition_id,
            alert_disposition_description="sdk live suite: before the typed update",
            alert_disposition_resolution_code="NON_PRODUCTIVE",
            prompt_for_note_flag=False,
        )
    )

    def _soft_delete() -> None:
        current = admin.alert_dispositions.get(disposition_id=disposition_id)
        if current is not None and not current.logical_delete_flag:
            admin.alert_dispositions.delete(disposition_id=disposition_id)

    cleanup_registry.add(f"delete-disposition:{disposition_id}", _soft_delete)
    before = admin.alert_dispositions.get(disposition_id=disposition_id)
    assert before is not None
    stamp_before = before.raw_dict().get("modifiedTimeStamp")
    assert stamp_before

    updated = admin.alert_dispositions.update(
        disposition_id=disposition_id,
        spec=AlertDispositionInput(
            alert_disposition_name=name,
            alert_disposition_description="sdk live suite: after the typed update",
            alert_disposition_resolution_code="INDETERMINATE",
            prompt_for_note_flag=True,
        ),
    )
    assert updated is not None

    after = admin.alert_dispositions.get(disposition_id=disposition_id)
    assert after is not None
    raw = after.raw_dict()
    assert raw["alertDispositionDescription"] == "sdk live suite: after the typed update"
    assert after.resolution_code == "INDETERMINATE"
    assert after.prompt_for_note is True
    assert after.logical_delete_flag is False
    assert raw.get("modifiedTimeStamp") != stamp_before

    _soft_delete()
    cleanup_registry.discard(f"delete-disposition:{disposition_id}")
    deleted = admin.alert_dispositions.get(disposition_id=disposition_id)
    assert deleted is not None and deleted.logical_delete_flag is True


#
# live-waiver: IndexingRequest -- built inside IndexingService.start_for and
# start_incremental from plain kwargs; the request object never leaves the SDK,
# and the job it produces is asserted above.
# live-waiver: ReferenceListItemInput, ReferenceListValidationResult,
# ReferenceListValidationIssue -- the mutation cycle below sends the generated
# ReferenceListItem model, and validation is reached only through the CLI
# (`sasvi refs validate`, test_cli_live.py), which asserts the rendered JSON.
# The typed result is pinned offline in tests/test_reference_workflow_helpers.py.


@pytest.mark.live_read
def test_live_entity_type_summaries_cover_manifest(
    live_client: Any, fixture_map: FixtureMap
) -> None:
    if not fixture_map.verified:
        pytest.skip("manifest namespace not verified on this tenant (tier < 2 session)")

    summaries = live_client.admin.entity_types.list_summaries()
    assert summaries
    assert all(isinstance(item, EntityTypeSummaryRecord) for item in summaries)
    by_name = {item.name: item for item in summaries}
    assert set(fixture_map.entities) <= set(by_name)
    for entity in fixture_map.entities.values():
        summary = by_name[entity.name]
        assert summary.id is not None
        assert summary.mode in {"MANAGED", "SOURCE"}
        assert summary.to_dict()["name"] == entity.name
        declared = {field.name for field in entity.fields}
        assert declared <= set(summary.field_names)


@pytest.mark.live_config
def test_live_entity_type_create_then_delete(
    live_client: Any,
    cleanup_registry: Any,
    sdt_token: Any,
) -> None:
    """Create a throwaway sdt_ entity type through the provisioner and delete it via the SDK.

    ``delete`` removes the stored object only; the SAND search type is removed
    separately, mirroring what the provisioner's ``delete_entity`` does.
    """
    # Field names are capped at 30 characters (live: size_constraint_violation_body on
    # fields[0].name, the generated primary key), so the type name stays short.
    name = f"sdt_et_{uuid.uuid4().hex[:10]}"
    spec = EntitySpec(
        name=name,
        table_name=name,
        primary_key_name=f"{name}_id",
        display_field_name="label",
        fields=(FieldSpec(name="label", kind="string", required=True),),
    )
    create_entity(live_client, spec)
    cleanup_registry.add(f"delete-entity:{name}", lambda: delete_entity(live_client, name=name))

    eventually(
        lambda: live_client.admin.entity_types.get(name=name) is not None,
        timeout_seconds=30.0,
        interval_seconds=1.0,
    )
    summary = next(
        (item for item in live_client.admin.entity_types.list_summaries() if item.name == name),
        None,
    )
    assert summary is not None
    assert summary.mode == "MANAGED"
    assert "label" in summary.field_names

    live_client.admin.entity_types.delete(name=name)
    eventually(
        lambda: live_client.admin.entity_types.get(name=name) is None,
        timeout_seconds=30.0,
        interval_seconds=1.0,
    )
    with pytest.raises(AdminNotFoundError):
        live_client.admin.entity_types.delete(name=name)
    try:
        live_client.admin.search_types.delete(name=name)
    except AdminNotFoundError:
        pass  # the search type was already gone


@pytest.mark.live_config
@pytest.mark.smoke
# live-waiver: ReferenceListRecord.validate_values -- posts the values to the SAND
# validation route, whose answer depends on tenant lists outside the sdt_
# namespace; the bundle test above exercises the same route for a package.
# live-waiver: ShapesService.delete_all, SynonymsService.clear -- each removes every
# shape or synonym on the tenant, not only the suite's; test_cli_shape_live deletes
# the suite's own shapes one by one through the same DELETE.
def test_live_reference_list_mutation_cycle(
    live_client: Any,
    cleanup_registry: Any,
    sdt_token: Any,
) -> None:
    """CRUD cycle against a throwaway list this test owns.

    The manifest-provisioned lists are deliberately left untouched: they must
    keep converging to the manifest (empty ``live_provision plan``), so the
    mutation cycle creates its own ``sdt_``-prefixed list and archives it at
    cleanup (the server has no hard delete for reference lists).
    """
    reference_lists = live_client.admin.reference_lists
    list_name = sdt_token("sdt-rl").replace("-", "_")
    label = "Sdt Throwaway Reference List"
    reference_list = reference_lists.create(
        name=list_name,
        label=label,
        description="Throwaway live-suite reference list",
        alphabetical_sort=False,
        items=[
            ReferenceListItem(
                code="BASE",
                archived=False,
                display_index=0,
                description="Base item",
            )
        ],
    )
    assert isinstance(reference_list, ReferenceListRecord)
    cleanup_registry.add(
        f"archive-reference-list:{list_name}",
        lambda: reference_list.update_metadata(archived=True),
    )

    token = sdt_token("ref")[-12:]
    created = reference_lists.get(name=list_name)
    assert (created.label, created.description) == (
        label,
        "Throwaway live-suite reference list",
    )
    assert created.item("BASE").description == "Base item"
    reference_list.update_metadata(label=f"SDT {token}", description=f"Updated {token}")
    refreshed_metadata = reference_lists.get(name=list_name)
    assert refreshed_metadata is not None
    assert refreshed_metadata.label == f"SDT {token}"
    assert refreshed_metadata.description == f"Updated {token}"
    reference_list.items.append(
        ReferenceListItem(
            code=token,
            archived=False,
            display_index=len(reference_list.items.list()),
            description="Live test item",
        )
    )
    assert any(item.code == token for item in reference_list.items.list())
    assert reference_list.raw is not None
    assert reference_list.to_dict()["name"] == list_name
    reference_list.items.remove(code=token)
    eventually(
        lambda: any(
            item.code == token and bool(item.archived) for item in reference_list.items.list()
        ),
        timeout_seconds=10.0,
        interval_seconds=0.5,
    )
    removed_item = next(item for item in reference_list.items.list() if item.code == token)
    assert bool(removed_item.archived)


@pytest.mark.live_config
@pytest.mark.parametrize("run_async", [False, True], ids=["sync", "async"])
def test_live_reference_list_builders_keep_labels_under_the_default_sort(
    live_client: Any, cleanup_registry: Any, sdt_token: Any, run_async: bool
) -> None:
    """The builders at their defaults, then item edits, against one list each."""
    reference_lists = live_client.admin.reference_lists

    def call(owner: Any, method: str, *args: Any, **kwargs: Any) -> Any:
        if run_async:
            return shared_loop.run(getattr(owner, f"{method}_async")(*args, **kwargs))
        return getattr(owner, method)(*args, **kwargs)

    def labels(name: str) -> dict[str, str]:
        record = reference_lists.get(name=name)
        return {item.code: item.label for item in record.items.list()}

    created = []
    for method, items in (
        ("create_from_values", ["eBay sale", "Two"]),
        ("create_from_mapping", {"EBAY_SALE": "eBay sale", "TWO": "Two"}),
    ):
        name = sdt_token("sdt-rl").replace("-", "_")
        record = call(reference_lists, method, name, items, label="SDT Label")
        cleanup_registry.add(
            f"archive-reference-list:{name}",
            lambda record=record: record.update_metadata(archived=True),
        )
        created.append(record)
        assert reference_lists.get(name=name).label == "SDT Label"
        assert labels(name) == {"EBAY_SALE": "eBay sale", "TWO": "Two"}

    record = created[0]
    call(record.items, "append", {"code": "THREE", "label": "number THREE"})
    call(record.items, "upsert", {"code": "TWO", "label": "number TWO"})
    assert labels(record.name) == {
        "EBAY_SALE": "eBay sale",
        "TWO": "number TWO",
        "THREE": "number THREE",
    }


_EXHAUSTIVE_ADMIN_LISTINGS = (
    "queues",
    "domains",
    "alert_dispositions",
    "triage_definitions",
    "routing_rules",
    "enrichment_fields",
    "scenario_tags",
    "search_types",
)


@pytest.mark.live_read
@pytest.mark.parametrize("service_name", _EXHAUSTIVE_ADMIN_LISTINGS)
def test_live_admin_list_all_is_the_same_at_any_page_size(
    live_client: Any, service_name: str
) -> None:
    """The tenant honours ``start``/``limit`` on each admin listing.

    A small page forces several requests, so a listing that ignored ``start``
    would raise ``IncompleteListingError`` and one that ignored ``limit`` would
    return duplicates. ``max_items`` bounds the small-page walk on a large tenant.
    """
    service = getattr(live_client.admin, service_name)
    everything = [record.id for record in service.list_all()]
    in_small_pages = [record.id for record in service.list_all(batch_size=4, max_items=40)]

    # No sort is sent, so only membership is compared, not order.
    assert len(set(everything)) == len(everything)
    assert len(set(in_small_pages)) == len(in_small_pages) == min(40, len(everything))
    assert set(in_small_pages) <= set(everything)
    assert {record.id for record in service.list()} <= set(everything)


@pytest.mark.live_read
def test_live_config_read_breadth(request: pytest.FixtureRequest, live_client: Any) -> None:
    # Alerts are a residual capability: when the tenant has none, only the
    # alert-scoped reads are dropped (branch-skip) — the breadth of the
    # remaining config reads must still hold on any tenant.
    try:
        alert = request.getfixturevalue("existing_alert")
    except pytest.skip.Exception:
        alert = None

    operations = {
        "data_stores.list": lambda: live_client.admin.data_stores.list(),
        "icons.list": lambda: live_client.admin.icons.list(),
        "transaction_types.list": lambda: live_client.admin.transaction_types.list(),
        "transaction_types.list_async": (
            lambda: shared_loop.run(live_client.admin.transaction_types.list_async())
        ),
        "queues.list": lambda: live_client.admin.queues.list(),
        "domains.list": lambda: live_client.admin.domains.list(),
        "strategies.list": lambda: live_client.admin.strategies.list(),
        "scenario_tags.list": lambda: live_client.admin.scenario_tags.list(),
        "triage_definitions.list": lambda: live_client.admin.triage_definitions.list(),
        "routing_rules.list": lambda: live_client.admin.routing_rules.list(),
        "enrichment_fields.list": lambda: live_client.admin.enrichment_fields.list(),
        "alert_dispositions.list": lambda: live_client.admin.alert_dispositions.list(),
        "alert_metadata.fields": lambda: live_client.admin.alert_metadata.fields(),
        "alerting_event_metadata.fields": (
            lambda: live_client.admin.alerting_event_metadata.fields()
        ),
        "search_types.list": lambda: live_client.admin.search_types.list(),
    }
    if alert is not None:
        operations["alert_dispositions.for_alert"] = lambda: (
            live_client.admin.alert_dispositions.for_alert(alert_id=alert.document_id)
        )
        domain_id = str(alert.fields.get("domain_id") or "") or None
        if domain_id is not None:
            operations["domains.get"] = lambda: live_client.admin.domains.get(domain_id=domain_id)
        queue_id = str(alert.fields.get("queue_id") or "") or None
        if queue_id is not None:
            operations["queues.get"] = lambda: live_client.admin.queues.get(queue_id=queue_id)

    failures: list[str] = []
    results: dict[str, Any] = {}
    for name, operation in operations.items():
        try:
            results[name] = operation()
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
            continue
        assert results[name] is not None, name

    if failures:
        raise AssertionError("Live config breadth failures:\n" + "\n".join(failures))

    # ``is not None`` let an empty list pass for every read. Listings
    # are lists, and where the tenant is known to hold the object (the alert's
    # own domain and queue; the metadata every tenant serves) the content is
    # checked.
    for name, result in results.items():
        if name.endswith(".list"):
            assert isinstance(result, list), name
    assert len(results["transaction_types.list_async"]) == len(results["transaction_types.list"])
    assert results["alert_metadata.fields"], "alert metadata must name at least one field"
    assert results["search_types.list"], "a provisioned tenant has at least one search type"
    if alert is not None:
        domain_id = str(alert.fields.get("domain_id") or "") or None
        if domain_id is not None:
            assert results["domains.get"].domain_id == domain_id
            assert any(item.domain_id == domain_id for item in results["domains.list"])
        queue_id = str(alert.fields.get("queue_id") or "") or None
        if queue_id is not None:
            assert results["queues.get"].queue_id == queue_id

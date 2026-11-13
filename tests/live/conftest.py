# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Any, cast

import pytest

from sasvi._entity_metadata import EntityFieldInfo
from sasvi.documents import ChildDocument, Document
from sasvi.errors import DocumentOperationError, NotFoundError
from tests.live_fixtures import provision
from tests.live_fixtures.session import FixtureMap, run_token
from tests.live_fixtures.tiering import TIER_DATA

from . import residual
from .support import (
    CleanupRegistry,
    create_child_document,
    create_managed_document,
)

# Session/function plumbing fixtures (live_tier, live_settings, live_client,
# live_run_id, provisioned_tenant, fixture_map, cleanup_registry, sdt_token)
# come from tests/live_fixtures/plugin.py.

# ──────────────────────────────────────────────────────────────────────────
# Unified fixture layer — manifest parametrization (collection time).
# Pure file parse, module-cached: zero env, zero network, so the offline
# gate can collect tests/live on every run (guarded by
# tests/test_live_fixtures_manifest.py).
# ──────────────────────────────────────────────────────────────────────────


@lru_cache(maxsize=1)
def _manifest():
    return provision.load_manifest()


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "manifest_entity" in metafunc.fixturenames:
        metafunc.parametrize("manifest_entity", provision.entity_ids(_manifest()))
    if "manifest_link" in metafunc.fixturenames:
        metafunc.parametrize("manifest_link", provision.link_ids(_manifest()))
    if "manifest_child" in metafunc.fixturenames:
        metafunc.parametrize("manifest_child", provision.child_ids(_manifest()))
    if "manifest_field_case" in metafunc.fixturenames:
        cases = [
            case
            for entity_name in provision.entity_ids(_manifest())
            for case in provision.field_matrix_ids(_manifest(), entity_name)
        ]
        metafunc.parametrize("manifest_field_case", cases)


# ──────────────────────────────────────────────────────────────────────────
# Unified fixture layer — runtime fixtures resolving manifest ids against the
# session FixtureMap (provided by tests/live_fixtures/plugin.py, which skips
# dependents when the namespace is required but not provisioned).
# ──────────────────────────────────────────────────────────────────────────


@pytest.fixture(scope="session")
def entity_field_infos() -> dict[str, dict[str, EntityFieldInfo]]:
    """Per-session cache: entity (or ``parent/child``) name -> field infos."""
    return {}


def _entity_fields(
    client,
    cache: dict[str, dict[str, EntityFieldInfo]],
    entity_name: str,
) -> dict[str, EntityFieldInfo]:
    if entity_name not in cache:
        cache[entity_name] = residual.field_info_map(
            client.admin.entity_types.fields(name=entity_name)
        )
    return cache[entity_name]


def _child_fields(
    client,
    cache: dict[str, dict[str, EntityFieldInfo]],
    parent_name: str,
    child_name: str,
) -> dict[str, EntityFieldInfo]:
    key = f"{parent_name}/{child_name}"
    if key not in cache:
        cache[key] = residual.field_info_map(
            client.admin.entity_types.child_fields(
                parent_name=parent_name,
                child_name=child_name,
            )
        )
    return cache[key]


def _create_manifest_document(
    client,
    fixture_map: FixtureMap,
    cache: dict[str, dict[str, EntityFieldInfo]],
    cleanup: CleanupRegistry,
    entity_name: str,
    seed: str,
) -> Document:
    entity = fixture_map.entities[entity_name]
    return create_managed_document(
        client,
        entity_type_name=entity.name,
        field_infos=_entity_fields(client, cache, entity.name),
        cleanup=cleanup,
        seed=seed,
    )


@pytest.fixture()
def managed_document(
    manifest_entity: str,
    live_client,
    fixture_map: FixtureMap,
    cleanup_registry: CleanupRegistry,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> Document:
    """A fresh document of the parametrized manifest entity (LIFO-cleaned)."""
    return _create_manifest_document(
        live_client,
        fixture_map,
        entity_field_infos,
        cleanup_registry,
        manifest_entity,
        sdt_token(),
    )


@pytest.fixture()
def secondary_managed_document(
    manifest_entity: str,
    live_client,
    fixture_map: FixtureMap,
    cleanup_registry: CleanupRegistry,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> Document:
    """A second, distinct document of the same parametrized manifest entity."""
    return _create_manifest_document(
        live_client,
        fixture_map,
        entity_field_infos,
        cleanup_registry,
        manifest_entity,
        sdt_token(),
    )


@pytest.fixture()
def linked_documents(
    manifest_link: str,
    live_client,
    fixture_map: FixtureMap,
    cleanup_registry: CleanupRegistry,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> tuple[Document, Document, Any]:
    """(from_doc, to_doc, link) for the parametrized manifest relationship.

    Both endpoint documents are created fresh; cleanup is LIFO (link, then
    to-doc, then from-doc). Manifest relationships declare no business fields,
    so the link is created without field values.
    """
    spec = fixture_map.relationships[manifest_link].spec
    assert spec.to_entity is not None, f"manifest link {manifest_link} has no to_entity"
    from_doc = _create_manifest_document(
        live_client,
        fixture_map,
        entity_field_infos,
        cleanup_registry,
        spec.from_entity,
        sdt_token(),
    )
    to_doc = _create_manifest_document(
        live_client,
        fixture_map,
        entity_field_infos,
        cleanup_registry,
        spec.to_entity,
        sdt_token(),
    )
    # live-waiver: RelationshipCreateInput -- constructed inside
    # DocumentRelationshipsManager.create from these arguments; a caller that
    # passes one reaches the same request, which this link already exercises.
    # live-waiver: GroupRef -- a USER_GROUP field value wrapper. The shared
    # tenant has no group the suite may safely reference, so the field matrix
    # uses UserRef; serialization is pinned in tests/test_capabilities.py.
    link = from_doc.relationships.create(to_doc, relationship=spec.relationship_name)
    link_id = getattr(link, "id", None)
    if link_id is not None:

        def _delete_link() -> None:
            try:
                from_doc.relationships.remove(relationship_link_id=str(link_id))
            except NotFoundError:
                # The test may have deleted the link already. Any other
                # failure reaches the registry instead of passing as cleaned up.
                return

        cleanup_registry.add(f"delete-link:{manifest_link}:{link_id}", _delete_link)
    return from_doc, to_doc, link


@pytest.fixture()
def child_document(
    manifest_child: str,
    live_client,
    fixture_map: FixtureMap,
    cleanup_registry: CleanupRegistry,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> ChildDocument:
    """A fresh child document (parametrized ``parent/child``) under a managed parent."""
    child_fixture = fixture_map.children[manifest_child]
    parent = _create_manifest_document(
        live_client,
        fixture_map,
        entity_field_infos,
        cleanup_registry,
        child_fixture.parent,
        sdt_token(),
    )
    child_name = child_fixture.child.name
    created = create_child_document(
        parent,
        child_type_name=child_name,
        field_infos=_child_fields(
            live_client, entity_field_infos, child_fixture.parent, child_name
        ),
        seed=sdt_token(),
    )

    def _delete_child() -> None:
        current = parent.children.of(child_name).get(child_id=created.child_id)
        if current is not None:
            current.delete()

    cleanup_registry.add(f"delete-child:{manifest_child}:{created.child_id}", _delete_child)
    return created


@pytest.fixture()
def manifest_reference_list(fixture_map: FixtureMap) -> str:
    """Name of the manifest's free-standing reference list (not enum-wired)."""
    wired = {
        field.reference_list_name
        for entity in fixture_map.entities.values()
        for field in entity.fields
        if field.kind == "enum" and field.reference_list_name
    }
    for name in fixture_map.reference_lists:
        if name not in wired:
            return name
    raise RuntimeError("manifest declares no free-standing reference list")


# ──────────────────────────────────────────────────────────────────────────
# Unified fixture layer — residual capabilities (read-only runtime discovery
# for what the manifest cannot provision; see tests/live/residual.py).
# ──────────────────────────────────────────────────────────────────────────


@pytest.fixture(scope="session")
def _fixture_map_or_none(request: pytest.FixtureRequest) -> FixtureMap | None:
    """FixtureMap when available; None when the namespace is not provisioned.

    Residual discovery must fall back to whatever the tenant has instead of
    inheriting the ``fixture_map`` skip.
    """
    try:
        return cast(FixtureMap, request.getfixturevalue("fixture_map"))
    except pytest.skip.Exception:
        return None


@pytest.fixture(scope="session")
def existing_alert(live_client):
    alert = residual.existing_alert(live_client)
    if alert is None:
        pytest.skip(residual.skip_reason("existing-alert"))
    return alert


@pytest.fixture(scope="session")
def alert_with_scenario_events(live_client):
    """An alert that carries scenario-fired events, or a named skip."""
    alert = residual.alert_with_scenario_events(live_client)
    if alert is None:
        pytest.skip(residual.skip_reason("alert-with-scenario-events"))
    return alert


@pytest.fixture(scope="session")
def prompted_disposition(live_client, existing_alert) -> residual.PromptedDisposition:
    found = residual.prompted_disposition(live_client, existing_alert)
    if found is None:
        pytest.skip(residual.skip_reason("prompted-disposition"))
    return found


@pytest.fixture(scope="session")
def alert_create_context(
    live_client,
    _fixture_map_or_none: FixtureMap | None,
) -> residual.AlertCreateContext:
    context = residual.alert_create_context(live_client, _fixture_map_or_none)
    if context is None:
        pytest.skip(residual.skip_reason("alert-create-context"))
    return context


@pytest.fixture()
def actionable_document(
    live_client: Any,
    alert_create_context: residual.AlertCreateContext,
    cleanup_registry: CleanupRegistry,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    sdt_token: Callable[..., str],
) -> Document:
    """A fresh document of the context's actionable entity type (LIFO-cleaned).

    ``alert_create_context`` prefers the manifest's ``sdt_person`` when the
    namespace is provisioned, so alert-create flows normally run against a
    manifest-owned document. Creation failure on a discovered fallback type is
    a capability gap, not a bug: skip with a machine-readable reason. Shared by
    the alert tests and the config tests that build on a suite-created alert.
    """
    entity_type = alert_create_context.actionable_entity_type
    try:
        return create_managed_document(
            live_client,
            entity_type_name=entity_type,
            field_infos=_entity_fields(live_client, entity_field_infos, entity_type),
            cleanup=cleanup_registry,
            seed=sdt_token(),
        )
    except DocumentOperationError as exc:
        pytest.skip(f"not-supported: actionable-entity-create ({entity_type}): {exc}")


@pytest.fixture(scope="session")
def workflow_binding(live_client) -> residual.WorkflowBinding:
    binding = residual.workflow_binding(live_client)
    if binding is None:
        pytest.skip(residual.skip_reason("workflow-binding"))
    return binding


@pytest.fixture(scope="session")
def session_cleanup_registry():
    """Cleanups for documents that outlive one test, run once at session end."""
    registry = CleanupRegistry()
    yield registry
    registry.run()


@pytest.fixture(scope="session")
def search_corpus(
    live_client,
    live_tier: int,
    live_run_id: str,
    _fixture_map_or_none: FixtureMap | None,
    entity_field_infos: dict[str, dict[str, EntityFieldInfo]],
    session_cleanup_registry: CleanupRegistry,
) -> residual.SearchCorpus:
    # At tier >= 2 the corpus is two sdt_person documents this session
    # writes and deletes at session end, so a blank tenant exercises search
    # instead of skipping it; tier 1 cannot write and discovers foreign data.
    if residual.owns_search_corpus(live_tier, _fixture_map_or_none):
        entity_name = residual.PREFERRED_ACTIONABLE_ENTITY
        fixture_map = cast(FixtureMap, _fixture_map_or_none)
        documents = [
            _create_manifest_document(
                live_client,
                fixture_map,
                entity_field_infos,
                session_cleanup_registry,
                entity_name,
                seed=run_token(live_run_id, "sdt-search"),
            )
            for _ in range(residual.SEARCH_CORPUS_MINIMUM)
        ]
        return residual.SearchCorpus(
            entity_name,
            _entity_fields(live_client, entity_field_infos, entity_name),
            [document.document_id for document in documents],
            owned=True,
        )
    if live_tier >= TIER_DATA:
        pytest.skip(
            residual.skip_reason(
                f"search-corpus ({residual.PREFERRED_ACTIONABLE_ENTITY} is not verified)"
            )
        )
    corpus = residual.search_corpus(live_client, _fixture_map_or_none)
    if corpus is None:
        pytest.skip(residual.skip_reason("search-corpus"))
    return corpus

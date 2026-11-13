# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import pytest

from sasvi._entity_metadata import EntityFieldInfo
from tests.live import residual
from tests.live.support import (
    CleanupRegistry,
    build_live_client,
    create_managed_document,
    live_settings_from_env,
    unique_token,
)


@pytest.fixture(scope="session")
def perf_live_client():
    settings = live_settings_from_env()
    client = build_live_client(settings)
    try:
        yield client
    finally:
        client.close()


def _require_investigation_type(client) -> None:
    entity_types = client.admin.entity_types.list(exclude_unauthorized=False)
    names = {
        str(getattr(entity_type, "name", ""))
        for entity_type in entity_types
        if isinstance(getattr(entity_type, "name", None), str)
    }
    if "investigation" not in names:
        pytest.fail(
            "Live perf suite requires the 'investigation' entity type in the controlled tenant.",
            pytrace=False,
        )


@pytest.fixture(scope="session")
def perf_search_type(perf_live_client) -> str:
    _require_investigation_type(perf_live_client)
    return "investigation"


@pytest.fixture(scope="session")
def perf_investigation_fields(perf_live_client) -> dict[str, EntityFieldInfo]:
    """Writable field infos for the hard-required ``investigation`` entity type."""
    _require_investigation_type(perf_live_client)
    fields = residual.field_info_map(
        perf_live_client.admin.entity_types.fields(name="investigation")
    )
    if not fields:
        pytest.fail(
            "Live perf suite requires managed writable fields on the 'investigation' "
            "entity type in the controlled tenant.",
            pytrace=False,
        )
    return fields


@pytest.fixture(scope="session")
def perf_alert_create_context(perf_live_client) -> residual.AlertCreateContext:
    """Alert-create prerequisites discovered read-only; skips when incomplete."""
    context = residual.alert_create_context(perf_live_client)
    if context is None:
        pytest.skip("tenant does not support investigation-backed alert creation")
    return context


@pytest.fixture()
def perf_cleanup_registry():
    registry = CleanupRegistry()
    yield registry
    registry.run()


@pytest.fixture()
def perf_investigation_document(
    perf_live_client,
    perf_investigation_fields: dict[str, EntityFieldInfo],
    perf_cleanup_registry: CleanupRegistry,
):
    return create_managed_document(
        perf_live_client,
        entity_type_name="investigation",
        field_infos=perf_investigation_fields,
        cleanup=perf_cleanup_registry,
        seed=unique_token("perf-investigation"),
    )

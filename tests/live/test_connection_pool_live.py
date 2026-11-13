# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live check of the shared connection pool and ``SVIClient(limits=...)``.

With one connection allowed for the whole client, reads through three services
in a row only succeed if the services share one pool and hand the connection
back between calls. The offline twin of this test (tests/test_shared_connection_pool.py)
pins the same behaviour against a local socket.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient
from sasvi.auth import UsernamePasswordTokenProvider

pytestmark = [pytest.mark.live, pytest.mark.live_read]


def _one_connection_client(live_settings: Any) -> SVIClient:
    provider = UsernamePasswordTokenProvider(
        username=live_settings.username,
        password=live_settings.password,
        verify_ssl=live_settings.verify_ssl,
        timeout=live_settings.timeout,
    )
    return SVIClient(
        base_url=live_settings.base_url,
        verify_ssl=live_settings.verify_ssl,
        timeout=live_settings.timeout,
        auth=provider,
        # A cap for the whole client, not one per service.
        limits=httpx2.Limits(max_connections=1, max_keepalive_connections=1),
        echo_connection=False,
    )


def test_live_reads_across_services_share_one_connection(live_settings: Any) -> None:
    client = _one_connection_client(live_settings)
    with client:
        assert client.runtime_config.limits is not None
        entity_types = client.admin.entity_types.list()
        workflows = client.admin.workflows.list()
        rules = client.admin.routing_rules.list()
    assert entity_types
    assert workflows is not None
    assert rules is not None


def test_live_async_reads_across_services_share_one_connection(live_settings: Any) -> None:
    client = _one_connection_client(live_settings)

    async def scenario() -> tuple[Any, Any]:
        try:
            entity_types = await client.admin.entity_types.list_async()
            workflows = await client.admin.workflows.list_async()
            return entity_types, workflows
        finally:
            await client.close_async()

    entity_types, workflows = asyncio.run(scenario())
    assert entity_types
    assert workflows is not None

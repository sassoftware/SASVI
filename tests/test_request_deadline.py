# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: ``request_deadline_seconds`` bounds the call.

The setting was only ever consulted when scheduling a retry, so a single slow
response ignored it completely: a 20 ms "deadline" happily returned a 100 ms
call, and the docs called it a hard per-call cap. It now bounds every attempt.

Async gets a real wall-clock cap. Sync caps each timeout phase at the budget
left when the attempt starts, which `httpx2.MockTransport` cannot demonstrate by
waiting (it never enforces timeouts), so these tests assert the timeout actually
handed to the transport.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._runtime import _ACTIVE_DEADLINE
from sasvi.auth import StaticTokenProvider, UsernamePasswordTokenProvider
from sasvi.errors import DeadlineExceededError

BASE_URL = "https://viya.example.test"


def _client(handler: Any, *, async_handler: Any = None, **config: Any) -> SVIClient:
    settings = SVIConfig(
        base_url=BASE_URL,
        max_retries=config.pop("max_retries", 0),
        retry_backoff_seconds=config.pop("retry_backoff_seconds", 0.0),
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(async_handler or handler)},
        **config,
    )
    return SVIClient(config=settings, auth=StaticTokenProvider("fictional-token"))


def _timeouts(handler_calls: list[dict[str, Any]]) -> dict[str, float | None]:
    assert handler_calls, "the transport was never called"
    return handler_calls[-1]


def _recording_handler(calls: list[dict[str, Any]], response: httpx2.Response) -> Any:
    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(dict(request.extensions.get("timeout", {})))
        return response

    return handler


def test_sync_attempts_are_capped_at_the_remaining_budget() -> None:
    calls: list[dict[str, Any]] = []
    handler = _recording_handler(calls, httpx2.Response(200, json=[]))

    with _client(handler, request_deadline_seconds=0.5, timeout=30.0) as client:
        client.documents.list(entity_type_name="person")

    # Every phase is bounded by the budget, not by the 30 s client timeout.
    for phase, value in _timeouts(calls).items():
        assert value is not None and value <= 0.5, phase


def test_a_per_call_timeout_cannot_extend_the_budget() -> None:
    calls: list[dict[str, Any]] = []
    handler = _recording_handler(calls, httpx2.Response(200, json={}))

    with _client(handler, request_deadline_seconds=0.5) as client:
        # admin.transport passes timeouts like this for long server-side work.
        client.custom.get("/identities/users/@currentUser", timeout=300.0)

    for phase, value in _timeouts(calls).items():
        assert value is not None and value <= 0.5, phase


def test_a_caller_supplied_extensions_timeout_is_capped_too() -> None:
    calls: list[dict[str, Any]] = []
    handler = _recording_handler(calls, httpx2.Response(200, json={}))

    with _client(handler, request_deadline_seconds=0.5) as client:
        client.custom.get(
            "/identities/users/@currentUser",
            extensions={"timeout": {"connect": 60.0, "read": 60.0, "write": 60.0, "pool": 60.0}},
        )

    for phase, value in _timeouts(calls).items():
        assert value is not None and value <= 0.5, phase


def test_without_a_deadline_the_client_timeout_is_untouched() -> None:
    calls: list[dict[str, Any]] = []
    handler = _recording_handler(calls, httpx2.Response(200, json=[]))

    with _client(handler, timeout=7.0) as client:
        client.documents.list(entity_type_name="person")

    assert _timeouts(calls)["read"] == 7.0


def test_async_enforces_a_hard_wall_clock_cap() -> None:
    async def slow(request: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(1.0)
        return httpx2.Response(200, json=[])

    async def run() -> float:
        with _client(
            lambda r: httpx2.Response(200), async_handler=slow, request_deadline_seconds=0.05
        ) as client:
            started = time.monotonic()
            with pytest.raises(DeadlineExceededError) as raised:
                await client.documents.list_async(entity_type_name="person")
            assert raised.value.deadline_seconds == 0.05
            assert raised.value.outcome_unknown is True
            return time.monotonic() - started

    # The attempt is cancelled at the budget, nowhere near the 1 s response.
    assert asyncio.run(run()) < 0.9


def test_no_attempt_starts_once_the_budget_is_spent() -> None:
    attempts = {"count": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        time.sleep(0.06)
        return httpx2.Response(503, json={"message": "unavailable"})

    with _client(handler, request_deadline_seconds=0.05, max_retries=3) as client:
        with pytest.raises(DeadlineExceededError):
            client.documents.list(entity_type_name="person")

    # One attempt ran; the budget was gone before a second could start.
    assert attempts["count"] == 1


def test_retry_after_past_the_budget_fails_fast_with_the_status() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(503, headers={"Retry-After": "30"}, json={"message": "slow down"})

    with _client(handler, request_deadline_seconds=1.0, max_retries=2) as client:
        with pytest.raises(DeadlineExceededError) as raised:
            client.documents.list(entity_type_name="person")

    assert raised.value.status_code == 503
    assert raised.value.deadline_seconds == 1.0


def test_token_acquisition_inherits_the_calling_budget() -> None:
    token_timeouts: list[dict[str, Any]] = []

    def token_handler(request: httpx2.Request) -> httpx2.Response:
        token_timeouts.append(dict(request.extensions.get("timeout", {})))
        return httpx2.Response(200, json={"access_token": "t", "expires_in": 3600})

    provider = UsernamePasswordTokenProvider(
        username="sas",
        password="fictional",
        base_url=BASE_URL,
        timeout=30.0,
        sync_httpx_args={"transport": httpx2.MockTransport(token_handler)},
    )
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        request_deadline_seconds=0.5,
        sync_httpx_args={
            "transport": httpx2.MockTransport(lambda request: httpx2.Response(200, json=[]))
        },
    )
    with SVIClient(config=config, auth=provider) as client:
        client.documents.list(entity_type_name="person")

    # The SASLogon client has no budget of its own; it must not outlive the
    # request that triggered it.
    assert token_timeouts
    for phase, value in token_timeouts[-1].items():
        assert value is not None and value <= 0.5, phase


def test_the_active_deadline_is_cleared_after_the_call() -> None:
    with _client(
        lambda request: httpx2.Response(200, json=[]), request_deadline_seconds=0.5
    ) as client:
        client.documents.list(entity_type_name="person")

    assert _ACTIVE_DEADLINE.get() is None

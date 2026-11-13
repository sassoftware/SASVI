# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: the alerting-event poll checks its interval and its timeout.

``AlertingEvent.alert(wait=True)`` accepted ``poll_interval=0`` (3,256 requests
in 0.3 s against a mock), raised a bare ``ValueError`` from ``time.sleep`` for a
negative one, and slept a full interval after the deadline had passed.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import ValidationError


def _event(requests: list[str]) -> Any:
    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request.url.path)
        return httpx2.Response(200, json={"alertingEventId": "E1", "id": "E1"})

    transport = httpx2.MockTransport(handler)
    client = SVIClient(
        config=SVIConfig(
            base_url="https://svi.example.test",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )
    return client.alerts.events.get(event_id="E1")


def _resolve(event: Any, mode: str, **kwargs: Any) -> Any:
    if mode == "sync":
        return event.alert(**kwargs)
    return asyncio.run(event.alert_async(**kwargs))


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize(
    "kwargs",
    [
        {"poll_interval": 0},
        {"poll_interval": -1},
        {"poll_interval": float("nan")},
        {"timeout": -0.1},
        {"timeout": float("nan")},
    ],
    ids=["interval-zero", "interval-negative", "interval-nan", "timeout-negative", "timeout-nan"],
)
def test_bad_poll_arguments_are_refused_before_any_request(
    kwargs: dict[str, float], mode: str
) -> None:
    requests: list[str] = []
    event = _event(requests)
    requests.clear()

    with pytest.raises(ValidationError):
        _resolve(event, mode, **{"timeout": 0.3, **kwargs})

    assert requests == []


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_poll_returns_when_the_timeout_is_spent_not_an_interval_later(mode: str) -> None:
    requests: list[str] = []
    event = _event(requests)
    requests.clear()

    began = time.monotonic()
    result = _resolve(event, mode, timeout=0.2, poll_interval=5.0)
    elapsed = time.monotonic() - began

    assert result is None
    assert elapsed < 2.0
    assert 1 <= len(requests) <= 2


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_poll_spaces_its_requests_by_the_interval(mode: str) -> None:
    requests: list[str] = []
    event = _event(requests)
    requests.clear()

    assert _resolve(event, mode, timeout=0.35, poll_interval=0.1) is None

    assert 2 <= len(requests) <= 5

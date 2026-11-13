# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A queued transport import can be picked up again, and one bad poll does not lose it.

``import_all(wait=False)`` returned a ``job_url`` that nothing in the SDK
could check. With ``wait=True`` one status poll that timed out raised a bare
``NetworkError`` with no ``result``, so the caller lost the job URL while the
import kept running on the server, and the obvious reaction was to submit the
whole import a second time.
"""

from __future__ import annotations

import io
import logging
import zipfile
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig, TransportImportResult
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AuthConfigurationError, ConfigurationImportError
from tests import shared_loop

BASE = "https://viya.example.test"
IMPORT_PATH = "/svi-transport/v1/solution/importAll"
JOB_PATH = "/svi-transport/v1/jobs/abc"
JOB_URL = f"{BASE}{JOB_PATH}"

MODES = ["sync", "async"]
Step = Callable[[httpx2.Request], httpx2.Response]


def _archive() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("manifest.properties", ".system.version.number=1\n")
    return buffer.getvalue()


def _job(status: str) -> Step:
    return lambda _request: httpx2.Response(200, json={"id": "abc", "status": status})


def _read_timeout(request: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadTimeout("slow", request=request)


def _unavailable(_request: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(503, json={"message": "down"})


class _Tenant:
    """Answer the import POST with 202, then play one step per status poll."""

    def __init__(self, *polls: Step) -> None:
        self._polls = list(polls)
        self.requests: list[tuple[str, str]] = []
        self.poll_timeouts: list[dict[str, Any]] = []

    @property
    def polls(self) -> int:
        return sum(1 for method, _ in self.requests if method == "GET")

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append((request.method, request.url.path))
        if request.method == "POST":
            return httpx2.Response(202, headers={"Location": JOB_PATH}, json={})
        self.poll_timeouts.append(dict(request.extensions.get("timeout", {})))
        step = self._polls.pop(0) if len(self._polls) > 1 else self._polls[0]
        return step(request)


def _client(tenant: _Tenant) -> SVIClient:
    transport = httpx2.MockTransport(tenant)
    config = SVIConfig(
        base_url=BASE,
        # The SDK's own GET retries are not under test; one attempt per poll
        # keeps the request count equal to the poll count.
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("token"))


def _call(mode: str, client: SVIClient, name: str, *args: Any, **kwargs: Any) -> Any:
    transport = client.admin.transport
    if mode == "sync":
        return getattr(transport, name)(*args, **kwargs)
    return shared_loop.run(getattr(transport, f"{name}_async")(*args, **kwargs))


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Replace the transport module's clock and sleeps with a fake."""
    state = SimpleNamespace(now=0.0, sleeps=[])

    def sleep(seconds: float) -> None:
        state.sleeps.append(seconds)
        state.now += seconds

    async def async_sleep(seconds: float) -> None:
        sleep(seconds)

    monkeypatch.setattr(
        "sasvi.admin._transport.time", SimpleNamespace(monotonic=lambda: state.now, sleep=sleep)
    )
    monkeypatch.setattr("sasvi.admin._transport.asyncio", SimpleNamespace(sleep=async_sleep))
    monkeypatch.setattr("sasvi.admin._transport._jittered", lambda delay: delay)
    return state


@pytest.mark.parametrize("mode", MODES)
def test_a_result_from_wait_false_can_be_waited_on(mode: str, clock: SimpleNamespace) -> None:
    tenant = _Tenant(_job("running"), _job("completed"))
    client = _client(tenant)

    submitted = _call(mode, client, "import_all", _archive(), wait=False)
    assert submitted.pending is True

    final = _call(mode, client, "wait_for_import", submitted, timeout=60, poll_interval=2)

    assert final.success is True
    assert final.job_status == "completed"
    assert final.job_url == JOB_URL
    assert tenant.requests == [("POST", IMPORT_PATH), ("GET", JOB_PATH), ("GET", JOB_PATH)]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("job_url", [JOB_URL, JOB_PATH], ids=["absolute", "relative"])
def test_a_saved_job_url_can_be_waited_on(mode: str, job_url: str, clock: SimpleNamespace) -> None:
    tenant = _Tenant(_job("completed"))

    final = _call(mode, _client(tenant), "wait_for_import", job_url, timeout=60, poll_interval=2)

    assert isinstance(final, TransportImportResult)
    assert final.success is True
    assert final.job_url == JOB_URL
    assert tenant.requests == [("GET", JOB_PATH)]


@pytest.mark.parametrize("mode", MODES)
def test_a_job_url_on_another_origin_is_refused_before_any_request(mode: str) -> None:
    tenant = _Tenant(_job("completed"))

    with pytest.raises(AuthConfigurationError, match="different origin"):
        _call(mode, _client(tenant), "wait_for_import", "https://evil.example.test/jobs/abc")

    assert tenant.requests == []


@pytest.mark.parametrize("mode", MODES)
def test_a_finished_result_is_returned_without_polling(mode: str) -> None:
    tenant = _Tenant(_job("completed"))
    done = TransportImportResult(status_code=200, components_invoked=1, components_successful=1)

    assert _call(mode, _client(tenant), "wait_for_import", done) is done
    assert tenant.requests == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("failure", [_read_timeout, _unavailable], ids=["timeout", "http-503"])
def test_one_failed_poll_is_logged_and_retried(
    mode: str, failure: Step, clock: SimpleNamespace, caplog: pytest.LogCaptureFixture
) -> None:
    tenant = _Tenant(failure, _job("running"), failure, _job("completed"))

    with caplog.at_level(logging.WARNING, logger="sasvi.admin._transport"):
        final = _call(mode, _client(tenant), "import_all", _archive(), timeout=60, poll_interval=2)

    assert final.success is True
    assert tenant.polls == 4
    warnings = [record for record in caplog.records if record.levelno == logging.WARNING]
    assert len(warnings) == 2
    assert "status check failed" in warnings[0].getMessage()
    assert JOB_PATH in warnings[0].getMessage()


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("failure", [_read_timeout, _unavailable], ids=["timeout", "http-503"])
def test_five_failed_polls_in_a_row_give_up_and_keep_the_job_url(
    mode: str, failure: Step, clock: SimpleNamespace
) -> None:
    tenant = _Tenant(failure)

    with pytest.raises(ConfigurationImportError, match="may still be running") as caught:
        _call(mode, _client(tenant), "import_all", _archive(), timeout=600, poll_interval=2)

    assert tenant.polls == 5
    error = caught.value
    assert error.result.job_url == JOB_URL
    assert error.result.accepted is True
    assert error.outcome_unknown is True
    assert JOB_URL in str(error)
    assert "wait_for_import" in str(error)
    assert error.__cause__ is not None


@pytest.mark.parametrize("mode", MODES)
def test_a_good_poll_resets_the_failure_count(mode: str, clock: SimpleNamespace) -> None:
    bad = [_read_timeout] * 4
    tenant = _Tenant(*bad, _job("running"), *bad, _job("completed"))

    final = _call(mode, _client(tenant), "import_all", _archive(), timeout=600, poll_interval=2)

    assert final.success is True
    assert tenant.polls == 10


@pytest.mark.parametrize("mode", MODES)
def test_failed_polls_that_run_out_the_clock_still_carry_the_result(
    mode: str, clock: SimpleNamespace
) -> None:
    tenant = _Tenant(_read_timeout)

    with pytest.raises(ConfigurationImportError, match="did not finish within 5s") as caught:
        _call(mode, _client(tenant), "import_all", _archive(), timeout=5, poll_interval=2)

    assert caught.value.result.job_url == JOB_URL
    assert tenant.polls == 3
    assert "ReadTimeout" in str(caught.value)


@pytest.mark.parametrize("mode", MODES)
def test_a_rejected_poll_is_not_retried(mode: str, clock: SimpleNamespace) -> None:
    tenant = _Tenant(lambda _request: httpx2.Response(404, json={"message": "gone"}))

    with pytest.raises(ConfigurationImportError, match="may still be running") as caught:
        _call(mode, _client(tenant), "import_all", _archive(), timeout=60, poll_interval=2)

    assert caught.value.status_code == 404
    assert tenant.polls == 1


@pytest.mark.parametrize("mode", MODES)
def test_each_poll_times_out_within_the_budget_that_is_left(
    mode: str, clock: SimpleNamespace
) -> None:
    tenant = _Tenant(_job("running"))

    with pytest.raises(ConfigurationImportError, match="did not finish within 5s"):
        _call(mode, _client(tenant), "import_all", _archive(), timeout=5, poll_interval=2)

    # Polls start at t=0, 2 and 4 with 5, 3 and 1 seconds left.
    reads = [timeout["read"] for timeout in tenant.poll_timeouts]
    assert len(reads) == 3
    for read, ceiling in zip(reads, (5.0, 3.0, 1.0), strict=True):
        assert read <= ceiling

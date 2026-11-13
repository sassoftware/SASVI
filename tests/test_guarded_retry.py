# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: a conditional write is not resent after an uncertain outcome.

The default ``retry_methods`` include PUT and DELETE, and the loop resent them
after a lost response or a 5xx. The SDK's writes are ``If-Match`` PUTs. When
the server applied the PUT and the response was lost, the retry carried the old
ETag and the caller saw a 412 for a write that had succeeded.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi._runtime import (
    _NO_RETRY,
    RetryingAsyncClient,
    RetryingClient,
    _decide,
    _is_guarded,
    _Policy,
    _Raise,
    _Retry,
    _Return,
    no_retry,
)
from sasvi.auth import StaticTokenProvider
from sasvi.custom import CustomEndpointClient
from sasvi.errors import NetworkError, ServiceUnreachableError
from tests import shared_loop

BASE_URL = "https://viya.example.test"
URL = f"{BASE_URL}/documents/person/1"
_KINDS = ["sync", "async"]
RETRY_METHODS = frozenset({"DELETE", "GET", "HEAD", "OPTIONS", "PUT"})
RETRY_STATUSES = frozenset({408, 429, 500, 502, 503, 504})


def _settings(handler: Any) -> dict[str, Any]:
    return {
        "transport": httpx2.MockTransport(handler),
        "max_retries": 2,
        "retry_statuses": RETRY_STATUSES,
        "retry_methods": RETRY_METHODS,
        "retry_backoff_seconds": 0.0,
    }


def _send(kind: str, handler: Any, method: str, *, scoped: bool = False, **kwargs: Any) -> Any:
    """Return the response, or the exception the request raised."""

    def scope() -> Any:
        return no_retry() if scoped else _NullScope()

    if kind == "sync":
        with RetryingClient(**_settings(handler)) as client, scope():
            try:
                return client.request(method, URL, **kwargs)
            except Exception as exc:  # noqa: BLE001 - the failure is the observation
                return exc

    async def run() -> Any:
        async with RetryingAsyncClient(**_settings(handler)) as client:
            with scope():
                try:
                    return await client.request(method, URL, **kwargs)
                except Exception as exc:  # noqa: BLE001 - the failure is the observation
                    return exc

    return shared_loop.run(run())


class _NullScope:
    def __enter__(self) -> None:
        return None

    def __exit__(self, *_exc: object) -> None:
        return None


@pytest.mark.parametrize("kind", _KINDS)
def test_a_lost_response_to_an_if_match_put_is_not_turned_into_a_412(kind: str) -> None:
    """The server applies the write, the response is lost, and no retry follows."""
    state = {"etag": "v1", "attempts": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        state["attempts"] += 1
        if request.headers.get("if-match") != state["etag"]:
            return httpx2.Response(412, json={"message": "precondition failed"})
        state["etag"] = "v2"
        raise httpx2.ReadTimeout("response lost", request=request)

    client = SVIClient(
        config=SVIConfig(
            base_url=BASE_URL,
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
            async_httpx_args={"transport": httpx2.MockTransport(handler)},
        ),
        auth=StaticTokenProvider("fictional-token"),
        echo_connection=False,
    )
    generated = client.api.datahub._client
    arguments: dict[str, Any] = {"json": {"a": 1}, "headers": {"If-Match": "v1"}}

    with pytest.raises(NetworkError) as caught:
        if kind == "sync":
            generated.get_httpx_client().put("/documents/person/1", **arguments)
        else:
            shared_loop.run(
                generated.get_async_httpx_client().put("/documents/person/1", **arguments)
            )

    assert caught.value.outcome_unknown is True
    assert caught.value.attempts == 1
    assert state == {"etag": "v2", "attempts": 1}


_GUARDS: dict[str, dict[str, Any]] = {
    "unguarded": {},
    "if-match": {"headers": {"If-Match": '"v1"'}},
    "if-unmodified-since": {"headers": [("if-unmodified-since", "Fri, 18 Sep 2026 09:00:00 GMT")]},
    "if-none-match": {"headers": httpx2.Headers({"IF-NONE-MATCH": "*"})},
    "extension": {"extensions": {"sasvi_no_retry": True}},
    "scope": {"scoped": True},
}


def _fault(fault: str, calls: list[str]) -> Any:
    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request.method)
        if fault == "never-left":
            raise httpx2.ConnectError("refused", request=request)
        if fault == "pool-timeout":
            raise httpx2.PoolTimeout("no free connection", request=request)
        if fault == "uncertain":
            raise httpx2.ReadError("connection reset", request=request)
        if fault == "status-429":
            return httpx2.Response(429, headers={"Retry-After": "0"})
        if fault == "status-408":
            return httpx2.Response(408)
        return httpx2.Response(503)

    return handler


_FAULTS = ["never-left", "pool-timeout", "uncertain", "status-408", "status-429", "status-503"]


@pytest.mark.parametrize("fault", _FAULTS)
@pytest.mark.parametrize("guard", list(_GUARDS))
@pytest.mark.parametrize("kind", _KINDS)
def test_a_guarded_put_is_resent_only_when_it_was_not_applied(
    kind: str, guard: str, fault: str
) -> None:
    calls: list[str] = []

    result = _send(kind, _fault(fault, calls), "PUT", **_GUARDS[guard])

    stops_early = guard != "unguarded" and fault in {"uncertain", "status-503"}
    assert len(calls) == (1 if stops_early else 3)
    if fault == "never-left":
        assert isinstance(result, ServiceUnreachableError)
        assert result.outcome_unknown is False
    elif fault == "pool-timeout":
        assert isinstance(result, NetworkError)
        assert result.outcome_unknown is False
    elif fault == "uncertain":
        assert isinstance(result, NetworkError)
        assert result.outcome_unknown is True
        assert result.attempts == len(calls)
    else:
        assert isinstance(result, httpx2.Response)
        assert result.status_code == int(fault.removeprefix("status-"))


@pytest.mark.parametrize("kind", _KINDS)
def test_a_conditional_get_is_still_retried(kind: str) -> None:
    calls: list[str] = []

    _send(kind, _fault("uncertain", calls), "GET", headers={"If-None-Match": '"v1"'})

    assert len(calls) == 3


@pytest.mark.parametrize("kind", _KINDS)
def test_a_nested_token_failure_is_retried_for_a_guarded_put(kind: str) -> None:
    calls: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request.method)
        # What BearerTokenAuth raises when token acquisition fails.
        raise NetworkError("token endpoint unreachable", outcome_unknown=True)

    result = _send(kind, handler, "PUT", headers={"If-Match": "v1"})

    assert isinstance(result, NetworkError)
    assert result.outcome_unknown is False
    assert len(calls) == 3


@pytest.mark.parametrize("first", ["uncertain", "status-503"])
@pytest.mark.parametrize("kind", _KINDS)
def test_a_delete_404_after_an_uncertain_attempt_is_tagged(
    kind: str, first: str, caplog: pytest.LogCaptureFixture
) -> None:
    calls: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request.method)
        if len(calls) == 1:
            if first == "uncertain":
                raise httpx2.ReadTimeout("response lost", request=request)
            return httpx2.Response(503)
        return httpx2.Response(404)

    with caplog.at_level(logging.WARNING, logger="sasvi._runtime"):
        result = _send(kind, handler, "DELETE")

    assert isinstance(result, httpx2.Response)
    assert result.status_code == 404
    assert result.extensions["sasvi_prior_attempt_outcome_unknown"] is True
    assert len(calls) == 2
    assert "may have deleted" in caplog.text


@pytest.mark.parametrize("first", ["never-left", "status-429", "none"])
@pytest.mark.parametrize("kind", _KINDS)
def test_a_delete_404_with_no_uncertain_attempt_is_not_tagged(
    kind: str, first: str, caplog: pytest.LogCaptureFixture
) -> None:
    calls: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request.method)
        if len(calls) == 1 and first == "never-left":
            raise httpx2.ConnectError("refused", request=request)
        if len(calls) == 1 and first == "status-429":
            return httpx2.Response(429, headers={"Retry-After": "0"})
        return httpx2.Response(404)

    with caplog.at_level(logging.WARNING, logger="sasvi._runtime"):
        result = _send(kind, handler, "DELETE")

    assert isinstance(result, httpx2.Response)
    assert "sasvi_prior_attempt_outcome_unknown" not in result.extensions
    assert "may have deleted" not in caplog.text


@pytest.mark.parametrize("kind", _KINDS)
def test_the_custom_client_forwards_the_no_retry_extension(kind: str) -> None:
    calls: list[str] = []
    handler = _fault("status-503", calls)
    client = CustomEndpointClient(
        config=SVIConfig(
            base_url=BASE_URL,
            max_retries=2,
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
            async_httpx_args={"transport": httpx2.MockTransport(handler)},
        ),
        token_provider=StaticTokenProvider("fictional-token"),
    )
    extensions = {"sasvi_no_retry": True}

    if kind == "sync":
        unguarded = client.put("/thing", json={})
        guarded = client.put("/thing", json={}, extensions=extensions)
    else:
        unguarded = shared_loop.run(client.put_async("/thing", json={}))
        guarded = shared_loop.run(client.put_async("/thing", json={}, extensions=extensions))

    assert unguarded.status_code == guarded.status_code == 503
    assert len(calls) == 3 + 1


def test_no_retry_does_not_reach_another_thread() -> None:
    seen: list[bool] = []

    with no_retry():
        worker = threading.Thread(target=lambda: seen.append(_NO_RETRY.get()))
        worker.start()
        worker.join()
        assert _NO_RETRY.get() is True

    assert seen == [False]
    assert _NO_RETRY.get() is False


def test_no_retry_does_not_reach_a_sibling_task() -> None:
    async def guarded(entered: asyncio.Event, release: asyncio.Event) -> bool:
        with no_retry():
            entered.set()
            await release.wait()
            return _NO_RETRY.get()

    async def sibling(entered: asyncio.Event, release: asyncio.Event) -> bool:
        await entered.wait()
        try:
            return _NO_RETRY.get()
        finally:
            release.set()

    async def run() -> list[bool]:
        entered, release = asyncio.Event(), asyncio.Event()
        results = await asyncio.gather(guarded(entered, release), sibling(entered, release))
        return [*results, _NO_RETRY.get()]

    assert shared_loop.run(run()) == [True, False, False]


def test_no_retry_ends_when_the_block_raises() -> None:
    with pytest.raises(KeyError), no_retry():
        raise KeyError("boom")

    assert _NO_RETRY.get() is False


def test_is_guarded_ignores_headers_it_cannot_read() -> None:
    assert _is_guarded("PUT", {"headers": 7}) is False
    assert _is_guarded("PUT", {}) is False
    assert _is_guarded("put", {"headers": {"if-match": "v1"}}) is True


_POLICY = _Policy(
    max_retries=2,
    retry_statuses=RETRY_STATUSES | {418},
    retry_methods=RETRY_METHODS,
    backoff_seconds=1.0,
    deadline_seconds=None,
)


def _decision(**overrides: Any) -> Any:
    settings: dict[str, Any] = {
        "policy": _POLICY,
        "method": "PUT",
        "shown_url": URL,
        "attempt": 0,
        "guarded": True,
        "deadline": None,
        "now": 100.0,
        "jitter": lambda delay: delay,
    }
    settings.update(overrides)
    return _decide(**settings)


def test_decide_for_a_guarded_request() -> None:
    request = httpx2.Request("PUT", URL)

    lost = _decision(exc=httpx2.ReadTimeout("lost", request=request))
    refused = _decision(exc=httpx2.ConnectError("refused", request=request))

    assert isinstance(lost, _Raise)
    assert isinstance(lost.error, NetworkError)
    assert lost.error.outcome_unknown is True
    assert refused == _Retry(1.0, uncertain=False)
    assert _decision(response=httpx2.Response(503, request=request)) == _Return("final:error")
    assert _decision(response=httpx2.Response(429, request=request)) == _Retry(1.0)
    # A configured status that is neither 408 nor 429 says nothing about the write.
    assert _decision(response=httpx2.Response(418, request=request)) == _Return("final:error")


def test_decide_marks_what_an_unguarded_retry_leaves_uncertain() -> None:
    request = httpx2.Request("DELETE", URL)

    def decide(**overrides: Any) -> Any:
        return _decision(**{"method": "DELETE", "guarded": False, **overrides})

    assert decide(exc=httpx2.ReadTimeout("lost", request=request)) == _Retry(1.0, uncertain=True)
    assert decide(response=httpx2.Response(503, request=request)) == _Retry(1.0, uncertain=True)
    assert decide(response=httpx2.Response(429, request=request)) == _Retry(1.0, uncertain=False)
    gone = httpx2.Response(404, request=request)
    assert decide(response=gone, prior_uncertain=True) == _Return(
        "final:error", prior_outcome_unknown=True
    )
    assert decide(response=gone) == _Return("final:error")
    assert decide(response=gone, prior_uncertain=True, method="PUT") == _Return("final:error")

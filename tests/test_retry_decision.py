# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests: the sync and async retry loops share one decision.

``RetryingClient`` and ``RetryingAsyncClient`` each carried their own copy of
the retry loop, and nothing kept the copies equal. These tests pin the shared
``_decide`` function branch by branch, then drive both clients through the same
faults and require the same error type, attempt count, ``outcome_unknown`` and
log-outcome sequence from each.
"""

from __future__ import annotations

import ast
import asyncio
import ssl
from pathlib import Path
from typing import Any

import httpx2
import pytest

import sasvi._runtime as runtime
from sasvi._runtime import (
    _RETRY_AFTER_CAP_SECONDS,
    RetryingAsyncClient,
    RetryingClient,
    _decide,
    _Policy,
    _Raise,
    _Retry,
    _Return,
)
from sasvi.errors import (
    DeadlineExceededError,
    NetworkError,
    ResponseTooLargeError,
    ServiceUnreachableError,
    TLSError,
    ValidationError,
)

URL = "https://viya.example.test/documents/person/1"
RETRY_METHODS = frozenset({"DELETE", "GET", "HEAD", "OPTIONS", "PUT"})
RETRY_STATUSES = frozenset({408, 429, 500, 502, 503, 504})

POLICY = _Policy(
    max_retries=2,
    retry_statuses=RETRY_STATUSES,
    retry_methods=RETRY_METHODS,
    backoff_seconds=1.0,
    deadline_seconds=None,
)


def _request(method: str = "GET") -> httpx2.Request:
    return httpx2.Request(method, URL)


def _tls_failure() -> httpx2.ConnectError:
    try:
        try:
            raise ssl.SSLError("certificate verify failed")
        except ssl.SSLError:
            # httpx2 attaches the SSL error by implicit chaining.
            raise httpx2.ConnectError("tls handshake failed", request=_request())  # noqa: B904
    except httpx2.ConnectError as exc:
        return exc


def _decision(**overrides: Any) -> Any:
    settings: dict[str, Any] = {
        "policy": POLICY,
        "method": "GET",
        "shown_url": URL,
        "attempt": 0,
        "guarded": False,
        "deadline": None,
        "now": 100.0,
        "jitter": lambda delay: delay,
    }
    settings.update(overrides)
    return _decide(**settings)


def test_decide_never_retries_a_tls_failure() -> None:
    decision = _decision(exc=_tls_failure())

    assert isinstance(decision, _Raise)
    assert isinstance(decision.error, TLSError)
    assert decision.tls_warning is True
    assert decision.log_outcome == "final:error"


def test_decide_retries_a_request_that_never_left() -> None:
    cause = httpx2.ConnectError("refused", request=_request())

    decision = _decision(exc=cause, attempt=1)

    assert decision == _Retry(2.0)


def test_decide_retries_an_uncertain_failure_on_a_retryable_method() -> None:
    decision = _decision(exc=httpx2.ReadTimeout("lost", request=_request()))

    assert decision == _Retry(1.0, uncertain=True)


def test_decide_raises_an_uncertain_failure_on_a_method_it_may_not_resend() -> None:
    cause = httpx2.ReadTimeout("lost", request=_request("POST"))

    decision = _decision(exc=cause, method="POST")

    assert isinstance(decision, _Raise)
    assert isinstance(decision.error, NetworkError)
    assert decision.error.outcome_unknown is True
    assert decision.cause is cause
    assert decision.tls_warning is False


def test_decide_raises_a_failure_that_is_not_a_network_error() -> None:
    decision = _decision(exc=httpx2.UnsupportedProtocol("ftp"))

    assert isinstance(decision, _Raise)
    assert isinstance(decision.error, ValidationError)


def test_decide_restates_a_nested_token_failure_as_never_sent() -> None:
    nested = NetworkError("token endpoint down", outcome_unknown=True)

    decision = _decision(exc=nested, attempt=2)

    assert isinstance(decision, _Raise)
    assert isinstance(decision.error, NetworkError)
    assert decision.error.outcome_unknown is False
    assert decision.error.attempts == 3


def test_decide_retries_a_retryable_status() -> None:
    decision = _decision(response=httpx2.Response(503, request=_request()))

    assert decision == _Retry(1.0, uncertain=True)


@pytest.mark.parametrize(("status", "outcome"), [(200, "final"), (404, "final:error")])
def test_decide_returns_a_status_it_does_not_retry(status: int, outcome: str) -> None:
    decision = _decision(response=httpx2.Response(status, request=_request()))

    assert decision == _Return(outcome)


def test_decide_returns_a_retryable_status_on_a_method_it_may_not_resend() -> None:
    decision = _decision(method="POST", response=httpx2.Response(503, request=_request("POST")))

    assert decision == _Return("final:error")


def test_decide_stops_on_the_last_attempt() -> None:
    failed = _decision(exc=httpx2.ReadTimeout("lost", request=_request()), attempt=2)
    answered = _decision(response=httpx2.Response(503, request=_request()), attempt=2)

    assert isinstance(failed, _Raise)
    assert isinstance(failed.error, NetworkError)
    assert failed.error.attempts == 3
    assert answered == _Return("final:error")


def test_decide_raises_when_the_backoff_would_pass_the_deadline() -> None:
    cause = httpx2.ReadTimeout("lost", request=_request())

    failed = _decision(exc=cause, deadline=100.5)
    answered = _decision(response=httpx2.Response(503, request=_request()), deadline=101.0)

    assert isinstance(failed, _Raise)
    assert isinstance(failed.error, DeadlineExceededError)
    assert failed.error.outcome_unknown is True
    assert failed.cause is cause
    # The attempt itself was retryable, and its log line says so.
    assert failed.log_outcome == "retry"
    assert isinstance(answered, _Raise)
    assert isinstance(answered.error, DeadlineExceededError)
    assert answered.error.status_code == 503
    assert answered.error.outcome_unknown is False
    assert answered.cause is None


def test_decide_retries_when_the_backoff_fits_the_deadline() -> None:
    decision = _decision(response=httpx2.Response(503, request=_request()), deadline=101.5)

    assert decision == _Retry(1.0, uncertain=True)


def test_decide_honours_a_longer_retry_after_and_caps_it() -> None:
    def answered(retry_after: str) -> Any:
        response = httpx2.Response(429, headers={"Retry-After": retry_after}, request=_request())
        return _decision(response=response)

    assert answered("7") == _Retry(7.0)
    # A shorter directive does not shorten the backoff.
    assert answered("0.25") == _Retry(1.0)
    assert answered("86400") == _Retry(_RETRY_AFTER_CAP_SECONDS)


def test_decide_counts_a_retry_after_against_the_deadline() -> None:
    response = httpx2.Response(429, headers={"Retry-After": "30"}, request=_request())

    decision = _decision(response=response, deadline=110.0)

    assert isinstance(decision, _Raise)
    assert isinstance(decision.error, DeadlineExceededError)


def test_decide_applies_the_jitter_it_is_given() -> None:
    decision = _decision(
        response=httpx2.Response(503, request=_request()), attempt=1, jitter=lambda delay: delay / 4
    )

    assert decision == _Retry(0.5, uncertain=True)


# ---------------------------------------------------------------------------
# Sync/async parity
# ---------------------------------------------------------------------------

_BODY_CAP = 16


def _fault_handler(fault: str, calls: list[str]) -> Any:
    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request.method)
        if fault == "connect-error":
            raise httpx2.ConnectError("refused", request=request)
        if fault == "read-timeout":
            raise httpx2.ReadTimeout("response lost", request=request)
        if fault == "tls-failure":
            try:
                raise ssl.SSLError("certificate verify failed")
            except ssl.SSLError:
                raise httpx2.ConnectError("tls handshake failed", request=request)  # noqa: B904
        if fault == "status-503":
            return httpx2.Response(503, json={})
        if fault == "status-429":
            return httpx2.Response(429, headers={"Retry-After": "0"}, json={})
        if fault == "oversize-body":
            return httpx2.Response(200, content=b"x" * (_BODY_CAP * 4))
        raise AssertionError(fault)

    return handler


def _observe(kind: str, method: str, fault: str, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    calls: list[str] = []
    outcomes: list[str] = []

    def record(*_args: Any, outcome: str, **_kwargs: Any) -> None:
        outcomes.append(outcome)

    monkeypatch.setattr(runtime, "log_http_response", record)
    monkeypatch.setattr(runtime, "log_http_transport_error", record)
    settings: dict[str, Any] = {
        "transport": httpx2.MockTransport(_fault_handler(fault, calls)),
        "max_retries": 2,
        "retry_statuses": RETRY_STATUSES,
        "retry_methods": RETRY_METHODS,
        "retry_backoff_seconds": 0.0,
        "max_response_bytes": _BODY_CAP,
    }
    seen: dict[str, Any] = {"error": None, "outcome_unknown": None, "status": None}

    def note(exc: Exception) -> None:
        seen["error"] = type(exc)
        seen["outcome_unknown"] = getattr(exc, "outcome_unknown", None)

    if kind == "sync":
        with RetryingClient(**settings) as client:
            try:
                seen["status"] = client.request(method, URL).status_code
            except Exception as exc:  # noqa: BLE001 - the type is the observation
                note(exc)
    else:

        async def run() -> None:
            async with RetryingAsyncClient(**settings) as client:
                try:
                    seen["status"] = (await client.request(method, URL)).status_code
                except Exception as exc:  # noqa: BLE001 - the type is the observation
                    note(exc)

        asyncio.run(run())
    return {**seen, "attempts": len(calls), "log_outcomes": outcomes}


def _expected(method: str, fault: str) -> dict[str, Any]:
    retried = method in RETRY_METHODS
    attempts = 3 if retried else 1
    trail = ["retry", "retry", "final:error"] if retried else ["final:error"]
    blank: dict[str, Any] = {"error": None, "outcome_unknown": None, "status": None}
    if fault == "connect-error":
        return {
            **blank,
            "error": ServiceUnreachableError,
            "outcome_unknown": False,
            "attempts": attempts,
            "log_outcomes": trail,
        }
    if fault == "read-timeout":
        return {
            **blank,
            "error": NetworkError,
            "outcome_unknown": True,
            "attempts": attempts,
            "log_outcomes": trail,
        }
    if fault == "tls-failure":
        return {**blank, "error": TLSError, "attempts": 1, "log_outcomes": ["final:error"]}
    if fault == "oversize-body":
        # The cap is enforced in `send`, below the retry loop, and is final.
        return {**blank, "error": ResponseTooLargeError, "attempts": 1, "log_outcomes": []}
    status = 503 if fault == "status-503" else 429
    return {**blank, "status": status, "attempts": attempts, "log_outcomes": trail}


_FAULTS = (
    "connect-error",
    "read-timeout",
    "status-503",
    "status-429",
    "tls-failure",
    "oversize-body",
)


@pytest.mark.parametrize("fault", _FAULTS)
@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE", "POST"])
@pytest.mark.parametrize("kind", ["sync", "async"])
def test_sync_and_async_loops_agree(
    kind: str, method: str, fault: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _observe(kind, method, fault, monkeypatch) == _expected(method, fault)


def _method_names(class_name: str) -> set[str]:
    tree = ast.parse(Path(runtime.__file__).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            return {
                item.name
                for item in node.body
                if isinstance(item, ast.FunctionDef | ast.AsyncFunctionDef)
            }
    raise AssertionError(f"{class_name} not found")


def test_the_twins_define_the_same_methods() -> None:
    sync_names = _method_names("RetryingClient")

    assert sync_names == _method_names("RetryingAsyncClient")
    # What is left in a twin is what has to await, including ``stream``, which
    # applies the per-call timeout. The rest is shared.
    assert sync_names == {"send", "request", "stream", "_request_within_deadline", "_sleep"}


# An earlier attempt that may have been applied keeps the outcome
# unknown, whatever the last failure says on its own.


def test_a_refused_retry_after_an_uncertain_attempt_stays_uncertain() -> None:
    from sasvi.errors import NetworkError, ServiceUnreachableError

    cause = httpx2.ConnectError("refused", request=_request())
    decision = _decision(method="PUT", exc=cause, attempt=POLICY.max_retries, prior_uncertain=True)
    assert isinstance(decision, _Raise)
    assert isinstance(decision.error, NetworkError)
    assert not isinstance(decision.error, ServiceUnreachableError)
    assert decision.error.outcome_unknown is True


def test_a_refused_first_attempt_is_still_safe_to_resend() -> None:
    cause = httpx2.ConnectError("refused", request=_request())
    decision = _decision(method="PUT", exc=cause, attempt=POLICY.max_retries)
    assert isinstance(decision, _Raise)
    assert decision.error.outcome_unknown is False


def test_a_deadline_after_an_uncertain_attempt_stays_uncertain() -> None:
    cause = httpx2.ConnectError("refused", request=_request())
    decision = _decision(method="PUT", exc=cause, attempt=0, prior_uncertain=True, deadline=100.5)
    assert isinstance(decision, _Raise)
    assert decision.error.outcome_unknown is True


def test_a_deadline_while_waiting_on_a_5xx_is_uncertain() -> None:
    response = httpx2.Response(503, headers={"Retry-After": "60"}, request=_request())
    decision = _decision(method="PUT", response=response, attempt=0, deadline=101.0)
    assert isinstance(decision, _Raise)
    assert decision.error.outcome_unknown is True


def test_a_nan_retry_after_is_ignored() -> None:
    # NaN passed the ``< 0`` check and ``min(nan, cap)`` returned NaN.
    from sasvi._runtime import _retry_after_seconds

    assert _retry_after_seconds(httpx2.Response(429, headers={"Retry-After": "nan"})) is None
    assert _retry_after_seconds(httpx2.Response(429, headers={"Retry-After": "inf"})) == (
        _RETRY_AFTER_CAP_SECONDS
    )
    assert _retry_after_seconds(httpx2.Response(429, headers={"Retry-After": "-inf"})) is None

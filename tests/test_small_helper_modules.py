# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import datetime as dt
import logging
import ssl
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import httpx2
import pytest

from sasvi._entity_metadata import (
    EntityFieldInfo,
    entity_field_info,
    entity_type_fields,
    entity_type_file_categories,
    serialize_field_value,
    serialize_field_values,
)
from sasvi._filters import (
    combine_filter_clauses,
    filter_and,
    filter_eq,
    filter_ge,
    filter_le,
    filter_literal,
    filter_or,
    quote_filter_string,
)
from sasvi._generated.alerts.models.error_2 import Error2 as AlertsError2
from sasvi._generated.alerts.models.validation_failure import ValidationFailure
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.datahub.types import UNSET
from sasvi._generated.sand.models.error_2 import Error2 as SandError2
from sasvi._generated.workflows.models.error_2 import Error2 as WorkflowsError2
from sasvi._logging import (
    DEFAULT_REDACTED_HEADERS,
    HTTPLoggingConfig,
    configure_logging,
    correlation_headers,
    log_http_request,
    log_http_transport_error,
    log_level_to_dict_value,
    normalize_log_level,
    normalize_redaction_names,
    package_logger,
    redact_headers,
    render_request_body,
    render_response_body,
    safe_url,
)
from sasvi._runtime import (
    RetryingAsyncClient,
    RetryingClient,
    aclose_generated_client,
    build_generated_client,
    close_generated_client,
)
from sasvi._service_utils import bind_many, bind_one, collection_items, filtered_kwargs, pythonize
from sasvi.admin._records import GenericAdminRecord
from sasvi.auth import StaticTokenProvider
from sasvi.config import SVIConfig
from sasvi.errors import (
    AdminOperationError,
    AlertOperationError,
    DeadlineExceededError,
    DocumentOperationError,
    ResponseTooLargeError,
    SearchOperationError,
    ServiceUnreachableError,
    SVIConfigurationError,
    SVIError,
    ValidationError,
    WorkflowOperationError,
    ensure_admin_success,
    ensure_alerts_success,
    ensure_datahub_success,
    ensure_search_success,
    ensure_workflows_success,
)
from sasvi.handles import raw_to_python
from sasvi.values import GroupRef, UserRef, serialize_user_group_value


class _GeneratedClientStub:
    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs
        self.sync_client: httpx2.Client | None = None
        self.async_client: httpx2.AsyncClient | None = None

    def set_httpx_client(self, client: httpx2.Client) -> None:
        self.sync_client = client

    def set_async_httpx_client(self, client: httpx2.AsyncClient) -> None:
        self.async_client = client


class _ClosableSyncClient:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


class _ClosableAsyncClient:
    def __init__(self) -> None:
        self.closed = False

    async def aclose(self) -> None:
        self.closed = True


class _GeneratedClosableStub:
    def __init__(self) -> None:
        self.sync = _ClosableSyncClient()
        self.async_ = _ClosableAsyncClient()

    def get_httpx_client(self) -> _ClosableSyncClient:
        return self.sync

    def get_async_httpx_client(self) -> _ClosableAsyncClient:
        return self.async_


class _FileCategoryStub:
    def to_dict(self) -> dict[str, Any]:
        return {
            "name": "Evidence",
            "label": "Evidence",
            "description": "Files",
            "required": True,
            "allowMultiple": True,
        }


def test_small_helper_modules_cover_config_filters_and_service_utilities() -> None:
    ssl_context = ssl.create_default_context()
    config = SVIConfig(
        base_url="https://viya.example.test/",
        service_urls={"sand": "https://search.example.test/custom/"},
        default_headers={"Accept": "application/json"},
        verify_ssl=ssl_context,
        retry_statuses=frozenset({429, 503}),
        retry_methods=frozenset({"PUT", "GET"}),
        log_level="debug",
        log_http=True,
        log_http_level="INFO",
        log_http_request_body=True,
        log_http_response_body=True,
        log_http_body_limit=128,
        log_http_query=True,
        log_http_headers=True,
        log_http_redacted_headers=frozenset({"X-Secret"}),
        log_http_redacted_query_params=frozenset({"secret"}),
        log_slow_request_seconds=0.5,
    )

    assert config.service_url("sand", "/svi-sand") == "https://search.example.test/custom"
    assert config.service_url("alerts", "svi-alerts") == "https://viya.example.test/svi-alerts"
    with pytest.raises(SVIConfigurationError, match="SVIConfig.base_url must be set"):
        SVIConfig(base_url=None).service_url("alerts", "/svi-alerts")

    # User-Agent expanded to "sasvi/<ver> python/<pyver> httpx2/<httpxver> (...)".
    assert config.headers()["User-Agent"].startswith("sasvi/")
    assert SVIConfig(default_headers={"user-agent": "custom-agent"}).headers()["user-agent"] == (
        "custom-agent"
    )

    payload = config.to_dict()
    assert payload["verify_ssl"].startswith("<ssl.SSLContext")
    assert payload["retry_statuses"] == [429, 503]
    assert payload["retry_methods"] == ["GET", "PUT"]
    assert payload["log_level"] == "DEBUG"
    assert payload["log_http"] is True
    assert payload["log_http_level"] == "INFO"
    assert payload["log_http_request_body"] is True
    assert payload["log_http_response_body"] is True
    assert payload["log_http_body_limit"] == 128
    assert payload["log_http_query"] is True
    assert payload["log_http_headers"] is True
    assert "authorization" in payload["log_http_redacted_headers"]
    assert "x-secret" in payload["log_http_redacted_headers"]
    assert "access_token" in payload["log_http_redacted_query_params"]
    assert "secret" in payload["log_http_redacted_query_params"]
    assert payload["log_slow_request_seconds"] == 0.5
    http_logging_config = config.http_logging_config()
    assert http_logging_config.enabled is True
    assert http_logging_config.response_body is True
    assert "authorization" in http_logging_config.redacted_headers
    assert "x-secret" in http_logging_config.redacted_headers

    bare_host_config = SVIConfig(
        base_url=" viya.example.test/root ",
        service_urls={"sand": "sand.example.test/custom/"},
    )
    assert bare_host_config.base_url == "https://viya.example.test/root"
    assert bare_host_config.service_url("alerts", "/svi-alert") == (
        "https://viya.example.test/root/svi-alert"
    )
    # service_urls overrides are normalized like base_url, so a bare
    # host override is upgraded to https:// instead of passing through verbatim.
    assert bare_host_config.service_url("sand", "/svi-sand") == ("https://sand.example.test/custom")
    # Http:// is refused by default. Opt in via SASVI_ALLOW_INSECURE for
    # the legacy test, or via the new allow_insecure kwarg on normalize_base_url.
    from sasvi.config import normalize_base_url

    assert (
        normalize_base_url("http://viya.example.test", allow_insecure=True)
        == "http://viya.example.test"
    )
    assert SVIConfig(base_url="https://viya.example.test").base_url == ("https://viya.example.test")
    with pytest.raises(SVIConfigurationError, match="SVIConfig.base_url must be set"):
        SVIConfig(base_url=" ").service_url("alerts", "/svi-alerts")

    assert normalize_log_level(None) is None
    assert normalize_log_level("INFO") == logging.INFO
    assert normalize_log_level("warning") == logging.WARNING
    assert normalize_log_level("10") == logging.DEBUG
    assert normalize_log_level(15) == 15
    with pytest.raises(ValueError, match="log_level"):
        normalize_log_level("")
    with pytest.raises(ValueError, match="log_level"):
        normalize_log_level("chatty")
    with pytest.raises(SVIConfigurationError, match="log_http_body_limit"):
        SVIConfig(log_http_body_limit=-1)
    with pytest.raises(SVIConfigurationError, match="log_slow_request_seconds"):
        SVIConfig(log_slow_request_seconds=-0.1)
    assert safe_url("https://user:secret@example.test/path?token=abc&ok=1#frag") == (
        "https://example.test/path"
    )
    assert (
        safe_url(
            "https://user:secret@example.test/path?token=abc&ok=1#frag",
            include_query=True,
        )
        == "https://example.test/path?token=%3Credacted%3E&ok=1"
    )
    body = render_response_body(
        httpx2.Response(
            200,
            headers={"Content-Type": "application/json"},
            json={"access_token": "secret", "ok": True},
        ),
        limit=100,
    )
    assert body == '{"access_token": "<redacted>", "ok": true}'

    assert quote_filter_string("O'Reilly\\Case") == "'O\\'Reilly\\\\Case'"
    assert filter_literal("name") == "'name'"
    assert filter_literal(False) == "false"
    assert filter_literal(None) == "null"
    assert filter_eq("status", "OPEN") == "eq(status,'OPEN')"
    assert filter_ge("score", 10) == "ge(score,10)"
    assert filter_le("score", 20) == "le(score,20)"
    assert filter_and("a", None, "b") == "and(a,b)"
    assert filter_or("a") == "a"
    assert combine_filter_clauses("and", []) is None

    assert collection_items(None) == []
    assert collection_items([1, 2]) == [1, 2]
    assert collection_items(SimpleNamespace(items=["alpha"])) == ["alpha"]
    assert collection_items(SimpleNamespace(additional_properties={"items": ["beta"]})) == ["beta"]
    assert bind_many([1, 2], lambda item: f"item-{item}") == ["item-1", "item-2"]
    assert bind_one(None, str) is None
    assert bind_one(3, lambda item: f"value-{item}") == "value-3"
    assert pythonize(None) is None
    assert pythonize(SimpleNamespace(answer=42)) == {"answer": 42}
    assert filtered_kwargs(a=1, b=UNSET, c="value") == {"a": 1, "c": "value"}


def test_logging_helpers_cover_body_rendering_and_redaction_edges() -> None:
    assert log_level_to_dict_value(None) is None
    assert log_level_to_dict_value(35) == 35
    assert normalize_redaction_names(None, default=frozenset({"authorization"})) == frozenset({
        "authorization"
    })
    assert normalize_redaction_names([" X-Secret ", ""], default=frozenset({"authorization"})) == (
        frozenset({"authorization", "x-secret"})
    )
    assert safe_url("/relative/path?token=secret#frag", include_query=True) == "/relative/path"
    assert safe_url("https://example.test:8443/path") == "https://example.test:8443/path"
    assert redact_headers(
        {"Authorization": "Bearer token", "X-Visible": "yes"},
        redacted_headers=DEFAULT_REDACTED_HEADERS,
    ) == {"Authorization": "<redacted>", "X-Visible": "yes"}
    assert correlation_headers({
        "X-Request-ID": "request-1",
        "TraceParent": "trace-1",
        "Authorization": "secret",
    }) == {"traceparent": "trace-1", "x-request-id": "request-1"}

    assert (
        render_request_body(
            {"json": {"nested": [{"password": "secret"}]}},
            headers={"Content-Type": "application/json"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == '{"nested": [{"password": "<redacted>"}]}'
    )
    assert (
        render_request_body(
            {"json": {"items": ({"secret": "hidden"},)}},
            headers={"Content-Type": "application/json"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == '{"items": [{"secret": "<redacted>"}]}'
    )
    assert (
        render_request_body(
            {"data": {"client_secret": "secret", "visible": "ok"}},
            headers={"Content-Type": "application/json"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == '{"client_secret": "<redacted>", "visible": "ok"}'
    )
    assert (
        render_request_body(
            {"data": "client_secret=secret&visible=ok"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == "client_secret=%3Credacted%3E&visible=ok"
    )
    assert (
        render_request_body(
            {"data": b"password=secret&visible=ok"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == "password=%3Credacted%3E&visible=ok"
    )
    assert (
        render_request_body(
            {"data": object()},
            headers={"Content-Type": "text/plain"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == "<skipped streaming data body>"
    )
    assert (
        render_request_body(
            {"content": b"token=abc&visible=ok"},
            headers={"Content-Type": "text/plain"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == "token=<redacted>&visible=ok"
    )
    assert (
        render_request_body(
            {"content": "secret=hidden visible=ok"},
            headers={"Content-Type": "text/plain"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == "secret=<redacted> visible=ok"
    )
    assert (
        render_request_body(
            {"content": object()},
            headers={"Content-Type": "text/plain"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == "<skipped streaming content body>"
    )
    assert (
        render_request_body(
            {"files": {"file": b"data"}},
            headers={"Content-Type": "multipart/form-data"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == "<skipped body content-type=multipart/form-data>"
    )
    assert (
        render_request_body(
            {"files": {"file": b"data"}},
            headers={"Content-Type": "text/plain"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        == "<skipped multipart body>"
    )
    assert (
        render_request_body(
            {},
            headers={"Content-Type": "application/json"},
            url="https://example.test/custom",
            service_name="custom",
            limit=100,
        )
        is None
    )
    with pytest.raises(ValueError, match="log_http_body_limit"):
        render_request_body(
            {"json": {"ok": True}},
            headers={"Content-Type": "application/json"},
            url="https://example.test/custom",
            service_name="custom",
            limit=-1,
        )
    # An unparseable JSON body is not logged verbatim; it could hold a secret.
    assert (
        render_response_body(
            httpx2.Response(200, headers={"Content-Type": "application/json"}, content=b"{"),
            limit=100,
        )
        == "<skipped unparseable JSON body>"
    )


def test_configure_logging_sets_only_package_logger_level(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[object] = []
    monkeypatch.setattr(
        logging,
        "basicConfig",
        lambda *args, **kwargs: calls.append((args, kwargs)),
    )
    root_logger = logging.getLogger()
    sdk_logger = package_logger()
    original_root_level = root_logger.level
    original_sdk_level = sdk_logger.level

    try:
        configure_logging("debug")

        assert sdk_logger.level == logging.DEBUG
        assert root_logger.level == original_root_level
        assert calls == []
    finally:
        sdk_logger.setLevel(original_sdk_level)


def test_direct_http_logging_helpers_cover_disabled_and_transport_edges(
    caplog: pytest.LogCaptureFixture,
) -> None:
    logger = logging.getLogger("sasvi.test.http-helpers")
    caplog.set_level(logging.DEBUG, logger=logger.name)

    log_http_request(
        logger,
        HTTPLoggingConfig(enabled=False),
        service_name="custom",
        method="GET",
        url="https://example.test/quiet",
        attempt=1,
        headers={},
        kwargs={},
    )
    log_http_request(
        logger,
        HTTPLoggingConfig(enabled=True, request_body=True),
        service_name=None,
        method="GET",
        url="https://example.test/no-body",
        attempt=1,
        headers={},
        kwargs={},
    )
    log_http_transport_error(
        logger,
        HTTPLoggingConfig(enabled=True, query=True, redacted_query_params=frozenset({"token"})),
        service_name=None,
        method="GET",
        url="https://example.test/fail?token=secret&ok=1",
        attempt=2,
        duration_ms=12.5,
        error=httpx2.ConnectError("boom"),
        outcome="failed",
    )

    rendered_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "quiet" not in rendered_logs
    assert "HTTP request GET https://example.test/no-body" in rendered_logs
    assert "details=None" in rendered_logs
    assert "HTTP transport error GET https://example.test/fail?token=%3Credacted%3E&ok=1" in (
        rendered_logs
    )
    assert "error_type=ConnectError" in rendered_logs


def test_retrying_clients_retry_expected_failures() -> None:
    sync_attempts = {"count": 0}

    def sync_handler(request: httpx2.Request) -> httpx2.Response:
        sync_attempts["count"] += 1
        status = 500 if sync_attempts["count"] == 1 else 200
        return httpx2.Response(status, request=request, json={"attempt": sync_attempts["count"]})

    client = RetryingClient(
        transport=httpx2.MockTransport(sync_handler),
        max_retries=1,
        retry_statuses=frozenset({500}),
        retry_methods=frozenset({"GET"}),
        retry_backoff_seconds=0,
    )

    response = client.request("GET", "https://example.test/retry")

    assert response.status_code == 200
    assert response.json() == {"attempt": 2}
    assert sync_attempts["count"] == 2
    client.close()

    async_attempts = {"count": 0}

    async def async_handler(request: httpx2.Request) -> httpx2.Response:
        async_attempts["count"] += 1
        status = 503 if async_attempts["count"] == 1 else 200
        return httpx2.Response(status, request=request, json={"attempt": async_attempts["count"]})

    async def _exercise() -> None:
        async_client = RetryingAsyncClient(
            transport=httpx2.MockTransport(async_handler),
            max_retries=1,
            retry_statuses=frozenset({503}),
            retry_methods=frozenset({"GET"}),
            retry_backoff_seconds=0,
        )
        response = await async_client.request("GET", "https://example.test/retry")
        assert response.status_code == 200
        assert response.json() == {"attempt": 2}
        await async_client.aclose()

    asyncio.run(_exercise())
    assert async_attempts["count"] == 2


def test_retrying_client_http_logging_redacts_and_truncates(
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock_values = iter([0.0, 0.2])
    monkeypatch.setattr(
        "sasvi._runtime.time.perf_counter",
        lambda: next(clock_values, 0.2),
    )
    caplog.set_level(logging.DEBUG, logger="sasvi")

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.headers["Authorization"] == "Bearer token"
        return httpx2.Response(
            201,
            request=request,
            headers={
                "Content-Type": "text/plain",
                "X-Request-ID": "request-123",
                "Set-Cookie": "secret-cookie",
            },
            content="abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz",
        )

    client = RetryingClient(
        transport=httpx2.MockTransport(handler),
        headers={"Authorization": "Bearer token", "X-Visible": "yes"},
        max_retries=0,
        retry_statuses=frozenset({500}),
        retry_methods=frozenset({"POST"}),
        retry_backoff_seconds=0,
        service_name="alerts",
        http_logging_config=HTTPLoggingConfig(
            enabled=True,
            request_body=True,
            response_body=True,
            body_limit=50,
            query=True,
            headers=True,
            slow_request_seconds=0.1,
        ),
    )

    response = client.post(
        "https://example.test/path?token=abc&visible=1",
        json={"name": "ok", "password": "secret"},
    )

    assert response.status_code == 201
    rendered_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "HTTP request POST https://example.test/path?token=%3Credacted%3E&visible=1" in (
        rendered_logs
    )
    assert "HTTP response POST https://example.test/path?token=%3Credacted%3E&visible=1" in (
        rendered_logs
    )
    assert "outcome=final:slow" in rendered_logs
    assert any(record.levelno == logging.WARNING for record in caplog.records)
    assert "status=201" in rendered_logs
    assert "duration_ms=200.00" in rendered_logs
    assert "request-123" in rendered_logs
    assert "Bearer token" not in rendered_logs
    assert "secret-cookie" not in rendered_logs
    assert '"password": "<redacted>"' in rendered_logs
    assert "<truncated" in rendered_logs
    client.close()


def test_retrying_client_skips_auth_and_binary_bodies(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="sasvi")

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            request=request,
            headers={"Content-Type": "image/png"},
            content=b"\x89PNG-secret-binary",
        )

    client = RetryingClient(
        transport=httpx2.MockTransport(handler),
        max_retries=0,
        retry_statuses=frozenset({500}),
        retry_methods=frozenset({"POST"}),
        retry_backoff_seconds=0,
        service_name="saslogon",
        http_logging_config=HTTPLoggingConfig(
            enabled=True,
            request_body=True,
            response_body=True,
        ),
    )

    client.post(
        "https://example.test/SASLogon/oauth/token",
        data={"password": "secret", "client_secret": "secret"},
    )

    rendered_logs = "\n".join(record.getMessage() for record in caplog.records)
    # Saslogon responses now use the same blanket "<redacted auth body>"
    # short-circuit as requests, so binary-body content-type sniffing is
    # bypassed for both directions. This is a stricter posture than the
    # original behavior — the assertion is updated to match.
    assert "<redacted auth body>" in rendered_logs
    assert "password=secret" not in rendered_logs
    assert "client_secret=secret" not in rendered_logs
    assert "PNG-secret-binary" not in rendered_logs
    client.close()


def test_retrying_client_redacts_form_and_plain_text_secret_bodies(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="sasvi")

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, request=request, text="ok")

    client = RetryingClient(
        transport=httpx2.MockTransport(handler),
        max_retries=0,
        retry_statuses=frozenset({500}),
        retry_methods=frozenset({"POST"}),
        retry_backoff_seconds=0,
        http_logging_config=HTTPLoggingConfig(enabled=True, request_body=True),
    )

    client.post(
        "https://example.test/form",
        content="password=secret&token=abc&visible=ok",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    client.post(
        "https://example.test/text",
        content="client_secret=secret visible=ok",
        headers={"Content-Type": "text/plain"},
    )

    rendered_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "password=%3Credacted%3E" in rendered_logs
    assert "token=%3Credacted%3E" in rendered_logs
    assert "client_secret=<redacted>" in rendered_logs
    assert "visible=ok" in rendered_logs
    assert "password=secret" not in rendered_logs
    assert "client_secret=secret" not in rendered_logs
    assert "token=abc" not in rendered_logs
    client.close()


def test_retrying_clients_do_not_retry_non_retryable_paths() -> None:
    request = httpx2.Request("GET", "https://example.test/error")
    transport_error = httpx2.ConnectError("boom", request=request)

    def sync_handler(_: httpx2.Request) -> httpx2.Response:
        raise transport_error

    client = RetryingClient(
        transport=httpx2.MockTransport(sync_handler),
        max_retries=2,
        retry_statuses=frozenset({500}),
        retry_methods=frozenset({"POST"}),
        retry_backoff_seconds=0,
    )

    # A non-retryable method still surfaces a typed SDK failure.
    with pytest.raises(ServiceUnreachableError) as unreachable:
        client.request("GET", "https://example.test/error")
    assert unreachable.value.__cause__ is transport_error
    assert unreachable.value.outcome_unknown is False

    client.close()


def test_retrying_clients_cover_sleep_and_transport_retry_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sleep_calls: list[float] = []
    monkeypatch.setattr("sasvi._runtime.time.sleep", sleep_calls.append)
    # Neutralize jitter so the asserted delays stay deterministic.
    monkeypatch.setattr("sasvi._runtime._jittered", lambda delay: delay)

    attempts = {"count": 0}

    def sync_handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise httpx2.ConnectError("boom", request=request)
        return httpx2.Response(200, request=request, json={"attempt": attempts["count"]})

    client = RetryingClient(
        transport=httpx2.MockTransport(sync_handler),
        max_retries=1,
        retry_statuses=frozenset({500}),
        retry_methods=frozenset({"GET"}),
        retry_backoff_seconds=0.1,
    )
    response = client.request("GET", "https://example.test/retry")
    assert response.json() == {"attempt": 2}
    assert sleep_calls == [0.1]
    client.close()

    async_sleep_calls: list[float] = []

    async def fake_async_sleep(delay: float) -> None:
        async_sleep_calls.append(delay)

    monkeypatch.setattr("sasvi._runtime.asyncio.sleep", fake_async_sleep)
    async_attempts = {"count": 0}

    async def async_handler(request: httpx2.Request) -> httpx2.Response:
        async_attempts["count"] += 1
        if async_attempts["count"] == 1:
            raise httpx2.ConnectError("boom", request=request)
        return httpx2.Response(200, request=request, json={"attempt": async_attempts["count"]})

    async def _exercise() -> None:
        async_client = RetryingAsyncClient(
            transport=httpx2.MockTransport(async_handler),
            max_retries=1,
            retry_statuses=frozenset({503}),
            retry_methods=frozenset({"GET"}),
            retry_backoff_seconds=0.2,
        )
        response = await async_client.request("GET", "https://example.test/retry")
        assert response.json() == {"attempt": 2}
        await async_client.aclose()

    asyncio.run(_exercise())
    assert async_sleep_calls == [0.2]

    async def _non_retryable_async() -> None:
        async_client = RetryingAsyncClient(
            transport=httpx2.MockTransport(
                lambda request: (_ for _ in ()).throw(httpx2.ConnectError("boom", request=request))
            ),
            max_retries=2,
            retry_statuses=frozenset({503}),
            retry_methods=frozenset({"POST"}),
            retry_backoff_seconds=0,
        )
        with pytest.raises(ServiceUnreachableError):
            await async_client.request("GET", "https://example.test/error")
        await async_client.aclose()

    asyncio.run(_non_retryable_async())


def test_retrying_clients_raise_runtime_error_when_retry_loop_never_runs() -> None:
    client = RetryingClient(
        transport=httpx2.MockTransport(lambda request: httpx2.Response(200, request=request)),
        max_retries=-1,
        retry_statuses=frozenset({500}),
        retry_methods=frozenset({"GET"}),
        retry_backoff_seconds=0,
    )
    # Now raises SVIError (a subclass-friendly base for catch-all
    # handlers) rather than bare RuntimeError.
    with pytest.raises(SVIError, match="retry loop exited unexpectedly"):
        client.request("GET", "https://example.test/runtime-error")
    client.close()


def _retrying_client(handler, **overrides: Any) -> RetryingClient:
    kwargs: dict[str, Any] = {
        "transport": httpx2.MockTransport(handler),
        "max_retries": 3,
        "retry_statuses": frozenset({429, 503}),
        "retry_methods": frozenset({"GET"}),
        "retry_backoff_seconds": 0.1,
    }
    kwargs.update(overrides)
    return RetryingClient(**kwargs)


def _rate_limited_then_ok(headers: dict[str, str]):
    attempts = {"count": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx2.Response(429, request=request, headers=headers)
        return httpx2.Response(200, request=request, json={"attempt": attempts["count"]})

    return handler


def test_retry_honors_retry_after_delta_seconds(monkeypatch: pytest.MonkeyPatch) -> None:
    # A server Retry-After directive must win over the computed backoff.
    sleep_calls: list[float] = []
    monkeypatch.setattr("sasvi._runtime.time.sleep", sleep_calls.append)
    monkeypatch.setattr("sasvi._runtime._jittered", lambda delay: delay)

    client = _retrying_client(_rate_limited_then_ok({"Retry-After": "7"}))
    response = client.request("GET", "https://example.test/rate-limited")
    assert response.status_code == 200
    assert sleep_calls == [7.0]
    client.close()


def test_retry_honors_retry_after_http_date(monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import datetime, timedelta, timezone
    from email.utils import format_datetime

    sleep_calls: list[float] = []
    monkeypatch.setattr("sasvi._runtime.time.sleep", sleep_calls.append)
    monkeypatch.setattr("sasvi._runtime._jittered", lambda delay: delay)

    retry_at = datetime.now(timezone.utc) + timedelta(seconds=10)
    client = _retrying_client(_rate_limited_then_ok({"Retry-After": format_datetime(retry_at)}))
    response = client.request("GET", "https://example.test/rate-limited")
    assert response.status_code == 200
    assert len(sleep_calls) == 1
    # Allow for elapsed wall-clock between header construction and parsing.
    assert 8.0 < sleep_calls[0] <= 10.5
    client.close()


def test_retry_after_is_capped(monkeypatch: pytest.MonkeyPatch) -> None:
    # A hostile/buggy Retry-After cannot park the client indefinitely.
    sleep_calls: list[float] = []
    monkeypatch.setattr("sasvi._runtime.time.sleep", sleep_calls.append)
    monkeypatch.setattr("sasvi._runtime._jittered", lambda delay: delay)

    client = _retrying_client(_rate_limited_then_ok({"Retry-After": "99999"}))
    response = client.request("GET", "https://example.test/rate-limited")
    assert response.status_code == 200
    assert sleep_calls == [120.0]
    client.close()


def test_retry_after_invalid_header_falls_back_to_backoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sleep_calls: list[float] = []
    monkeypatch.setattr("sasvi._runtime.time.sleep", sleep_calls.append)
    monkeypatch.setattr("sasvi._runtime._jittered", lambda delay: delay)

    client = _retrying_client(_rate_limited_then_ok({"Retry-After": "soon-ish"}))
    response = client.request("GET", "https://example.test/rate-limited")
    assert response.status_code == 200
    assert sleep_calls == [0.1]
    client.close()


def test_retry_jitter_stays_within_bounds(monkeypatch: pytest.MonkeyPatch) -> None:
    # With the real RNG, the first retry delay for backoff=1.0 must be
    # a jittered value in [0.5, 1.5].
    sleep_calls: list[float] = []
    monkeypatch.setattr("sasvi._runtime.time.sleep", sleep_calls.append)

    client = _retrying_client(
        _rate_limited_then_ok({}),
        retry_backoff_seconds=1.0,
    )
    response = client.request("GET", "https://example.test/rate-limited")
    assert response.status_code == 200
    assert len(sleep_calls) == 1
    assert 0.5 <= sleep_calls[0] <= 1.5
    client.close()


def test_retry_after_counts_against_request_deadline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A server-dictated wait that cannot fit inside the request
    # deadline aborts immediately instead of sleeping through the budget.
    sleep_calls: list[float] = []
    monkeypatch.setattr("sasvi._runtime.time.sleep", sleep_calls.append)

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(503, request=request, headers={"Retry-After": "30"})

    client = _retrying_client(handler, request_deadline_seconds=1.0)
    with pytest.raises(DeadlineExceededError, match="deadline") as deadline:
        client.request("GET", "https://example.test/unavailable")
    assert deadline.value.status_code == 503
    assert deadline.value.deadline_seconds == 1.0
    assert sleep_calls == []
    client.close()


def test_async_retry_honors_retry_after_delta_seconds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sleep_calls: list[float] = []

    async def fake_async_sleep(delay: float) -> None:
        sleep_calls.append(delay)

    monkeypatch.setattr("sasvi._runtime.asyncio.sleep", fake_async_sleep)
    monkeypatch.setattr("sasvi._runtime._jittered", lambda delay: delay)

    attempts = {"count": 0}

    async def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx2.Response(429, request=request, headers={"Retry-After": "7"})
        return httpx2.Response(200, request=request)

    async def _exercise() -> None:
        client = RetryingAsyncClient(
            transport=httpx2.MockTransport(handler),
            max_retries=3,
            retry_statuses=frozenset({429}),
            retry_methods=frozenset({"GET"}),
            retry_backoff_seconds=0.1,
        )
        response = await client.request("GET", "https://example.test/rate-limited")
        assert response.status_code == 200
        await client.aclose()

    asyncio.run(_exercise())
    assert sleep_calls == [7.0]


def test_response_size_guard_raises_typed_error() -> None:
    # A declared Content-Length above the cap fails with a typed error.
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            request=request,
            content=b"x" * 100,
            headers={"Content-Length": "100"},
        )

    capped = _retrying_client(handler, max_response_bytes=10)
    with pytest.raises(ResponseTooLargeError, match="100 bytes"):
        capped.request("GET", "https://example.test/huge")
    capped.close()

    uncapped = _retrying_client(handler)
    assert uncapped.request("GET", "https://example.test/huge").status_code == 200
    uncapped.close()


def test_response_size_guard_bounds_a_body_with_no_usable_length() -> None:
    """A header the SDK cannot read is not a licence to buffer the body.

    This used to assert the opposite, recording it as a documented
    limitation: only a parseable ``Content-Length`` was guarded, so a body with
    a missing or garbage header was buffered in full whatever the cap said. The
    cap is a read budget now, so the bytes are counted as they arrive.
    """

    def garbage_header(request: httpx2.Request) -> httpx2.Response:
        response = httpx2.Response(200, request=request, content=b"x" * 100)
        response.headers["Content-Length"] = "not-a-number"
        return response

    client = _retrying_client(garbage_header, max_response_bytes=10)
    with pytest.raises(ResponseTooLargeError, match="after reading"):
        client.request("GET", "https://example.test/huge")
    client.close()


def test_response_size_guard_lets_a_body_within_the_cap_through() -> None:
    """The budget must not narrow what a compliant response can return."""

    def small(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, request=request, content=b"x" * 8)

    client = _retrying_client(small, max_response_bytes=10)
    response = client.request("GET", "https://example.test/small")
    assert response.status_code == 200
    # The body still reads exactly as a buffered response would.
    assert response.content == b"x" * 8
    assert response.text == "x" * 8
    client.close()


def test_response_size_guard_is_not_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    # An oversize 503 must fail terminally on the first attempt rather
    # than burning retries on a response we refuse to read.
    sleep_calls: list[float] = []
    monkeypatch.setattr("sasvi._runtime.time.sleep", sleep_calls.append)
    attempts = {"count": 0}

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts["count"] += 1
        return httpx2.Response(
            503,
            request=request,
            content=b"x" * 100,
            headers={"Content-Length": "100"},
        )

    client = _retrying_client(handler, max_response_bytes=10)
    with pytest.raises(ResponseTooLargeError):
        client.request("GET", "https://example.test/huge")
    assert attempts["count"] == 1
    assert sleep_calls == []
    client.close()


def test_async_response_size_guard_raises_typed_error() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            request=request,
            content=b"x" * 100,
            headers={"Content-Length": "100"},
        )

    async def _exercise() -> None:
        client = RetryingAsyncClient(
            transport=httpx2.MockTransport(handler),
            max_retries=3,
            retry_statuses=frozenset({503}),
            retry_methods=frozenset({"GET"}),
            retry_backoff_seconds=0.1,
            max_response_bytes=10,
        )
        with pytest.raises(ResponseTooLargeError, match="100 bytes"):
            await client.request("GET", "https://example.test/huge")
        await client.aclose()

    asyncio.run(_exercise())

    async def _exercise() -> None:
        async_client = RetryingAsyncClient(
            transport=httpx2.MockTransport(lambda request: httpx2.Response(200, request=request)),
            max_retries=-1,
            retry_statuses=frozenset({500}),
            retry_methods=frozenset({"GET"}),
            retry_backoff_seconds=0,
        )
        # Now raises SVIError (a subclass-friendly base for catch-all
        # handlers) rather than bare RuntimeError.
        with pytest.raises(SVIError, match="retry loop exited unexpectedly"):
            await async_client.request("GET", "https://example.test/runtime-error")
        await async_client.aclose()

    asyncio.run(_exercise())


def test_build_and_close_generated_clients_wire_runtime_configuration() -> None:
    config = SVIConfig(
        base_url="https://viya.example.test",
        service_urls={"alerts": "https://alerts.example.test/custom"},
        default_headers={"X-Test": "true"},
        timeout=12.5,
        verify_ssl=False,
        follow_redirects=True,
        raise_on_unexpected_status=False,
        max_retries=4,
        retry_statuses=frozenset({429, 503}),
        retry_methods=frozenset({"GET", "PATCH"}),
        retry_backoff_seconds=0.25,
        max_response_bytes=4096,
        sync_httpx_args={"limits": httpx2.Limits(max_connections=5)},
        async_httpx_args={"limits": httpx2.Limits(max_connections=7)},
    )

    generated = build_generated_client(
        _GeneratedClientStub,
        config=config,
        service_name="alerts",
        default_path="/should-not-be-used",
        token_provider=StaticTokenProvider("token"),
    )

    assert generated.kwargs["base_url"] == "https://alerts.example.test/custom"
    assert generated.kwargs["timeout"] == 12.5
    assert generated.kwargs["verify_ssl"] is False
    assert generated.kwargs["follow_redirects"] is True
    assert generated.kwargs["raise_on_unexpected_status"] is False
    assert generated.kwargs["headers"]["X-Test"] == "true"
    assert "User-Agent" in generated.kwargs["headers"]
    assert isinstance(generated.sync_client, RetryingClient)
    assert isinstance(generated.async_client, RetryingAsyncClient)
    assert generated.sync_client._policy.max_retries == 4
    assert generated.async_client._policy.backoff_seconds == 0.25
    # The declared-response-size cap reaches both transports.
    assert generated.sync_client._max_response_bytes == 4096
    assert generated.async_client._max_response_bytes == 4096
    assert generated.sync_client.auth is not None

    closable = _GeneratedClosableStub()
    close_generated_client(closable)
    asyncio.run(aclose_generated_client(closable))
    assert closable.sync.closed is True
    assert closable.async_.closed is True


def test_error_normalizers_raise_expected_sdk_errors() -> None:
    admin_missing = AlertsError2(message="missing", http_status_code=404)
    admin_failure = ValidationFailure(message="bad admin payload")
    datahub_failure = SasError(message="hub failed")
    alerts_missing = AlertsError2(http_status_code=404)
    alerts_failure = AlertsError2(message="alert failed", http_status_code=500)
    search_failure = SandError2(message="", http_status_code=500)
    workflows_failure = WorkflowsError2(http_status_code=500, version=1)

    assert ensure_admin_success(admin_missing, missing_is_none=True) is None
    with pytest.raises(AdminOperationError, match="bad admin payload"):
        ensure_admin_success(admin_failure)

    assert (
        ensure_datahub_success(
            SasError(message="missing", http_status_code=404),
            missing_is_none=True,
        )
        is None
    )
    with pytest.raises(DocumentOperationError, match="hub failed"):
        ensure_datahub_success(datahub_failure)

    assert ensure_alerts_success(alerts_missing, missing_is_none=True) is None
    with pytest.raises(AlertOperationError, match="alert failed"):
        ensure_alerts_success(alerts_failure)

    with pytest.raises(SearchOperationError, match="Search operation failed"):
        ensure_search_success(search_failure)
    with pytest.raises(WorkflowOperationError, match="Workflow operation failed"):
        ensure_workflows_success(workflows_failure)

    # 404/409 now map to typed NotFoundError/
    # ConflictError subclasses across admin/datahub/alerts, while still being
    # catchable as the domain base error.
    from sasvi.errors import (
        AdminConflictError,
        AdminNotFoundError,
        AlertNotFoundError,
        ConflictError,
        DocumentConflictError,
        DocumentNotFoundError,
        NotFoundError,
    )

    with pytest.raises(NotFoundError) as admin_404:
        ensure_admin_success(AlertsError2(message="gone", http_status_code=404))
    assert isinstance(admin_404.value, (AdminNotFoundError, AdminOperationError))
    with pytest.raises(ConflictError) as admin_409:
        ensure_admin_success(AlertsError2(message="conflict", http_status_code=409))
    assert isinstance(admin_409.value, AdminConflictError)

    with pytest.raises(NotFoundError) as hub_404:
        ensure_datahub_success(SasError(message="gone", http_status_code=404))
    assert isinstance(hub_404.value, DocumentNotFoundError)
    with pytest.raises(ConflictError) as hub_409:
        ensure_datahub_success(SasError(message="conflict", http_status_code=409))
    assert isinstance(hub_409.value, DocumentConflictError)

    with pytest.raises(NotFoundError) as alert_404:
        ensure_alerts_success(AlertsError2(message="gone", http_status_code=404))
    assert isinstance(alert_404.value, (AlertNotFoundError, AlertOperationError))
    # The alert family registered no conflict class, so 409 and 412 stayed
    # on the base class while every other family raised a ConflictError.
    from sasvi.errors import AlertConflictError

    for conflict_status in (409, 412):
        with pytest.raises(ConflictError) as alert_conflict:
            ensure_alerts_success(
                AlertsError2(message="conflict", http_status_code=conflict_status)
            )
        assert isinstance(alert_conflict.value, AlertConflictError)
        assert isinstance(alert_conflict.value, AlertOperationError)

    assert ensure_admin_success({"ok": True}) == {"ok": True}
    assert ensure_admin_success(None) is None
    assert ensure_alerts_success(None) is None
    assert ensure_search_success(SandError2(http_status_code=404), missing_is_none=True) is None
    assert (
        ensure_workflows_success(
            WorkflowsError2(http_status_code=404, version=1),
            missing_is_none=True,
        )
        is None
    )
    assert ensure_search_success(None) is None
    with pytest.raises(AdminOperationError, match="Configuration operation failed"):
        ensure_admin_success(AlertsError2(http_status_code="broken"))  # type: ignore[arg-type]
    with pytest.raises(AdminOperationError, match="Configuration operation failed"):
        ensure_admin_success(AlertsError2(http_status_code="broken"), missing_is_none=True)  # type: ignore[arg-type]
    with pytest.raises(AdminOperationError, match="Configuration operation failed"):
        ensure_admin_success(AlertsError2(), missing_is_none=True)


def test_user_group_serialization_supports_supported_shapes() -> None:
    assert serialize_user_group_value(None) is None
    assert serialize_user_group_value("already-serialized") == "already-serialized"
    assert serialize_user_group_value(UserRef("user-1")) == '[{"id":"user-1","type":"user"}]'
    assert serialize_user_group_value(GroupRef("group-1")) == '[{"id":"group-1","type":"group"}]'
    assert serialize_user_group_value({"id": "user-2", "type": "user"}) == (
        '[{"id":"user-2","type":"user"}]'
    )
    assert serialize_user_group_value(("group-2", "group")) == '[{"id":"group-2","type":"group"}]'
    assert serialize_user_group_value([UserRef("user-1"), ("group-2", "group")]) == (
        '[{"id":"user-1","type":"user"},{"id":"group-2","type":"group"}]'
    )

    # Now a typed sasvi.errors.ValidationError.
    with pytest.raises(ValidationError, match="USER_GROUP values must be UserRef"):
        serialize_user_group_value({"id": "broken"})


def test_entity_metadata_helpers_normalize_and_serialize_fields() -> None:
    field = SimpleNamespace(
        name="owner",
        label="Owner",
        description="Assigned owner",
        data_type="STRING",
        logical_data_type="USER_GROUP",
        required=True,
        read_only=False,
        system_reserved=False,
        auto_generated=False,
        allow_multiple_selections=True,
        constraining_list_name="USERS",
        additional_properties={
            "columnName": "OWNER_COL",
            "length": 64,
            "cascadingReferenceDataFilterByCode": "COUNTRY",
            "cascadingReferenceDataFilterByField": "country_code",
        },
    )
    read_only_field = SimpleNamespace(
        name="generatedId",
        data_type="STRING",
        read_only=True,
        additional_properties={},
    )
    invalid_field = SimpleNamespace(name=UNSET, additional_properties={})
    entity_type = SimpleNamespace(fields=[field, read_only_field, invalid_field])
    category_entity_type = SimpleNamespace(
        additional_properties={
            "fileCategories": [
                _FileCategoryStub(),
                {"category": "Image", "label": "Image files"},
                "ignored",
            ]
        }
    )

    info = entity_field_info(field)

    assert info is not None
    assert info.name == "owner"
    assert info.writable is True
    assert "label='Owner'" in repr(info)
    assert "required=True" in repr(info)
    assert "list='USERS'" in repr(info)
    assert info.additional_properties["column_name"] == "OWNER_COL"
    assert info.additional_properties["columnName"] == "OWNER_COL"
    assert info.cascading_reference_data_filter_by_code == "COUNTRY"
    assert entity_field_info(invalid_field) is None

    writable_fields = entity_type_fields(entity_type)
    all_fields = entity_type_fields(entity_type, writable_only=False)
    assert list(writable_fields) == ["owner"]
    assert set(all_fields) == {"owner", "generatedId"}

    categories = entity_type_file_categories(category_entity_type)
    assert categories["Evidence"].description == "Files"
    assert categories["Evidence"].required is True
    assert categories["Evidence"].allow_multiple is True
    assert categories["Image"].label == "Image files"
    assert "description='Files'" in repr(categories["Evidence"])
    assert "required=True" in repr(categories["Evidence"])
    assert "allow_multiple=True" in repr(categories["Evidence"])
    assert (
        entity_type_file_categories(
            SimpleNamespace(additional_properties={"fileCategories": "bad"})
        )
        == {}
    )
    assert (
        entity_type_file_categories(
            SimpleNamespace(additional_properties={"fileCategories": [{"label": "missing-name"}]})
        )
        == {}
    )

    assert serialize_field_value(UserRef("user-9"), field_info=info) == (
        '[{"id":"user-9","type":"user"}]'
    )
    assert (
        serialize_field_value(
            dt.datetime(2026, 4, 1, 8, 30),
            field_info=EntityFieldInfo(name="d", data_type="DATE"),
        )
        == "2026-04-01"
    )
    assert (
        serialize_field_value(
            dt.date(2026, 4, 2),
            field_info=EntityFieldInfo(name="d_date", data_type="DATE"),
        )
        == "2026-04-02"
    )
    assert (
        serialize_field_value(
            dt.date(2026, 4, 1),
            field_info=EntityFieldInfo(name="ts", data_type="TIMESTAMP"),
        )
        == "2026-04-01T00:00:00"
    )
    assert (
        serialize_field_value(
            1,
            field_info=EntityFieldInfo(name="flag", data_type="BOOLEAN"),
        )
        is True
    )
    assert (
        serialize_field_value(
            "7",
            field_info=EntityFieldInfo(name="count", data_type="INTEGER"),
        )
        == 7
    )
    assert (
        serialize_field_value(
            Decimal("1.5"),
            field_info=EntityFieldInfo(name="score", data_type="NUMERIC"),
        )
        == 1.5
    )
    assert serialize_field_value(
        ("A", "B"),
        field_info=EntityFieldInfo(
            name="tags",
            data_type="STRING",
            allow_multiple_selections=True,
        ),
    ) == ["A", "B"]
    assert (
        serialize_field_value(
            42,
            field_info=EntityFieldInfo(name="text", data_type="STRING"),
        )
        == "42"
    )
    assert serialize_field_value(
        {"raw": True},
        field_info=EntityFieldInfo(name="json", data_type="JSON"),
    ) == {"raw": True}
    assert (
        serialize_field_value(
            "2026-04-01",
            field_info=EntityFieldInfo(name="d2", data_type="DATE"),
        )
        == "2026-04-01"
    )
    assert (
        serialize_field_value(
            "2026-04-01T10:00:00",
            field_info=EntityFieldInfo(name="ts2", data_type="TIMESTAMP"),
        )
        == "2026-04-01T10:00:00"
    )
    assert (
        serialize_field_value(
            "raw-value",
            field_info=EntityFieldInfo(name="other", data_type="BLOB"),
        )
        == "raw-value"
    )

    serialized = serialize_field_values(
        {
            "owner": UserRef("user-9"),
            "count": "4",
            "timestamp": dt.datetime(2026, 4, 1, 12, 0),
        },
        field_infos={
            "owner": info,
            "count": EntityFieldInfo(name="count", data_type="INTEGER"),
            "timestamp": EntityFieldInfo(name="timestamp", data_type="TIMESTAMP"),
        },
    )
    assert serialized == {
        "owner": '[{"id":"user-9","type":"user"}]',
        "count": 4,
        "timestamp": "2026-04-01T12:00:00",
    }


def test_serialize_field_value_treats_user_group_data_type_as_chooser() -> None:
    info = EntityFieldInfo(
        name="assigned_to",
        data_type="USER_GROUP",
        logical_data_type=None,
    )
    multi_info = EntityFieldInfo(
        name="watchers",
        data_type="USER_GROUP",
        logical_data_type=None,
        allow_multiple_selections=True,
    )

    assert serialize_field_value(UserRef("sas"), field_info=info) == (
        '[{"id":"sas","type":"user"}]'
    )
    assert serialize_field_value(GroupRef("reviewers"), field_info=info) == (
        '[{"id":"reviewers","type":"group"}]'
    )
    assert (
        serialize_field_value(
            [UserRef("analyst"), GroupRef("reviewers")],
            field_info=multi_info,
        )
        == '[{"id":"analyst","type":"user"},{"id":"reviewers","type":"group"}]'
    )


def test_generic_admin_record_repr_and_to_dict_cover_fallbacks() -> None:
    record = GenericAdminRecord({
        "id": "record-1",
        "name": "Record",
        "label": "Record Label",
        "description": "Description",
        "links": [{"rel": "self"}],
    })
    scalar_record = GenericAdminRecord("value")

    assert record.id == "record-1"
    assert record.name == "Record"
    assert record.label == "Record Label"
    assert record.description == "Description"
    assert "name='Record'" in repr(record)
    assert "label='Record Label'" in repr(record)
    assert record.to_dict()["description"] == "Description"
    assert scalar_record.to_dict() == {"value": "value"}
    assert raw_to_python(("a", {"missing": UNSET})) == ("a", {"missing": None})


def test_write_private_text_creates_owner_only_files(tmp_path) -> None:
    """CLI-written files must be 0600 from the first byte."""

    import stat
    import sys

    from sasvi.cli._fsutil import write_private_text

    target = tmp_path / "export.json"
    write_private_text(target, '{"a": 1}')
    assert target.read_text(encoding="utf-8") == '{"a": 1}'
    if sys.platform != "win32":
        assert stat.S_IMODE(target.stat().st_mode) == 0o600

    # Overwriting truncates the previous content entirely.
    pre_existing = tmp_path / "existing.json"
    pre_existing.write_text("x" * 100, encoding="utf-8")
    write_private_text(pre_existing, "short")
    assert pre_existing.read_text(encoding="utf-8") == "short"


def test_size_budget_bounds_the_async_client_too() -> None:
    """Sync and async share one read budget."""
    import asyncio

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, request=request, stream=httpx2.ByteStream(b"y" * 100))

    client = RetryingAsyncClient(
        transport=httpx2.MockTransport(handler),
        max_retries=0,
        retry_statuses=frozenset(),
        retry_methods=frozenset(),
        retry_backoff_seconds=0.0,
        max_response_bytes=10,
    )

    async def _run() -> None:
        with pytest.raises(ResponseTooLargeError, match="after reading"):
            await client.request("GET", "https://example.test/huge")
        await client.aclose()

    asyncio.run(_run())


def test_an_explicit_stream_is_left_to_the_caller() -> None:
    """A caller that asked to stream still owns the read, cap or no cap."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, request=request, content=b"x" * 100)

    client = _retrying_client(handler, max_response_bytes=10)
    request = client.build_request("GET", "https://example.test/huge")
    response = client.send(request, stream=True)
    # Nothing was read on the caller's behalf, so nothing could exceed the cap:
    # the 100-byte body is still there for the caller to read as it chooses.
    assert response.read() == b"x" * 100
    response.close()
    client.close()


def test_no_cap_means_no_streaming_detour() -> None:
    """The default configuration takes HTTPX's own path, unchanged."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, request=request, content=b"x" * 100)

    client = _retrying_client(handler)
    response = client.request("GET", "https://example.test/huge")
    assert response.content == b"x" * 100
    client.close()


def test_the_default_config_bounds_a_response() -> None:
    """The budget used to exist only for deployments that asked for it.

    ``max_response_bytes`` defaulted to ``None``, so a caller who never set it
    had no bound at all -- exactly the state SEC-05 reported. The default is now
    1 GiB, far above anything the SDK legitimately buffers.
    """
    from sasvi.config import SVIConfig

    assert SVIConfig(base_url="https://trusted.example").max_response_bytes == 1024**3


def test_opting_out_of_the_budget_is_still_possible() -> None:
    """``None`` remains the explicit opt-out, and it skips the counted read."""
    import httpx2

    from sasvi._runtime import RetryingClient
    from sasvi.config import SVIConfig

    assert (
        SVIConfig(base_url="https://t.example", max_response_bytes=None).max_response_bytes is None
    )

    body = b"x" * 128
    with RetryingClient(
        max_response_bytes=None,
        max_retries=0,
        retry_statuses=frozenset(),
        retry_methods=frozenset(),
        retry_backoff_seconds=0,
        transport=httpx2.MockTransport(lambda request: httpx2.Response(200, content=body)),
    ) as client:
        assert client.get("https://t.example/x").content == body


def test_one_message_for_one_oversize_condition() -> None:
    """The retry loop repeated the size check with different wording.

    The budget is now enforced in ``send``, which runs before the retry
    loop sees a response, so that branch was unreachable -- two messages for one
    condition, one of them untested. Only the read-budget message survives.
    """
    import httpx2
    import pytest

    from sasvi._runtime import RetryingClient
    from sasvi.errors import ResponseTooLargeError

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, headers={"Content-Length": "64"}, content=b"x" * 64)

    with RetryingClient(
        max_response_bytes=8,
        max_retries=3,
        retry_statuses=frozenset({500}),
        retry_methods=frozenset({"GET"}),
        retry_backoff_seconds=0,
        transport=httpx2.MockTransport(handler),
    ) as client:
        with pytest.raises(ResponseTooLargeError) as caught:
            client.get("https://t.example/data")

    # The declared-size fast reject, not the retry loop's former duplicate.
    assert "declares Content-Length 64" in str(caught.value)
    assert "max_response_bytes=8" in str(caught.value)


@pytest.mark.parametrize("data_type", ["STRING", "USER_GROUP", None])
def test_serialize_field_value_never_stores_a_user_ref_as_its_repr(data_type: str | None) -> None:
    """A tenant reports manifest-provisioned user_ref fields as plain STRING with no
    selection strategy, so the value's own type has to drive serialization."""
    info = EntityFieldInfo(name="assigned_to", data_type=data_type)

    assert serialize_field_value(UserRef("u1"), field_info=info) == ('[{"id":"u1","type":"user"}]')
    assert serialize_field_value(GroupRef("g1"), field_info=info) == (
        '[{"id":"g1","type":"group"}]'
    )
    assert serialize_field_value([UserRef("u1"), GroupRef("g1")], field_info=info) == (
        '[{"id":"u1","type":"user"},{"id":"g1","type":"group"}]'
    )


def test_serialize_field_value_user_ref_without_field_metadata() -> None:
    assert serialize_field_value(UserRef("u1"), field_info=None) == '[{"id":"u1","type":"user"}]'


def test_serialize_field_value_leaves_non_reference_values_alone_on_string_fields() -> None:
    info = EntityFieldInfo(name="note", data_type="STRING")

    assert serialize_field_value("plain", field_info=info) == "plain"
    assert serialize_field_value(7, field_info=info) == "7"
    # Only typed references are rerouted; an empty or mixed list is not one.
    # It used to be stored as its repr. A single-value field now refuses it.
    with pytest.raises(DocumentOperationError, match="does not allow multiple selections"):
        serialize_field_value([], field_info=info)
    with pytest.raises(DocumentOperationError, match="does not allow multiple selections"):
        serialize_field_value([UserRef("u1"), "x"], field_info=info)


def test_entity_field_info_resolves_reference_codes_from_the_bound_service() -> None:
    """The child_fields() catalog hands out EntityFieldInfo; its codes come from
    `record.items.list()` on the reference-list record, not from iterating the record."""
    requested: list[str] = []

    class _Items:
        def list(self) -> list[SimpleNamespace]:
            return [SimpleNamespace(code="bank"), SimpleNamespace(code="witness")]

    class _Service:
        def get(self, *, name: str) -> SimpleNamespace:
            requested.append(name)
            return SimpleNamespace(items=_Items())

    entity_type = EntityType.from_dict({
        "name": "inv_cd_updates",
        "parentName": "investigation",
        "fields": [
            {
                "name": "iu_category_cd",
                "dataType": "REFERENCE_DATA",
                "constrainingListName": "investigation_update_cat",
            },
            {"name": "iu_details_txt", "dataType": "STRING"},
        ],
    })
    catalog = entity_type_fields(entity_type, reference_lists_service=_Service())

    codes = [item.code for item in catalog["iu_category_cd"].resolve_reference_options()]

    assert catalog["iu_category_cd"].constraining_list_name == "investigation_update_cat"
    assert codes == ["bank", "witness"]
    assert requested == ["investigation_update_cat"]
    # A field with no constraining list has no options rather than raising.
    assert catalog["iu_details_txt"].resolve_reference_options() == []

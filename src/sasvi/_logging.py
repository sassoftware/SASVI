# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Redaction-aware HTTP logging helpers for the SDK transport.

Renders log-safe URLs, headers, and request/response bodies for the transport
layer, stripping credentials and other sensitive values (auth headers, tokens,
CSRF tokens, secret-shaped body keys) and truncating oversized content before
anything reaches a log record.
"""

from __future__ import annotations

import base64
import binascii
import json
import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx2

_LEVEL_NAMES: Final[dict[str, int]] = {
    "CRITICAL": logging.CRITICAL,
    "FATAL": logging.FATAL,
    "ERROR": logging.ERROR,
    "WARNING": logging.WARNING,
    "WARN": logging.WARN,
    "INFO": logging.INFO,
    "DEBUG": logging.DEBUG,
    "NOTSET": logging.NOTSET,
}
_STANDARD_LEVEL_NAMES: Final[dict[int, str]] = {
    logging.CRITICAL: "CRITICAL",
    logging.ERROR: "ERROR",
    logging.WARNING: "WARNING",
    logging.INFO: "INFO",
    logging.DEBUG: "DEBUG",
    logging.NOTSET: "NOTSET",
}
DEFAULT_REDACTED_HEADERS: Final[frozenset[str]] = frozenset({
    "authorization",
    "cookie",
    "proxy-authorization",
    "sas-csrf-token",
    "set-cookie",
    "x-csrf-token",
    "x-xsrf-token",
    # Mirror the body-key secret vocabulary into the header set.
    # These carry credentials as headers too; without them a custom secret
    # header is redacted in bodies but printed cleartext in header logs and in
    # config repr/to_dict.
    "x-api-key",
    "x-auth-token",
})
DEFAULT_REDACTED_QUERY_PARAMS: Final[frozenset[str]] = frozenset({
    "access_token",
    "auth",
    "authorization",
    "client_secret",
    "code",
    "password",
    "refresh_token",
    "token",
})
_CORRELATION_HEADERS: Final[tuple[str, ...]] = (
    "traceparent",
    "x-correlation-id",
    "x-request-id",
    "x-sas-request-id",
)
_BINARY_CONTENT_MARKERS: Final[tuple[str, ...]] = (
    "application/octet-stream",
    "image/",
    "audio/",
    "video/",
    "multipart/",
)
_SENSITIVE_BODY_KEYS: Final[frozenset[str]] = frozenset({
    *DEFAULT_REDACTED_QUERY_PARAMS,
    "authcode",
    "clientsecret",
    "csrf",
    "secret",
    "x-csrf-token",
    # Extend the default allowlist with the cross-platform secret
    # vocabulary so operators enabling body logging do not silently leak
    # credentials that happen to live under non-SAS keys.
    "api_key",
    "apikey",
    "x-api-key",
    "x-auth-token",
    "bearer",
    "jwt",
    "id_token",
    "private_key",
    "privatekey",
    "session_id",
    "sessionid",
    "jti",
})
_SECRET_ASSIGNMENT_RE: Final[re.Pattern[str]] = re.compile(
    r"(?i)\b("
    + "|".join(re.escape(key) for key in sorted(_SENSITIVE_BODY_KEYS, key=len, reverse=True))
    + r")\s*=\s*([^&\s;,]+)"
)
#: A quoted ``"key": "value"`` pair, as an error page or a ``text/*`` body
#: carries JSON-shaped content without a JSON media type.
_SECRET_QUOTED_PAIR_RE: Final[re.Pattern[str]] = re.compile(
    r"(?i)([\"'](?:"
    + "|".join(re.escape(key) for key in sorted(_SENSITIVE_BODY_KEYS, key=len, reverse=True))
    + r")[\"']\s*:\s*)([\"'])(?:\\.|(?!\2).)*\2"
)

#: A credential with no key name in front of it. The key-based patterns
#: above missed ``invalid token Bearer eyJ...`` in a gateway page or a service
#: message, so it reached exception text, ``details``, ``raw`` and HTTP logs.
_FREE_TEXT_SECRET_RES: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
    # The value must look like a credential: 12+ token characters with a digit
    # or punctuation in them, so "Basic auth" or "a bearer token" stay prose.
    (
        re.compile(
            r"(?i)\b(Bearer|Basic)(\s+)(?=[A-Za-z0-9\-._~+/]*[0-9\-._~+/])"
            r"[A-Za-z0-9\-._~+/]{12,}=*"
        ),
        r"\1\2<redacted>",
    ),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{2,}\.[A-Za-z0-9_-]{2,}\.[A-Za-z0-9_-]*"), "<redacted>"),
)
#: A Basic value made of letters only (``Basic dXNlcjpwYXNz``) has no digit for
#: the rule above to see. It is redacted when it decodes to ``id:secret``, which
#: prose such as "Basic authentication" never does.
_BASIC_CANDIDATE_RE: Final[re.Pattern[str]] = re.compile(
    r"(?i)\b(Basic)(\s+)([A-Za-z0-9+/]{8,}={0,2})(?![A-Za-z0-9+/=])"
)


def _redact_basic_credential(match: re.Match[str]) -> str:
    try:
        decoded = base64.b64decode(match.group(3), validate=True)
    except (binascii.Error, ValueError):
        return match.group(0)
    if b":" not in decoded:
        return match.group(0)
    return f"{match.group(1)}{match.group(2)}<redacted>"


def _redact_free_text(text: str) -> str:
    """Return ``text`` with bearer, Basic and JWT credentials replaced by ``<redacted>``."""
    for pattern, replacement in _FREE_TEXT_SECRET_RES:
        text = pattern.sub(replacement, text)
    return _BASIC_CANDIDATE_RE.sub(_redact_basic_credential, text)


@dataclass(frozen=True, slots=True)
class HTTPLoggingConfig:
    """Internal transport logging configuration."""

    enabled: bool = False
    level: int = logging.DEBUG
    request_body: bool = False
    response_body: bool = False
    body_limit: int = 4096
    query: bool = False
    headers: bool = False
    redacted_headers: frozenset[str] = DEFAULT_REDACTED_HEADERS
    redacted_query_params: frozenset[str] = DEFAULT_REDACTED_QUERY_PARAMS
    slow_request_seconds: float | None = None


def normalize_log_level(level: int | str | None) -> int | None:
    """Normalize a Python logging level value accepted by the SDK.

    Args:
        level: A level number, a level name such as ``"debug"`` (any case),
            a numeric string such as ``"10"``, or ``None``.

    Returns:
        The level number, or ``None`` when ``level`` is ``None``.

    Raises:
        ValueError: When ``level`` is an empty string or names no logging
            level.
    """
    if level is None:
        return None
    if isinstance(level, int):
        return level
    normalized = str(level).strip()
    if normalized == "":
        raise ValueError("log_level must not be empty")
    if normalized.lstrip("-").isdigit():
        return int(normalized)
    resolved = _LEVEL_NAMES.get(normalized.upper())
    if resolved is None:
        accepted = ", ".join(sorted(_LEVEL_NAMES))
        raise ValueError(
            f"log_level must be a logging level name or integer; got {level!r}. "
            f"Accepted names: {accepted}"
        )
    return resolved


def log_level_to_dict_value(level: int | None) -> int | str | None:
    """Return the curated config representation for a normalized log level.

    Args:
        level: A level number from :func:`normalize_log_level`, or ``None``.

    Returns:
        The standard level name, such as ``"DEBUG"``, for a standard level;
        the number itself for a custom level; ``None`` for ``None``.
    """
    if level is None:
        return None
    return _STANDARD_LEVEL_NAMES.get(level, level)


def normalize_redaction_names(
    values: Sequence[str] | frozenset[str] | None,
    *,
    default: frozenset[str],
) -> frozenset[str]:
    """Normalize case-insensitive redaction names.

    Args:
        values: Header or query-parameter names to add, in any case. Blank
            names are dropped. ``None`` adds nothing.
        default: The built-in names. The result always contains all of them,
            so a caller can widen the redaction set but never narrow it.

    Returns:
        ``default`` united with the lower-cased, stripped ``values``.
    """
    if values is None:
        return default
    return default | frozenset(str(value).strip().lower() for value in values if str(value).strip())


def package_logger() -> logging.Logger:
    """Return the root SDK logger."""
    return logging.getLogger("sasvi")


def configure_logging(level: int | str | None = None) -> None:
    """Set the SDK package logger level without configuring application handlers.

    Args:
        level: Any value :func:`normalize_log_level` accepts. ``None`` leaves
            the ``sasvi`` logger's level unchanged.

    Raises:
        ValueError: When ``level`` is an empty string or names no logging
            level.
    """
    normalized = normalize_log_level(level)
    if normalized is not None:
        package_logger().setLevel(normalized)


_SAFE_URL_QUERY_LIMIT = 2048


def safe_url(
    value: object,
    *,
    include_query: bool = False,
    redacted_query_params: frozenset[str] = DEFAULT_REDACTED_QUERY_PARAMS,
) -> str:
    """Render a URL for logs without fragments, userinfo, passwords, or unsafe query values.

    When ``include_query`` is on, the query string is capped at 2048 characters
    and ends in ``&truncated=1``, so a long search query cannot blow up a log
    record.

    Args:
        value: The URL, as a string, an ``httpx2.URL`` or anything whose
            ``str()`` is a URL. A value without a scheme and host is treated
            as a path and returned without its query and fragment.
        include_query: Keep the query string, with the values of
            ``redacted_query_params`` replaced by ``<redacted>``. Off by
            default, which drops the query string.
        redacted_query_params: Lower-case query-parameter names whose values
            are hidden when ``include_query`` is on.

    Returns:
        The scheme, host, port and path, plus the redacted query string when
        ``include_query`` is on.
    """
    # When ``include_query`` is on, the resulting query string is capped at
    # ``_SAFE_URL_QUERY_LIMIT`` (2048) characters and ends in ``&truncated=1``, so
    # investigation query content (which may carry tenant-sensitive search terms) cannot blow
    # up a log record.
    rendered = str(value)
    parsed = urlsplit(rendered)
    if not parsed.scheme or not parsed.netloc:
        path = rendered.split("?", 1)[0].split("#", 1)[0]
        return path

    hostname = parsed.hostname or ""
    netloc = hostname
    if parsed.port is not None:
        netloc = f"{hostname}:{parsed.port}"

    query = ""
    if include_query and parsed.query:
        query = urlencode(
            [
                (key, "<redacted>" if key.lower() in redacted_query_params else value)
                for key, value in parse_qsl(parsed.query, keep_blank_values=True)
            ],
            doseq=True,
        )
        if len(query) > _SAFE_URL_QUERY_LIMIT:
            query = query[:_SAFE_URL_QUERY_LIMIT] + "&truncated=1"
    return urlunsplit((parsed.scheme, netloc, parsed.path, query, ""))


def redact_headers(
    headers: Mapping[str, str],
    *,
    redacted_headers: frozenset[str] = DEFAULT_REDACTED_HEADERS,
) -> dict[str, str]:
    """Return log-safe HTTP headers.

    Args:
        headers: The headers to render.
        redacted_headers: Lower-case header names whose values are replaced
            by ``<redacted>``. Names in ``headers`` match in any case.

    Returns:
        A copy of ``headers`` with the named values replaced.
    """
    return {
        key: "<redacted>" if key.lower() in redacted_headers else value
        for key, value in headers.items()
    }


def safe_httpx_args(
    args: Mapping[str, Any],
    *,
    redacted_headers: frozenset[str] = DEFAULT_REDACTED_HEADERS,
) -> dict[str, object]:
    """Return httpx2 client kwargs with every credential-bearing value redacted.

    Headers are redacted by name. Cookies and an ``auth`` value are replaced
    whole, and a proxy URL loses its userinfo.

    Args:
        args: Keyword arguments meant for an ``httpx2.Client`` or
            ``httpx2.AsyncClient``.
        redacted_headers: Lower-case header names whose values are hidden.

    Returns:
        A shallow copy of ``args`` that is safe to print or serialize.
    """
    # SVIConfig had this redaction, but token providers carry the
    # same `*_httpx_args` and rendered them through a key-name-only redactor, so a
    # proxy password and cookie values reached provider repr() and to_dict().
    snapshot: dict[str, object] = dict(args)
    nested = snapshot.get("headers")
    if isinstance(nested, Mapping):
        snapshot["headers"] = redact_headers(nested, redacted_headers=redacted_headers)
    for key in ("cookies", "auth"):
        if snapshot.get(key) is not None:
            snapshot[key] = "<redacted>"
    proxy = snapshot.get("proxy")
    if isinstance(proxy, httpx2.Proxy):
        snapshot["proxy"] = safe_url(proxy.url)
    elif proxy is not None:
        snapshot["proxy"] = safe_url(proxy)
    return snapshot


def correlation_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Return selected non-sensitive correlation headers.

    Args:
        headers: Request or response headers, matched in any case.

    Returns:
        The ``traceparent``, ``x-correlation-id``, ``x-request-id`` and
        ``x-sas-request-id`` headers that are present, keyed by lower-case
        name.
    """
    lowered = {key.lower(): value for key, value in headers.items()}
    return {name: lowered[name] for name in _CORRELATION_HEADERS if name in lowered}


def _header_value(headers: Mapping[str, str], name: str) -> str:
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return ""


def _is_text_content_type(content_type: str) -> bool:
    normalized = content_type.lower()
    if any(marker in normalized for marker in _BINARY_CONTENT_MARKERS):
        return False
    return (
        normalized == ""
        or normalized.startswith("text/")
        or "json" in normalized
        or "xml" in normalized
        or "yaml" in normalized
        or "x-www-form-urlencoded" in normalized
    )


def _truncate(value: str, limit: int) -> str:
    if limit < 0:
        raise ValueError("log_http_body_limit must be greater than or equal to 0")
    if len(value) <= limit:
        return value
    return f"{value[:limit]}...<truncated {len(value) - limit} chars>"


def _redact_body_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {
            key: (
                "<redacted>"
                if str(key).lower() in _SENSITIVE_BODY_KEYS
                else _redact_body_value(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_body_value(item) for item in value]
    if isinstance(value, tuple):
        return [_redact_body_value(item) for item in value]
    if isinstance(value, str):
        return _redact_free_text(value)
    return value


def _redact_body_text(text: str, content_type: str) -> str:
    normalized = content_type.lower()
    if "json" in normalized:
        try:
            return json.dumps(_redact_body_value(json.loads(text)), default=str)
        except Exception:
            # An unparseable body was logged verbatim, so a credential in
            # malformed JSON reached the log. Fail closed instead.
            return "<skipped unparseable JSON body>"
    if "x-www-form-urlencoded" in normalized:
        try:
            return urlencode(
                [
                    (key, "<redacted>" if key.lower() in _SENSITIVE_BODY_KEYS else value)
                    for key, value in parse_qsl(text, keep_blank_values=True)
                ],
                doseq=True,
            )
        except Exception:
            return "<skipped unreadable form body>"
    text = _SECRET_QUOTED_PAIR_RE.sub(r"\1\2<redacted>\2", text)
    return _redact_free_text(_SECRET_ASSIGNMENT_RE.sub(r"\1=<redacted>", text))


def _decode_body_bytes(content: bytes) -> str:
    try:
        return content.decode("utf-8", errors="replace")
    except Exception:
        return ""


def render_request_body(
    kwargs: Mapping[str, Any],
    *,
    headers: Mapping[str, str],
    url: object,
    service_name: str | None,
    limit: int,
) -> str | None:
    """Render a request body from HTTPX request kwargs when safe and available.

    Args:
        kwargs: The keyword arguments for the HTTPX request. The body is read
            from ``json``, ``data``, ``content`` or ``files``, in that order.
        headers: The request headers; ``Content-Type`` decides whether the
            body is text that can be rendered.
        url: The request URL. A URL whose path contains ``/oauth/token`` has
            its body withheld.
        service_name: The calling service's name. ``"saslogon"`` has its body
            withheld.
        limit: Most characters of body text to keep; the rest is replaced by
            a truncation marker.

    Returns:
        The redacted, truncated body text; ``<redacted auth body>`` for a
        token request; a ``<skipped ...>`` marker for a binary content type
        or a multipart or streamed body; ``None`` when a request with a text
        content type carries no body.

    Raises:
        ValueError: When ``limit`` is negative and there is text to truncate.
    """
    if service_name == "saslogon" or "/oauth/token" in safe_url(url):
        return "<redacted auth body>"
    content_type = _header_value(headers, "content-type")
    if not _is_text_content_type(content_type):
        return f"<skipped body content-type={content_type or 'unknown'}>"

    if kwargs.get("json") is not None:
        return _truncate(json.dumps(_redact_body_value(kwargs["json"]), default=str), limit)
    if kwargs.get("data") is not None:
        data = kwargs["data"]
        if isinstance(data, Mapping):
            return _truncate(json.dumps(_redact_body_value(data), default=str), limit)
        if isinstance(data, str):
            return _truncate(_redact_body_text(data, content_type), limit)
        if isinstance(data, bytes | bytearray):
            redacted = _redact_body_text(_decode_body_bytes(bytes(data)), content_type)
            return _truncate(redacted, limit)
        return "<skipped streaming data body>"
    if kwargs.get("content") is not None:
        content = kwargs["content"]
        if isinstance(content, bytes):
            return _truncate(_redact_body_text(_decode_body_bytes(content), content_type), limit)
        if isinstance(content, str):
            return _truncate(_redact_body_text(content, content_type), limit)
        return "<skipped streaming content body>"
    if kwargs.get("files") is not None:
        return "<skipped multipart body>"
    return None


def render_response_body(
    response: httpx2.Response,
    *,
    limit: int,
    service_name: str | None = None,
    url: object | None = None,
) -> str | None:
    """Render a response body when safe and available.

    A response from the SAS Logon token endpoint carries tokens, so its body is
    rendered as ``<redacted auth body>`` whatever its keys are.

    Args:
        response: The HTTPX response whose body to render.
        limit: Most characters of body text to keep; the rest is replaced by
            a truncation marker.
        service_name: The calling service's name. ``"saslogon"`` has its body
            withheld.
        url: The request URL. A URL whose path contains ``/oauth/token`` has
            its body withheld.

    Returns:
        The redacted, truncated body text, or a ``<redacted ...>`` or
        ``<skipped ...>`` marker when the body is a token response, binary,
        or cannot be read.
    """
    # When the response came from the SAS Logon token endpoint, the body contains
    # ``access_token`` / ``refresh_token`` / ``id_token`` / ``jti``. Blanket-redact via
    # ``<redacted auth body>`` instead of relying on the key-by-key allowlist (which
    # previously omitted ``id_token`` and ``jti``).
    if service_name == "saslogon" or (url is not None and "/oauth/token" in safe_url(url)):
        return "<redacted auth body>"
    content_type = response.headers.get("content-type", "")
    if not _is_text_content_type(content_type):
        return f"<skipped body content-type={content_type or 'unknown'}>"
    try:
        return _truncate(
            _redact_body_text(response.text, content_type),
            limit,
        )
    except Exception:
        return "<skipped unreadable body>"


def _http_extra(
    *,
    service_name: str | None,
    method: str,
    url: object,
    config: HTTPLoggingConfig,
    attempt: int,
    status_code: int | None = None,
    duration_ms: float | None = None,
    outcome: str | None = None,
) -> dict[str, Any]:
    return {
        "sasvi_http_service": service_name,
        "sasvi_http_method": method.upper(),
        "sasvi_http_url": safe_url(
            url,
            include_query=config.query,
            redacted_query_params=config.redacted_query_params,
        ),
        "sasvi_http_status_code": status_code,
        "sasvi_http_duration_ms": duration_ms,
        "sasvi_http_attempt": attempt,
        "sasvi_http_outcome": outcome,
    }


def log_http_request(
    logger: logging.Logger,
    config: HTTPLoggingConfig,
    *,
    service_name: str | None,
    method: str,
    url: object,
    attempt: int,
    headers: Mapping[str, str],
    kwargs: Mapping[str, Any],
) -> None:
    """Log an HTTP request summary and optional safe request details.

    Args:
        logger: The logger to write to.
        config: The client's HTTP logging settings. Nothing is logged unless
            ``config.enabled`` is set.
        service_name: The calling service's name, recorded on the log line
            and as ``sasvi_http_service``.
        method: The HTTP method.
        url: The request URL, rendered through :func:`safe_url`.
        attempt: The 1-based attempt number within a retried request.
        headers: The request headers, logged redacted when
            ``config.headers`` is set.
        kwargs: The keyword arguments for the HTTPX request. The body is
            read from them and logged redacted when ``config.request_body``
            is set.
    """
    if not config.enabled:
        return
    safe_target = safe_url(
        url,
        include_query=config.query,
        redacted_query_params=config.redacted_query_params,
    )
    details: dict[str, Any] = {}
    if config.headers:
        details["headers"] = redact_headers(headers, redacted_headers=config.redacted_headers)
    if config.request_body:
        body = render_request_body(
            kwargs,
            headers=headers,
            url=url,
            service_name=service_name,
            limit=config.body_limit,
        )
        if body is not None:
            details["body"] = body
    logger.log(
        config.level,
        "HTTP request %s %s service=%s attempt=%s details=%s",
        method.upper(),
        safe_target,
        service_name or "unknown",
        attempt,
        details or None,
        extra=_http_extra(
            service_name=service_name,
            method=method,
            url=url,
            config=config,
            attempt=attempt,
            outcome="request",
        ),
    )


def log_http_response(
    logger: logging.Logger,
    config: HTTPLoggingConfig,
    *,
    service_name: str | None,
    method: str,
    url: object,
    attempt: int,
    response: httpx2.Response,
    duration_ms: float,
    outcome: str,
) -> None:
    """Log an HTTP response summary and optional safe response body.

    A response slower than ``config.slow_request_seconds`` is logged at
    WARNING or above, and ``:slow`` is appended to its outcome.

    Args:
        logger: The logger to write to.
        config: The client's HTTP logging settings. Nothing is logged unless
            ``config.enabled`` is set.
        service_name: The calling service's name, recorded on the log line
            and as ``sasvi_http_service``.
        method: The HTTP method.
        url: The request URL, rendered through :func:`safe_url`.
        attempt: The 1-based attempt number within a retried request.
        response: The response. Its status, correlation headers, and,
            when enabled, its redacted headers and body are logged.
        duration_ms: Time the attempt took, in milliseconds.
        outcome: How the attempt ended: ``"retry"``, ``"final"`` or
            ``"final:error"``.
    """
    if not config.enabled:
        return
    safe_target = safe_url(
        url,
        include_query=config.query,
        redacted_query_params=config.redacted_query_params,
    )
    details: dict[str, Any] = {"correlation_headers": correlation_headers(response.headers)}
    if config.headers:
        details["headers"] = redact_headers(
            response.headers,
            redacted_headers=config.redacted_headers,
        )
    if config.response_body:
        # Pass service_name + url so the SASLogon-token blanket redaction
        # applies to response bodies (not just request bodies).
        details["body"] = render_response_body(
            response,
            limit=config.body_limit,
            service_name=service_name,
            url=url,
        )
    level = config.level
    if (
        config.slow_request_seconds is not None
        and duration_ms >= config.slow_request_seconds * 1000
    ):
        level = max(level, logging.WARNING)
        outcome = f"{outcome}:slow"
    logger.log(
        level,
        "HTTP response %s %s status=%s duration_ms=%.2f service=%s attempt=%s outcome=%s "
        "details=%s",
        method.upper(),
        safe_target,
        response.status_code,
        duration_ms,
        service_name or "unknown",
        attempt,
        outcome,
        details,
        extra=_http_extra(
            service_name=service_name,
            method=method,
            url=url,
            config=config,
            attempt=attempt,
            status_code=response.status_code,
            duration_ms=duration_ms,
            outcome=outcome,
        ),
    )


def log_http_transport_error(
    logger: logging.Logger,
    config: HTTPLoggingConfig,
    *,
    service_name: str | None,
    method: str,
    url: object,
    attempt: int,
    duration_ms: float,
    error: Exception,
    outcome: str,
) -> None:
    """Log an HTTP transport error without dumping request payloads.

    Args:
        logger: The logger to write to.
        config: The client's HTTP logging settings. Nothing is logged unless
            ``config.enabled`` is set.
        service_name: The calling service's name, recorded on the log line
            and as ``sasvi_http_service``.
        method: The HTTP method.
        url: The request URL, rendered through :func:`safe_url`.
        attempt: The 1-based attempt number within a retried request.
        duration_ms: Time the attempt took before it failed, in
            milliseconds.
        error: The transport exception. Only its type name is logged.
        outcome: How the attempt ended: ``"retry"``, ``"final"`` or
            ``"final:error"``.
    """
    if not config.enabled:
        return
    safe_target = safe_url(
        url,
        include_query=config.query,
        redacted_query_params=config.redacted_query_params,
    )
    logger.log(
        config.level,
        "HTTP transport error %s %s duration_ms=%.2f service=%s attempt=%s outcome=%s "
        "error_type=%s",
        method.upper(),
        safe_target,
        duration_ms,
        service_name or "unknown",
        attempt,
        outcome,
        type(error).__name__,
        extra=_http_extra(
            service_name=service_name,
            method=method,
            url=url,
            config=config,
            attempt=attempt,
            duration_ms=duration_ms,
            outcome=outcome,
        ),
    )

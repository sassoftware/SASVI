# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Client configuration: base-URL normalization, retry, and HTTP logging.

Defines :class:`SVIConfig` (the top-level transport configuration), the
:class:`RetryPolicy` and :class:`HTTPLogPolicy` value objects it composes, and
:func:`normalize_base_url`, which enforces the SDK's URL security defaults
(scheme allowlist, userinfo refusal, and plaintext-``http`` guarding). Invalid
settings are rejected at construction with :class:`ValueError`.
"""

from __future__ import annotations

import math
import os
import ssl
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, cast
from urllib.parse import urlsplit

import httpx2

from ._logging import (
    DEFAULT_REDACTED_HEADERS,
    DEFAULT_REDACTED_QUERY_PARAMS,
    HTTPLoggingConfig,
    log_level_to_dict_value,
    normalize_log_level,
    normalize_redaction_names,
    redact_headers,
    safe_httpx_args,
    safe_url,
)
from ._typing import PythonObject, PythonValue
from ._version import __version__
from .errors import InvalidBaseURLError, SVIConfigurationError


def _default_user_agent() -> str:
    """Build a diagnostically-rich User-Agent.

    Format: ``sasvi/<sdk-version> python/<python-version> httpx2/<httpx2-version>``.
    Operators triaging traffic can identify the SDK version, Python runtime,
    and httpx2 version at a glance.
    """
    import platform
    import sys

    try:
        import httpx2 as _httpx  # noqa: WPS433 - intentional inline import

        httpx_version = _httpx.__version__
    except Exception:  # pragma: no cover - httpx2 is a hard dep
        httpx_version = "unknown"
    py_version = ".".join(str(part) for part in sys.version_info[:3])
    plat = platform.system().lower() or "unknown"
    return f"sasvi/{__version__} python/{py_version} httpx2/{httpx_version} ({plat})"


_ALLOWED_BASE_URL_SCHEMES: frozenset[str] = frozenset({"https", "http"})


def _is_loopback_host(host: str | None) -> bool:
    if not host:
        return False
    lowered = host.lower()
    return lowered in {"localhost", "127.0.0.1", "[::1]", "::1"}


_TRUE_WORDS = frozenset({"1", "true", "yes", "on"})
_FALSE_WORDS = frozenset({"0", "false", "no", "off"})


def verify_ssl_from_env(
    name: str = "SASVI_VERIFY_SSL",
    default: bool | str = True,
    *,
    environ: Mapping[str, str] | None = None,
) -> bool | str:
    """Read a TLS verification setting from the environment.

    Accepts the same boolean words as every other ``SASVI_*`` switch, or the
    path of an existing CA bundle file or certificate directory, which is
    returned with ``~`` expanded. Anything else raises, so a typo such as
    ``flase`` or a missing bundle never falls back to some other trust setting.

    Args:
        name: Environment variable to read.
        default: Value returned when the variable is unset.
        environ: The mapping to read, such as resolved settings; defaults to
            ``os.environ``.

    Returns:
        ``True``, ``False``, or the CA bundle path.

    Raises:
        SVIConfigurationError: When the value is neither a boolean word nor the
            path of an existing file or directory.
    """
    # The variable took booleans only, while `.env.example` promised a
    # CA bundle path and `SVIConfig(verify_ssl=...)` accepted one. `from_env`
    # rejected the path and `sasvi auth login` read it as `true`, verified
    # against the default store, failed, and then suggested turning
    # verification off: the one advice a private-CA tenant should never get.
    value = (os.environ if environ is None else environ).get(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in _TRUE_WORDS:
        return True
    if normalized in _FALSE_WORDS:
        return False
    path = os.path.expanduser(value.strip())
    if path and (os.path.isfile(path) or os.path.isdir(path)):
        return path
    from .errors import SVIConfigurationError

    raise SVIConfigurationError(
        f"Environment variable {name} must be a boolean "
        f"(1/0/true/false/yes/no/on/off) or the path of an existing CA bundle "
        f"file or certificate directory; got {value!r}"
    )


def normalize_base_url(
    base_url: str | None,
    *,
    allow_insecure: bool = False,
) -> str | None:
    """Return a usable Viya base URL, defaulting bare hosts to HTTPS.

    Schemes are enforced and userinfo is refused:

    - Only ``https`` and ``http`` schemes are accepted. ``ftp://``, ``file://``,
      and bare ``host:port`` strings (which ``urlsplit`` would otherwise read
      as ``scheme=host``) all raise.
    - ``http://`` is refused for non-loopback hosts unless ``allow_insecure=True``
      (or the ``SASVI_ALLOW_INSECURE`` env var is set). When allowed, a WARNING
      is emitted via the SDK logger.
    - URLs that carry user-info (``https://u:p@host``) are refused. Credentials
      belong on a token provider, not in the URL.

    Args:
        base_url: User-supplied base URL or bare host.
        allow_insecure: Opt-in switch to permit ``http://`` for non-loopback hosts.
    """
    # A non-HTTP scheme, a plain-HTTP remote host and credentials in the URL were
    # all accepted.
    import logging

    if base_url is None:
        return None
    normalized = str(base_url).strip()
    if normalized == "":
        return normalized

    # We treat the input as a full URL only when it carries an explicit
    # scheme separator "://". Strings like "viya.example:8443" are bare
    # host:port shorthand — urlsplit would otherwise misparse them as
    # scheme="viya.example".
    has_scheme = "://" in normalized
    if has_scheme:
        parsed = urlsplit(normalized)
        if parsed.scheme.lower() not in _ALLOWED_BASE_URL_SCHEMES:
            raise InvalidBaseURLError(
                f"Unsupported scheme {parsed.scheme.lower()!r} in "
                f"base_url={safe_url(normalized)!r}; "
                "only https and http are accepted."
            )
    else:
        # A leading slash is a path, not a host. "/svi-datahub" became
        # "https://svi-datahub", and the bearer token went to whatever a search
        # domain resolved that name to.
        if normalized.startswith("/"):
            raise InvalidBaseURLError(
                f"{normalized!r} has no host; pass an absolute URL such as "
                f"https://host{normalized} (a bare host or host:port is also accepted)."
            )
        parsed = urlsplit(f"https://{normalized}")

    scheme = parsed.scheme.lower()
    if scheme not in _ALLOWED_BASE_URL_SCHEMES:
        raise InvalidBaseURLError(
            f"Unsupported scheme {scheme!r} in base_url={safe_url(normalized)!r}; "
            "only https and http are accepted."
        )

    if parsed.username or parsed.password:
        raise InvalidBaseURLError(
            "base_url must not embed credentials in the URL; "
            "use an auth provider (StaticTokenProvider, ClientCredentialsTokenProvider, "
            "UsernamePasswordTokenProvider, AuthorizationCodeTokenProvider) instead."
        )

    if scheme == "http" and not _is_loopback_host(parsed.hostname):
        if not allow_insecure and not _truthy_env("SASVI_ALLOW_INSECURE"):
            raise InvalidBaseURLError(
                f"http:// base_url={safe_url(normalized)!r} would send bearer tokens in "
                "plaintext. Pass allow_insecure=True (or set SASVI_ALLOW_INSECURE=true) "
                "if this is intentional, or fix the URL to https://."
            )
        logging.getLogger("sasvi.config").warning(
            "Using http:// base_url (%s); bearer tokens will be sent in plaintext.",
            safe_url(normalized),
        )

    # Round-trip through urlunsplit-equivalent to keep the original path / query.
    rebuilt = parsed.scheme + "://" + parsed.netloc
    if parsed.path:
        rebuilt += parsed.path
    if parsed.query:
        rebuilt += "?" + parsed.query
    if parsed.fragment:
        rebuilt += "#" + parsed.fragment
    return rebuilt


def _safe_config_url(url: str | None) -> str | None:
    """Return ``url`` with userinfo and credential query values removed."""
    if not url:
        return url
    return safe_url(url, include_query=True)


def _truthy_env(name: str) -> bool:
    import os

    raw = os.environ.get(name)
    if raw is None:
        return False
    return raw.strip().lower() in {"1", "true", "yes", "on"}


_DEFAULT_MAX_RESPONSE_BYTES = 1024 * 1024 * 1024
"""Default response read budget: 1 GiB. ``None`` disables the bound."""


def _check_seconds(name: str, value: object, *, allow_zero: bool = False) -> float:
    """Validate a duration in seconds.

    Args:
        name: Setting name, for the error message.
        value: The configured value.
        allow_zero: Accept ``0`` (for backoff and logging thresholds).

    Returns:
        The value as a float.

    Raises:
        SVIConfigurationError: When the value is a bool, not a number, not
            finite, negative, or zero where zero is not allowed.
    """
    # NaN, infinity and True passed every check. A NaN deadline compares
    # false against the clock, so it switched the deadline off; infinity reached
    # the socket as OverflowError; True became a one-second timeout.
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise SVIConfigurationError(f"{name} must be a number of seconds; got {value!r}.")
    seconds = float(value)
    if not math.isfinite(seconds) or seconds < 0 or (seconds == 0 and not allow_zero):
        bound = ">= 0" if allow_zero else "> 0"
        raise SVIConfigurationError(f"{name} must be a finite number {bound}; got {value!r}.")
    return seconds


def _check_int(name: str, value: object, *, minimum: int) -> int:
    """Validate a whole-number setting.

    Args:
        name: Setting name, for the error message.
        value: The configured value.
        minimum: The smallest accepted value.

    Returns:
        The value as an int.

    Raises:
        SVIConfigurationError: When the value is a bool, not an int, or below
            ``minimum``.
    """
    # Only ``< 0`` was checked. ``max_retries=1.5`` passed construction
    # and every request then failed with a bare TypeError from ``range``;
    # ``max_retries="3"`` failed construction with a bare TypeError; ``True``
    # silently meant one retry.
    if isinstance(value, bool) or not isinstance(value, int):
        raise SVIConfigurationError(f"{name} must be an integer; got {value!r}.")
    if value < minimum:
        bound = "> 0" if minimum == 1 else f">= {minimum}"
        raise SVIConfigurationError(f"{name} must be {bound}; got {value!r}.")
    return value


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """Retry behavior for HTTP calls.

    This is the derived, read-only view of the retry settings (``SVIConfig``'s
    ``retry_policy`` property). Configure retries via the flat ``SVIClient`` /
    ``SVIConfig`` keyword arguments (``max_retries``, ``retry_backoff_seconds``,
    ``retry_statuses``, ``retry_methods``); ``RetryPolicy`` is not a constructor
    argument.

    Attributes:
        max_retries: Maximum retry attempts after the initial request. ``0``
            disables retries entirely.
        backoff_seconds: Base sleep between retries. Each attempt multiplies
            by ``2**attempt`` (exponential backoff) with proportional jitter
            (0.5x-1.5x) to avoid synchronized retry waves; a ``Retry-After``
            response header is honored when it asks for a longer wait.
        statuses: HTTP status codes that trigger a retry on retryable methods.
            Defaults include 408, 429, and 5xx.
        methods: HTTP methods that may be retried. Defaults to idempotent
            methods only (``GET``, ``HEAD``, ``OPTIONS``, ``PUT``, ``DELETE``).
        request_deadline_seconds: Optional budget for one logical request,
            covering every attempt and the waits between them. ``None``
            disables it. Async enforces it as a wall-clock cap. Sync caps each
            timeout phase at the budget left when an attempt starts and checks
            the clock between body chunks, so a slow read overshoots by at most
            one read wait. It is a bound on each wait, not a hard cap.
    """

    # Retries ignored Retry-After and slept in lockstep.

    max_retries: int = 3
    backoff_seconds: float = 0.5
    statuses: frozenset[int] = field(
        default_factory=lambda: frozenset({408, 429, 500, 502, 503, 504})
    )
    methods: frozenset[str] = field(
        default_factory=lambda: frozenset({"DELETE", "GET", "HEAD", "OPTIONS", "PUT"})
    )
    request_deadline_seconds: float | None = None

    def __post_init__(self) -> None:
        """Validate the retry bounds after dataclass initialization.

        Raises:
            SVIConfigurationError: When ``max_retries`` is not a non-negative
                integer, ``backoff_seconds`` is negative or not finite, or
                ``request_deadline_seconds`` is not a finite positive number.
        """
        _check_int("max_retries", self.max_retries, minimum=0)
        _check_seconds("backoff_seconds", self.backoff_seconds, allow_zero=True)
        if self.request_deadline_seconds is not None:
            _check_seconds("request_deadline_seconds", self.request_deadline_seconds)


@dataclass(frozen=True, slots=True)
class HTTPLogPolicy:
    """HTTP request/response logging behavior.

    This is the derived, read-only view of the logging settings (``SVIConfig``'s
    ``http_log_policy`` property). Configure logging via the flat ``SVIClient`` /
    ``SVIConfig`` ``log_http*`` keyword arguments; ``HTTPLogPolicy`` is not a
    constructor argument. All redactable fields (headers, query params, bodies)
    are sanitized before being emitted; never disable redaction in production.

    Attributes:
        enabled: When ``True``, emit one log record per HTTP request/response.
        level: Log level for request/response records.
        request_body: When ``True``, include a truncated, sanitized request body.
        response_body: When ``True``, include a truncated, sanitized response body.
        body_limit: Maximum body characters per log record (truncated beyond).
        query: When ``True``, include sanitized query strings in the URL.
        headers: When ``True``, include sanitized request and response headers.
        redacted_headers: Additional case-insensitive header names to redact.
        redacted_query_params: Additional case-insensitive query names to redact.
        slow_request_seconds: Threshold above which requests log at WARNING.
    """

    enabled: bool = False
    level: int | str = "DEBUG"
    request_body: bool = False
    response_body: bool = False
    body_limit: int = 4096
    query: bool = False
    headers: bool = False
    redacted_headers: frozenset[str] | None = None
    redacted_query_params: frozenset[str] | None = None
    slow_request_seconds: float | None = None

    def __post_init__(self) -> None:
        """Validate the logging bounds after dataclass initialization.

        Raises:
            SVIConfigurationError: When ``body_limit`` is not a non-negative
                integer or ``slow_request_seconds`` is negative or not finite.
        """
        _check_int("body_limit", self.body_limit, minimum=0)
        if self.slow_request_seconds is not None:
            # A NaN or infinite threshold passed the ``< 0`` check.
            _check_seconds("slow_request_seconds", self.slow_request_seconds, allow_zero=True)


@dataclass(frozen=True, slots=True)
class SVIConfig:
    """Shared runtime configuration for Visual Investigator service clients.

    Attributes:
        base_url: Viya base URL every service path is appended to.
        service_urls: Absolute per-service URL overrides keyed by service name.
            Each one goes through :func:`normalize_base_url`; a path-only value
            is refused.
        timeout: Per-request timeout: a scalar applied to every phase, or an
            ``httpx2.Timeout`` for per-phase control. ``None`` and a disabled
            phase are refused.
        request_deadline_seconds: Wall-clock budget for one logical request
            across its retries, or ``None`` for no cap. Each attempt's timeout
            phases are capped at the budget left, no retry begins after it is
            gone, and a per-call ``timeout=`` cannot extend it. Async cancels
            the attempt at the wall clock; sync checks the clock between body
            chunks, so a slow read overshoots by at most one read wait.
        max_response_bytes: Largest response body the SDK reads, counted as it
            arrives, 1 GiB by default. ``None`` removes the cap.
        verify_ssl: TLS verification: ``True``, a CA bundle path, or a shared
            ``ssl.SSLContext``.
        follow_redirects: Whether HTTPX follows redirects. Credentials never
            follow a redirect to another origin.
        default_headers: Headers sent with every request.
        user_agent: ``User-Agent`` value, applied unless ``default_headers``
            carries one.
        raise_on_unexpected_status: Whether generated clients raise on a status
            the spec does not list.
        max_retries: Retries after the first attempt for retryable failures.
        retry_backoff_seconds: Base of the exponential, jittered backoff.
        retry_statuses: Status codes that are retried on a retryable method.
        retry_methods: Methods that are retried; writes that are not idempotent
            are left out.
        sync_httpx_args: Extra keyword arguments for the sync HTTPX clients.
        async_httpx_args: Extra keyword arguments for the async HTTPX clients.
        log_level: SDK package log level applied at client construction, or
            ``None`` to leave logging configuration to the application.
        log_http: Whether to log one record per HTTP request and response.
        log_http_level: Level of those records.
        log_http_request_body: Whether to include a sanitized request body.
        log_http_response_body: Whether to include a sanitized response body.
        log_http_body_limit: Characters of body kept per log record.
        log_http_query: Whether to include sanitized query strings in logged URLs.
        log_http_headers: Whether to include sanitized headers.
        log_http_redacted_headers: Extra header names to redact.
        log_http_redacted_query_params: Extra query parameter names to redact.
        log_slow_request_seconds: Duration above which a request logs at WARNING.
        limits: Connection limits for the whole client: one sync pool and one
            async pool, shared by every service, are each held to it. ``None``
            uses a ``limits`` entry in ``sync_httpx_args`` / ``async_httpx_args``
            for that side, else the HTTPX default (100 connections, 20 kept
            alive). Setting both this and an HTTPX ``limits`` entry is refused.
            When those arguments carry ``transport``, ``mounts`` or ``proxy``,
            or a proxy is set in the environment, every HTTPX client keeps its
            own pool and the limit applies to each one.
    """

    base_url: str | None = None
    service_urls: Mapping[str, str] = field(default_factory=dict)
    # ``timeout`` accepts either a scalar (applied uniformly) or an
    # ``httpx2.Timeout`` for per-phase tuning (connect / read / write / pool).
    # Reject ``None`` and non-positive values so a misconfiguration cannot
    # silently produce an indefinite hang.
    timeout: float | httpx2.Timeout = 30.0
    # Total wall-clock cap across retries for a single logical request.
    # ``None`` (the default) preserves the legacy "no cap" behavior so adopters
    # opt in. When set, it bounds the whole call — each attempt's timeout
    # phases are capped at the budget left when it starts, no retry begins after
    # the budget is gone, and async cancels the attempt outright. Sync
    # also checks the clock between body chunks, so a slow read overshoots by
    # at most one read wait. Sync is a bound on each wait, not a hard cap.
    request_deadline_seconds: float | None = None
    # Cap on how many bytes a response body may occupy. The body
    # is read in chunks and counted, so this is a read budget, not a
    # Content-Length assertion: a chunked response, a missing or lying
    # Content-Length, and a compressed body that expands are all bounded, and
    # an honestly declared oversize response is rejected before it is read at
    # all. Exceeding it raises ResponseTooLargeError, which is never retried.
    #
    # The default was ``None`` -- no bound at all -- so the guard only
    # existed for deployments that knew to ask for it. 1 GiB is far above any
    # legitimate response the SDK buffers (the largest are transport archives
    # and attachment downloads) and still stops a runaway upstream from taking
    # the process with it. Set ``None`` to opt out.
    max_response_bytes: int | None = _DEFAULT_MAX_RESPONSE_BYTES
    verify_ssl: bool | str | ssl.SSLContext = True
    follow_redirects: bool = False
    default_headers: Mapping[str, str] = field(default_factory=dict)
    # Richer User-Agent for server-side triage; legacy "sasvi/<ver>" was
    # too sparse to distinguish SDK callers under load. Operators can override
    # via ``SVIConfig(user_agent=...)`` or by setting a ``User-Agent`` entry
    # in ``default_headers``.
    user_agent: str = field(default_factory=_default_user_agent)
    raise_on_unexpected_status: bool = True
    max_retries: int = 3
    retry_backoff_seconds: float = 0.5
    # 408 Request Timeout is canonically safe to retry on idempotent
    # methods. The previous default omitted it, so transient client-side
    # timeouts surfaced as exceptions instead of being retried for free.
    retry_statuses: frozenset[int] = field(
        default_factory=lambda: frozenset({408, 429, 500, 502, 503, 504})
    )
    retry_methods: frozenset[str] = field(
        default_factory=lambda: frozenset({"DELETE", "GET", "HEAD", "OPTIONS", "PUT"})
    )
    sync_httpx_args: Mapping[str, Any] = field(default_factory=dict)
    async_httpx_args: Mapping[str, Any] = field(default_factory=dict)
    log_level: int | str | None = None
    log_http: bool = False
    log_http_level: int | str = "DEBUG"
    log_http_request_body: bool = False
    log_http_response_body: bool = False
    log_http_body_limit: int = 4096
    log_http_query: bool = False
    log_http_headers: bool = False
    log_http_redacted_headers: frozenset[str] | None = None
    log_http_redacted_query_params: frozenset[str] | None = None
    log_slow_request_seconds: float | None = None
    # ``limits`` reached HTTPX only through the two argument maps, which
    # every one of the 16 HTTPX clients received, so it capped each pool and the
    # client as a whole could open eight times as many connections. Last, so a
    # positional construction written before it keeps its meaning.
    limits: httpx2.Limits | None = None

    def __post_init__(self) -> None:
        """Normalize URLs and validate transport settings after init.

        Applies :func:`normalize_base_url` to ``base_url`` and every
        ``service_urls`` override, and rejects unusable timeout, deadline,
        logging, and response-size settings.

        Raises:
            InvalidBaseURLError: When ``base_url`` or a ``service_urls`` override
                fails URL normalization (via :func:`normalize_base_url`). It is
                both an ``SVIConfigurationError`` and a ``ValueError``.
            SVIConfigurationError: When the retry bounds, ``timeout``, ``log_http_level``,
                ``log_http_body_limit``, ``log_slow_request_seconds``,
                ``request_deadline_seconds``, ``max_response_bytes`` or
                ``limits`` is invalid.
        """
        object.__setattr__(self, "base_url", normalize_base_url(self.base_url))
        # service_urls overrides previously bypassed every base-URL
        # protection (userinfo refusal, http-off-loopback refusal, scheme
        # allowlist). Validate each override with the same normalizer;
        # SASVI_ALLOW_INSECURE remains the escape hatch for plaintext http,
        # exactly as for base_url.
        if self.service_urls:
            normalized_overrides = {
                str(name): cast(str, normalize_base_url(url))
                for name, url in self.service_urls.items()
                if url  # service_url() already treats falsy entries as absent
            }
            object.__setattr__(self, "service_urls", normalized_overrides)
        # RetryPolicy validated these bounds and SVIConfig did not, so
        # ``max_retries=-1`` was accepted, the retry loop ran zero times, and the
        # first request failed with "retry loop exited unexpectedly" having sent
        # nothing. Building the policy here applies the one set of checks.
        self.retry_policy()
        # An unknown level name raised a bare ValueError, so a caller's
        # ``except SVIError`` around construction (the contract the other
        # settings follow) did not catch it and the CLI reported an unexpected error.
        try:
            log_level = normalize_log_level(self.log_level)
            log_http_level = normalize_log_level(self.log_http_level)
        except ValueError as exc:
            raise SVIConfigurationError(str(exc)) from exc
        object.__setattr__(self, "log_level", log_level)
        if log_http_level is None:
            raise SVIConfigurationError("log_http_level must not be None")
        _check_int("log_http_body_limit", self.log_http_body_limit, minimum=0)
        if self.log_slow_request_seconds is not None:
            _check_seconds(
                "log_slow_request_seconds", self.log_slow_request_seconds, allow_zero=True
            )
        # Refuse a None timeout — an indefinite hang is never desirable
        # by accident. Reject non-positive scalars too.
        timeout = self.timeout
        if timeout is None:
            raise SVIConfigurationError(
                "timeout must not be None; use a positive float for a uniform "
                "timeout or httpx2.Timeout(...) for per-phase control."
            )
        if not isinstance(timeout, httpx2.Timeout):
            _check_seconds("timeout", timeout)
        # An httpx2.Timeout with a None sub-phase is the same indefinite
        # hang the check above rejects for a scalar None — httpx2 treats a None phase as "no
        # timeout". A server that accepts the connection but never sends a body
        # would hang read forever. Reject any None phase explicitly.
        if isinstance(timeout, httpx2.Timeout):
            none_phases = [
                phase
                for phase in ("connect", "read", "write", "pool")
                if getattr(timeout, phase, None) is None
            ]
            if none_phases:
                raise SVIConfigurationError(
                    "timeout must not disable any phase; "
                    f"httpx2.Timeout has None for: {', '.join(none_phases)}. "
                    "Set a finite value for every phase (connect/read/write/pool)."
                )
            for phase in ("connect", "read", "write", "pool"):
                _check_seconds(f"timeout.{phase}", getattr(timeout, phase))
        # A non-positive response-size cap is always a misconfiguration.
        if self.max_response_bytes is not None:
            _check_int("max_response_bytes", self.max_response_bytes, minimum=1)
        self._check_limits()
        object.__setattr__(self, "log_http_level", log_http_level)
        object.__setattr__(
            self,
            "log_http_redacted_headers",
            normalize_redaction_names(
                self.log_http_redacted_headers,
                default=DEFAULT_REDACTED_HEADERS,
            ),
        )
        object.__setattr__(
            self,
            "log_http_redacted_query_params",
            normalize_redaction_names(
                self.log_http_redacted_query_params,
                default=DEFAULT_REDACTED_QUERY_PARAMS,
            ),
        )

    def _check_limits(self) -> None:
        """Refuse a ``limits`` that is not ``httpx2.Limits`` or that a second setting contradicts.

        Raises:
            SVIConfigurationError: When ``limits`` is not an ``httpx2.Limits``, or
                is set together with a ``limits`` entry in the HTTPX arguments.
        """
        if self.limits is None:
            return
        if not isinstance(self.limits, httpx2.Limits):
            raise SVIConfigurationError(
                f"limits must be an httpx2.Limits, not {type(self.limits).__name__}."
            )
        # Two limits for one pool leave no obvious winner; say it once.
        doubled = [
            name
            for name, args in (
                ("sync_httpx_args", self.sync_httpx_args),
                ("async_httpx_args", self.async_httpx_args),
            )
            if "limits" in args
        ]
        if doubled:
            raise SVIConfigurationError(
                f"limits is set together with a limits entry in {' and '.join(doubled)}. "
                "Set it once: limits= caps the whole client, the HTTPX argument "
                "only its own side."
            )

    def service_url(self, service_name: str, default_path: str) -> str:
        """Resolve the effective base URL for a generated service.

        Args:
            service_name: Logical service name such as `"sand"` or `"alerts"`.
            default_path: Default URL path appended to `base_url` when no override exists.

        Returns:
            The fully resolved service URL without a trailing slash.

        Raises:
            SVIConfigurationError: If no explicit service override exists and
                `base_url` is missing.
        """
        override = self.service_urls.get(service_name)
        if override:
            return override.rstrip("/")
        if not self.base_url:
            raise SVIConfigurationError(
                "SVIConfig.base_url must be set when no explicit override is "
                f"provided for {service_name!r}"
            )
        normalized_path = default_path if default_path.startswith("/") else f"/{default_path}"
        return f"{self.base_url.rstrip('/')}{normalized_path}"

    def headers(self) -> dict[str, str]:
        """Return default headers with a user agent applied when needed.

        Returns:
            A mutable header dictionary suitable for request construction.
        """
        headers = dict(self.default_headers)
        if not any(header.lower() == "user-agent" for header in headers):
            headers["User-Agent"] = self.user_agent
        return headers

    def retry_policy(self) -> RetryPolicy:
        """Return the active retry behavior as a :class:`RetryPolicy`.

        Useful for inspection and for passing to other clients that share the
        same retry profile.
        """
        return RetryPolicy(
            max_retries=self.max_retries,
            backoff_seconds=self.retry_backoff_seconds,
            statuses=self.retry_statuses,
            methods=self.retry_methods,
            request_deadline_seconds=self.request_deadline_seconds,
        )

    def http_log_policy(self) -> HTTPLogPolicy:
        """Return the active HTTP logging behavior as an :class:`HTTPLogPolicy`."""
        return HTTPLogPolicy(
            enabled=self.log_http,
            level=cast(int | str, self.log_http_level),
            request_body=self.log_http_request_body,
            response_body=self.log_http_response_body,
            body_limit=self.log_http_body_limit,
            query=self.log_http_query,
            headers=self.log_http_headers,
            redacted_headers=cast(frozenset[str] | None, self.log_http_redacted_headers),
            redacted_query_params=cast(frozenset[str] | None, self.log_http_redacted_query_params),
            slow_request_seconds=self.log_slow_request_seconds,
        )

    def http_logging_config(self) -> HTTPLoggingConfig:
        """Return the normalized internal HTTP logging configuration."""
        return HTTPLoggingConfig(
            enabled=self.log_http,
            level=cast(int, self.log_http_level),
            request_body=self.log_http_request_body,
            response_body=self.log_http_response_body,
            body_limit=self.log_http_body_limit,
            query=self.log_http_query,
            headers=self.log_http_headers,
            redacted_headers=cast(frozenset[str], self.log_http_redacted_headers),
            redacted_query_params=cast(
                frozenset[str],
                self.log_http_redacted_query_params,
            ),
            slow_request_seconds=self.log_slow_request_seconds,
        )

    def _safe_default_headers(self) -> dict[str, str]:
        """Return ``default_headers`` with secret-bearing values redacted."""
        redacted = cast(
            frozenset[str],
            self.log_http_redacted_headers or DEFAULT_REDACTED_HEADERS,
        )
        return redact_headers(self.default_headers, redacted_headers=redacted)

    def _safe_httpx_args(self, args: Mapping[str, Any]) -> dict[str, Any]:
        """Redact credentials from httpx2 kwargs: headers, cookies, auth and proxy URLs."""
        # Only headers were redacted. Cookies, an auth tuple and the
        # password in a proxy URL reached repr() and to_dict() as given.
        return safe_httpx_args(
            args,
            redacted_headers=cast(
                frozenset[str],
                self.log_http_redacted_headers or DEFAULT_REDACTED_HEADERS,
            ),
        )

    def __repr__(self) -> str:
        """Diagnostic-safe repr: redact ``default_headers``."""
        # The repr printed ``default_headers``, which can carry a credential.
        snapshot = self.to_dict()
        rendered = ", ".join(f"{key}={value!r}" for key, value in snapshot.items())
        return f"{type(self).__name__}({rendered})"

    def to_dict(self) -> PythonObject:
        """Return a JSON-serializable snapshot of the runtime configuration."""
        verify_ssl: PythonValue
        if isinstance(self.verify_ssl, ssl.SSLContext):
            verify_ssl = repr(self.verify_ssl)
        else:
            verify_ssl = self.verify_ssl
        timeout_value: PythonValue
        if isinstance(self.timeout, httpx2.Timeout):
            timeout_value = repr(self.timeout)
        else:
            timeout_value = self.timeout
        return {
            # A base URL can carry a token in its query string.
            "base_url": _safe_config_url(self.base_url),
            "service_urls": {
                name: _safe_config_url(url) for name, url in self.service_urls.items()
            },
            "timeout": timeout_value,
            "verify_ssl": verify_ssl,
            "follow_redirects": self.follow_redirects,
            "default_headers": self._safe_default_headers(),
            "user_agent": self.user_agent,
            "raise_on_unexpected_status": self.raise_on_unexpected_status,
            "max_retries": self.max_retries,
            "retry_backoff_seconds": self.retry_backoff_seconds,
            "retry_statuses": cast(PythonValue, sorted(self.retry_statuses)),
            "retry_methods": cast(PythonValue, sorted(self.retry_methods)),
            "request_deadline_seconds": self.request_deadline_seconds,
            "max_response_bytes": self.max_response_bytes,
            "sync_httpx_args": self._safe_httpx_args(self.sync_httpx_args),
            "async_httpx_args": self._safe_httpx_args(self.async_httpx_args),
            "log_level": log_level_to_dict_value(cast(int | None, self.log_level)),
            "log_http": self.log_http,
            "log_http_level": log_level_to_dict_value(cast(int, self.log_http_level)),
            "log_http_request_body": self.log_http_request_body,
            "log_http_response_body": self.log_http_response_body,
            "log_http_body_limit": self.log_http_body_limit,
            "log_http_query": self.log_http_query,
            "log_http_headers": self.log_http_headers,
            "log_http_redacted_headers": sorted(
                cast(frozenset[str], self.log_http_redacted_headers)
            ),
            "log_http_redacted_query_params": sorted(
                cast(frozenset[str], self.log_http_redacted_query_params)
            ),
            "log_slow_request_seconds": self.log_slow_request_seconds,
            "limits": None if self.limits is None else repr(self.limits),
        }

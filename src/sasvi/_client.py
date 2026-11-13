# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The ``SVIClient`` entry point wiring auth, transport, and service layers.

Defines the high-level client that owns authentication, per-service generated
clients over the hardened transport, and the handwritten convenience services
(documents, alerts, search, workflows, admin, custom requests). Supports use as
a sync or async context manager.
"""

from __future__ import annotations

import functools
import importlib
import logging
import math
import os
import ssl
import sys
from collections.abc import Awaitable, Callable, Mapping, MutableMapping, Sequence
from dataclasses import dataclass, fields, replace
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import urlparse

import httpx2

from ._document_runtime_files import invalidate_upload_folder_cache
from ._logging import configure_logging, safe_url
from ._runtime import (
    aclose_generated_client,
    build_generated_client,
    build_shared_pool,
    close_generated_client,
    shared_ssl_context,
)
from .admin import ConfigDomain, EntityEventMetadataProvider
from .alerts import AlertsService
from .api import (
    AlertsAPI,
    APINamespace,
    DatahubAPI,
    FilesAPI,
    FoldersAPI,
    SandAPI,
    TransportAPI,
    WorkflowsAPI,
)
from .auth import (
    AuthorizationCodeTokenProvider,
    ClientCredentialsTokenProvider,
    StaticTokenProvider,
    TokenProvider,
    UsernamePasswordTokenProvider,
)
from .config import SVIConfig, normalize_base_url, verify_ssl_from_env
from .custom import CustomEndpointClient
from .documents import DocumentCollection
from .errors import AuthConfigurationError, SVIConfigurationError, SVIError
from .search import Search
from .settings import ResolvedSettings, resolve_settings
from .workflows import WorkflowsService

if TYPE_CHECKING:
    from contextlib import AbstractContextManager

    from ._preview import RequestPreview
    from ._preview_runtime import PreviewCapture

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ServiceDefinition:
    """Generated-client import metadata for one Viya service.

    Args:
        client_module: Import path for the generated client class.
        default_path: Default service path appended to the Viya base URL when no
            explicit service URL override is configured.
    """

    client_module: str
    default_path: str


SERVICE_DEFINITIONS = {
    "alerts": ServiceDefinition(
        client_module="sasvi._generated.alerts.client",
        default_path="/svi-alert",
    ),
    "datahub": ServiceDefinition(
        client_module="sasvi._generated.datahub.client",
        default_path="/svi-datahub",
    ),
    "files": ServiceDefinition(
        client_module="sasvi._generated.files.client",
        default_path="/files",
    ),
    "folders": ServiceDefinition(
        client_module="sasvi._generated.folders.client",
        default_path="/folders",
    ),
    "sand": ServiceDefinition(
        client_module="sasvi._generated.sand.client",
        default_path="/svi-sand",
    ),
    "transport": ServiceDefinition(
        client_module="sasvi._generated.transport.client",
        default_path="/svi-transport",
    ),
    "workflows": ServiceDefinition(
        client_module="sasvi._generated.workflows.client",
        default_path="/svi-datahub/workflows",
    ),
}

RAW_API_CLASSES = {
    "alerts": AlertsAPI,
    "datahub": DatahubAPI,
    "files": FilesAPI,
    "folders": FoldersAPI,
    "sand": SandAPI,
    "transport": TransportAPI,
    "workflows": WorkflowsAPI,
}


# Environment settings that ``from_env(config=...)`` cannot apply.
_CONFIG_SHADOWED_ENV = (
    "SASVI_TIMEOUT",
    "SASVI_VERIFY_SSL",
    "SASVI_LOG_LEVEL",
    "SASVI_LOG_HTTP",
    "SASVI_LOG_HTTP_LEVEL",
    "SASVI_LOG_HTTP_RESPONSE_BODY",
    "SASVI_LOG_HTTP_BODY_LIMIT",
)


def _parse_env_bool(name: str, default: bool, env: Mapping[str, str] | None = None) -> bool:
    value = (os.environ if env is None else env).get(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    from .errors import SVIConfigurationError

    raise SVIConfigurationError(
        f"Environment variable {name} must be a boolean "
        f"(1/0/true/false/yes/no/on/off); got {value!r}"
    )


def _parse_env_float(name: str, default: float, env: Mapping[str, str] | None = None) -> float:
    value = (os.environ if env is None else env).get(name)
    if value is None:
        return default
    from .errors import SVIConfigurationError

    try:
        number = float(value)
    except ValueError as exc:
        # Surface a typed SVIConfigurationError (as
        # _parse_env_bool does) instead of a bare ValueError for malformed env.
        raise SVIConfigurationError(
            f"Environment variable {name} must be a number; got {value!r}"
        ) from exc
    # float() accepts "inf" and "nan".
    if not math.isfinite(number):
        raise SVIConfigurationError(
            f"Environment variable {name} must be a finite number; got {value!r}"
        )
    return number


def _parse_env_int(name: str, default: int, env: Mapping[str, str] | None = None) -> int:
    value = (os.environ if env is None else env).get(name)
    if value is None:
        return default
    from .errors import SVIConfigurationError

    try:
        return int(value)
    except ValueError as exc:
        raise SVIConfigurationError(
            f"Environment variable {name} must be an integer; got {value!r}"
        ) from exc


def _parse_env_scopes(value: str | None) -> Sequence[str]:
    if value is None:
        return ()
    normalized = value.replace(",", " ")
    return tuple(part for part in normalized.split() if part)


# The token state a bound copy of a provider carries over from the original.
_TOKEN_STATE_FIELDS = (
    "_cached_token",
    "_refresh_token",
    "_expires_at",
    "_pending_authorization_url",
    "_pending_code_verifier",
)


def _bind_auth_base_url(auth: TokenProvider | None, config: SVIConfig) -> TokenProvider | None:
    """Bind a caller-supplied token provider to an SVIClient runtime config.

    Do NOT mutate the caller-supplied provider in place. That quietly
    propagates a weaker TLS posture beyond the immediate call site (the same
    provider can be passed to a later SVIClient and observe the downgrade).
    Instead, build the updated provider via :func:`dataclasses.replace` and
    return the new instance. The caller's reference is untouched.
    """
    if auth is None:
        return auth

    if not isinstance(
        auth,
        ClientCredentialsTokenProvider
        | AuthorizationCodeTokenProvider
        | UsernamePasswordTokenProvider,
    ):
        return auth

    saslogon_service_url = config.service_urls.get("saslogon")
    overrides: dict[str, Any] = {}

    if saslogon_service_url:
        if auth.token_url is None:
            overrides["token_url"] = f"{saslogon_service_url.rstrip('/')}/oauth/token"
        if isinstance(auth, AuthorizationCodeTokenProvider) and auth.authorize_url is None:
            overrides["authorize_url"] = f"{saslogon_service_url.rstrip('/')}/oauth/authorize"
    elif auth.base_url is None and config.base_url is not None:
        overrides["base_url"] = config.base_url

    if auth.verify_ssl is True and config.verify_ssl is not True:
        # Surface the cross-plane downgrade rather than performing it
        # silently. The caller likely wants the auth provider to inherit a
        # caller-owned CA bundle path or a relaxed verify setting for a dev
        # tenant; print the WARNING so a misconfiguration is visible.
        logger.warning(
            "Auth provider verify_ssl was True; inheriting the SVIClient "
            "verify_ssl value (%r) for SAS Logon calls. The caller's original "
            "provider is left unchanged; pass verify_ssl explicitly to silence.",
            config.verify_ssl,
        )
        overrides["verify_ssl"] = config.verify_ssl

    if not auth.sync_httpx_args and config.sync_httpx_args:
        overrides["sync_httpx_args"] = config.sync_httpx_args
    if not auth.async_httpx_args and config.async_httpx_args:
        overrides["async_httpx_args"] = config.async_httpx_args

    if not overrides:
        return auth
    # dataclasses.replace builds a provider whose init=False fields start
    # at their defaults, so a provider that had already been authorized lost its
    # token, its refresh token and its pending PKCE pair. An authorization-code
    # provider then opened the browser a second time and spent a second code.
    with auth._sync_lock:
        bound = replace(auth, **overrides)
        for name in _TOKEN_STATE_FIELDS:
            if hasattr(auth, name):
                setattr(bound, name, getattr(auth, name))
    return bound


def _same_verify_setting(
    left: bool | str | ssl.SSLContext,
    right: bool | str | ssl.SSLContext,
) -> bool:
    if isinstance(left, str) and isinstance(right, str):
        return left == right
    return left is right


def _share_ssl_context(
    auth: TokenProvider | None,
    config: SVIConfig,
    ssl_context: ssl.SSLContext | None,
) -> None:
    """Hand the client's TLS context to an OAuth provider with the same setting.

    The provider's SAS Logon pair built two more contexts. A provider
    whose ``verify_ssl`` differs keeps its own setting and resolves one context
    for its pair, so neither plane changes the other's TLS posture.
    """
    if ssl_context is None or not isinstance(
        auth,
        ClientCredentialsTokenProvider
        | AuthorizationCodeTokenProvider
        | UsernamePasswordTokenProvider,
    ):
        return
    if auth._saslogon_client is not None or auth._ssl_context is not None:
        return
    if _same_verify_setting(auth.verify_ssl, config.verify_ssl):
        auth._ssl_context = ssl_context


def _provider_default_timeout() -> float:
    """Return the token providers' own ``timeout`` default, read from the dataclass."""
    for provider_field in fields(ClientCredentialsTokenProvider):
        if provider_field.name == "timeout":
            return cast(float, provider_field.default)
    raise SVIError("ClientCredentialsTokenProvider has no timeout field")  # pragma: no cover


def _build_env_auth(
    *, config: SVIConfig, env: Mapping[str, str] | None = None
) -> TokenProvider | None:
    """Build the token provider the ``SASVI_*`` credential variables describe.

    Args:
        config: The runtime configuration the client will use. Its ``base_url``,
            ``timeout``, ``verify_ssl`` and HTTPX arguments are handed to the
            provider, so the SAS Logon calls run with the settings the data
            plane runs with.
        env: The resolved settings to read; defaults to ``os.environ``.

    Returns:
        The provider, or ``None`` when no credential variable is set.
    """
    # The provider read SASVI_TIMEOUT and SASVI_VERIFY_SSL itself, so a
    # from_env(config=...) call that logged "ignoring SASVI_VERIFY_SSL" still sent
    # every token request with the variable's value, an explicit timeout= or
    # verify_ssl= override never reached SAS Logon, and a malformed variable the
    # caller had replaced still failed the call. config= already won over the
    # variables for the client, but not for its provider.
    base_url = config.base_url
    sync_httpx_args = config.sync_httpx_args
    async_httpx_args = config.async_httpx_args
    # The providers take a scalar timeout; a per-phase httpx2.Timeout on the
    # client leaves the provider at its own default.
    timeout = (
        float(config.timeout)
        if isinstance(config.timeout, int | float)
        else _provider_default_timeout()
    )
    verify_ssl = config.verify_ssl
    settings = os.environ if env is None else env
    access_token = settings.get("SASVI_ACCESS_TOKEN")
    client_id = settings.get("SASVI_CLIENT_ID")
    client_secret = settings.get("SASVI_CLIENT_SECRET")
    username = settings.get("SASVI_USERNAME")
    password = settings.get("SASVI_PASSWORD")

    if access_token:
        return StaticTokenProvider(access_token)
    if client_id and client_secret:
        return ClientCredentialsTokenProvider(
            base_url=base_url,
            client_id=client_id,
            client_secret=client_secret,
            token_url=settings.get("SASVI_TOKEN_URL"),
            scopes=_parse_env_scopes(settings.get("SASVI_SCOPES")),
            timeout=timeout,
            verify_ssl=verify_ssl,
            sync_httpx_args=sync_httpx_args,
            async_httpx_args=async_httpx_args,
        )
    if username and password:
        return UsernamePasswordTokenProvider(
            base_url=base_url,
            username=username,
            password=password,
            client_id=client_id or "sas.cli",
            client_secret=client_secret,
            token_url=settings.get("SASVI_TOKEN_URL"),
            scopes=_parse_env_scopes(settings.get("SASVI_SCOPES")),
            timeout=timeout,
            verify_ssl=verify_ssl,
            sync_httpx_args=sync_httpx_args,
            async_httpx_args=async_httpx_args,
        )
    return None


def _resolve_auth(
    auth: TokenProvider | None, config: SVIConfig, env: Mapping[str, str] | None = None
) -> TokenProvider | None:
    if auth is not None:
        return _bind_auth_base_url(auth, config)
    return _bind_auth_base_url(_build_env_auth(config=config, env=env), config)


def _auth_username(auth: TokenProvider | None) -> str | None:
    if isinstance(auth, UsernamePasswordTokenProvider):
        return auth.username
    return os.environ.get("SASVI_USERNAME")


def _resolve_base_url(
    overrides: MutableMapping[str, Any], env: Mapping[str, str] | None = None
) -> str:
    # This read with `.get` where every sibling resolver uses `.pop`
    # (auth, timeout, verify_ssl, the log_* family). `base_url` therefore
    # survived in `overrides` and collided with the explicit argument when they
    # were splatted together, so `SVIClient.from_env(base_url=...)` raised
    # `TypeError: got multiple values for keyword argument 'base_url'` -- a
    # documented parameter that could not be used.
    base_url = overrides.pop("base_url", None) or (os.environ if env is None else env).get(
        "SASVI_BASE_URL"
    )
    if base_url is None:
        raise AuthConfigurationError("SASVI_BASE_URL must be set or base_url must be provided")
    return cast(str, normalize_base_url(str(base_url)))


def _resolve_auth_for_env(
    *,
    base_url: str,
    explicit_auth: TokenProvider | None,
    sync_httpx_args: Mapping[str, Any],
    async_httpx_args: Mapping[str, Any],
    timeout: float | httpx2.Timeout | None = None,
    verify_ssl: bool | str | ssl.SSLContext | None = None,
    env: Mapping[str, str] | None = None,
) -> TokenProvider:
    # The connection settings from_env resolved reach the provider.
    # The SDK-built provider starts with the client's verify_ssl, so
    # nothing is inherited later and no warning names a provider nobody passed.
    settings: dict[str, Any] = {
        name: value
        for name, value in (("timeout", timeout), ("verify_ssl", verify_ssl))
        if value is not None
    }
    config = SVIConfig(
        base_url=base_url,
        sync_httpx_args=sync_httpx_args,
        async_httpx_args=async_httpx_args,
        **settings,
    )
    auth = _resolve_auth(explicit_auth, config, env)
    if auth is None:
        raise AuthConfigurationError(
            "Set SASVI_ACCESS_TOKEN, both SASVI_CLIENT_ID and SASVI_CLIENT_SECRET, "
            "or both SASVI_USERNAME and SASVI_PASSWORD"
        )
    return auth


def _interactive_session() -> bool:
    return bool(
        hasattr(sys, "ps1")
        or "ipykernel" in sys.modules
        or "IPython" in sys.modules
        or os.environ.get("JPY_PARENT_PID")
    )


class SVIClient:
    """High-level entry point for generated and handwritten SDK capabilities.

    Use `SVIClient` when you want one object that owns authentication, generated service
    clients, and the stable handwritten convenience layer.

    Args:
        base_url: Base Viya URL used to derive per-service URLs when `config` is not provided.
        auth: Token provider used for SAS authentication. When omitted, auth can be resolved from
            environment variables.
        config: Explicit runtime configuration. It is the complete configuration, so passing
            it together with any other connection or logging keyword argument raises
            ``SVIConfigurationError``. Use ``dataclasses.replace(config, ...)`` to adjust one.
        service_urls: Optional per-service URL overrides keyed by service name.
        timeout: Default HTTP timeout in seconds.
        verify_ssl: TLS verification setting forwarded to HTTPX.
        follow_redirects: Whether generated clients should follow redirects.
        default_headers: Default headers applied to all requests.
        raise_on_unexpected_status: Whether generated clients should raise on unknown status codes.
        max_retries: Number of retry attempts for retryable requests.
        retry_backoff_seconds: Base backoff between retries.
        retry_statuses: HTTP status codes that trigger retries.
        retry_methods: HTTP methods that are eligible for retries.
        request_deadline_seconds: Wall-clock budget for one logical request across
            its retries, or ``None`` for no cap. A per-call ``timeout=`` cannot
            extend it.
        max_response_bytes: Largest response body the SDK reads, 1 GiB by default;
            ``None`` removes the cap. A larger body raises ``ResponseTooLargeError``.
        limits: ``httpx2.Limits`` for the whole client. Every service shares one
            sync and one async connection pool, and each pool is held to this.
            See ``SVIConfig.limits`` for when it applies per HTTPX client instead.
        user_agent: ``User-Agent`` header value; the default names the SDK, Python
            and HTTPX versions.
        sync_httpx_args: Extra keyword arguments forwarded to sync HTTPX clients.
        async_httpx_args: Extra keyword arguments forwarded to async HTTPX clients.
        log_level: Optional SDK package log level to apply during client construction.
        log_http: Whether to emit HTTP request/response summary logs.
        log_http_level: Log level used for HTTP summary/detail logs.
        log_http_request_body: Whether to log safe, text request bodies.
        log_http_response_body: Whether to log safe, text response bodies.
        log_http_body_limit: Maximum request/response body characters to log.
        log_http_query: Whether sanitized query strings should be included in logged URLs.
        log_http_headers: Whether sanitized request/response headers should be logged.
        log_http_redacted_headers: Additional case-insensitive header names to redact.
        log_http_redacted_query_params: Additional case-insensitive query names to redact.
        log_slow_request_seconds: Optional threshold for warning-level slow request logs.
        echo_connection: Whether to print the connected host once at construction.
            Defaults to on in an interactive session (REPL or notebook).
        upload_folder_path: Managed-folder path staged uploads go through.
        upload_folder_uri: Managed-folder URI that replaces the path lookup when set.
    """

    api: APINamespace
    alerts: AlertsService
    admin: ConfigDomain
    custom: CustomEndpointClient
    documents: DocumentCollection
    runtime_config: SVIConfig
    search: Search
    workflows: WorkflowsService
    _echo_connection: bool
    # Closing had no idempotency guard of its own. It rested entirely on
    # HTTPX tolerating a second close, and `close_async` re-ran the whole sync
    # path, so a client used from both worlds closed each transport twice.
    # Class-level so the guard holds even for an instance built without
    # __init__, which is how some tests construct a bare client.
    _sync_closed: bool = False
    _owns_auth: bool = False
    _async_closed: bool = False

    def __init__(
        self,
        *,
        base_url: str | None = None,
        auth: TokenProvider | None = None,
        config: SVIConfig | None = None,
        service_urls: Mapping[str, str] | None = None,
        timeout: float | None = None,
        verify_ssl: bool | str | ssl.SSLContext | None = None,
        follow_redirects: bool | None = None,
        default_headers: Mapping[str, str] | None = None,
        raise_on_unexpected_status: bool | None = None,
        max_retries: int | None = None,
        retry_backoff_seconds: float | None = None,
        retry_statuses: frozenset[int] | None = None,
        retry_methods: frozenset[str] | None = None,
        request_deadline_seconds: float | None = None,
        max_response_bytes: int | None = None,
        limits: httpx2.Limits | None = None,
        user_agent: str | None = None,
        sync_httpx_args: Mapping[str, Any] | None = None,
        async_httpx_args: Mapping[str, Any] | None = None,
        log_level: int | str | None = None,
        log_http: bool | None = None,
        log_http_level: int | str | None = None,
        log_http_request_body: bool | None = None,
        log_http_response_body: bool | None = None,
        log_http_body_limit: int | None = None,
        log_http_query: bool | None = None,
        log_http_headers: bool | None = None,
        log_http_redacted_headers: frozenset[str] | None = None,
        log_http_redacted_query_params: frozenset[str] | None = None,
        log_slow_request_seconds: float | None = None,
        echo_connection: bool | None = None,
        upload_folder_path: str = "/visual-investigator",
        upload_folder_uri: str | None = None,
    ) -> None:
        """Construct a client and its service layers; see the class docstring for arguments."""
        # The retry pair drifted first: the convenience constructor restated
        # `frozenset({429, 500, 502, 503, 504})` here, that copy never gained
        # the 408 the SVIConfig default has, and `or` could not tell an omitted
        # argument from an explicit empty set. Thirteen more defaults
        # were still written twice -- agreeing today, which is the state the
        # retry pair was in before it drifted -- and three SVIConfig fields
        # could not be reached from here at all. Every value below is either
        # something the caller supplied or SVIConfig's own default; there is no
        # second copy to fall out of step.
        overrides: dict[str, Any] = {
            name: value
            for name, value in (
                ("timeout", timeout),
                ("verify_ssl", verify_ssl),
                ("follow_redirects", follow_redirects),
                ("raise_on_unexpected_status", raise_on_unexpected_status),
                ("max_retries", max_retries),
                ("retry_backoff_seconds", retry_backoff_seconds),
                ("retry_statuses", retry_statuses),
                ("retry_methods", retry_methods),
                ("request_deadline_seconds", request_deadline_seconds),
                ("max_response_bytes", max_response_bytes),
                ("limits", limits),
                ("user_agent", user_agent),
                ("log_http", log_http),
                ("log_http_level", log_http_level),
                ("log_http_request_body", log_http_request_body),
                ("log_http_response_body", log_http_response_body),
                ("log_http_body_limit", log_http_body_limit),
                ("log_http_query", log_http_query),
                ("log_http_headers", log_http_headers),
                ("log_http_redacted_headers", log_http_redacted_headers),
                ("log_http_redacted_query_params", log_http_redacted_query_params),
                ("log_slow_request_seconds", log_slow_request_seconds),
            )
            if value is not None
        }
        if config is not None:
            # This read ``config or SVIConfig(...)``, so every sibling
            # keyword was dropped without a word. A caller adding
            # ``request_deadline_seconds=`` next to an existing ``config=`` got no
            # deadline and default retries, and found out during an incident.
            # Merging is not offered: which ``base_url`` or header set should win
            # has no obvious answer, so the caller states it with ``replace``.
            ignored = sorted({
                *overrides,
                *(
                    name
                    for name, value in (
                        ("base_url", base_url),
                        ("service_urls", service_urls),
                        ("default_headers", default_headers),
                        ("sync_httpx_args", sync_httpx_args),
                        ("async_httpx_args", async_httpx_args),
                        ("log_level", log_level),
                    )
                    if value is not None
                ),
            })
            if ignored:
                from .errors import SVIConfigurationError

                raise SVIConfigurationError(
                    "SVIClient got config= together with "
                    f"{', '.join(ignored)}. config= is the complete runtime "
                    "configuration, so those values would be ignored. Put them on "
                    "the config instead, for example "
                    "dataclasses.replace(config, timeout=5.0)."
                )
        self.runtime_config = config or SVIConfig(
            base_url=base_url,
            service_urls=service_urls or {},
            default_headers=default_headers or {},
            sync_httpx_args=sync_httpx_args or {},
            async_httpx_args=async_httpx_args or {},
            log_level=log_level,
            **overrides,
        )
        if self.runtime_config.log_level is not None:
            configure_logging(self.runtime_config.log_level)
        logger.debug("Initializing SVIClient for %s", safe_url(self.runtime_config.base_url))
        self.auth = _resolve_auth(auth, self.runtime_config)
        # Previously this branch silently mutated runtime_config.verify_ssl
        # to match a weaker auth-provider verify_ssl, propagating an unsafe TLS
        # posture across every Viya service. The cross-plane downgrade now
        # surfaces as a WARNING; the data plane stays at the requested value.
        # Callers who genuinely want a uniform weaker verify_ssl should set it
        # on the SVIClient explicitly.
        if (
            isinstance(
                self.auth,
                ClientCredentialsTokenProvider
                | AuthorizationCodeTokenProvider
                | UsernamePasswordTokenProvider,
            )
            and self.runtime_config.verify_ssl is True
            and self.auth.verify_ssl is not True
        ):
            logger.warning(
                "Auth provider verify_ssl=%r differs from SVIClient verify_ssl=True; "
                "the data plane will continue verifying TLS. Pass verify_ssl=False "
                "to SVIClient explicitly if a uniform downgrade is intended.",
                self.auth.verify_ssl,
            )
        # A provider the SDK built from the environment, or copied while
        # binding it, has no other owner. Nothing closed its SAS Logon clients.
        # A provider the caller passed and that was used as it is stays theirs.
        self._owns_auth = self.auth is not None and self.auth is not auth
        # One TLS context for all 16 HTTPX clients. Building one per
        # client was 95% of construction time, and a CA bundle path made HTTPX
        # warn 16 times. runtime_config.verify_ssl keeps the caller's value.
        ssl_context = shared_ssl_context(self.runtime_config)
        _share_ssl_context(self.auth, self.runtime_config, ssl_context)
        # And one connection pool per side for all of them, so a request
        # reuses a connection another service opened and ``limits`` caps the client.
        self._connection_pool = build_shared_pool(self.runtime_config, ssl_context)
        self._generated_clients: dict[str, Any] = {}
        api_namespaces: dict[str, Any] = {}

        try:
            for service_name, service_definition in SERVICE_DEFINITIONS.items():
                client_module = importlib.import_module(service_definition.client_module)
                generated_client_cls = client_module.Client
                generated_client = build_generated_client(
                    generated_client_cls,
                    config=self.runtime_config,
                    service_name=service_name,
                    default_path=service_definition.default_path,
                    token_provider=self.auth,
                    ssl_context=ssl_context,
                    connection_pool=self._connection_pool,
                )
                self._generated_clients[service_name] = generated_client
                api_namespaces[service_name] = RAW_API_CLASSES[service_name](generated_client)
                logger.debug("Initialized %s API namespace", service_name)
        except Exception:
            # Close any clients built before the failure so their connection
            # pools are released instead of surviving to GC as a ResourceWarning;
            # the caller has no object to close on a failed __init__.
            for generated_client in self._generated_clients.values():
                try:
                    close_generated_client(generated_client)
                except Exception:
                    logger.debug("Error closing a partially-built client during cleanup")
            try:
                self._connection_pool.close()
            except Exception:
                logger.debug("Error closing the shared connection pool during cleanup")
            raise

        self.api = APINamespace(
            alerts=api_namespaces["alerts"],
            datahub=api_namespaces["datahub"],
            files=api_namespaces["files"],
            folders=api_namespaces["folders"],
            sand=api_namespaces["sand"],
            transport=api_namespaces["transport"],
            workflows=api_namespaces["workflows"],
        )
        datahub_api = self.api.datahub
        files_api = self.api.files
        folders_api = self.api.folders
        alerts_api = self.api.alerts
        sand_api = self.api.sand
        workflows_api = self.api.workflows
        self.documents = DocumentCollection(
            datahub_api=datahub_api,
            files_api=files_api,
            folders_api=folders_api,
            sand_api=sand_api,
            workflows_api=workflows_api,
            current_username=_auth_username(self.auth),
            upload_folder_path=upload_folder_path,
            upload_folder_uri=upload_folder_uri,
            # The documents layer reads event items through this provider
            # and imports nothing from sasvi.admin.
            entity_event_metadata=EntityEventMetadataProvider(sand_api=sand_api),
        )
        self.alerts = AlertsService(
            alerts_api=alerts_api,
            datahub_api=datahub_api,
            documents=self.documents,
            workflows_api=workflows_api,
            current_username=_auth_username(self.auth),
        )
        self.admin = ConfigDomain(
            datahub_api=datahub_api,
            sand_api=sand_api,
            alerts_api=alerts_api,
            workflows_api=workflows_api,
            transport_api=self.api.transport,
            documents=self.documents,
        )
        self.search = Search(sand_api=sand_api, documents=self.documents, alerts=self.alerts)
        self.workflows = WorkflowsService(
            workflows_api=workflows_api,
            documents=self.documents,
            current_username=_auth_username(self.auth),
        )
        self.custom = CustomEndpointClient(
            config=self.runtime_config,
            token_provider=self.auth,
            ssl_context=ssl_context,
            connection_pool=self._connection_pool,
        )
        self._connection_verified = False
        self._echo_connection = (
            echo_connection if echo_connection is not None else _interactive_session()
        )
        logger.debug("SVIClient initialized for %s", safe_url(self.runtime_config.base_url))

    def __repr__(self) -> str:
        """Return a credential-safe summary of the client's connection state."""
        # Route base_url through safe_url so URL-embedded credentials
        # never surface via notebook autorepr or string formatting.
        return (
            "SVIClient("
            f"base_url={safe_url(self.runtime_config.base_url)!r}, "
            f"verify_ssl={self.runtime_config.verify_ssl!r}, "
            f"connected={self._connection_verified!r}"
            ")"
        )

    def _echo_connection_banner(self) -> None:
        if not self._echo_connection or not self._connection_verified:
            return
        # Redact userinfo before printing to stdout (notebook capture, CI logs).
        print(
            "SVIClient connected "
            f"to {safe_url(self.runtime_config.base_url)} "
            f"(verify_ssl={self.runtime_config.verify_ssl})"
        )

    def verify_connection(self) -> None:
        """Verify connectivity with an explicit synchronous metadata request.

        Performs ``GET /svi-datahub/admin/storedObjects/all`` to confirm auth
        and reachability, then marks the client as verified. The call downloads
        the full representation of every entity type, so it is not a cheap
        ping on a tenant with a large configuration. In interactive sessions
        this also prints a one-line confirmation banner.

        Raises:
            AuthConfigurationError: When auth resolution fails before the
                request is sent.
            AdminOperationError: When the metadata endpoint returns an error.
            NetworkError: When the request never completed.
            TLSError: When TLS negotiation or certificate validation failed.
        """
        # A transport failure reached the caller as a bare httpx2 exception.
        self.admin.entity_types.list(exclude_unauthorized=False)
        self._connection_verified = True
        logger.info("SVIClient connection verified for %s", safe_url(self.runtime_config.base_url))
        self._echo_connection_banner()

    async def verify_connection_async(self) -> None:
        """Verify connectivity with an explicit asynchronous metadata request.

        See :meth:`verify_connection` for behavior; this variant uses async I/O.
        """
        await self.admin.entity_types.list_async(exclude_unauthorized=False)
        self._connection_verified = True
        logger.info(
            "SVIClient async connection verified for %s",
            safe_url(self.runtime_config.base_url),
        )
        self._echo_connection_banner()

    @property
    def environment_host(self) -> str | None:
        """The hostname portion of the configured Viya base URL.

        This is primarily useful when auth flows need to explain which Viya host
        the client will talk to without repeating the full service path.
        """
        base_url = self.runtime_config.base_url
        if base_url is None:
            return None
        return urlparse(base_url).hostname

    @classmethod
    def from_env(
        cls,
        *,
        env_file: str | os.PathLike[str] | None = None,
        use_login_cache: bool = False,
        profile: str | None = None,
        settings: ResolvedSettings | None = None,
        **overrides: Any,
    ) -> SVIClient:
        """Build a client from `SASVI_*` settings.

        With no options this reads only the process environment. A `.env` file, a
        named profile and the token that `sasvi auth login` caches are read only
        when asked for; the precedence is explicit overrides, then the process
        environment, then the `.env` file, then the profile, then the login cache
        (see :func:`sasvi.settings.resolve_settings`). Nothing is written to
        `os.environ`.

        `SASVI_VERIFY_SSL` takes `true` or `false` (or `1`/`0`, `yes`/`no`,
        `on`/`off`), or the path of a CA bundle file or certificate directory for a
        tenant whose certificate a private CA issued. The bundle then replaces the
        default trust store for this client only.

        Args:
            env_file: A `.env` file whose `SASVI_*` keys apply below the process
                environment. The path must exist.
            use_login_cache: Use the `sasvi auth login` cache (the profile's, when a
                profile is named) when no other layer supplies an access token. The
                token is used only for the origin it was issued for, and so is the
                TLS setting saved with it.
            profile: A profile name from `profiles.toml` (see :mod:`sasvi.profiles`).
            settings: Settings already resolved with
                :func:`sasvi.settings.resolve_settings`. Use instead of the three
                options above, not with them.
            **overrides: Explicit constructor overrides. Passed values win over environment
                variables for the same setting. A token provider built from the
                credential variables runs its SAS Logon calls with the ``timeout`` and
                ``verify_ssl`` the client ends up with (the override, else the variable,
                else the config); a per-phase ``httpx2.Timeout`` leaves the provider's
                own timeout in place.

        Returns:
            A configured `SVIClient`.

        Raises:
            AuthConfigurationError: If `SASVI_BASE_URL` or compatible auth variables are missing.
            SVIConfigurationError: If ``config=`` is passed together with another connection
                keyword, or ``settings=`` together with ``env_file``, ``use_login_cache``
                or ``profile``. With ``config=`` alone the config wins, and a WARNING names
                any ``SASVI_*`` connection settings it overrode. Also raised when a
                ``SASVI_*`` setting does not parse, for example a `SASVI_VERIFY_SSL`
                that is neither a boolean word nor an existing path, when the `.env` file
                does not exist, or when the profile is not defined or the profiles file
                is not valid.
        """
        supplied_config = cast(SVIConfig | None, overrides.get("config"))
        explicit_base_url = overrides.get("base_url")
        if settings is None:
            config_base_url = supplied_config.base_url if supplied_config is not None else None
            settings = resolve_settings(
                env_file=env_file,
                use_login_cache=use_login_cache,
                profile=profile,
                base_url=str(explicit_base_url or config_base_url or "") or None,
            )
        elif env_file is not None or use_login_cache or profile is not None:
            raise SVIConfigurationError(
                "Pass settings= or env_file=/use_login_cache=/profile=, not both."
            )
        env = settings.values
        if supplied_config is not None and supplied_config.base_url and not explicit_base_url:
            # The config names the tenant, so SASVI_BASE_URL is not required.
            base_url = supplied_config.base_url
        else:
            base_url = _resolve_base_url(overrides, env)
        explicit_auth = cast(TokenProvider | None, overrides.pop("auth", None))
        if supplied_config is not None:
            # The config wins for the SAS Logon provider too.
            timeout: Any = supplied_config.timeout
            verify_ssl: Any = supplied_config.verify_ssl
            sync_httpx_args = supplied_config.sync_httpx_args
            async_httpx_args = supplied_config.async_httpx_args
        else:
            # pop(key, default) evaluates the default first, so an explicit
            # timeout= or verify_ssl= still failed on a malformed variable it replaces.
            timeout = (
                overrides.pop("timeout")
                if "timeout" in overrides
                else _parse_env_float("SASVI_TIMEOUT", 30.0, env)
            )
            verify_ssl = (
                overrides.pop("verify_ssl")
                if "verify_ssl" in overrides
                else verify_ssl_from_env("SASVI_VERIFY_SSL", True, environ=env)
            )
            sync_httpx_args = cast(Mapping[str, Any], overrides.get("sync_httpx_args", {}))
            async_httpx_args = cast(Mapping[str, Any], overrides.get("async_httpx_args", {}))
        auth = _resolve_auth_for_env(
            base_url=base_url,
            explicit_auth=explicit_auth,
            sync_httpx_args=sync_httpx_args,
            async_httpx_args=async_httpx_args,
            timeout=timeout,
            verify_ssl=verify_ssl,
            env=env,
        )

        if supplied_config is not None:
            # ``timeout`` and ``verify_ssl`` were always injected below,
            # which SVIClient now refuses next to ``config=``. The config wins;
            # say which environment settings it overrode rather than dropping
            # them silently.
            shadowed = [name for name in _CONFIG_SHADOWED_ENV if name in env]
            if shadowed:
                logger.warning(
                    "SVIClient.from_env got config=, which is the complete runtime "
                    "configuration; ignoring %s.",
                    ", ".join(shadowed),
                )
            if explicit_base_url:
                # Two tenant URLs were named; SVIClient refuses the pair.
                overrides["base_url"] = base_url
            elif supplied_config.base_url is None:
                overrides["config"] = replace(supplied_config, base_url=base_url)
            client = cls(auth=auth, **overrides)
            client._owns_auth = client._owns_auth or auth is not explicit_auth
            return client

        if "log_level" not in overrides and "SASVI_LOG_LEVEL" in env:
            overrides["log_level"] = env["SASVI_LOG_LEVEL"]
        if "log_http" not in overrides and "SASVI_LOG_HTTP" in env:
            overrides["log_http"] = _parse_env_bool("SASVI_LOG_HTTP", False, env)
        if "log_http_level" not in overrides and "SASVI_LOG_HTTP_LEVEL" in env:
            overrides["log_http_level"] = env["SASVI_LOG_HTTP_LEVEL"]
        if "log_http_response_body" not in overrides and "SASVI_LOG_HTTP_RESPONSE_BODY" in env:
            overrides["log_http_response_body"] = _parse_env_bool(
                "SASVI_LOG_HTTP_RESPONSE_BODY", False, env
            )
        if "log_http_body_limit" not in overrides and "SASVI_LOG_HTTP_BODY_LIMIT" in env:
            overrides["log_http_body_limit"] = _parse_env_int(
                "SASVI_LOG_HTTP_BODY_LIMIT", 4096, env
            )
        client = cls(
            base_url=base_url,
            auth=auth,
            timeout=timeout,
            verify_ssl=verify_ssl,
            **overrides,
        )
        # A provider built here from the environment, or copied while
        # binding it, reaches __init__ as ``auth=`` and would look like the
        # caller's. The caller has no handle to it, so the client closes it.
        client._owns_auth = client._owns_auth or auth is not explicit_auth
        return client

    def preview_next(self) -> AbstractContextManager[PreviewCapture]:
        """Context manager: capture the next handwritten SDK call as a RequestPreview.

        Wrap any handwritten SDK call that fires exactly one generated
        endpoint. The user-facing method runs through its normal
        body-building / validation, but the HTTP request itself is
        intercepted and packaged into a :class:`RequestPreview` instead
        of firing.

        Example::

            with svi.preview_next() as p:
                svi.documents.create_document(entity_type_name="alerts", body={...})
            print(p.captured.to_curl())

        Multi-call methods (bulk operations, fetch-then-update flows)
        raise :class:`PreviewMultiCallError`. For those, use the
        method's explicit ``*_preview`` companion if one exists.

        Raises:
            PreviewMultiCallError: When the block makes a second request.
            PreviewIncompleteError: When the block captured a read and the
                method then failed before building the request it was asked
                about; the read is on the error's ``captured``.
        """
        from ._preview_runtime import preview_session

        return preview_session(self.api)

    def preview(self, callable_: Callable[..., Any], *args: Any, **kwargs: Any) -> RequestPreview:
        """Functional sugar around :meth:`preview_next`.

        Args:
            callable_: A handwritten SDK method or bound callable to
                preview. Should be a method that fires a single HTTP
                request (e.g. ``svi.alerts.disposition``).
            *args: Positional arguments forwarded to ``callable_``.
            **kwargs: Keyword arguments forwarded to ``callable_``.

        Returns:
            The :class:`RequestPreview` that ``callable_(*args, **kwargs)``
            would fire, capturing method, URL, headers and body, without
            firing it.

        Raises:
            PreviewNotCapturedError: When the call returned without making a
                request.
            PreviewMultiCallError: When the call made a second request.
            PreviewIncompleteError: When the call captured a read and then
                failed before building the request it was asked about.

        Example::

            preview = svi.preview(
                svi.alerts.disposition,
                alert_id="alert-1",
                disposition_id="d-1",
            )
            print(preview.to_curl())
        """
        from ._preview_runtime import preview_call

        return preview_call(self.api, callable_, *args, **kwargs)

    @property
    def is_closed(self) -> bool:
        """Whether the client's synchronous transports have been closed.

        A closed client still answers configuration questions; it will not send
        another request.
        """
        return self._sync_closed

    def forget_upload_folders(self, *, upload_folder_path: str | None = None) -> None:
        """Drop cached upload-folder URIs so the next upload re-resolves them.

        The SDK caches the URI it resolved for an upload folder, because every
        attachment upload needs it and it rarely changes. A folder moved or
        recreated on the tenant keeps resolving to the old URI until the cache
        is cleared, so call this after a folder change.

        Args:
            upload_folder_path: Drop only this path's entry; omit to clear
                every cached folder.
        """
        invalidate_upload_folder_cache(
            self.documents._upload_folder_uri_cache,
            upload_folder_path=upload_folder_path,
        )

    def close(self) -> None:
        """Close synchronous generated clients without hidden async cleanup.

        Closing is idempotent: calling this twice, or calling it after
        ``close_async``, does nothing the second time.

        The service clients close first, then ``custom``, then the connection
        pool they share, then the token provider when the SDK built it from the
        environment or copied it while binding it. A provider you passed in and
        that was used unchanged (``client.auth is your_provider``) stays open for
        you to close.
        """
        # A second close, or a close after close_async, closed the transports twice.
        if self._sync_closed:
            return
        closers: list[tuple[str, Callable[[], object]]] = [
            (f"the {name} client", functools.partial(close_generated_client, generated_client))
            for name, generated_client in self._generated_clients.items()
        ]
        custom = getattr(self, "custom", None)
        if custom is not None:
            closers.append(("the custom client", custom.close))
        # The clients above only let go of the shared pool; it is closed
        # here, once, after every client that sends through it.
        pool = getattr(self, "_connection_pool", None)
        if pool is not None:
            closers.append(("the shared connection pool", pool.close))
        # Last, because the service clients ask the provider for tokens.
        provider_close = getattr(self._owned_auth(), "close", None)
        if callable(provider_close):
            closers.append(("the token provider", provider_close))
        # The first failing close stopped the loop, so every later
        # transport stayed open while the flag already said closed. Every
        # resource is attempted, and the first failure is raised afterwards.
        failures = _run_closers(closers)
        self._sync_closed = True
        if failures:
            raise failures[0]

    async def close_async(self) -> None:
        """Close sync and async generated clients with full awaitable cleanup.

        Closing is idempotent, and closes the synchronous transports too, so a
        client used from both worlds needs one call.
        """
        # See close.
        # A failing sync close no longer skips the async transports.
        sync_failure: Exception | None = None
        try:
            self.close()
        except Exception as exc:  # noqa: BLE001 - re-raised below, after the async closes
            sync_failure = exc
        failures: list[Exception] = []
        if not self._async_closed:
            closers: list[tuple[str, Callable[[], Awaitable[object]]]] = [
                (f"the async {name} client", functools.partial(aclose_generated_client, client))
                for name, client in self._generated_clients.items()
            ]
            custom = getattr(self, "custom", None)
            if custom is not None:
                closers.append(("the async custom client", custom.close_async))
            pool = getattr(self, "_connection_pool", None)
            if pool is not None:
                closers.append(("the shared async connection pool", pool.aclose))
            provider_close = getattr(self._owned_auth(), "close_async", None)
            if callable(provider_close):
                closers.append(("the token provider", provider_close))
            failures = await _run_async_closers(closers)
            self._async_closed = True
        if sync_failure is not None:
            raise sync_failure
        if failures:
            raise failures[0]

    def _owned_auth(self) -> TokenProvider | None:
        return getattr(self, "auth", None) if self._owns_auth else None

    def __enter__(self) -> SVIClient:
        """Enter a synchronous context manager, returning this client."""
        return self

    def __exit__(self, exc_type: Any = None, exc: Any = None, traceback: Any = None) -> None:
        """Close the client when leaving a synchronous context manager.

        When the block raised, a failure to close is logged and the block's
        exception propagates unchanged.

        Args:
            exc_type: Type of the exception the block raised, or ``None``.
            exc: The exception the block raised, or ``None``.
            traceback: Its traceback, or ``None``.
        """
        if exc_type is None:
            self.close()
            return
        # A close failure replaced the exception the caller's block raised.
        try:
            self.close()
        except Exception as cleanup:  # noqa: BLE001 - the block's exception wins
            logger.warning("Closing the client failed after %s: %s", exc_type.__name__, cleanup)

    async def __aenter__(self) -> SVIClient:
        """Enter an asynchronous context manager, returning this client."""
        return self

    async def __aexit__(self, exc_type: Any = None, exc: Any = None, traceback: Any = None) -> None:
        """Close the client when leaving an asynchronous context manager.

        When the block raised, a failure to close is logged and the block's
        exception propagates unchanged.

        Args:
            exc_type: Type of the exception the block raised, or ``None``.
            exc: The exception the block raised, or ``None``.
            traceback: Its traceback, or ``None``.
        """
        if exc_type is None:
            await self.close_async()
            return
        # See __exit__.
        try:
            await self.close_async()
        except Exception as cleanup:  # noqa: BLE001 - the block's exception wins
            logger.warning("Closing the client failed after %s: %s", exc_type.__name__, cleanup)


def _run_closers(closers: list[tuple[str, Callable[[], object]]]) -> list[Exception]:
    """Call every closer, logging and collecting failures instead of stopping."""
    failures: list[Exception] = []
    for label, closer in closers:
        try:
            closer()
        except Exception as exc:  # noqa: BLE001 - collected and re-raised by the caller
            logger.warning("Closing %s failed: %s", label, exc)
            failures.append(exc)
    return failures


async def _run_async_closers(
    closers: list[tuple[str, Callable[[], Awaitable[object]]]],
) -> list[Exception]:
    """Await every closer, logging and collecting failures instead of stopping."""
    failures: list[Exception] = []
    for label, closer in closers:
        try:
            await closer()
        except Exception as exc:  # noqa: BLE001 - collected and re-raised by the caller
            logger.warning("Closing %s failed: %s", label, exc)
            failures.append(exc)
    return failures

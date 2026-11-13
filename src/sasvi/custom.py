# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Low-level requester for custom SVI extension endpoints.

Exposes :class:`CustomEndpointClient`, a thin authenticated wrapper over the
retrying HTTPX transport for calling endpoints the typed service layer does not
cover. It reuses the client's auth, retry, and response-size guards, and keeps
requests locked to the configured base-URL origin unless the caller explicitly
opts out with ``allow_external_auth=True``.
"""

from __future__ import annotations

import logging
import ssl
from collections.abc import Mapping
from typing import Any, cast
from urllib.parse import urlsplit

import httpx2

from ._logging import DEFAULT_REDACTED_HEADERS, safe_url
from ._runtime import (
    RetryingAsyncClient,
    RetryingClient,
    SharedConnectionPool,
    _client_args,
    shared_ssl_context,
)
from .auth import BearerTokenAuth, TokenProvider
from .config import SVIConfig, _is_loopback_host, normalize_base_url
from .errors import AuthConfigurationError, InvalidBaseURLError

logger = logging.getLogger(__name__)

_ALLOWED_TARGET_SCHEMES = frozenset({"https", "http"})
"""Schemes a custom endpoint request may target, matching ``normalize_base_url``."""


def _origin(url: str | httpx2.URL) -> tuple[str, str | None, int | None]:
    parts = urlsplit(str(url))
    port = parts.port
    if port is None:
        if parts.scheme == "https":
            port = 443
        elif parts.scheme == "http":
            port = 80
    return (parts.scheme.lower(), parts.hostname, port)


def _credential_header_names(
    headers: Any,
    vocabulary: frozenset[str] = DEFAULT_REDACTED_HEADERS,
) -> frozenset[str]:
    """Return which of ``headers`` carry a credential.

    The origin lock used to key on "a token provider was supplied", so
    an application authenticating through ``SVIConfig.default_headers`` -- or
    through a per-request header -- sent its credentials to whatever origin the
    caller passed in, including an off-loopback ``http://`` one, with no
    ``allow_external_auth=True``. The redaction vocabulary is already the
    repository's answer to "which header names hold a secret", so the lock uses
    the same list rather than inventing a second one.

    ``vocabulary`` is the caller's *effective* list, so an operator who
    declares a bespoke secret header in ``SVIConfig.log_http_redacted_headers``
    arms this lock with it too. Keying on the module-level default let the two
    vocabularies drift, the same failure the logging side already had to fix
    once.

    Args:
        headers: Anything HTTPX accepts as headers (a mapping, a sequence of
            pairs, or an ``httpx2.Headers``), or ``None``.
        vocabulary: Lowercased header names that count as credentials.

    Returns:
        The lowercased names present in ``headers`` that carry credentials.
    """
    if not headers:
        return frozenset()
    # HTTPX accepts a mapping, a sequence of pairs, or an httpx2.Headers.
    # Iterating the raw object assumed a mapping, so `headers=[("X-Api-Key",
    # "k")]` -- input HTTPX sends happily -- raised AttributeError from inside
    # the security check. Normalize first, then scan. Genuinely malformed input
    # still raises HTTPX's own error, which building the request would have
    # raised a moment later anyway.
    normalized = httpx2.Headers(headers)
    return frozenset(name for name in normalized.keys() if name in vocabulary)


def _validate_absolute_target(url: str | httpx2.URL) -> None:
    """Apply the base-URL scheme and userinfo rules to an absolute request URL.

    A relative ``path`` is resolved through :func:`normalize_base_url`,
    which refuses a non-HTTP scheme and refuses credentials embedded in the URL.
    An absolute ``path`` skipped that function entirely, so ``file://`` targets
    and ``https://user:pass@host`` URLs reached the transport unchecked. The
    off-loopback ``http://`` decision stays with the origin lock, which already
    warns about it under ``allow_external_auth=True``.

    Args:
        url: Absolute URL supplied by the caller.

    Raises:
        InvalidBaseURLError: When the scheme is not ``https``/``http``, or the
            URL embeds user-info. Also a ``ValueError``.
    """
    parts = urlsplit(str(url))
    if parts.scheme.lower() not in _ALLOWED_TARGET_SCHEMES:
        raise InvalidBaseURLError(
            f"Unsupported scheme {parts.scheme.lower()!r} in custom endpoint URL "
            f"{str(url)!r}; only https and http are accepted."
        )
    if parts.username or parts.password:
        raise InvalidBaseURLError(
            "Custom endpoint URLs must not embed credentials in the URL; "
            "use an auth provider or a credential header instead."
        )


class CustomEndpointClient:
    """Low-level requester for custom extension endpoints."""

    def __init__(
        self,
        *,
        config: SVIConfig,
        token_provider: TokenProvider | None = None,
        ssl_context: ssl.SSLContext | None = None,
        connection_pool: SharedConnectionPool | None = None,
    ) -> None:
        """Build the requester from client configuration and optional auth.

        Args:
            config: Transport configuration providing base URL, timeouts,
                retry policy, and response-size limits.
            token_provider: Optional token provider. When supplied, requests are
                authenticated. Requests are locked to the configured base-URL
                origin whether or not one is supplied.
            ssl_context: TLS context shared with the owning client's other
                HTTPX clients. When omitted, one context is resolved here for
                the sync and async pair.
            connection_pool: Connection pools shared with the owning client's
                service clients. Closing this requester leaves them open. When
                omitted, the sync and async clients each build their own.
        """
        self._config = config
        # This pair built two more TLS contexts on top of the 14 the
        # service clients built. It takes the owning client's context instead.
        if ssl_context is None:
            ssl_context = shared_ssl_context(config)
        headers = config.headers()
        # Use the operator's effective redaction vocabulary, not the
        # module default, so a bespoke secret header declared in
        # SVIConfig.log_http_redacted_headers arms the lock as well.
        # `normalize_redaction_names` unions with the module list, so this can
        # only ever widen the lock, never narrow it.
        self._credential_header_vocabulary = cast(
            frozenset[str],
            config.log_http_redacted_headers or DEFAULT_REDACTED_HEADERS,
        )
        # Credentials reach a request through a token provider OR through
        # configured default headers. Both have to arm the origin lock.
        self._config_credential_headers = _credential_header_names(
            headers, self._credential_header_vocabulary
        )
        self._has_token_provider = token_provider is not None
        self._authenticated = self._has_token_provider or bool(self._config_credential_headers)
        auth = BearerTokenAuth(token_provider) if token_provider is not None else None
        self._client = RetryingClient(
            base_url="",
            headers=headers,
            timeout=config.timeout,
            follow_redirects=config.follow_redirects,
            auth=auth,
            max_retries=config.max_retries,
            retry_statuses=config.retry_statuses,
            retry_methods=config.retry_methods,
            retry_backoff_seconds=config.retry_backoff_seconds,
            # Forward the wall-clock deadline so custom endpoint
            # retries are bounded like every other client; otherwise a slow
            # upstream can retry unbounded past the configured cap.
            request_deadline_seconds=config.request_deadline_seconds,
            # Forward the optional declared-response-size cap.
            max_response_bytes=config.max_response_bytes,
            service_name="custom",
            http_logging_config=config.http_logging_config(),
            # The owning SVIClient's pool, not a 15th and 16th of its own.
            **_client_args(
                config,
                config.sync_httpx_args,
                ssl_context,
                None if connection_pool is None else connection_pool.sync_transport,
            ),
        )
        self._async_client = RetryingAsyncClient(
            base_url="",
            headers=headers,
            timeout=config.timeout,
            follow_redirects=config.follow_redirects,
            auth=auth,
            max_retries=config.max_retries,
            retry_statuses=config.retry_statuses,
            retry_methods=config.retry_methods,
            retry_backoff_seconds=config.retry_backoff_seconds,
            # Forward the wall-clock deadline (async path).
            request_deadline_seconds=config.request_deadline_seconds,
            max_response_bytes=config.max_response_bytes,
            service_name="custom",
            http_logging_config=config.http_logging_config(),
            **_client_args(
                config,
                config.async_httpx_args,
                ssl_context,
                None if connection_pool is None else connection_pool.async_transport,
            ),
        )

    def _resolve_url(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        allow_external_auth: bool = False,
        headers: Mapping[str, str] | None = None,
        cookies: Any = None,
    ) -> str | httpx2.URL:
        rendered_path = str(path)
        if urlsplit(rendered_path).scheme:
            # A relative path goes through normalize_base_url's scheme
            # allowlist and userinfo refusal; an absolute one used to go
            # through nothing at all.
            _validate_absolute_target(path)
            resolved: str | httpx2.URL = path
        else:
            root = normalize_base_url(base_url) if base_url is not None else self._config.base_url
            if not root:
                raise AuthConfigurationError(
                    "SVIConfig.base_url or custom request base_url must be set for relative paths"
                )
            resolved = f"{root.rstrip('/')}/{rendered_path.lstrip('/')}"
        self._validate_auth_target(
            resolved,
            allow_external_auth=allow_external_auth,
            headers=headers,
            cookies=cookies,
        )
        return resolved

    def _validate_auth_target(
        self,
        url: str | httpx2.URL,
        *,
        allow_external_auth: bool,
        headers: Mapping[str, str] | None = None,
        cookies: Any = None,
    ) -> None:
        carries_credentials = self._carries_credentials(headers=headers, cookies=cookies)
        # The origin lock judged the URL only, so a caller-set Host header
        # could route the authenticated request to another virtual host behind the
        # same address. A Host header must name the URL's own host and port, with
        # or without allow_external_auth: that opt-in names a URL, not a Host.
        host_header = httpx2.Headers(headers or {}).get("host")
        if host_header is not None:
            target_netloc = httpx2.URL(str(url)).netloc.decode("ascii").lower()
            if str(host_header).strip().lower() != target_netloc:
                raise AuthConfigurationError(
                    f"The Host header {host_header!r} does not name the request target "
                    f"{safe_url(url)}. Custom endpoint requests do not accept a Host "
                    "header for another host; nothing was sent."
                )
        if allow_external_auth:
            # allow_external_auth is an explicit opt-in to send the SDK
            # credential to another origin, but it must never do so silently in
            # cleartext. If the target is an off-loopback http:// URL the
            # credential travels unencrypted; surface a WARNING so the plaintext
            # exposure is visible. Do not downgrade or block: the opt-in is
            # honored, https/loopback are unaffected.
            scheme, host, _ = _origin(url)
            if carries_credentials and scheme == "http" and not _is_loopback_host(host):
                logger.warning(
                    # This used to say "bearer token" unconditionally. The
                    # credential may be a header or a cookie, and naming the wrong
                    # one sends the reader looking in the wrong place.
                    "Sending SDK credentials to off-loopback http:// target %s in "
                    "cleartext (allow_external_auth=True). Use https:// to protect "
                    "them.",
                    safe_url(url),
                )
            return
        trusted = self._config.base_url
        if not trusted:
            # No trusted origin is configured, so there is no origin to lock to.
            # Only a request that actually carries a credential is refused.
            if not carries_credentials:
                return
            raise AuthConfigurationError(
                "Authenticated custom endpoint requests require SVIConfig.base_url as "
                "the trusted origin. Pass allow_external_auth=True only when "
                "intentionally sending SDK authentication to another origin."
            )
        if _origin(url) == _origin(trusted):
            return
        # The lock used to apply only when the SDK recognized a credential
        # on the request, which made it fail open for every credential shape the
        # vocabulary did not name -- a bespoke secret header, a cookie jar set on
        # the underlying HTTPX client, a token in a query parameter. Gate on the
        # target instead. What the request carries now only picks the wording.
        if carries_credentials:
            raise AuthConfigurationError(
                "Authenticated custom endpoint requests are limited to the configured "
                "SVIConfig.base_url origin by default. Pass allow_external_auth=True "
                "only when intentionally sending SDK authentication to another origin."
            )
        raise AuthConfigurationError(
            "Custom endpoint requests are limited to the configured SVIConfig.base_url "
            f"origin by default; {safe_url(url)} is a different origin. Pass "
            "allow_external_auth=True to send this request there anyway."
        )

    def _carries_credentials(
        self,
        *,
        headers: Mapping[str, str] | None,
        cookies: Any,
    ) -> bool:
        """Report whether this request would carry a credential off-origin.

        It checks the token provider, the configured default headers, a
        per-request credential header, an explicit per-request cookie jar, and
        the cookie jar held by the underlying HTTPX clients, which a caller can
        populate through ``SVIConfig.sync_httpx_args``/
        ``async_httpx_args`` or by mutating the client after construction. It is
        read at request time for that reason, not cached at construction.

        Args:
            headers: Per-request headers, or ``None``.
            cookies: Per-request cookies accepted by HTTPX, or ``None``.

        Returns:
            ``True`` when a credential would travel with the request.
        """
        if self._authenticated or bool(cookies):
            return True
        if bool(self._client.cookies) or bool(self._async_client.cookies):
            return True
        return bool(_credential_header_names(headers, self._credential_header_vocabulary))

    @staticmethod
    def _request_kwargs(
        *,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        extra: Mapping[str, Any],
    ) -> dict[str, Any]:
        kwargs = dict(extra)
        if headers is not None:
            kwargs["headers"] = headers
        if params is not None:
            kwargs["params"] = params
        if json is not None:
            kwargs["json"] = json
        if data is not None:
            kwargs["data"] = data
        if files is not None:
            kwargs["files"] = files
        if content is not None:
            kwargs["content"] = content
        if cookies is not None:
            kwargs["cookies"] = cookies
        if follow_redirects is not None:
            kwargs["follow_redirects"] = follow_redirects
        if timeout is not None:
            kwargs["timeout"] = timeout
        if extensions is not None:
            kwargs["extensions"] = extensions
        return kwargs

    def request(
        self,
        method: str,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
        **kwargs: Any,
    ) -> httpx2.Response:
        """Send an authenticated custom endpoint request.

        Args:
            method: HTTP method, for example ``"GET"`` or ``"POST"``.
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            files: Multipart file payload, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.
            **kwargs: Other keyword arguments passed unchanged to
                ``httpx2.Client.request``.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        # A request to another origin carried the SDK's credentials. A transport
        # failure reached the caller as a bare httpx2 exception.
        url = self._resolve_url(
            path,
            base_url=base_url,
            allow_external_auth=allow_external_auth,
            headers=headers,
            cookies=cookies,
        )
        logger.debug("Sending custom endpoint request %s %s", method.upper(), safe_url(url))
        return self._client.request(
            method,
            url,
            **self._request_kwargs(
                headers=headers,
                params=params,
                json=json,
                data=data,
                files=files,
                content=content,
                cookies=cookies,
                follow_redirects=follow_redirects,
                timeout=timeout,
                extensions=extensions,
                extra=kwargs,
            ),
        )

    async def request_async(
        self,
        method: str,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
        **kwargs: Any,
    ) -> httpx2.Response:
        """Send an authenticated custom endpoint request asynchronously.

        Args:
            method: HTTP method, for example ``"GET"`` or ``"POST"``.
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            files: Multipart file payload, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.
            **kwargs: Other keyword arguments passed unchanged to
                ``httpx2.AsyncClient.request``.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        # See request.
        url = self._resolve_url(
            path,
            base_url=base_url,
            allow_external_auth=allow_external_auth,
            headers=headers,
            cookies=cookies,
        )
        logger.debug(
            "Sending async custom endpoint request %s %s",
            method.upper(),
            safe_url(url),
        )
        return await self._async_client.request(
            method,
            url,
            **self._request_kwargs(
                headers=headers,
                params=params,
                json=json,
                data=data,
                files=files,
                content=content,
                cookies=cookies,
                follow_redirects=follow_redirects,
                timeout=timeout,
                extensions=extensions,
                extra=kwargs,
            ),
        )

    def get(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated ``GET`` request and return the raw response.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return self.request(
            "GET",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    def post(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated ``POST`` request and return the raw response.

        Use ``json`` for JSON bodies, ``data`` for form or raw data, ``files``
        for multipart uploads, or ``content`` for explicit raw content.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            files: Multipart file payload, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return self.request(
            "POST",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            json=json,
            data=data,
            files=files,
            content=content,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    def put(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated ``PUT`` request and return the raw response.

        Use this for full-resource replacement endpoints that expect JSON, form
        data, multipart files, or raw content.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            files: Multipart file payload, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return self.request(
            "PUT",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            json=json,
            data=data,
            files=files,
            content=content,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    def patch(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated ``PATCH`` request and return the raw response.

        Use this for partial update endpoints that expect JSON, form data,
        multipart files, or raw content.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            files: Multipart file payload, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return self.request(
            "PATCH",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            json=json,
            data=data,
            files=files,
            content=content,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    def delete(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated ``DELETE`` request and return the raw response.

        ``json``, ``data``, and ``content`` are available for endpoints that
        accept a request body with ``DELETE``.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return self.request(
            "DELETE",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            json=json,
            data=data,
            content=content,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    async def get_async(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated async ``GET`` request and return the raw response.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return await self.request_async(
            "GET",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    async def post_async(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated async ``POST`` request and return the raw response.

        Use ``json`` for JSON bodies, ``data`` for form or raw data, ``files``
        for multipart uploads, or ``content`` for explicit raw content.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            files: Multipart file payload, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return await self.request_async(
            "POST",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            json=json,
            data=data,
            files=files,
            content=content,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    async def put_async(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated async ``PUT`` request and return the raw response.

        Use this for full-resource replacement endpoints that expect JSON, form
        data, multipart files, or raw content.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            files: Multipart file payload, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return await self.request_async(
            "PUT",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            json=json,
            data=data,
            files=files,
            content=content,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    async def patch_async(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated async ``PATCH`` request and return the raw response.

        Use this for partial update endpoints that expect JSON, form data,
        multipart files, or raw content.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            files: Multipart file payload, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return await self.request_async(
            "PATCH",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            json=json,
            data=data,
            files=files,
            content=content,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    async def delete_async(
        self,
        path: str | httpx2.URL,
        *,
        base_url: str | None = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        data: Any = None,
        content: Any = None,
        cookies: Any = None,
        follow_redirects: bool | None = None,
        timeout: float | httpx2.Timeout | None = None,
        extensions: Mapping[str, Any] | None = None,
        allow_external_auth: bool = False,
    ) -> httpx2.Response:
        """Send an authenticated async ``DELETE`` request and return the raw response.

        ``json``, ``data``, and ``content`` are available for endpoints that
        accept a request body with ``DELETE``.

        Args:
            path: Absolute URL, or a path relative to ``base_url`` or
                ``SVIConfig.base_url``. An absolute URL must use ``https`` or ``http``
                and carry no user-info.
            base_url: Root for a relative ``path``, used instead of
                ``SVIConfig.base_url``. It goes through the same normalization, so a
                bare host becomes HTTPS. Ignored when ``path`` is absolute.
            headers: Headers for this request, merged by HTTPX over the SDK
                defaults. A ``Host`` header must name the target URL's own host and
                port unless ``allow_external_auth`` is ``True``.
            params: Query parameters added to the URL.
            json: Request body, serialized as JSON by HTTPX.
            data: Form fields or raw body data, passed to HTTPX unchanged.
            content: Raw body as ``bytes``, text or a byte stream.
            cookies: Cookies for this request. A request that sets cookies is
                treated as carrying a credential by the origin checks.
            follow_redirects: Whether to follow redirects for this request.
                ``None`` keeps ``SVIConfig.follow_redirects``.
            timeout: Timeout for this request, in seconds or as an
                ``httpx2.Timeout``. ``None`` keeps ``SVIConfig.timeout``.
            extensions: HTTPX request extensions, passed through unchanged.
            allow_external_auth: When ``True``, permit a request to an origin
                other than the configured base URL, including one carrying SDK
                credentials. Defaults to ``False``, so every request stays locked to
                the base-URL origin.

        Returns:
            Raw ``httpx2.Response``. Callers own status handling and payload parsing.

        Raises:
            AuthConfigurationError: When the resolved URL targets an origin
                other than ``SVIConfig.base_url`` and ``allow_external_auth`` is
                ``False``, when a ``Host`` header names another host, or when a
                credential-carrying request has no configured base URL to lock to.
            InvalidBaseURLError: When an absolute ``path`` uses a scheme other than
                ``https``/``http`` or embeds user-info, or when ``base_url``
                fails normalization.
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted. Check
                ``outcome_unknown`` before resending a write.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            DeadlineExceededError: When ``request_deadline_seconds`` elapsed.
            ResponseTooLargeError: When the response declares a body above
                ``SVIConfig.max_response_bytes``.
        """
        return await self.request_async(
            "DELETE",
            path,
            base_url=base_url,
            headers=headers,
            params=params,
            json=json,
            data=data,
            content=content,
            cookies=cookies,
            follow_redirects=follow_redirects,
            timeout=timeout,
            extensions=extensions,
            allow_external_auth=allow_external_auth,
        )

    def close(self) -> None:
        """Close the underlying synchronous HTTP client and release resources.

        A connection pool shared with the owning ``SVIClient`` stays open; that
        client closes it.
        """
        self._client.close()

    async def close_async(self) -> None:
        """Close the underlying asynchronous HTTP client and release resources."""
        await self._async_client.aclose()

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Token providers and the HTTPX auth adapter for SAS Logon.

Provides the :class:`TokenProvider` protocol and concrete implementations for
each supported OAuth flow (:class:`StaticTokenProvider`,
:class:`ClientCredentialsTokenProvider`, :class:`UsernamePasswordTokenProvider`,
and :class:`AuthorizationCodeTokenProvider`), plus :class:`BearerTokenAuth`,
which attaches tokens to requests and performs single-shot re-auth on 401.
Secret-bearing fields are redacted in ``repr`` and dict snapshots so credentials
never leak through logs. Misconfiguration raises
:class:`sasvi.errors.AuthConfigurationError`.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import math
import secrets
import ssl
import threading
import time
import weakref
import webbrowser
from collections.abc import AsyncGenerator, Callable, Generator, Mapping, Sequence
from dataclasses import dataclass, field, is_dataclass
from dataclasses import fields as dataclass_fields
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol, cast
from urllib.parse import parse_qs, urlencode, urlparse

import httpx2

from ._logging import _SENSITIVE_BODY_KEYS, DEFAULT_REDACTED_HEADERS, safe_httpx_args, safe_url
from ._typing import JsonObject
from .errors import (
    AuthConfigurationError,
    AuthInputError,
    AuthServiceUnavailableError,
    NetworkError,
    TLSError,
)

logger = logging.getLogger(__name__)

#: Request extension the retrying client sets when the body can be sent only
#: once: an iterator, a generator, or a stream that cannot rewind.
ONE_SHOT_BODY_EXTENSION = "sasvi_one_shot_body"

_REDACTED_VALUE = "<redacted>"
# The SAS Logon client resends a token POST at most twice. The default
# retry methods leave POST out, and the token endpoint is the only thing this
# client calls.
_TOKEN_GRANT_MAX_RETRIES = 2
_TOKEN_GRANT_RETRY_METHODS = frozenset({"DELETE", "GET", "HEAD", "OPTIONS", "POST", "PUT"})
# This list used to be six names of its own, so a provider field named
# `api_key`, `jwt`, `secret`, `id_token` or `session_id` printed in cleartext
# through `repr()` and `to_dict()` while HTTP logging redacted the very same
# name. One vocabulary, used by both, or the two drift again.
_SENSITIVE_PROVIDER_FIELDS = frozenset(
    {
        "access_token",
        "authorization",
        "client_secret",
        "password",
        "refresh_token",
        "token",
    }
    | {key.replace("-", "_") for key in _SENSITIVE_BODY_KEYS}
    | _SENSITIVE_BODY_KEYS
    | {key.replace("-", "_") for key in DEFAULT_REDACTED_HEADERS}
    | DEFAULT_REDACTED_HEADERS
)

_HTTPX_ARGS_FIELDS = frozenset({"sync_httpx_args", "async_httpx_args"})


def _redact_provider_value(key: object, value: Any) -> Any:
    normalized_key = str(key).strip().lower()
    if normalized_key in _SENSITIVE_PROVIDER_FIELDS:
        return _REDACTED_VALUE
    # C14-6: to_dict() promises a JSON-serializable snapshot; a shared TLS
    # context is rendered as a marker, as the config snapshot renders its own.
    if isinstance(value, ssl.SSLContext):
        return "<SSLContext>"
    # Httpx kwargs hold credentials under names the key list cannot know
    # (a proxy URL's userinfo, cookie values), so they get the config redaction.
    if normalized_key in _HTTPX_ARGS_FIELDS and isinstance(value, Mapping):
        value = safe_httpx_args(value)
    if isinstance(value, Mapping):
        return {
            item_key: _redact_provider_value(item_key, item) for item_key, item in value.items()
        }
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [_redact_provider_value("", item) for item in value]
    return value


class TokenProvider(Protocol):
    """Provides access tokens for sync and async HTTP flows."""

    def get_token(self) -> str:
        """Return an access token for synchronous request flows."""
        ...

    async def get_token_async(self) -> str:
        """Return an access token for asynchronous request flows."""
        ...


def _provider_dict(provider: object) -> dict[str, Any]:
    if not is_dataclass(provider):
        raise TypeError("provider must be a dataclass instance")
    payload: dict[str, Any] = {}
    for dataclass_field in dataclass_fields(provider):
        name = dataclass_field.name
        if name.startswith("_"):
            continue
        value = getattr(provider, name)
        if callable(value):
            continue
        # Every field goes through the redactor. A separate Sequence
        # branch used to assign `list(value)` with no redaction at all, so a
        # list-valued field printed its contents raw however sensitive its name
        # was, and mappings nested inside it were never walked. Only `scopes`
        # reaches it today, which is why nothing leaks yet -- but the next
        # list-valued field would have inherited the hole. That branch also
        # turned a `bytes` field into a list of integers.
        payload[name] = _redact_provider_value(name, value)
    return payload


def _provider_repr(provider: object) -> str:
    """Build a redaction-aware ``repr()`` for a token-provider dataclass.

    Secret-bearing fields surface as ``<redacted>`` via :func:`_provider_dict`,
    so notebook autorepr, ``logger.debug("%r", provider)`` and a locals-capturing
    traceback never print the provider's own fields. During a token request the
    secrets in the SDK's frames are wrapped too, but HTTPX's frames below
    hold the encoded form body, which a locals-capturing reporter can still read.

    Known limit: a provider holds no ``SVIConfig``, so a bespoke secret header
    name an operator declared in ``SVIConfig.log_http_redacted_headers`` cannot
    reach this redactor the way it reaches HTTP logging and the custom-request
    origin lock. Redaction here covers the shared vocabulary in
    ``_SENSITIVE_PROVIDER_FIELDS``; a provider configured with a header name
    outside it still prints that value. Keep such a credential out of
    ``headers=`` on a provider, or extend the shared vocabulary.
    """
    payload = _provider_dict(provider)
    rendered = ", ".join(f"{key}={value!r}" for key, value in payload.items())
    return f"{type(provider).__name__}({rendered})"


@dataclass(frozen=True, slots=True)
class TokenState:
    """What an OAuth provider holds right now, without the token values.

    Attributes:
        expires_at: Absolute UTC time at which the provider stops using its
            access token, or ``None`` when it holds no token. The provider's
            ``expiry_skew_seconds`` is already subtracted.
        has_refresh_token: Whether the provider holds a refresh token.
    """

    expires_at: datetime | None
    has_refresh_token: bool


def _token_state(
    cached_token: str | None, expires_at: float, refresh_token: str | None
) -> TokenState:
    # `_expires_at` is a monotonic clock value. `sasvi auth login` read it
    # with getattr and a 3570 s fallback, so a rename here would have written a
    # wrong expiry to the login cache instead of failing.
    if cached_token is None:
        return TokenState(expires_at=None, has_refresh_token=refresh_token is not None)
    remaining = expires_at - time.monotonic()
    return TokenState(
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=remaining),
        has_refresh_token=refresh_token is not None,
    )


@dataclass(slots=True)
class StaticTokenProvider:
    """Token provider that always returns the same bearer token.

    Args:
        token: Pre-acquired SAS access token.
    """

    token: str = field(repr=False)

    def get_token(self) -> str:
        """Return the configured access token for synchronous callers."""
        return self.token

    async def get_token_async(self) -> str:
        """Return the configured access token for asynchronous callers."""
        return self.token

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the static token provider."""
        return _provider_dict(self)

    def __repr__(self) -> str:  # pragma: no cover - thin redaction wrapper
        """Return a redacted repr that never exposes secret fields."""
        return _provider_repr(self)


class BearerTokenAuth(httpx2.Auth):
    """HTTPX auth adapter backed by a token provider.

    Args:
        token_provider: Token provider used to resolve access tokens for each
            request flow.
        auth_header_name: Header name used to carry the token.
        prefix: Token prefix, typically ``"Bearer"``.
    """

    def __init__(
        self,
        token_provider: TokenProvider,
        *,
        auth_header_name: str = "Authorization",
        prefix: str = "Bearer",
    ) -> None:
        """Initialize the auth adapter with a provider and header settings.

        Args:
            token_provider: Token provider used to resolve access tokens.
            auth_header_name: Header name used to carry the token.
            prefix: Token prefix, typically ``"Bearer"``.
        """
        self._token_provider = token_provider
        self._auth_header_name = auth_header_name
        self._prefix = prefix

    # Single-shot re-auth on 401 is implemented directly inside
    # sync_auth_flow / async_auth_flow below. We deliberately do NOT set
    # requires_response_body — httpx2 only consults that flag in the base
    # Auth.auth_flow wrapper, which this class overrides, so a previous
    # assignment here was inert and its comment claimed buffering behavior
    # that never existed.

    def _attach(self, request: httpx2.Request, token: str) -> None:
        request.headers[self._auth_header_name] = (
            f"{self._prefix} {token}" if self._prefix else token
        )

    @staticmethod
    def _local_failure(exc: OSError) -> NetworkError | TLSError:
        """Type a builtin failure raised by the token provider.

        A provider backed by a keyring, a file or a socket can raise a
        builtin ``TimeoutError`` or ``OSError``. It escaped the sync client
        untyped, and the async client reported it as an exhausted request
        deadline with ``outcome_unknown=True``, for a request that was never
        sent. A ``NetworkError`` here takes the retry loop's existing
        nested-token path, which marks the request as never sent.

        Args:
            exc: The failure the provider raised.

        Returns:
            The typed failure to raise in its place.
        """
        detail = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
        if isinstance(exc, ssl.SSLError):
            # ssl.SSLError is an OSError. It stays a TLS failure, never retried.
            return TLSError(f"TLS failure while the token provider fetched a token. {detail}")
        return NetworkError(
            f"The token provider failed before the request was sent. {detail}",
            outcome_unknown=False,
        )

    def _token(self) -> str:
        try:
            return self._token_provider.get_token()
        except OSError as exc:  # TimeoutError is an OSError
            raise self._local_failure(exc) from exc

    async def _token_async(self) -> str:
        try:
            return await self._token_provider.get_token_async()
        except OSError as exc:  # TimeoutError is an OSError
            raise self._local_failure(exc) from exc

    def _discard(self, rejected: str) -> bool:
        """Drop the provider's cached token after the server rejected ``rejected``.

        ``invalidate()`` is unconditional. When several requests shared a
        stale token, the first 401 refreshed it and a later 401 for the same old
        token threw the fresh one away, which cost another token request. A
        provider with ``invalidate_rejected`` keeps a token it fetched since.

        Args:
            rejected: The token the 401 response answered.

        Returns:
            ``False`` when the provider cannot refresh, so a retry is pointless.
        """
        conditional = getattr(self._token_provider, "invalidate_rejected", None)
        if conditional is not None:
            conditional(rejected)
            return True
        invalidate = getattr(self._token_provider, "invalidate", None)
        if invalidate is None:
            return False
        invalidate()
        return True

    def sync_auth_flow(
        self, request: httpx2.Request
    ) -> Generator[httpx2.Request, httpx2.Response, None]:
        """Attach the current bearer token to a synchronous HTTPX request.

        On a 401 response the token provider is invalidated and the request is
        retried once with a fresh token. Without that, a long-lived session
        could not recover from a stale cached token until it expired.

        Note: the retry re-yields the same request object. A body that can be
        sent only once (an iterator, a generator or a stream that cannot
        rewind) is not resent: the 401 goes back to the caller and a WARNING
        is logged. Pass ``bytes``, a path or a seekable file when a mid-upload
        token expiry must be survivable.

        Args:
            request: Outgoing HTTPX request to mutate in-place.

        Yields:
            The authenticated request (twice on retry).
        """
        # A stale cached token failed every request until it expired. The retry cannot
        # replay a streaming body.
        token = self._token()
        self._attach(request, token)
        response = yield request
        if response.status_code != 401 or not self._discard(token):
            return
        if _one_shot(request):
            return
        self._attach(request, self._token())
        yield request

    async def async_auth_flow(
        self, request: httpx2.Request
    ) -> AsyncGenerator[httpx2.Request, httpx2.Response]:
        """Attach the current bearer token to an asynchronous HTTPX request.

        On a 401 response the token provider is invalidated and the request is
        retried once with a fresh token. The same non-replayable-body caveat as
        :meth:`sync_auth_flow` applies.

        Args:
            request: Outgoing HTTPX request to mutate in-place.

        Yields:
            The authenticated request (twice on retry).
        """
        # See sync_auth_flow.
        token = await self._token_async()
        self._attach(request, token)
        response = yield request
        if response.status_code != 401 or not self._discard(token):
            return
        if _one_shot(request):
            return
        self._attach(request, await self._token_async())
        yield request


def _one_shot(request: httpx2.Request) -> bool:
    """Return whether a 401 must go back to the caller because the body is spent.

    Args:
        request: The request the server rejected.

    Returns:
        ``True`` when the retrying client marked the body as sendable once.
    """
    # Re-yielding the request sent an empty body for an iterator, or
    # raised a raw httpx2.StreamConsumed for a generator. A replacing PUT could
    # then succeed with nothing in it.
    if not request.extensions.get(ONE_SHOT_BODY_EXTENSION):
        return False
    logger.warning(
        "%s %s answered 401 and its body cannot be sent again; returning the 401 "
        "instead of retrying with a fresh token. Pass bytes, a path or a seekable "
        "file to survive a token refresh.",
        request.method,
        safe_url(request.url),
    )
    return True


def _saslogon_service_url(
    *,
    base_url: str | None,
    authorize_url: str | None = None,
    token_url: str | None = None,
) -> str:
    # This root serves the token client, so an explicit token_url wins.
    # authorize_url came first, and a token exchange went to the authorize host.
    for candidate in (token_url, authorize_url):
        if not candidate:
            continue
        parsed = urlparse(candidate)
        if not parsed.scheme or not parsed.netloc:
            continue
        path = parsed.path
        marker = path.find("/oauth/")
        if marker >= 0:
            return f"{parsed.scheme}://{parsed.netloc}{path[:marker] or '/SASLogon'}".rstrip("/")
        return f"{parsed.scheme}://{parsed.netloc}{path.rsplit('/', 1)[0]}".rstrip("/")
    if base_url is None:
        raise AuthInputError("base_url or explicit SASLogon URLs must be configured")
    return f"{base_url.rstrip('/')}/SASLogon"


class _RedactedStr(str):
    """A secret string whose ``repr()`` hides the value.

    A token request kept the password, the ``Basic`` header, the
    authorization code and the PKCE verifier in plain locals and in the
    generated grant bodies, whose attrs ``repr`` prints every field. Error
    reporters that capture frame locals (Sentry by default,
    ``rich.traceback(show_locals=True)``,
    ``TracebackException(capture_locals=True)``) then shipped them. A dict, an
    attrs body or a locals formatter renders values through ``repr()``, so
    wrapping each secret where it enters the request keeps it out of those
    renderings while HTTPX still sends the real value. HTTPX's own frames
    further down hold the encoded form body; that part cannot be removed here.
    """

    __slots__ = ()

    def __repr__(self) -> str:
        return "'<redacted>'"


def _basic_authorization_header(client_id: str, client_secret: str | None) -> str:
    payload = f"{client_id}:{client_secret or ''}".encode()
    return _RedactedStr(f"Basic {base64.b64encode(payload).decode('ascii')}")


#: The longest token lifetime accepted, one year. A larger value is clamped.
_MAX_EXPIRES_IN_SECONDS = 366 * 24 * 3600


def _expires_in_seconds(payload: Mapping[str, Any]) -> int:
    """Read ``expires_in`` from a token response, refusing a value that is not a lifetime.

    Args:
        payload: The decoded token response.

    Returns:
        Whole seconds, at most one year. ``3600`` when the key is absent.

    Raises:
        AuthConfigurationError: When the value is not a non-negative finite number
            or a string of ASCII digits. The value is not echoed.
    """
    # int(payload["expires_in"]) raised a bare ValueError/TypeError/
    # OverflowError carrying the value, after the refresh token was already
    # stored, and the get_token fallback (which catches AuthConfigurationError)
    # never ran.
    value = payload.get("expires_in", 3600)
    number: float | None = None
    # str.isdigit() is true for a superscript or other Unicode digit
    # ("²") that int() rejects, so a malformed response escaped as a bare
    # ValueError past the get_token fallbacks. Accept ASCII digits only.
    stripped = value.strip() if isinstance(value, str) else ""
    if stripped.isascii() and stripped.isdigit():
        number = int(stripped)
    elif isinstance(value, int | float) and not isinstance(value, bool):
        number = value
    if number is None or not math.isfinite(number) or number < 0:
        raise AuthConfigurationError(
            "Token response carried an invalid expires_in",
            remediation="The SAS Logon response is malformed; check any proxy in front of it.",
        )
    return min(int(number), _MAX_EXPIRES_IN_SECONDS)


def _token_cache_seconds(provider: Any, expires_in: int) -> int:
    """Return how long a token stays cached, given its reported lifetime.

    Args:
        provider: The token provider storing the token.
        expires_in: The lifetime SAS Logon reported, in seconds.

    Returns:
        ``expires_in`` minus the provider's ``expiry_skew_seconds``, or the whole
        lifetime when the skew would leave nothing.
    """
    # ``max(expires_in - skew, 0)`` cached a token whose lifetime was at
    # or below the skew for zero seconds, so every request sent a token POST
    # and every thread serialised on the provider's lock.
    skew = int(provider.expiry_skew_seconds)
    if expires_in > skew:
        return expires_in - skew
    if not provider._short_lifetime_warned:
        logger.warning(
            "SAS Logon reported a token lifetime of %ss, at or below "
            "expiry_skew_seconds=%s; the token is kept for its whole lifetime and "
            "refreshed when it expires.",
            expires_in,
            skew,
        )
        provider._short_lifetime_warned = True
    return expires_in


def _store_token_from_generated_response(
    store: Callable[[Mapping[str, Any]], str],
    response: Any,
) -> str:
    if response is None:
        raise AuthInputError("Token response was empty")
    if hasattr(response, "to_dict"):
        payload = response.to_dict()
    elif isinstance(response, Mapping):
        payload = dict(response)
    else:
        raise AuthInputError("Unexpected token response type")
    return store(payload)


def _build_saslogon_client(
    *,
    base_url: str | None,
    authorize_url: str | None,
    token_url: str | None,
    timeout: float,
    verify_ssl: bool | str | ssl.SSLContext,
    headers: Mapping[str, str],
    sync_httpx_args: Mapping[str, Any],
    async_httpx_args: Mapping[str, Any],
    ssl_context: ssl.SSLContext | None = None,
) -> Any:
    from ._generated.saslogon.client import Client as SASLogonClient
    from ._runtime import build_generated_client
    from .config import SVIConfig

    service_url = _saslogon_service_url(
        base_url=base_url,
        authorize_url=authorize_url,
        token_url=token_url,
    )
    generated_client = build_generated_client(
        cast(Any, SASLogonClient),
        config=SVIConfig(
            base_url=service_url,
            service_urls={"saslogon": service_url},
            timeout=timeout,
            verify_ssl=verify_ssl,
            default_headers=headers,
            sync_httpx_args=sync_httpx_args,
            async_httpx_args=async_httpx_args,
            raise_on_unexpected_status=True,
            # The token POST was never resent, so one 503 from SAS Logon
            # during a rolling restart failed every request that needed a token.
            # The client-credentials and password grants are repeatable, so
            # they get two bounded retries through the shared loop (jitter,
            # Retry-After, the caller's deadline). The single-use grants run
            # inside no_retry() at their call sites.
            max_retries=_TOKEN_GRANT_MAX_RETRIES,
            retry_methods=_TOKEN_GRANT_RETRY_METHODS,
        ),
        service_name="saslogon",
        default_path="/SASLogon",
        token_provider=None,
        # None makes build_generated_client resolve one context for this
        # sync and async pair. An SVIClient with the same verify_ssl hands over
        # its own, so the provider adds no context at all.
        ssl_context=ssl_context,
    )
    return generated_client


def _close_saslogon_client(generated_client: Any | None) -> None:
    if generated_client is not None:
        generated_client.get_httpx_client().close()


async def _close_saslogon_client_async(generated_client: Any | None) -> None:
    if generated_client is not None:
        generated_client.get_httpx_client().close()
        await generated_client.get_async_httpx_client().aclose()


@dataclass(slots=True)
class _RefreshTokenBody:
    refresh_token: str = field(repr=False)
    client_id: str | None = None
    scope: str | None = None

    def to_dict(self) -> dict[str, str]:
        payload = {
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token,
        }
        if self.client_id:
            payload["client_id"] = self.client_id
        if self.scope:
            payload["scope"] = self.scope
        return payload


def _decode_token_response(response: Any) -> Any:
    """Decode a 2xx SAS Logon token response body as JSON.

    A successful status with a non-JSON body (e.g. an HTML login page returned
    by a misconfigured endpoint or a proxy) is a configuration problem, not a
    parse error the caller should have to handle. It is surfaced as a typed
    :class:`sasvi.errors.AuthConfigurationError` redacted to the content type and
    status only. The body may echo submitted grant material or a freshly minted
    token, so it is never included in the message.

    Args:
        response: The HTTPX response for a 2xx token request.

    Returns:
        The decoded JSON payload.

    Raises:
        AuthConfigurationError: When the response body is not valid JSON.
    """
    try:
        return response.json()
    except ValueError:
        # Never surface the body or any token material, and
        # keep this token path free of exc_info so locals-capturing handlers
        # cannot serialize the response body.
        content_type = response.headers.get("Content-Type", "unknown")
        raise AuthConfigurationError(
            "SAS Logon token endpoint returned a non-JSON 2xx response",
            status_code=response.status_code,
            remediation=(
                "Confirm the configured token endpoint points at SAS Logon and is not "
                "an HTML login page, proxy, or redirect (received Content-Type "
                f"'{content_type}')."
            ),
        ) from None


def _token_request_error(response: Any) -> AuthConfigurationError:
    """Build the typed error for a non-2xx SAS Logon token response.

    Args:
        response: The HTTPX response for the failed token request.

    Returns:
        :class:`sasvi.errors.AuthServiceUnavailableError` for 408, 429 and 5xx,
        otherwise :class:`sasvi.errors.AuthConfigurationError`.
    """
    # The SAS Logon error body can echo the submitted grant
    # (client_secret / password / refresh_token) or a freshly minted token.
    # Raise a typed error redacted to the status only, never the body or any
    # token material, and keep this token path free of exc_info.
    status_code = response.status_code
    if status_code in (408, 429) or status_code >= 500:
        from ._runtime import _retry_after_seconds

        # A SAS Logon outage (a Viya rolling restart answers 502/503)
        # reached the caller as a configuration error telling them to check
        # their credentials, and code keyed on TransientError never fired.
        return AuthServiceUnavailableError(
            f"SAS Logon token endpoint is unavailable (HTTP {status_code})",
            status_code=status_code,
            retry_after=_retry_after_seconds(response),
            remediation=(
                "SAS Logon answered with a transient status. The credentials were not "
                "rejected. Retry after the service recovers."
            ),
        )
    return AuthConfigurationError(
        "SAS Logon token request failed",
        status_code=status_code,
        remediation="Verify the client credentials, grant configuration, and token endpoint URL.",
    )


def _post_token_request(
    *,
    client: Any,
    body: Any,
    authorization: str,
) -> dict[str, Any]:
    response = client.get_httpx_client().post(
        "/oauth/token",
        data=body.to_dict(),
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": authorization,
        },
    )
    if response.is_error:
        raise _token_request_error(response)
    payload = _decode_token_response(response)
    if not isinstance(payload, dict):
        raise AuthConfigurationError(
            "SAS Logon returned an unexpected token response payload",
            remediation="Confirm the configured token endpoint points at SAS Logon.",
        )
    return payload


async def _post_token_request_async(
    *,
    client: Any,
    body: Any,
    authorization: str,
) -> dict[str, Any]:
    response = await client.get_async_httpx_client().post(
        "/oauth/token",
        data=body.to_dict(),
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": authorization,
        },
    )
    if response.is_error:
        raise _token_request_error(response)
    payload = _decode_token_response(response)
    if not isinstance(payload, dict):
        raise AuthConfigurationError(
            "SAS Logon returned an unexpected token response payload",
            remediation="Confirm the configured token endpoint points at SAS Logon.",
        )
    return payload


@dataclass(slots=True)
class ClientCredentialsTokenProvider:
    """SAS Logon client-credentials token provider with in-memory refresh.

    A refresh is serialised among sync callers and among async callers on one
    event loop, but the two planes do not share a lock: a thread and a task
    refreshing at the same instant each send a token request, and the later
    response wins. No stale token is served.

    Args:
        client_id: OAuth client identifier.
        client_secret: OAuth client secret.
        base_url: Viya base URL used to derive the SAS Logon token endpoint.
        token_url: SAS Logon root hint. The part before its ``/oauth/`` segment
            (or before its last path segment) is the root, and the token request
            always goes to ``<root>/oauth/token``; a different last segment is not
            honoured.
        scopes: Optional OAuth scopes.
        timeout: HTTP timeout in seconds for token calls.
        verify_ssl: TLS verification setting forwarded to HTTPX.
        headers: Extra headers sent with token requests.
        expiry_skew_seconds: Seconds to subtract from reported expiry before refreshing.
        sync_httpx_args: Extra keyword arguments for sync HTTPX clients.
        async_httpx_args: Extra keyword arguments for async HTTPX clients.
    """

    client_id: str
    client_secret: str = field(repr=False)
    base_url: str | None = None
    token_url: str | None = None
    scopes: Sequence[str] = ()
    timeout: float = 10.0
    verify_ssl: bool | str | ssl.SSLContext = True
    headers: Mapping[str, str] = field(default_factory=dict)
    expiry_skew_seconds: int = 30
    sync_httpx_args: Mapping[str, Any] = field(default_factory=dict)
    async_httpx_args: Mapping[str, Any] = field(default_factory=dict)
    _cached_token: str | None = field(default=None, init=False, repr=False)
    _expires_at: float = field(default=0.0, init=False, repr=False)
    # The short-lifetime WARNING is logged once per provider.
    _short_lifetime_warned: bool = field(default=False, init=False, repr=False, compare=False)
    _sync_lock: threading.Lock = field(
        default_factory=threading.Lock,
        init=False,
        repr=False,
    )
    # Keyed weakly by the event loop itself — entries die with their
    # loop, so the map cannot grow without bound and id() reuse can no longer
    # hand a new loop a lock bound to a dead one.
    _async_locks: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = field(
        default_factory=weakref.WeakKeyDictionary,
        init=False,
        repr=False,
    )
    _saslogon_client: Any | None = field(default=None, init=False, repr=False)
    # Set by an SVIClient whose verify_ssl matches, so the SAS Logon pair
    # reuses the client's TLS context instead of building its own.
    _ssl_context: ssl.SSLContext | None = field(default=None, init=False, repr=False, compare=False)

    def _is_current(self) -> bool:
        return self._cached_token is not None and time.monotonic() < self._expires_at

    def token_state(self) -> TokenState:
        """Report the held token's absolute expiry and whether a refresh token is held.

        Makes no request and returns no token value.

        Returns:
            The current :class:`TokenState`.
        """
        return _token_state(self._cached_token, self._expires_at, None)

    def invalidate(self) -> None:
        """Discard any cached token so the next call forces a refresh."""
        self._cached_token = None
        self._expires_at = 0.0

    def invalidate_rejected(self, token: str) -> None:
        """Discard the cached token only if it is the one the server rejected.

        A 401 that answered an older token leaves a newer cached token in
        place. The comparison takes no lock. A refresh that lands between the
        comparison and the discard costs one extra token request.

        Args:
            token: The access token a 401 response answered.
        """
        # A 401 for an old token discarded a token another caller had just fetched.
        if self._cached_token == token:
            self.invalidate()

    def __repr__(self) -> str:  # pragma: no cover - thin redaction wrapper
        """Return a redacted repr that never exposes secret fields."""
        return _provider_repr(self)

    def _token_request_data(self) -> dict[str, str]:
        payload = {"grant_type": "client_credentials"}
        if self.scopes:
            payload["scope"] = " ".join(self.scopes)
        return payload

    def _client(self) -> Any:
        if self._saslogon_client is None:
            self._saslogon_client = _build_saslogon_client(
                base_url=self.base_url,
                authorize_url=None,
                token_url=self.token_url,
                timeout=self.timeout,
                verify_ssl=self.verify_ssl,
                headers={"Accept": "application/json", **self.headers},
                sync_httpx_args=self.sync_httpx_args,
                async_httpx_args=self.async_httpx_args,
                ssl_context=self._ssl_context,
            )
        return self._saslogon_client

    def close(self) -> None:
        """Close the synchronous SAS Logon HTTP client this provider built.

        Closing is idempotent and does nothing before the first token request.
        An ``SVIClient`` closes a provider it built from the environment or
        copied while binding it. A provider you construct and pass in unchanged
        stays yours to close.
        """
        # The SAS Logon HTTP clients a provider built were never closed.
        _close_saslogon_client(self._saslogon_client)

    async def close_async(self) -> None:
        """Close the sync and async SAS Logon HTTP clients this provider built.

        Closing is idempotent and does nothing before the first token request.
        """
        # The SAS Logon HTTP clients a provider built were never closed.
        await _close_saslogon_client_async(self._saslogon_client)

    def _store_token(self, payload: Mapping[str, Any]) -> str:
        token = payload.get("access_token")
        if not isinstance(token, str) or not token:
            raise AuthConfigurationError(
                "Token response did not include an access_token",
                remediation=(
                    "Confirm the SAS Logon client is authorized for this grant "
                    "type and that the token endpoint returns an access_token."
                ),
            )
        expires_in = _expires_in_seconds(payload)
        self._cached_token = token
        self._expires_at = time.monotonic() + _token_cache_seconds(self, expires_in)
        return token

    def get_token(self) -> str:
        """Return a cached access token or fetch a fresh one synchronously.

        Raises:
            AuthConfigurationError: When the token endpoint rejects the client
                credentials or returns a non-2xx response.
            AuthServiceUnavailableError: When the token endpoint still answers
                408, 429 or 5xx after two retries.
        """
        if self._is_current():
            return self._cached_token or ""
        with self._sync_lock:
            if self._is_current():
                return self._cached_token or ""

            from ._generated.saslogon.models.grant_client_credentials_body import (
                GrantClientCredentialsBody,
            )

            logger.debug("Client credentials token refresh started")
            try:
                payload = _post_token_request(
                    client=self._client(),
                    body=GrantClientCredentialsBody.from_dict(self._token_request_data()),
                    authorization=_basic_authorization_header(self.client_id, self.client_secret),
                )
                token = self._store_token(payload)
                logger.debug("Client credentials token refresh succeeded")
                return token
            except Exception:
                # Avoid exc_info=True so locals-capturing handlers (Sentry, structlog,
                # rich) do not serialize provider repr / grant body via captured locals.
                logger.debug("Client credentials token refresh failed")
                raise

    async def get_token_async(self) -> str:
        """Return a cached access token or fetch a fresh one asynchronously.

        Raises:
            AuthConfigurationError: When the token endpoint rejects the client
                credentials or returns a non-2xx response.
            AuthServiceUnavailableError: When the token endpoint still answers
                408, 429 or 5xx after two retries.
        """
        if self._is_current():
            return self._cached_token or ""

        async_lock = self._async_locks.setdefault(asyncio.get_running_loop(), asyncio.Lock())

        async with async_lock:
            if self._is_current():
                return self._cached_token or ""

            from ._generated.saslogon.models.grant_client_credentials_body import (
                GrantClientCredentialsBody,
            )

            logger.debug("Async client credentials token refresh started")
            try:
                payload = await _post_token_request_async(
                    client=self._client(),
                    body=GrantClientCredentialsBody.from_dict(self._token_request_data()),
                    authorization=_basic_authorization_header(self.client_id, self.client_secret),
                )
                token = self._store_token(payload)
                logger.debug("Async client credentials token refresh succeeded")
                return token
            except Exception:
                # Avoid exc_info=True (Sentry/structlog/rich locals capture).
                logger.debug("Async client credentials token refresh failed")
                raise

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the client-credentials provider."""
        return _provider_dict(self)


@dataclass(slots=True)
class UsernamePasswordTokenProvider:
    """SAS Logon password-grant token provider.

    The async twin runs the sync flow in a worker thread under the loop's own
    lock; a thread and a task refreshing at the same instant each send a token
    request, and the later response wins.

    This flow is convenient for controlled smoke tests, but SAS does not recommend
    the password grant outside dev/test contexts.

    Args:
        username: SAS username.
        password: SAS password.
        client_id: OAuth client identifier.
        client_secret: Optional OAuth client secret.
        base_url: Viya base URL used to derive the SAS Logon token endpoint.
        token_url: SAS Logon root hint. The part before its ``/oauth/`` segment
            (or before its last path segment) is the root, and the token request
            always goes to ``<root>/oauth/token``; a different last segment is not
            honoured.
        scopes: Optional OAuth scopes.
        timeout: HTTP timeout in seconds for token calls.
        verify_ssl: TLS verification setting forwarded to HTTPX.
        headers: Extra headers sent with token requests.
        expiry_skew_seconds: Seconds to subtract from reported expiry before refreshing.
        sync_httpx_args: Extra keyword arguments for sync HTTPX clients.
        async_httpx_args: Extra keyword arguments for async HTTPX clients.
    """

    username: str
    password: str = field(repr=False)
    client_id: str = "sas.cli"
    client_secret: str | None = field(default=None, repr=False)
    base_url: str | None = None
    token_url: str | None = None
    scopes: Sequence[str] = ()
    timeout: float = 10.0
    verify_ssl: bool | str | ssl.SSLContext = True
    headers: Mapping[str, str] = field(default_factory=dict)
    expiry_skew_seconds: int = 30
    sync_httpx_args: Mapping[str, Any] = field(default_factory=dict)
    async_httpx_args: Mapping[str, Any] = field(default_factory=dict)
    _cached_token: str | None = field(default=None, init=False, repr=False)
    _refresh_token: str | None = field(default=None, init=False, repr=False)
    _expires_at: float = field(default=0.0, init=False, repr=False)
    # The short-lifetime WARNING is logged once per provider.
    _short_lifetime_warned: bool = field(default=False, init=False, repr=False, compare=False)
    _sync_lock: threading.Lock = field(
        default_factory=threading.Lock,
        init=False,
        repr=False,
    )
    # Keyed weakly by the event loop itself — entries die with their
    # loop, so the map cannot grow without bound and id() reuse can no longer
    # hand a new loop a lock bound to a dead one.
    _async_locks: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = field(
        default_factory=weakref.WeakKeyDictionary,
        init=False,
        repr=False,
    )
    _saslogon_client: Any | None = field(default=None, init=False, repr=False)
    # Set by an SVIClient whose verify_ssl matches, so the SAS Logon pair
    # reuses the client's TLS context instead of building its own.
    _ssl_context: ssl.SSLContext | None = field(default=None, init=False, repr=False, compare=False)

    def _is_current(self) -> bool:
        return self._cached_token is not None and time.monotonic() < self._expires_at

    def token_state(self) -> TokenState:
        """Report the held token's absolute expiry and whether a refresh token is held.

        Makes no request and returns no token value.

        Returns:
            The current :class:`TokenState`.
        """
        return _token_state(self._cached_token, self._expires_at, self._refresh_token)

    def invalidate(self) -> None:
        """Discard cached access and refresh tokens."""
        self._cached_token = None
        self._refresh_token = None
        self._expires_at = 0.0

    def invalidate_rejected(self, token: str) -> None:
        """Discard the cached access token only if it is the one the server rejected.

        A 401 that answered an older token leaves a newer cached token in
        place. The comparison takes no lock. A refresh that lands between the
        comparison and the discard costs one extra token request. The refresh
        token is kept, so the next request tries the refresh grant before a
        full login.

        Args:
            token: The access token a 401 response answered.
        """
        # A 401 for an old token discarded a token another caller had just fetched.
        # It also discarded the refresh token, so a resource 401 sent the password
        # grant again, or prompted an authorization-code user, when a refresh would do.
        if self._cached_token == token:
            self._cached_token = None
            self._expires_at = 0.0

    def __repr__(self) -> str:  # pragma: no cover - thin redaction wrapper
        """Return a redacted repr that never exposes secret fields."""
        return _provider_repr(self)

    def _client(self) -> Any:
        if self._saslogon_client is None:
            self._saslogon_client = _build_saslogon_client(
                base_url=self.base_url,
                authorize_url=None,
                token_url=self.token_url,
                timeout=self.timeout,
                verify_ssl=self.verify_ssl,
                headers={"Accept": "application/json", **self.headers},
                sync_httpx_args=self.sync_httpx_args,
                async_httpx_args=self.async_httpx_args,
                ssl_context=self._ssl_context,
            )
        return self._saslogon_client

    def close(self) -> None:
        """Close the synchronous SAS Logon HTTP client this provider built.

        Closing is idempotent and does nothing before the first token request.
        An ``SVIClient`` closes a provider it built from the environment or
        copied while binding it. A provider you construct and pass in unchanged
        stays yours to close.
        """
        # The SAS Logon HTTP clients a provider built were never closed.
        _close_saslogon_client(self._saslogon_client)

    async def close_async(self) -> None:
        """Close the sync and async SAS Logon HTTP clients this provider built.

        Closing is idempotent and does nothing before the first token request.
        """
        # The SAS Logon HTTP clients a provider built were never closed.
        await _close_saslogon_client_async(self._saslogon_client)

    def _store_token(self, payload: Mapping[str, Any]) -> str:
        token = payload.get("access_token")
        if not isinstance(token, str) or not token:
            raise AuthConfigurationError(
                "Token response did not include an access_token",
                remediation=(
                    "Confirm the SAS Logon client is authorized for this grant "
                    "type and that the token endpoint returns an access_token."
                ),
            )
        expires_in = _expires_in_seconds(payload)
        refresh_token = payload.get("refresh_token")
        if isinstance(refresh_token, str) and refresh_token:
            self._refresh_token = refresh_token
        self._cached_token = token
        self._expires_at = time.monotonic() + _token_cache_seconds(self, expires_in)
        return token

    def _grant_request_data(self) -> dict[str, str]:
        payload = {
            "grant_type": "password",
            "username": self.username,
            "password": _RedactedStr(self.password),
        }
        if self.scopes:
            payload["scope"] = " ".join(self.scopes)
        return payload

    def _refresh_request_data(self) -> dict[str, str]:
        if not self._refresh_token:
            raise AuthInputError("No refresh token is available")
        payload = {
            "grant_type": "refresh_token",
            "refresh_token": _RedactedStr(self._refresh_token),
        }
        if self.scopes:
            payload["scope"] = " ".join(self.scopes)
        return payload

    def _request_token(self, data: Mapping[str, str]) -> str:
        if data.get("grant_type") == "password":
            from ._generated.saslogon.models.grant_password_body import GrantPasswordBody

            logger.debug("Password grant token refresh started")
            try:
                payload = _post_token_request(
                    client=self._client(),
                    body=GrantPasswordBody.from_dict(dict(data)),
                    authorization=_basic_authorization_header(self.client_id, self.client_secret),
                )
                token = self._store_token(payload)
                logger.debug("Password grant token refresh succeeded")
                return token
            except Exception:
                # Avoid exc_info=True (Sentry/structlog/rich locals capture).
                logger.debug("Password grant token refresh failed")
                raise

        from ._runtime import no_retry

        logger.debug("Refresh-token grant token refresh started")
        try:
            # SAS Logon can rotate a refresh token when it is used. After
            # a lost response or a 5xx the old one may be spent, so this grant
            # is sent once.
            with no_retry():
                payload = _post_token_request(
                    client=self._client(),
                    body=_RefreshTokenBody(
                        refresh_token=cast(str, data["refresh_token"]),
                        client_id=None if self.client_secret else self.client_id,
                        scope=" ".join(self.scopes) if self.scopes else None,
                    ),
                    authorization=_basic_authorization_header(self.client_id, self.client_secret),
                )
            token = self._store_token(payload)
            logger.debug("Refresh-token grant token refresh succeeded")
            return token
        except Exception:
            # Avoid exc_info=True (Sentry/structlog/rich locals capture).
            logger.debug("Refresh-token grant token refresh failed")
            raise

    def get_token(self) -> str:
        """Return a cached access token or obtain one with the password grant.

        Raises:
            AuthConfigurationError: When the token endpoint rejects the
                credentials or returns a non-2xx response.
            AuthServiceUnavailableError: When the token endpoint still answers
                408, 429 or 5xx after two retries. It is an
                ``AuthConfigurationError``; catch it first to tell an outage
                from bad credentials.
        """
        if self._is_current():
            return self._cached_token or ""
        with self._sync_lock:
            if self._is_current():
                return self._cached_token or ""
            if self._refresh_token:
                try:
                    return self._request_token(self._refresh_request_data())
                except AuthServiceUnavailableError:
                    # An outage says nothing about the refresh token.
                    # Keep it, and do not send the password while SAS Logon is down.
                    raise
                except AuthConfigurationError:
                    # A non-2xx refresh now raises AuthConfigurationError
                    # (was httpx2.HTTPStatusError); keep falling back to a full
                    # grant so an expired refresh token still recovers.
                    # Only the server rejecting the refresh justifies
                    # discarding it. A transport failure says nothing about the
                    # token, and dropping it there forced a needless full grant.
                    self.invalidate()
            return self._request_token(self._grant_request_data())

    async def get_token_async(self) -> str:
        """Return a token asynchronously using the same refresh rules as `get_token()`.

        Raises:
            AuthConfigurationError: When the token endpoint rejects the
                credentials or returns a non-2xx response.
            AuthServiceUnavailableError: When the token endpoint still answers
                408, 429 or 5xx after two retries. It is an
                ``AuthConfigurationError``; catch it first to tell an outage
                from bad credentials.
        """
        if self._is_current():
            return self._cached_token or ""

        async_lock = self._async_locks.setdefault(asyncio.get_running_loop(), asyncio.Lock())

        async with async_lock:
            if self._is_current():
                return self._cached_token or ""
            return await asyncio.to_thread(self.get_token)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the password-grant provider."""
        return _provider_dict(self)


def _kernel_getpass() -> Callable[[str], str] | None:
    """Return the ``getpass`` a Jupyter kernel is forwarding to its front end, if any.

    While a cell runs, ipykernel points ``getpass.getpass`` at the kernel's own
    method, which asks the notebook front end for masked input. When the cell
    ends it puts the standard-library function back. The result is that method
    while it is installed and ``None`` at any other time, including in a plain
    IPython terminal shell, which has no kernel.

    Looks the shell up through ``sys.modules`` so that importing ``sasvi``
    never imports IPython.
    """
    import getpass
    import sys

    ipython = sys.modules.get("IPython")
    get_ipython = getattr(ipython, "get_ipython", None)
    if get_ipython is None:
        return None
    try:
        shell = get_ipython()
    except Exception:  # a broken IPython install counts as "not a kernel"
        # Avoid exc_info=True: this runs on the token-acquisition path.
        logger.debug("IPython.get_ipython() failed; treating the process as no kernel")
        return None
    kernel = getattr(shell, "kernel", None)
    # F-571: the shell keeps its kernel after a cell ends, but getpass is the
    # standard-library function again by then. A background thread or task that
    # asked for a token at that point read the kernel host's standard input: it
    # got EOFError, or waited on the terminal that started Jupyter. Only the
    # kernel's own method counts, and the caller calls the object checked here,
    # so a cell that ends in between cannot swap the function underneath it.
    forwarded = getpass.getpass
    if kernel is not None and getattr(forwarded, "__self__", None) is kernel:
        return forwarded
    return None


def _default_authorization_prompt(url: str) -> str:
    """Default interactive prompt for the authorization-code flow.

    Reads the code from a terminal, or from the notebook front end while a
    Jupyter cell is running, where the kernel forwards ``getpass`` to an input
    box in the cell. Anywhere else (server, cron, a notebook thread or task
    that outlived its cell) it raises instead of blocking on stdin, so an
    embedded service that falls through to the authorization-code path fails
    fast rather than hanging every caller until the process is killed. A
    kernel whose front end cannot answer input requests raises as well, after
    the URL is printed.
    """
    import getpass
    import sys

    kernel_getpass = _kernel_getpass()
    if kernel_getpass is None and not sys.stdin.isatty():
        raise AuthConfigurationError(
            "AuthorizationCodeTokenProvider's default prompt needs an interactive "
            "terminal or a running Jupyter notebook cell. In a notebook, sign in from "
            "a cell before you start background work, for example with "
            "svi.verify_connection(). In an application, pass prompt_for_code= a "
            "callable that returns the code (see website/docs/Guides/authentication.md)."
        )
    print("Open this URL in a browser, authenticate, and paste the authorization code.")
    print(url)
    # The code is bearer-equivalent until exchanged; getpass keeps it
    # out of terminal scrollback, session recordings and notebook output.
    if kernel_getpass is None:
        return getpass.getpass("Authorization code: ").strip()
    try:
        return kernel_getpass("Authorization code: ").strip()
    except Exception as exc:
        # ipykernel raises IPython's StdinNotImplementedError when the front end
        # cannot answer input requests (nbconvert, papermill, some hosted
        # notebooks). Matched by name so sasvi does not import IPython.
        if type(exc).__name__ == "StdinNotImplementedError":
            raise AuthConfigurationError(
                "This notebook front end cannot answer input requests, so the default "
                "prompt cannot ask for the authorization code. Sign in at the URL above "
                "and pass the code to authorize(code=...) on the provider that printed "
                "it. An SVIClient holds its own copy of the provider you gave it, so "
                "with a client call svi.auth.authorize(code=...) (see "
                "website/docs/Guides/authentication.md)."
            ) from exc
        raise


@dataclass(slots=True)
class AuthorizationCodeTokenProvider:
    """Interactive SAS Logon authorization-code token provider with PKCE.

    The async twin runs the sync flow in a worker thread under the loop's own
    lock; a thread and a task refreshing at the same instant each send a token
    request, and the later response wins.

    Args:
        client_id: OAuth client identifier.
        client_secret: Optional OAuth client secret.
        base_url: Viya base URL used to derive SAS Logon authorize and token endpoints.
        authorize_url: SAS Logon root hint for the authorize URL, read the same way
            as ``token_url``; the browser is sent to ``<root>/oauth/authorize``.
        token_url: SAS Logon root hint. The part before its ``/oauth/`` segment
            (or before its last path segment) is the root, and the token request
            always goes to ``<root>/oauth/token``; a different last segment is not
            honoured.
        redirect_uri: OAuth redirect URI.
        scopes: Optional OAuth scopes.
        timeout: HTTP timeout in seconds for token calls.
        verify_ssl: TLS verification setting forwarded to HTTPX.
        headers: Extra headers sent with token requests.
        expiry_skew_seconds: Seconds to subtract from reported expiry before refreshing.
        open_browser: Whether to open the authorization URL automatically.
        prompt_for_code: Callback used to collect the returned authorization code.
        browser_opener: Callback used when `open_browser=True`.
        sync_httpx_args: Extra keyword arguments for sync HTTPX clients.
        async_httpx_args: Extra keyword arguments for async HTTPX clients.
    """

    client_id: str = "sas.cli"
    client_secret: str | None = field(default=None, repr=False)
    base_url: str | None = None
    authorize_url: str | None = None
    token_url: str | None = None
    redirect_uri: str = "urn:ietf:wg:oauth:2.0:oob"
    scopes: Sequence[str] = ()
    timeout: float = 10.0
    verify_ssl: bool | str | ssl.SSLContext = True
    headers: Mapping[str, str] = field(default_factory=dict)
    expiry_skew_seconds: int = 30
    open_browser: bool = False
    prompt_for_code: Callable[[str], str] = field(
        default=_default_authorization_prompt,
        repr=False,
    )
    browser_opener: Callable[[str], Any] = field(default=webbrowser.open, repr=False)
    sync_httpx_args: Mapping[str, Any] = field(default_factory=dict)
    async_httpx_args: Mapping[str, Any] = field(default_factory=dict)
    _cached_token: str | None = field(default=None, init=False, repr=False)
    _refresh_token: str | None = field(default=None, init=False, repr=False)
    _expires_at: float = field(default=0.0, init=False, repr=False)
    # The short-lifetime WARNING is logged once per provider.
    _short_lifetime_warned: bool = field(default=False, init=False, repr=False, compare=False)
    _pending_authorization_url: str | None = field(default=None, init=False, repr=False)
    _pending_code_verifier: str | None = field(default=None, init=False, repr=False)
    _sync_lock: threading.Lock = field(
        default_factory=threading.Lock,
        init=False,
        repr=False,
    )
    # Keyed weakly by the event loop itself — entries die with their
    # loop, so the map cannot grow without bound and id() reuse can no longer
    # hand a new loop a lock bound to a dead one.
    _async_locks: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = field(
        default_factory=weakref.WeakKeyDictionary,
        init=False,
        repr=False,
    )
    _saslogon_client: Any | None = field(default=None, init=False, repr=False)
    # Set by an SVIClient whose verify_ssl matches, so the SAS Logon pair
    # reuses the client's TLS context instead of building its own.
    _ssl_context: ssl.SSLContext | None = field(default=None, init=False, repr=False, compare=False)

    def __repr__(self) -> str:  # pragma: no cover - thin redaction wrapper
        """Return a redacted repr that never exposes secret fields."""
        return _provider_repr(self)

    def _resolved_authorize_url(self) -> str:
        from .config import normalize_base_url

        # The URL was validated only when the token client was built,
        # after the browser had opened it and the prompt had printed it, so a
        # plaintext http:// login page or a URL with a password in it was shown
        # before InvalidBaseURLError. Validate before anything uses it.
        if self.authorize_url:
            return str(normalize_base_url(self.authorize_url))
        if self.base_url is None:
            raise AuthInputError(
                "base_url or authorize_url must be configured for authorization code auth"
            )
        return f"{str(normalize_base_url(self.base_url)).rstrip('/')}/SASLogon/oauth/authorize"

    def _is_current(self) -> bool:
        return self._cached_token is not None and time.monotonic() < self._expires_at

    def token_state(self) -> TokenState:
        """Report the held token's absolute expiry and whether a refresh token is held.

        Makes no request and returns no token value.

        Returns:
            The current :class:`TokenState`.
        """
        return _token_state(self._cached_token, self._expires_at, self._refresh_token)

    def invalidate(self) -> None:
        """Discard cached access and refresh tokens."""
        self._cached_token = None
        self._refresh_token = None
        self._expires_at = 0.0
        self._pending_authorization_url = None
        self._pending_code_verifier = None

    def invalidate_rejected(self, token: str) -> None:
        """Discard the cached access token only if it is the one the server rejected.

        A 401 that answered an older token leaves a newer cached token in
        place. The comparison takes no lock. A refresh that lands between the
        comparison and the discard costs one extra token request. The refresh
        token is kept, so the next request tries the refresh grant before a
        full login.

        Args:
            token: The access token a 401 response answered.
        """
        # A 401 for an old token discarded a token another caller had just fetched.
        # It also discarded the refresh token, so a resource 401 sent the password
        # grant again, or prompted an authorization-code user, when a refresh would do.
        if self._cached_token == token:
            self._cached_token = None
            self._expires_at = 0.0

    def _client(self) -> Any:
        if self._saslogon_client is None:
            self._saslogon_client = _build_saslogon_client(
                base_url=self.base_url,
                authorize_url=self.authorize_url,
                token_url=self.token_url,
                timeout=self.timeout,
                verify_ssl=self.verify_ssl,
                headers={"Accept": "application/json", **self.headers},
                sync_httpx_args=self.sync_httpx_args,
                async_httpx_args=self.async_httpx_args,
                ssl_context=self._ssl_context,
            )
        return self._saslogon_client

    def close(self) -> None:
        """Close the synchronous SAS Logon HTTP client this provider built.

        Closing is idempotent and does nothing before the first token request.
        An ``SVIClient`` closes a provider it built from the environment or
        copied while binding it. A provider you construct and pass in unchanged
        stays yours to close.
        """
        # The SAS Logon HTTP clients a provider built were never closed.
        _close_saslogon_client(self._saslogon_client)

    async def close_async(self) -> None:
        """Close the sync and async SAS Logon HTTP clients this provider built.

        Closing is idempotent and does nothing before the first token request.
        """
        # The SAS Logon HTTP clients a provider built were never closed.
        await _close_saslogon_client_async(self._saslogon_client)

    def _store_token(self, payload: Mapping[str, Any]) -> str:
        token = payload.get("access_token")
        if not isinstance(token, str) or not token:
            raise AuthConfigurationError(
                "Token response did not include an access_token",
                remediation=(
                    "Confirm the SAS Logon client is authorized for this grant "
                    "type and that the token endpoint returns an access_token."
                ),
            )
        expires_in = _expires_in_seconds(payload)
        refresh_token = payload.get("refresh_token")
        if isinstance(refresh_token, str) and refresh_token:
            self._refresh_token = refresh_token
        self._cached_token = token
        self._expires_at = time.monotonic() + _token_cache_seconds(self, expires_in)
        return token

    def _pkce_pair(self) -> tuple[str, str]:
        code_verifier = secrets.token_urlsafe(96)
        code_challenge = (
            base64
            .urlsafe_b64encode(hashlib.sha256(code_verifier.encode("utf-8")).digest())
            .decode("ascii")
            .rstrip("=")
        )
        return code_verifier, code_challenge

    def build_authorization_url(self) -> tuple[str, str]:
        """Build an authorization URL and PKCE verifier pair.

        Returns:
            A tuple of `(authorization_url, code_verifier)`.

        Raises:
            InvalidBaseURLError: When the authorize URL or base URL is unsafe:
                not https (without the insecure opt-in), or carrying userinfo.
            AuthInputError: When neither ``authorize_url`` nor ``base_url`` is set.
        """
        code_verifier, code_challenge = self._pkce_pair()
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "code_challenge_method": "S256",
            "code_challenge": code_challenge,
            "redirect_uri": self.redirect_uri,
            # PKCE binds the code to this client, but without `state` a
            # pasted callback URL could come from a login someone else started.
            # The callback's state is checked in _normalize_authorization_code.
            "state": secrets.token_urlsafe(24),
        }
        if self.scopes:
            params["scope"] = " ".join(self.scopes)
        return f"{self._resolved_authorize_url()}?{urlencode(params)}", code_verifier

    def _pending_authorization(self) -> tuple[str, str]:
        if self._pending_authorization_url is not None and self._pending_code_verifier is not None:
            return self._pending_authorization_url, self._pending_code_verifier

        authorization_url, code_verifier = self.build_authorization_url()
        self._pending_authorization_url = authorization_url
        self._pending_code_verifier = code_verifier
        return authorization_url, code_verifier

    def _clear_pending_authorization(self) -> None:
        self._pending_authorization_url = None
        self._pending_code_verifier = None

    def _normalize_authorization_code(self, value: str) -> str:
        authorization_code = value.strip()
        if not authorization_code:
            return authorization_code

        parsed = urlparse(authorization_code)
        if parsed.scheme and parsed.netloc:
            params = parse_qs(parsed.query)
            if "code" in params and params["code"]:
                self._check_callback_state(params.get("state", [None])[0])
                return params["code"][0].strip()

        return authorization_code

    def _check_callback_state(self, returned: str | None) -> None:
        """Refuse a pasted callback URL whose ``state`` is not this login's.

        A bare code has no state to check and is accepted as before.

        Args:
            returned: The ``state`` query value of the pasted callback URL.

        Raises:
            AuthInputError: When a login is pending and the callback's state is
                missing or different.
        """
        if self._pending_authorization_url is None:
            return
        expected = parse_qs(urlparse(self._pending_authorization_url).query).get("state")
        if not expected:
            return
        if returned is None or not secrets.compare_digest(returned, expected[0]):
            raise AuthInputError(
                "The pasted callback URL does not belong to this login (its state "
                "parameter does not match). Start the login again and paste the URL "
                "the browser shows after you sign in."
            )

    def authorize(self, code: str | None = None) -> str:
        """Exchange an authorization code for an access token.

        Args:
            code: Optional authorization code. When omitted, `prompt_for_code` is used.

        Returns:
            The new access token.

        Raises:
            AuthConfigurationError: When the token endpoint rejects the code
                exchange or returns a non-2xx response.
            AuthInputError: When no authorization code could be obtained.
            InvalidBaseURLError: When the authorize URL is unsafe. Raised before
                the browser opens or the prompt shows the URL.
        """
        authorization_url, verifier = self._pending_authorization()
        code_verifier = _RedactedStr(verifier)
        del verifier
        if self.open_browser and code is None:
            # A non-default browser_opener (anything but webbrowser.open)
            # could be a phishing-style misdirection vector. Surface the swap
            # at INFO so it shows up in operator logs.
            if self.browser_opener is not webbrowser.open:
                logger.info(
                    "AuthorizationCodeTokenProvider.browser_opener is %r, "
                    "not the stdlib webbrowser.open; verify this is intentional.",
                    self.browser_opener,
                )
            self.browser_opener(authorization_url)
        authorization_code = _RedactedStr(
            self._normalize_authorization_code(code or self.prompt_for_code(authorization_url))
        )
        if not authorization_code:
            raise AuthInputError("Authorization code is required")

        from ._generated.saslogon.models.grant_authorization_code_body import (
            GrantAuthorizationCodeBody,
        )
        from ._generated.saslogon.types import UNSET as SASLOGON_UNSET

        form_data = GrantAuthorizationCodeBody(
            grant_type="authorization_code",
            code=authorization_code,
            client_id=self.client_id if not self.client_secret else SASLOGON_UNSET,
            scope=" ".join(self.scopes) if self.scopes else SASLOGON_UNSET,
        )
        form_data["redirect_uri"] = self.redirect_uri
        form_data["code_verifier"] = code_verifier
        from ._runtime import no_retry

        # An authorization code is single-use. Resending it after a lost
        # response or a 5xx would turn a login that succeeded into invalid_grant.
        with no_retry():
            payload = _post_token_request(
                client=self._client(),
                body=form_data,
                authorization=_basic_authorization_header(self.client_id, self.client_secret),
            )
        token = self._store_token(payload)
        self._clear_pending_authorization()
        return token

    def _refresh(self) -> str:
        if not self._refresh_token:
            raise AuthInputError("No refresh token is available")

        from ._runtime import no_retry

        # A refresh token can rotate on use, so this grant is sent once.
        with no_retry():
            payload = _post_token_request(
                client=self._client(),
                body=_RefreshTokenBody(
                    refresh_token=_RedactedStr(self._refresh_token),
                    client_id=None if self.client_secret else self.client_id,
                    scope=" ".join(self.scopes) if self.scopes else None,
                ),
                authorization=_basic_authorization_header(self.client_id, self.client_secret),
            )
        return self._store_token(payload)

    def get_token(self) -> str:
        """Return a cached token, refresh one, or start the PKCE flow.

        Raises:
            AuthConfigurationError: When the token endpoint rejects the refresh
                or code exchange, or returns a non-2xx response.
            AuthServiceUnavailableError: When the token endpoint still answers
                408, 429 or 5xx while refreshing. It is an
                ``AuthConfigurationError``; the refresh token is kept.
            AuthInputError: When the interactive flow obtains no authorization code.
            InvalidBaseURLError: When the authorize URL is unsafe.
        """
        if self._is_current():
            return self._cached_token or ""

        with self._sync_lock:
            if self._is_current():
                return self._cached_token or ""
            if self._refresh_token:
                try:
                    return self._refresh()
                except AuthServiceUnavailableError:
                    # An outage says nothing about the refresh token.
                    # Keep it, and do not start an interactive login for it.
                    raise
                except AuthConfigurationError:
                    # A non-2xx refresh now raises AuthConfigurationError
                    # (was httpx2.HTTPStatusError); keep falling back to the
                    # interactive flow so an expired refresh token recovers.
                    # A transport failure must not send the user through
                    # an interactive login when the refresh token is still good.
                    self._cached_token = None
                    self._refresh_token = None
                    self._expires_at = 0.0
            return self.authorize()

    async def get_token_async(self) -> str:
        """Return a token asynchronously using the same refresh rules as `get_token()`.

        Raises:
            AuthConfigurationError: When the token endpoint rejects the refresh
                or code exchange, or returns a non-2xx response.
            AuthServiceUnavailableError: When the token endpoint still answers
                408, 429 or 5xx while refreshing. It is an
                ``AuthConfigurationError``.
            AuthInputError: When the interactive flow obtains no authorization code.
            InvalidBaseURLError: When the authorize URL is unsafe.
        """
        if self._is_current():
            return self._cached_token or ""

        async_lock = self._async_locks.setdefault(asyncio.get_running_loop(), asyncio.Lock())

        async with async_lock:
            if self._is_current():
                return self._cached_token or ""
            return await asyncio.to_thread(self.get_token)

    def to_dict(self) -> JsonObject:
        """Return a JSON-serializable snapshot of the authorization-code provider."""
        return _provider_dict(self)

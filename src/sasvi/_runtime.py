# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Security-hardened HTTPX transport wiring for generated service clients.

Provides the sync and async retrying HTTP clients used under the generated
service layer: idempotent-only retries with jittered exponential backoff,
``Retry-After`` handling, TLS-error classification (never retried), declared
response-size caps, optional wall-clock deadlines, and redaction-aware HTTP
logging.
"""

from __future__ import annotations

import asyncio
import logging
import math
import os
import random
import ssl
import time
import urllib.request
import weakref
import zlib
from collections.abc import (
    AsyncGenerator,
    AsyncIterator,
    Callable,
    Generator,
    Iterable,
    Iterator,
    Mapping,
)
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Protocol, TypeVar, cast

import httpx2

from ._logging import (
    DEFAULT_REDACTED_HEADERS,
    HTTPLoggingConfig,
    log_http_request,
    log_http_response,
    log_http_transport_error,
    safe_url,
)
from .auth import ONE_SHOT_BODY_EXTENSION, BearerTokenAuth, TokenProvider
from .config import SVIConfig, _is_loopback_host
from .errors import (
    ClientClosedError,
    DeadlineExceededError,
    EventLoopChangedError,
    InvalidBaseURLError,
    MalformedResponseError,
    NetworkError,
    ResponseTooLargeError,
    ServiceUnreachableError,
    SVIError,
    TLSError,
    ValidationError,
    is_tls_failure,
)

logger = logging.getLogger(__name__)

# Bound server-dictated sleeps so a hostile or buggy Retry-After value
# cannot park the client indefinitely. Callers with a hard budget should also
# set request_deadline_seconds, which the delay still counts against.
_RETRY_AFTER_CAP_SECONDS = 120.0


def _jittered(delay: float) -> float:
    """Proportional jitter (0.5x-1.5x) to break synchronized retry waves."""
    return delay * random.uniform(0.5, 1.5)


def _retry_after_seconds(response: httpx2.Response) -> float | None:
    """Parse a Retry-After header as delta-seconds or HTTP-date.

    Returns ``None`` when the header is absent or unparseable. Values are
    clamped to ``[0, _RETRY_AFTER_CAP_SECONDS]``.
    """
    raw = response.headers.get("Retry-After")
    if raw is None:
        return None
    seconds: float | None = None
    try:
        seconds = float(raw)
    except ValueError:
        try:
            parsed = parsedate_to_datetime(raw)
        except (TypeError, ValueError):
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        seconds = (parsed - datetime.now(timezone.utc)).total_seconds()
    # float("nan") compares false against 0 and min() hands it back, so
    # a ``Retry-After: nan`` reached the delay arithmetic as NaN.
    if seconds is None or math.isnan(seconds) or seconds < 0:
        return None
    return min(seconds, _RETRY_AFTER_CAP_SECONDS)


def _declared_size_violation(response: httpx2.Response, max_bytes: int | None) -> int | None:
    """Return the declared Content-Length when it exceeds the cap.

    This is the fast reject for a response that declares its oversize
    honestly, so nothing is read at all. It is no longer the bound -- the
    counted read in ``send`` is, and it covers a missing, unparseable or lying
    length. Returns ``None`` when the header is absent, unusable, within
    bounds, or no cap is configured.
    """
    if max_bytes is None:
        return None
    raw = response.headers.get("Content-Length")
    if raw is None:
        return None
    try:
        declared = int(raw)
    except ValueError:
        return None
    return declared if declared > max_bytes else None


def _has_tls_cause(exc: BaseException) -> bool:
    """True when a TLS failure is anywhere in the exception chain.

    httpx2 wraps the underlying failure so the ``ssl.SSLError`` is rarely the
    direct ``__cause__``. In httpx2 0.28 a verification failure surfaces as
    ``httpx2.ConnectError -> httpcore2.ConnectError -> ssl.SSLError`` where the
    final link is attached via ``__context__`` (implicit chaining), not
    ``__cause__``. Inspecting a single ``__cause__`` level therefore misses the
    real TLS signal.

    Args:
        exc: The exception to inspect.

    Returns:
        ``True`` if any link in the chain is a TLS failure.
    """
    # This walked the chain itself, with a second copy of the cycle
    # guard and the 50-link cap that `errors.is_tls_failure` also carries, so a
    # fix to one guard could miss the other. The walk lives in `errors` only.
    return is_tls_failure(exc)


def _transport_failure(
    exc: Exception,
    *,
    method: str,
    url: str | httpx2.URL,
    attempts: int,
) -> SVIError:
    """Map an HTTPX request failure onto the typed SDK hierarchy.

    Callers that catch ``SVIError`` must see transport failures too; leaking
    ``httpx2`` types made a dead tenant look different from every other SDK
    failure. The original exception is kept as ``__cause__`` by the caller.

    Args:
        exc: Failure raised while sending the request.
        method: HTTP method of the failed request.
        url: Request URL; redacted before it reaches the error.
        attempts: Number of attempts made when the failure became final.

    Returns:
        The ``sasvi.errors`` failure to raise in place of ``exc``.
    """
    name = method.upper()
    target = safe_url(url)
    detail = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
    shared: dict[str, Any] = {"method": name, "url": target, "attempts": attempts}

    if _has_tls_cause(exc):
        return TLSError(f"TLS failure during {name} {target}. {detail}", **shared)
    if isinstance(exc, httpx2.ConnectError | httpx2.ConnectTimeout | httpx2.ProxyError):
        return ServiceUnreachableError(
            f"Could not reach {name} {target} after {attempts} attempt(s). {detail}",
            **shared,
        )
    if isinstance(exc, httpx2.PoolTimeout):
        # The request never left the client, so resending it is safe.
        return NetworkError(
            f"No connection was free for {name} {target} after {attempts} attempt(s). {detail}",
            outcome_unknown=False,
            **shared,
        )
    if isinstance(exc, httpx2.UnsupportedProtocol | httpx2.LocalProtocolError | httpx2.InvalidURL):
        return ValidationError(f"{name} {target} is not a request the client can send. {detail}")
    if isinstance(exc, httpx2.DecodingError | httpx2.TooManyRedirects):
        return MalformedResponseError(
            f"{name} {target} returned a response the client could not read. {detail}"
        )
    # Read/write failures and protocol errors from the server: the request may
    # already have been applied, so a non-idempotent caller must not resend it
    # blindly.
    return NetworkError(
        f"{name} {target} failed after {attempts} attempt(s) without a complete response. {detail}",
        outcome_unknown=True,
        **shared,
    )


def _nested_token_failure(
    exc: NetworkError,
    *,
    method: str,
    url: str | httpx2.URL,
    attempts: int,
) -> NetworkError:
    """Restate a token-acquisition failure against the calling request.

    Token acquisition runs inside the auth flow of the request being sent, so
    its failure aborts a request that never left the client.

    Args:
        exc: The failure raised while acquiring a token.
        method: HTTP method of the request that triggered acquisition.
        url: URL of that request; redacted before it reaches the error.
        attempts: Number of attempts made when the failure became final.

    Returns:
        A failure of the same class, scoped to the calling request.
    """
    name = method.upper()
    target = safe_url(url)
    return type(exc)(
        f"Authentication token request failed before {name} {target} "
        f"after {attempts} attempt(s). {exc}",
        method=name,
        url=target,
        attempts=attempts,
        outcome_unknown=False,
    )


def _after_uncertain_attempt(error: NetworkError) -> NetworkError:
    """Restate a known-unsent failure that followed an attempt which may have applied.

    Args:
        error: The final failure, which by itself says nothing was sent.

    Returns:
        A :class:`NetworkError` with ``outcome_unknown=True``. It is not a
        :class:`ServiceUnreachableError`, whose contract is that resending is safe.
    """
    return NetworkError(
        f"{error} An earlier attempt may have been applied.",
        method=error.method,
        url=error.url,
        attempts=error.attempts,
        outcome_unknown=True,
    )


def _close_quietly(response: httpx2.Response) -> None:
    """Close a response whose outcome is already decided, logging a failure.

    Args:
        response: The response to release.
    """
    # A failing close in a finally block replaced the typed error being
    # raised (ResponseTooLargeError, the retry decision's error) with a raw
    # OSError. The close is secondary at every call site.
    try:
        response.close()
    except Exception as exc:  # noqa: BLE001 - logged; the caller's outcome stands
        logger.warning("Closing the response from %s failed: %s", safe_url(response.url), exc)


async def _aclose_quietly(response: httpx2.Response) -> None:
    """Async twin of :func:`_close_quietly`.

    Args:
        response: The response to release.
    """
    try:
        await response.aclose()
    except Exception as exc:  # noqa: BLE001 - logged; the caller's outcome stands
        logger.warning("Closing the response from %s failed: %s", safe_url(response.url), exc)


def _deadline_error(
    *,
    deadline_seconds: float | None,
    method: str,
    url: str | httpx2.URL,
    attempts: int,
    outcome_unknown: bool = False,
    status_code: int | None = None,
) -> DeadlineExceededError:
    """Build the typed failure for an exhausted request budget.

    Args:
        deadline_seconds: The configured budget, in seconds.
        method: HTTP method of the request that ran out of budget.
        url: Request URL; redacted before it reaches the error.
        attempts: Number of attempts made when the budget ran out.
        outcome_unknown: Whether the server may still have applied the request.
        status_code: Status of the last response, when there was one.

    Returns:
        The :class:`DeadlineExceededError` to raise.
    """
    name = method.upper()
    target = safe_url(url)
    status_note = f" (last status {status_code})" if status_code is not None else ""
    # A deadline inherited from an outer request has no local setting,
    # and the message used to read "Request deadline of Nones".
    budget = f" of {deadline_seconds}s" if deadline_seconds is not None else ""
    return DeadlineExceededError(
        f"Request deadline{budget} exhausted for {name} {target} "
        f"after {attempts} attempt(s){status_note}",
        deadline_seconds=deadline_seconds,
        method=name,
        url=target,
        attempts=attempts,
        outcome_unknown=outcome_unknown,
        status_code=status_code,
    )


# The budget a call is running under, so a nested client (SASLogon token
# acquisition inside the auth flow) cannot outlive the request that triggered it.
_ACTIVE_DEADLINE: ContextVar[float | None] = ContextVar("sasvi_request_deadline", default=None)

# The attempt a body read belongs to, so a deadline that runs out inside
# `send` reports the same attempt count the retry loop would.
_ACTIVE_ATTEMPT: ContextVar[int] = ContextVar("sasvi_request_attempt", default=1)

_TIMEOUT_PHASES = ("connect", "read", "write", "pool")

# A per-call timeout for requests a handwritten service sends through a
# generated binding, which takes no timeout argument. Without it a bulk import
# ran under the client-wide default and was cut off while the server worked.
_CALL_TIMEOUT: ContextVar[float | None] = ContextVar("sasvi_call_timeout", default=None)

# Set by no_retry(). A ContextVar, so the scope follows the calling
# thread or asyncio task and no other.
_NO_RETRY: ContextVar[bool] = ContextVar("sasvi_no_retry", default=False)

#: Request extension that marks one request as guarded.
NO_RETRY_EXTENSION = "sasvi_no_retry"
#: Response extension set on a DELETE 404 that followed an uncertain attempt.
PRIOR_ATTEMPT_UNKNOWN_EXTENSION = "sasvi_prior_attempt_outcome_unknown"


class RequestInterceptor(Protocol):
    """Something that answers a request in place of the network.

    The retrying clients know nothing about who installs one. The preview
    entry points do (``sasvi._preview_runtime``), which keeps this module free of
    an import on them.
    """

    def intercept(
        self,
        *,
        method: str,
        url: str,
        params: Any,
        headers: Any,
        json: Any,
        base_url: str,
        content: Any = None,
    ) -> httpx2.Response:
        """Answer one request without sending it.

        Args:
            method: HTTP method as the caller passed it.
            url: Relative or absolute URL as the caller passed it.
            params: Query parameters as the caller passed them, or ``None``.
            headers: Per-request headers as the caller passed them, or ``None``.
            json: JSON body as the caller passed it, or ``None``.
            base_url: Base URL of the client that received the request.
            content: Raw body as the caller passed it, or ``None``.

        Returns:
            The response the caller gets back.
        """
        ...


# A preview used to swap the HTTPX clients on the shared generated
# clients, so a second thread's real DELETE was swallowed while the first one
# previewed. A ContextVar scopes the interception to the caller: other threads
# and tasks keep sending, and every retrying client in the context is covered.
_REQUEST_INTERCEPTOR: ContextVar[RequestInterceptor | None] = ContextVar(
    "sasvi_request_interceptor", default=None
)


def _request_content(request: httpx2.Request) -> bytes | None:
    """Return the body of a built request, or ``None`` when it has none or is a stream."""
    # Only a JSON body was handed to a preview, so a form or raw
    # content= body was dropped. The bytes go across and the capture decides.
    try:
        content = request.content
    except httpx2.RequestNotRead:
        return None
    return content or None


# The ``request()`` keyword arguments ``build_request()`` accepts; ``auth`` and
# ``follow_redirects`` belong to sending.
_BUILD_REQUEST_KWARGS = (
    "content",
    "data",
    "files",
    "json",
    "params",
    "headers",
    "cookies",
    "timeout",
    "extensions",
)
# Headers HTTPX adds for its own transport that a reproduced request must set
# for itself: curl without ``--compressed`` cannot read a gzip answer it was
# made to ask for, and the length and host are computed per request.
_TRANSPORT_HEADERS = frozenset({
    "accept-encoding",
    "connection",
    "content-length",
    "host",
    "transfer-encoding",
})


def _preview_headers(request: httpx2.Request) -> dict[str, str]:
    """Return the headers of a built request that a preview reproduces."""
    # The two capture paths disagreed on what "the headers" were.
    return {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in _TRANSPORT_HEADERS
    }


_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
_CONDITIONAL_HEADERS = ("if-match", "if-unmodified-since", "if-none-match")
# A status that says the server refused the request before acting on it.
_REFUSED_STATUSES = frozenset({408, 429})


@contextmanager
def no_retry() -> Generator[None, None, None]:
    """Mark every request sent inside the block as guarded.

    A guarded request is not resent after a failure that leaves its outcome
    unknown, or after a 5xx. It is still resent when it provably never left the
    client, and after a 408 or 429. Generated operations cannot pass request
    extensions, so a handwritten service wraps the call instead. The scope
    follows the current thread or asyncio task.

    Yields:
        Nothing. The guard lasts for the block.
    """
    # A resent conditional write reported a 412 for a write that had succeeded.
    token = _NO_RETRY.set(True)
    try:
        yield
    finally:
        _NO_RETRY.reset(token)


def _is_guarded(method: str, kwargs: Mapping[str, Any]) -> bool:
    """Return whether a request must not be resent after an uncertain outcome.

    The SDK's writes are ``If-Match`` PUTs. When the server applied one
    and the response was lost, the automatic retry carried the old ETag, and
    the caller saw a 412 for a write that had succeeded.

    Args:
        method: HTTP method of the request.
        kwargs: Keyword arguments handed to ``request``.

    Returns:
        ``True`` for a non-safe method that carries a conditional header, a
        request that sets the ``sasvi_no_retry`` extension, and any request
        inside :func:`no_retry`.
    """
    if _NO_RETRY.get():
        return True
    extensions = kwargs.get("extensions")
    if isinstance(extensions, Mapping) and extensions.get(NO_RETRY_EXTENSION):
        return True
    if method.upper() in _SAFE_METHODS:
        return False
    raw_headers = kwargs.get("headers")
    if raw_headers is None:
        return False
    try:
        headers = httpx2.Headers(raw_headers)
    except (TypeError, ValueError):
        # HTTPX rejects the same headers when it builds the request.
        return False
    return any(name in headers for name in _CONDITIONAL_HEADERS)


def _resolve_deadline(budget: float | None) -> float | None:
    """Return the absolute deadline this request runs under, if any.

    Args:
        budget: This client's ``request_deadline_seconds``.

    Returns:
        A ``time.monotonic()`` instant, or ``None`` when nothing bounds the call.
    """
    candidates = [deadline for deadline in (_ACTIVE_DEADLINE.get(), None) if deadline is not None]
    if budget is not None:
        candidates.append(time.monotonic() + budget)
    return min(candidates) if candidates else None


@contextmanager
def _request_budget(seconds: float) -> Generator[None, None, None]:
    """Bound every SDK request made inside the block by ``seconds``.

    A polling loop has one overall budget, and a status request near its
    end must not run for the client's full timeout times its retries. Publishing
    the budget as the active deadline caps each attempt's timeout and stops the
    retry loop, the same way a nested token request is bounded. A tighter
    deadline that is already active wins.

    Args:
        seconds: Budget for the block, in seconds.

    Yields:
        Nothing. Requests made inside the block raise
        :class:`~sasvi.errors.DeadlineExceededError` once the budget is spent.
    """
    deadline = time.monotonic() + seconds
    active = _ACTIVE_DEADLINE.get()
    token = _ACTIVE_DEADLINE.set(deadline if active is None else min(active, deadline))
    try:
        yield
    finally:
        _ACTIVE_DEADLINE.reset(token)


@contextmanager
def _call_timeout(seconds: float) -> Generator[None, None, None]:
    """Give every SDK request made inside the block ``seconds`` as its timeout.

    A request that passes its own ``timeout=`` keeps it, and an active deadline
    still caps each attempt. The scope follows the current thread or asyncio task.

    Args:
        seconds: Timeout for each phase of each request, in seconds.

    Yields:
        Nothing. The timeout lasts for the block.
    """
    token = _CALL_TIMEOUT.set(seconds)
    try:
        yield
    finally:
        _CALL_TIMEOUT.reset(token)


def _with_call_timeout(kwargs: dict[str, Any]) -> dict[str, Any]:
    """Return ``kwargs`` with the block's timeout when the call set none of its own."""
    seconds = _CALL_TIMEOUT.get()
    if seconds is None or "timeout" in kwargs:
        return kwargs
    return {**kwargs, "timeout": seconds}


def _capped_timeout(base: Any, remaining: float) -> httpx2.Timeout:
    """Cap every timeout phase at the budget left for this attempt.

    Args:
        base: The timeout that would otherwise apply: an ``httpx2.Timeout``, a
            scalar, or ``None`` for "no limit".
        remaining: Seconds left in the budget.

    Returns:
        A timeout whose every phase is at most ``remaining``.
    """
    if isinstance(base, httpx2.Timeout):
        phases = {phase: getattr(base, phase) for phase in _TIMEOUT_PHASES}
    elif base is None or base is httpx2.USE_CLIENT_DEFAULT:
        phases = dict.fromkeys(_TIMEOUT_PHASES, None)
    else:
        phases = dict.fromkeys(_TIMEOUT_PHASES, float(cast(float, base)))
    return httpx2.Timeout(**{
        phase: remaining if value is None else min(float(value), remaining)
        for phase, value in phases.items()
    })


def _replayable_body(kwargs: Mapping[str, Any]) -> bool:
    """Return whether a second send of this request would carry the same body.

    Args:
        kwargs: Keyword arguments handed to ``request``.

    Returns:
        ``True`` for no body, ``bytes``/``str``, form and JSON bodies, and a
        body object that declares ``replayable`` (the SDK's upload body).
        ``False`` for iterators, generators and other streams HTTPX reads once.
    """
    # ``files`` was never inspected, so a multipart part backed by a
    # pipe, a socket or another response's stream counted as replayable. HTTPX
    # re-renders every part on each send and reads an unseekable one from its
    # exhausted position, so a retried or re-authenticated PUT landed with an
    # empty part: the same loss the checks below prevent for ``content=`` and
    # ``data=``.
    files = kwargs.get("files")
    if files is not None and not all(_replayable_part(part) for part in _multipart_values(files)):
        return False
    content = kwargs.get("content")
    if content is None:
        data = kwargs.get("data")
        if data is None or isinstance(data, Mapping):
            return True
        content = data
    if isinstance(content, bytes | bytearray | str | memoryview):
        return True
    return getattr(content, "replayable", False) is True


def _multipart_values(files: Any) -> Iterator[Any]:
    """Yield the file value of each ``files=`` entry, whatever shape HTTPX accepts.

    Args:
        files: The ``files`` argument: a mapping or a sequence of ``(name, value)``
            pairs, where a value is the content or a ``(filename, content, ...)``
            tuple.

    Yields:
        The content object of each part.
    """
    entries = files.items() if isinstance(files, Mapping) else files
    try:
        pairs = list(entries)
    except TypeError:
        return
    for pair in pairs:
        if not isinstance(pair, tuple | list) or len(pair) != 2:
            continue
        value = pair[1]
        if isinstance(value, tuple | list):
            yield value[1] if len(value) > 1 else None
        else:
            yield value


def _replayable_part(value: Any) -> bool:
    """Return whether HTTPX can render one multipart part a second time.

    Args:
        value: The part's content as the caller passed it.

    Returns:
        ``True`` for ``bytes``, ``str`` and a file object that can seek back to
        the start; ``False`` for a stream that cannot rewind.
    """
    if value is None or isinstance(value, bytes | bytearray | str | memoryview):
        return True
    seekable = getattr(value, "seekable", None)
    if callable(seekable):
        try:
            return bool(seekable())
        except (OSError, ValueError):
            return False
    return hasattr(value, "seek")


def _mark_one_shot(kwargs: Mapping[str, Any]) -> dict[str, Any]:
    """Return ``kwargs`` with the one-shot body extension set for the auth flow.

    Args:
        kwargs: Keyword arguments handed to ``request``.

    Returns:
        A copy whose ``extensions`` carry the one-shot marker.
    """
    marked = dict(kwargs)
    extensions = marked.get("extensions")
    marked["extensions"] = {
        **(dict(extensions) if isinstance(extensions, Mapping) else {}),
        ONE_SHOT_BODY_EXTENSION: True,
    }
    return marked


def _check_call_timeouts(kwargs: Mapping[str, Any]) -> None:
    """Refuse a per-call timeout that would let the request hang or fail raw.

    Args:
        kwargs: Keyword arguments handed to ``request``.

    Raises:
        ValidationError: When a phase is ``None``, not a number, not finite or
            not positive. Nothing has been sent.
    """
    # The client refuses a None timeout, but a per-call
    # timeout=httpx2.Timeout(None) or extensions={"timeout": {...None...}} reached
    # the transport with no timeout at all when no deadline was set, and NaN or
    # infinity reached the socket as a raw ValueError or OverflowError.
    phases: dict[str, Any] = {}
    requested = kwargs.get("timeout", httpx2.USE_CLIENT_DEFAULT)
    if requested is not httpx2.USE_CLIENT_DEFAULT:
        try:
            phases.update(httpx2.Timeout(requested).as_dict())
        except (TypeError, ValueError) as exc:
            raise ValidationError(f"timeout={requested!r} is not a usable timeout.") from exc
    extensions = kwargs.get("extensions")
    if isinstance(extensions, Mapping) and isinstance(extensions.get("timeout"), Mapping):
        given = dict(extensions["timeout"])
        # A phase left out of extensions["timeout"] reached the transport
        # unbounded, and {} disabled all four. Missing phases are now filled from
        # the timeout in force (_complete_extension_timeout); an empty dict or an
        # unknown phase name is refused, since neither can be what was meant.
        unknown = sorted(set(given) - set(_TIMEOUT_PHASES))
        if not given or unknown:
            raise ValidationError(
                f"extensions['timeout']={given!r} must name at least one of "
                f"{list(_TIMEOUT_PHASES)}"
                + (f"; unknown phase(s) {unknown}" if unknown else "")
                + ". Nothing was sent."
            )
        phases.update({f"extensions timeout {phase}": value for phase, value in given.items()})
    for phase, value in phases.items():
        if (
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValidationError(
                f"The {phase} timeout must be a finite number of seconds > 0; got {value!r}. "
                "Nothing was sent."
            )


def _complete_extension_timeout(
    kwargs: Mapping[str, Any], client_timeout: Any
) -> Mapping[str, Any]:
    """Return ``kwargs`` with every phase present in ``extensions["timeout"]``.

    HTTPX reads ``extensions["timeout"]`` in preference to ``timeout=`` and
    treats a missing phase as no timeout at all. A phase the caller left out
    takes its value from the call's ``timeout=``, else from the client.

    Args:
        kwargs: Keyword arguments for this request, already checked by
            :func:`_check_call_timeouts`.
        client_timeout: The client's default timeout.

    Returns:
        ``kwargs`` itself when there is nothing to fill, else a copy.
    """
    extensions = kwargs.get("extensions")
    if not isinstance(extensions, Mapping) or not isinstance(extensions.get("timeout"), Mapping):
        return kwargs
    given = dict(extensions["timeout"])
    if set(given) >= set(_TIMEOUT_PHASES):
        return kwargs
    requested = kwargs.get("timeout", httpx2.USE_CLIENT_DEFAULT)
    base = client_timeout if requested is httpx2.USE_CLIENT_DEFAULT else requested
    complete = {**httpx2.Timeout(base).as_dict(), **given}
    return {**kwargs, "extensions": {**dict(extensions), "timeout": complete}}


def _attempt_kwargs(
    kwargs: Mapping[str, Any], client_timeout: Any, remaining: float
) -> dict[str, Any]:
    """Return per-attempt request kwargs bounded by the remaining budget.

    A caller's own ``timeout`` or ``extensions["timeout"]`` is honored up to the
    budget, never beyond it: a per-call timeout cannot extend an SLA the caller
    also asked for.

    Args:
        kwargs: Keyword arguments for this request.
        client_timeout: The client's default timeout.
        remaining: Seconds left in the budget.

    Returns:
        A copy of ``kwargs`` with the timeouts capped.
    """
    bounded = dict(kwargs)
    requested = bounded.get("timeout", httpx2.USE_CLIENT_DEFAULT)
    base = client_timeout if requested is httpx2.USE_CLIENT_DEFAULT else requested
    bounded["timeout"] = _capped_timeout(base, remaining)
    extensions = bounded.get("extensions")
    if isinstance(extensions, Mapping) and "timeout" in extensions:
        # httpx2 reads extensions["timeout"] in preference to the argument.
        existing = extensions["timeout"]
        capped = {
            phase: remaining if value is None else min(float(value), remaining)
            for phase, value in dict(cast(Mapping[str, Any], existing)).items()
        }
        bounded["extensions"] = {**dict(extensions), "timeout": capped}
    return bounded


class GeneratedClientProtocol(Protocol):
    """Structural contract for generated clients that host an HTTPX transport."""

    def set_httpx_client(self, client: httpx2.Client) -> None:
        """Attach the synchronous HTTPX client used by generated operations.

        Args:
            client: The client every later synchronous operation sends through.
        """
        ...

    def set_async_httpx_client(self, client: httpx2.AsyncClient) -> None:
        """Attach the asynchronous HTTPX client used by generated operations.

        Args:
            client: The client every later asynchronous operation sends through.
        """
        ...

    def get_httpx_client(self) -> httpx2.Client:
        """Return the synchronous HTTPX client backing generated operations."""
        ...

    def get_async_httpx_client(self) -> httpx2.AsyncClient:
        """Return the asynchronous HTTPX client backing generated operations."""
        ...


GeneratedClientT = TypeVar("GeneratedClientT", bound=GeneratedClientProtocol)
GeneratedClientFactory = Callable[..., GeneratedClientT]


class _BoundedDecoder:
    """Decode a gzip or deflate body in pieces no larger than the budget's room.

    HTTPX decodes a whole raw chunk before the budget sees it, so one
    64 KiB socket read of a highly compressible body allocated up to about
    66 MiB (141 MiB measured) under a 32 KiB cap. ``zlib`` can stop producing
    output at ``max_length`` and keep the rest of the input, so the decoded
    allocation per step is bounded by the cap, not by the compression ratio.

    Args:
        encoding: The ``Content-Encoding`` value, already lower-cased.
    """

    __slots__ = ("_first_deflate_attempt", "_zlib")

    def __init__(self, encoding: str) -> None:
        """Create the ``zlib`` decompressor for ``encoding``."""
        self._first_deflate_attempt = encoding == "deflate"
        self._zlib = (
            zlib.decompressobj()
            if encoding == "deflate"
            else zlib.decompressobj(zlib.MAX_WBITS | 16)
        )

    def decode(self, data: bytes, room: Callable[[], int]) -> Iterator[bytes]:
        """Yield decoded pieces of ``data``, each at most ``room()`` bytes long.

        Args:
            data: One raw chunk from the wire.
            room: Returns how many bytes the next piece may hold (``0`` for
                unbounded), read again before each piece.

        Yields:
            Decoded bytes, in order.

        Raises:
            zlib.error: When the data is not valid for the encoding.
        """
        while True:
            limit = room()
            try:
                piece = self._zlib.decompress(data, limit)
            except zlib.error:
                if not self._first_deflate_attempt:
                    raise
                # Like HTTPX: a "deflate" body is sometimes a raw stream.
                self._first_deflate_attempt = False
                self._zlib = zlib.decompressobj(-zlib.MAX_WBITS)
                piece = self._zlib.decompress(data, limit)
            self._first_deflate_attempt = False
            yield piece
            data = self._zlib.unconsumed_tail
            # Output capped at ``limit`` may leave decoded bytes pending even
            # when the input was fully consumed.
            if not data and (limit == 0 or len(piece) < limit):
                return

    def flush(self) -> bytes:
        """Return whatever the decompressor still holds at the end of the body."""
        return self._zlib.flush()


def _bounded_decoder(response: httpx2.Response, budget: _BodyBudget) -> _BoundedDecoder | None:
    """Return the decoder the SDK drives itself, or ``None`` to let HTTPX decode.

    Args:
        response: The streamed response, before any body read.
        budget: The read budget for the body.

    Returns:
        A decoder for a capped gzip or deflate body that HTTPX has not read yet.
    """
    if budget.room() == 0 or hasattr(response, "_content"):
        return None
    encoding = response.headers.get("Content-Encoding", "").strip().lower()
    if encoding not in {"gzip", "x-gzip", "deflate"}:
        return None
    return _BoundedDecoder(encoding)


def _attach_body(response: httpx2.Response, body: bytes) -> None:
    """Present a streamed response as a fully read one.

    HTTPX's own non-streaming ``send`` calls ``Response.read()``, which sets
    ``_content``. Having read the stream in bounded chunks, the SDK sets the
    same attribute so ``.text``, ``.json()`` and ``.content`` behave exactly as
    they would have.

    Args:
        response: The streamed response whose body was read.
        body: The bytes read from it.
    """
    response._content = body  # noqa: SLF001 - mirrors httpx2.Response.read()


def _too_large(
    *, read: int, max_bytes: int, method: str, url: str | httpx2.URL, status_code: int
) -> ResponseTooLargeError:
    """Build the terminal error for a body that outgrew the configured cap.

    Args:
        read: Bytes read before the cap was passed.
        max_bytes: The configured ceiling.
        method: HTTP method of the request.
        url: Request URL, redacted for display by the caller.
        status_code: Status the response carried.

    Returns:
        The typed error to raise.
    """
    return ResponseTooLargeError(
        f"Response for {method.upper()} {safe_url(url)} exceeded "
        f"max_response_bytes={max_bytes} after reading {read} bytes.",
        status_code=status_code,
    )


def _strip_cross_origin_credentials(
    headers: httpx2.Headers,
    *,
    original: httpx2.URL,
    target: httpx2.URL,
    vocabulary: frozenset[str] = DEFAULT_REDACTED_HEADERS,
) -> httpx2.Headers:
    """Drop credential headers when a redirect leaves the original origin.

    HTTPX strips ``Authorization`` on a cross-origin redirect and lets
    the cookie store decide about ``Cookie``, but it knows nothing about the
    other names that carry credentials in practice -- ``X-Api-Key``,
    ``X-Auth-Token``, a CSRF token. An application authenticating with one of
    those, and opting into ``follow_redirects=True``, handed it to whatever
    origin the redirect named.

    ``vocabulary`` is the client's effective redaction list rather than
    the module default, so a bespoke secret header an operator declared in
    ``SVIConfig.log_http_redacted_headers`` is stripped here too. Keying on the
    default meant a header the SDK redacts in its own logs still crossed the
    origin in cleartext.

    Args:
        headers: Headers HTTPX prepared for the redirect request.
        original: URL the redirect came from.
        target: URL the redirect points at.
        vocabulary: Lowercased header names treated as credentials.

    Returns:
        The same headers, with credential names removed on an origin change.
    """
    if _same_request_origin(original, target):
        return headers
    for name in vocabulary:
        if name in {"set-cookie"}:
            continue
        headers.pop(name, None)
    return headers


def _carries_body(request: httpx2.Request) -> bool:
    """Return whether ``request`` will send a body.

    Args:
        request: A built request.

    Returns:
        ``True`` for a non-zero ``Content-Length`` or any ``Transfer-Encoding``.
    """
    length = request.headers.get("content-length")
    if length is not None:
        return length.strip() not in {"", "0"}
    return "transfer-encoding" in request.headers


def _same_request_origin(left: httpx2.URL, right: httpx2.URL) -> bool:
    """Return whether two URLs share scheme, host, and effective port.

    The scheme counts, so a same-host ``http://`` to ``https://`` upgrade
    redirect reads as an origin change and its credentials are dropped. HTTPX
    keeps ``Authorization`` across that hop (``_is_https_redirect``). The
    stricter rule is deliberate. The SDK already refuses an off-loopback
    ``http://`` base URL unless ``SASVI_ALLOW_INSECURE`` is set, so a plaintext
    first hop is an opted-into configuration, and re-sending the credential
    because the *second* hop is encrypted would reward it. The first hop already
    exposed the credential; the upgrade does not take that back.

    Args:
        left: First URL.
        right: Second URL.

    Returns:
        ``True`` when both name the same origin.
    """
    return left.scheme == right.scheme and left.host == right.host and left.port == right.port


@dataclass(frozen=True, slots=True)
class _Policy:
    """The retry settings one decision needs, frozen at client construction."""

    max_retries: int
    retry_statuses: frozenset[int]
    retry_methods: frozenset[str]
    backoff_seconds: float
    deadline_seconds: float | None


@dataclass(frozen=True, slots=True)
class _Retry:
    """Sleep ``delay`` seconds, then send the request again."""

    delay: float
    log_outcome: str = "retry"
    #: The attempt may have been applied: an uncertain failure or a 5xx.
    uncertain: bool = False


@dataclass(frozen=True, slots=True)
class _Raise:
    """Stop and raise ``error`` from ``cause``."""

    error: SVIError
    cause: BaseException | None
    tls_warning: bool = False
    log_outcome: str = "final:error"


@dataclass(frozen=True, slots=True)
class _Return:
    """Hand the response to the caller."""

    log_outcome: str
    #: A DELETE 404 that followed an attempt which may have done the delete.
    prior_outcome_unknown: bool = False


_Decision = _Retry | _Raise | _Return


def _decide(
    *,
    policy: _Policy,
    method: str,
    shown_url: str | httpx2.URL,
    attempt: int,
    guarded: bool,
    deadline: float | None,
    now: float,
    exc: Exception | None = None,
    response: httpx2.Response | None = None,
    jitter: Callable[[float], float] = _jittered,
    prior_uncertain: bool = False,
    replayable: bool = True,
) -> _Decision:
    """Decide what the retry loop does with one finished attempt.

    The sync and async loops each carried their own copy of this
    decision, about 200 lines apiece, and nothing kept them equal. A fix made in
    one twin and missed in the other gave sync and async callers different
    retry behaviour for the same fault. The decision is now one pure function:
    it reads no clock, sleeps nowhere and logs nothing, so both loops call it
    and a table test covers every branch.

    Args:
        policy: The client's retry settings.
        method: HTTP method of the request.
        shown_url: Absolute URL for error messages; redacted before use.
        attempt: Zero-based index of the attempt that just finished.
        guarded: Whether the request must not be resent after an uncertain
            outcome.
        deadline: Absolute ``time.monotonic()`` deadline, or ``None``.
        now: The current ``time.monotonic()`` reading.
        exc: The failure the attempt raised, when it raised one.
        response: The response the attempt returned, when it returned one.
        jitter: Maps the exponential backoff onto the delay to sleep.
        prior_uncertain: Whether an earlier attempt of this request ended in
            an uncertain failure or a 5xx.
        replayable: Whether a second send would carry the same body. A spent
            one-shot body is never resent.

    Returns:
        ``_Retry`` with the delay to sleep, ``_Raise`` with the typed error and
        its cause, or ``_Return`` when the response goes to the caller. Each
        carries the ``outcome`` for the attempt's HTTP log line.
    """
    attempt_number = attempt + 1
    retryable_method = method.upper() in policy.retry_methods
    last_attempt = attempt >= policy.max_retries
    # Jitter breaks synchronized retry waves.
    delay = jitter(policy.backoff_seconds * (2**attempt))

    if exc is not None:
        # Every transport failure leaves as an SVIError. A nested
        # NetworkError comes from token acquisition inside the auth flow, which
        # never reached this request, so it is retried the same way but can
        # never be an uncertain outcome.
        error: SVIError = (
            _nested_token_failure(exc, method=method, url=shown_url, attempts=attempt_number)
            if isinstance(exc, NetworkError)
            else _transport_failure(exc, method=method, url=shown_url, attempts=attempt_number)
        )
        # Refuse to silently retry TLS errors. A handshake failure or
        # chain-trust error is the exact signal an SDK must surface to
        # operators; retrying buries it as transport noise and could mask an
        # active downgrade attempt. httpx2 wraps the ssl.SSLError deep in the
        # chain (via __context__, not __cause__), so _has_tls_cause walks the
        # full chain.
        if isinstance(error, TLSError):
            return _Raise(error, exc, tls_warning=True)
        # A later failure that provably never reached the server (a
        # refused connection) replaced the uncertainty of an earlier attempt that
        # did, and the caller was told resending was safe.
        if prior_uncertain and isinstance(error, NetworkError) and not error.outcome_unknown:
            error = _after_uncertain_attempt(error)
        if not isinstance(error, NetworkError) or last_attempt or not retryable_method:
            return _Raise(error, exc)
        # A conditional write whose response was lost may have been
        # applied. Resending it with the old ETag turned that success into a
        # 412 the caller could not tell from a real conflict. A failure that
        # never left the client is still safe to resend.
        if guarded and error.outcome_unknown:
            return _Raise(error, exc)
        # A one-shot body (an iterator or a stream that cannot rewind) may
        # have been read before the failure. Resending it sends what is left of
        # it, possibly nothing, and a replacing PUT can then succeed empty.
        if not replayable and error.outcome_unknown:
            return _Raise(error, exc)
        # The deadline check uses the exact delay that would be slept
        # (previously it over-estimated with 2**(attempt + 1)).
        if deadline is not None and now + delay >= deadline:
            return _Raise(
                _deadline_error(
                    deadline_seconds=policy.deadline_seconds,
                    method=method,
                    url=shown_url,
                    attempts=attempt_number,
                    outcome_unknown=error.outcome_unknown or prior_uncertain,
                ),
                exc,
                log_outcome="retry",
            )
        return _Retry(delay, uncertain=error.outcome_unknown)

    if response is None:
        raise SVIError("retry decision needs a failure or a response")
    retryable = (
        retryable_method
        and response.status_code in policy.retry_statuses
        and not last_attempt
        # The response means the body was read, so a one-shot body is spent.
        and replayable
    )
    # A 5xx does not say whether the write was applied, so a guarded
    # request gets the status back. 408 and 429 refuse the request unprocessed.
    if guarded and response.status_code not in _REFUSED_STATUSES:
        retryable = False
    if not retryable:
        return _Return(
            "final:error" if response.status_code >= 400 else "final",
            # A retried DELETE that finds nothing may be seeing its own
            # first attempt. The caller cannot tell that from "never existed".
            prior_outcome_unknown=(
                prior_uncertain and method.upper() == "DELETE" and response.status_code == 404
            ),
        )
    # Honor Retry-After (429/503 rate-limit and availability signals)
    # when it asks for a longer wait; the same delay feeds the deadline
    # check.
    retry_after = _retry_after_seconds(response)
    if retry_after is not None:
        delay = max(delay, retry_after)
    if deadline is not None and now + delay >= deadline:
        return _Raise(
            _deadline_error(
                deadline_seconds=policy.deadline_seconds,
                method=method,
                url=shown_url,
                attempts=attempt_number,
                status_code=response.status_code,
                # A 5xx to a write, or an earlier uncertain attempt, may
                # have applied it. A safe method applies nothing.
                outcome_unknown=prior_uncertain
                or (response.status_code >= 500 and method.upper() not in _SAFE_METHODS),
            ),
            None,
            log_outcome="retry",
        )
    return _Retry(delay, uncertain=response.status_code >= 500)


class _BodyBudget:
    """Counts a response body against the size cap and the deadline as it is read.

    The cap is a read budget, not a header assertion. The sync
    and async ``send`` share this counter, so only the chunk iteration differs.
    """

    __slots__ = ("_chunks", "_deadline", "_deadline_seconds", "_max_bytes", "_read", "_request")

    def __init__(
        self,
        *,
        request: httpx2.Request,
        max_bytes: int | None,
        deadline: float | None = None,
        deadline_seconds: float | None = None,
    ) -> None:
        """Start an empty budget for one response to ``request``."""
        self._request = request
        self._max_bytes = max_bytes
        self._deadline = deadline
        self._deadline_seconds = deadline_seconds
        self._chunks: list[bytes] = []
        self._read = 0

    def declared_violation(self, response: httpx2.Response) -> ResponseTooLargeError | None:
        """Return the error for a response that declares its own oversize.

        Args:
            response: The streamed response, before any body read.

        Returns:
            The error to raise once the response is closed, or ``None``.
        """
        declared = _declared_size_violation(response, self._max_bytes)
        if declared is None:
            return None
        return ResponseTooLargeError(
            f"Response for {self._request.method.upper()} {safe_url(self._request.url)} declares "
            f"Content-Length {declared} bytes, exceeding max_response_bytes={self._max_bytes}.",
            status_code=response.status_code,
        )

    def room(self) -> int:
        """Return how many decoded bytes one more chunk may hold without waste.

        One byte past the cap is enough for :meth:`add` to reject the body, so
        a decoder never needs to produce more than that.

        Returns:
            The bytes left under the cap plus one, or ``0`` for "unbounded".
        """
        if self._max_bytes is None:
            return 0
        return max(1, self._max_bytes - self._read + 1)

    def add(self, response: httpx2.Response, chunk: bytes) -> None:
        """Count one chunk.

        Args:
            response: The response being read.
            chunk: The bytes just read from it.

        Raises:
            ResponseTooLargeError: When the body passes the configured cap.
            DeadlineExceededError: When the request deadline passed while the
                body was still arriving.
        """
        self._read += len(chunk)
        # A read timeout restarts with every chunk, so a server that
        # trickles bytes held a sync caller far past request_deadline_seconds
        # (1 byte per 0.4 s under a 1.0 s deadline returned after 4.4 s). The
        # clock is checked between chunks. One read wait is the overshoot left.
        if self._deadline is not None and time.monotonic() >= self._deadline:
            raise _deadline_error(
                deadline_seconds=self._deadline_seconds,
                method=self._request.method,
                url=self._request.url,
                attempts=_ACTIVE_ATTEMPT.get(),
                outcome_unknown=True,
                status_code=response.status_code,
            )
        if self._max_bytes is not None and self._read > self._max_bytes:
            raise _too_large(
                read=self._read,
                max_bytes=self._max_bytes,
                method=self._request.method,
                url=self._request.url,
                status_code=response.status_code,
            )
        self._chunks.append(chunk)

    def body(self) -> bytes:
        """Return the bytes read so far."""
        return b"".join(self._chunks)


#: Statuses whose body HTTPX reads itself before the caller sees a response.
_HOP_STATUSES = frozenset({301, 302, 303, 307, 308, 401})


def _hop_too_large(request: httpx2.Request, max_bytes: int) -> ResponseTooLargeError:
    return ResponseTooLargeError(
        f"An intermediate response for {request.method.upper()} {safe_url(request.url)} "
        f"exceeded max_response_bytes={max_bytes}.",
    )


def _hop_decoder(response: httpx2.Response) -> Any:
    """Return the content decoder HTTPX will apply to ``response``'s body.

    The hop cap counted the encoded bytes, so a 16 KB gzip body that
    decodes to 16 MiB passed a 32 KiB cap. The final body is counted after
    decoding; hops now are too. The decoder comes from a throwaway response so
    its choice matches HTTPX's own (gzip, deflate, br, zstd, stacked
    encodings), which keeps the one private call in one place.
    """
    return httpx2.Response(response.status_code, headers=response.headers)._get_content_decoder()


def _count_decoded(
    pieces: Iterable[bytes], read: int, request: httpx2.Request, max_bytes: int
) -> int:
    """Add the decoded ``pieces`` to ``read``; raise once the total passes ``max_bytes``.

    httpx2's decoders yield the decompressed bytes in pieces rather than
    returning one string, so the count stops at the first piece over the cap
    instead of decoding the whole chunk first.
    """
    for piece in pieces:
        read += len(piece)
        if read > max_bytes:
            raise _hop_too_large(request, max_bytes)
    return read


class _CountedStream(httpx2.SyncByteStream):
    """A response body that raises once more than ``max_bytes`` decoded bytes arrive."""

    def __init__(self, inner: Any, request: httpx2.Request, max_bytes: int, decoder: Any) -> None:
        self._inner = inner
        self._request = request
        self._max_bytes = max_bytes
        self._decoder = decoder

    def __iter__(self) -> Iterator[bytes]:
        read = 0
        for chunk in self._inner:
            read = _count_decoded(self._decoder.decode(chunk), read, self._request, self._max_bytes)
            yield chunk
        _count_decoded(self._decoder.flush(), read, self._request, self._max_bytes)

    def close(self) -> None:
        self._inner.close()


class _AsyncCountedStream(httpx2.AsyncByteStream):
    """Async twin of :class:`_CountedStream`."""

    def __init__(self, inner: Any, request: httpx2.Request, max_bytes: int, decoder: Any) -> None:
        self._inner = inner
        self._request = request
        self._max_bytes = max_bytes
        self._decoder = decoder

    async def __aiter__(self) -> AsyncIterator[bytes]:
        read = 0
        async for chunk in self._inner:
            read = _count_decoded(self._decoder.decode(chunk), read, self._request, self._max_bytes)
            yield chunk
        _count_decoded(self._decoder.flush(), read, self._request, self._max_bytes)

    async def aclose(self) -> None:
        await self._inner.aclose()


class _HopCap(httpx2.BaseTransport):
    """Transport that bounds the bodies of redirect and 401 responses."""

    def __init__(self, inner: httpx2.BaseTransport, max_bytes: int) -> None:
        self._inner = inner
        self._max_bytes = max_bytes

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        response = self._inner.handle_request(request)
        if response.status_code in _HOP_STATUSES:
            response.stream = _CountedStream(
                response.stream, request, self._max_bytes, _hop_decoder(response)
            )
        return response

    def close(self) -> None:
        self._inner.close()

    def __getattr__(self, name: str) -> Any:
        # Code that inspects the transport (its pool, its TLS context) still
        # reaches the one HTTPX built.
        return getattr(self._inner, name)


class _AsyncHopCap(httpx2.AsyncBaseTransport):
    """Async twin of :class:`_HopCap`."""

    def __init__(self, inner: httpx2.AsyncBaseTransport, max_bytes: int) -> None:
        self._inner = inner
        self._max_bytes = max_bytes

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        response = await self._inner.handle_async_request(request)
        if response.status_code in _HOP_STATUSES:
            response.stream = _AsyncCountedStream(
                response.stream, request, self._max_bytes, _hop_decoder(response)
            )
        return response

    async def aclose(self) -> None:
        await self._inner.aclose()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


class _LoopBinding:
    """The event loop whose connections an async connection pool holds."""

    __slots__ = ("first_loop",)

    def __init__(self) -> None:
        self.first_loop: weakref.ReferenceType[asyncio.AbstractEventLoop] | None = None


class _SharedTransport(httpx2.BaseTransport):
    """A client's handle on the shared sync pool; closing the client leaves the pool open."""

    def __init__(self, pool: httpx2.BaseTransport) -> None:
        self._inner = pool

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        return self._inner.handle_request(request)

    def close(self) -> None:
        # Every HTTPX client of one SVIClient sends through this pool, and
        # each closes its transport when it is closed. Closing one service client
        # would have closed the connections of all the others.
        # SharedConnectionPool.close closes the pool once.
        return None

    def __getattr__(self, name: str) -> Any:
        # Code that inspects the transport (its pool, its TLS context) still
        # reaches the one the SDK built.
        return getattr(self._inner, name)


class _SharedAsyncTransport(httpx2.AsyncBaseTransport):
    """Async twin of :class:`_SharedTransport`, carrying the pool's loop binding."""

    def __init__(self, pool: httpx2.AsyncBaseTransport, loop_binding: _LoopBinding) -> None:
        self._inner = pool
        self.loop_binding = loop_binding

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        return await self._inner.handle_async_request(request)

    async def aclose(self) -> None:
        # See _SharedTransport.close.
        return None

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


class SharedConnectionPool:
    """The sync and async connection pools that the HTTPX clients of one SVIClient share.

    Either side is ``None`` when the caller's HTTPX arguments need each client
    to build its own transport: a ``transport``, ``mounts`` or ``proxy``
    argument, or a proxy HTTPX would take from the environment.

    Args:
        sync_transport: The shared sync pool, or ``None`` for per-client pools.
        async_transport: The shared async pool, or ``None`` for per-client pools.
    """

    def __init__(
        self,
        *,
        sync_transport: httpx2.HTTPTransport | None,
        async_transport: httpx2.AsyncHTTPTransport | None,
    ) -> None:
        """Wrap the two pools; see the class docstring for arguments."""
        self._sync = sync_transport
        self._async = async_transport
        self._sync_handle = None if sync_transport is None else _SharedTransport(sync_transport)
        self._async_handle = (
            None
            if async_transport is None
            else _SharedAsyncTransport(async_transport, _LoopBinding())
        )
        self._sync_closed = False
        self._async_closed = False

    @property
    def sync_transport(self) -> httpx2.BaseTransport | None:
        """The non-closing handle each sync client sends through, or ``None`` when not shared."""
        return self._sync_handle

    @property
    def async_transport(self) -> httpx2.AsyncBaseTransport | None:
        """The non-closing handle each async client sends through, or ``None`` when not shared."""
        return self._async_handle

    def close(self) -> None:
        """Close the shared sync pool; a second call does nothing."""
        if self._sync is None or self._sync_closed:
            return
        self._sync_closed = True
        self._sync.close()

    async def aclose(self) -> None:
        """Close the shared async pool; a second call does nothing."""
        if self._async is None or self._async_closed:
            return
        self._async_closed = True
        await self._async.aclose()


class _RetryingMixin:
    """State and per-attempt bookkeeping shared by the two retrying clients.

    Everything here is synchronous and identical for both twins. The
    clients themselves keep only what has to await: ``send``, ``request``, the
    loop and ``_sleep``.
    """

    #: Word placed in the DEBUG retry line so the twin is identifiable.
    _LOG_KIND = ""

    #: Whether the client's connections belong to one event loop.
    _LOOP_BOUND = False
    _loop_binding: _LoopBinding | None = None

    def __init__(
        self,
        *,
        max_retries: int,
        retry_statuses: frozenset[int],
        retry_methods: frozenset[str],
        retry_backoff_seconds: float,
        service_name: str | None = None,
        http_logging_config: HTTPLoggingConfig | None = None,
        # Optional wall-clock deadline across the entire retry loop.
        request_deadline_seconds: float | None = None,
        # Optional cap on declared response Content-Length.
        max_response_bytes: int | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize the retrying client with its retry policy and limits."""
        cast(Any, super()).__init__(**kwargs)
        transport = kwargs.get("transport")
        # Clients that send through one shared async pool share its
        # connections, so they share the loop those connections belong to. A
        # client with its own pool keeps a binding of its own.
        self._loop_binding = (
            transport.loop_binding
            if isinstance(transport, _SharedAsyncTransport)
            else _LoopBinding()
        )
        self._service_name = service_name
        self._http_logging_config = http_logging_config or HTTPLoggingConfig()
        self._request_deadline_seconds = request_deadline_seconds
        self._max_response_bytes = max_response_bytes
        if max_response_bytes is not None:
            self._cap_internal_reads(max_response_bytes)
        # C13-7: the one copy of the retry settings. The loop bound, the debug
        # line and _decide all read it, so they cannot disagree.
        self._policy = _Policy(
            max_retries=max_retries,
            retry_statuses=frozenset(retry_statuses),
            retry_methods=frozenset(method.upper() for method in retry_methods),
            backoff_seconds=retry_backoff_seconds,
            deadline_seconds=request_deadline_seconds,
        )

    def _cap_internal_reads(self, max_bytes: int) -> None:
        """Count the bodies HTTPX reads on its own against ``max_bytes``.

        Args:
            max_bytes: The response size cap.
        """
        # The cap wrapped send(), but HTTPX reads a redirect hop's body
        # and a 401's body itself, inside send(), before re-authenticating or
        # following. Those bodies were read whole whatever their size. The
        # transport now counts them; the final body keeps its own budget.
        client = cast(Any, self)
        wrapper = _AsyncHopCap if isinstance(self, httpx2.AsyncClient) else _HopCap
        client._transport = wrapper(client._transport, max_bytes)
        client._mounts = {
            pattern: None if transport is None else wrapper(transport, max_bytes)
            for pattern, transport in client._mounts.items()
        }

    def _body_budget(self, request: httpx2.Request, *, stream: bool) -> _BodyBudget | None:
        """Return the read budget for this response, or ``None`` for HTTPX's own read."""
        deadline = _ACTIVE_DEADLINE.get()
        if stream or (self._max_response_bytes is None and deadline is None):
            return None
        return _BodyBudget(
            request=request,
            max_bytes=self._max_response_bytes,
            deadline=deadline,
            deadline_seconds=self._request_deadline_seconds,
        )

    def _ensure_usable(self, method: str, url: str | httpx2.URL) -> None:
        """Refuse a request this client can no longer send, as an SDK error.

        Args:
            method: HTTP method of the request.
            url: URL of the request, for the message.

        Raises:
            ClientClosedError: When the client was closed.
            EventLoopChangedError: When an async client is used on a second
                event loop.
        """
        # HTTPX raises a bare RuntimeError for both cases, which escaped
        # `except SVIError`, including from a Document kept after client.close().
        if cast(Any, self).is_closed:
            raise ClientClosedError(
                f"{method.upper()} {safe_url(str(self._display_url(url)))} was not sent: "
                "the client is closed. Create a new SVIClient, and fetch any "
                "document or handle again from it."
            )
        if not self._LOOP_BOUND:
            return
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            return
        binding = self._loop_binding
        if binding is None:
            binding = self._loop_binding = _LoopBinding()
        if binding.first_loop is None:
            binding.first_loop = weakref.ref(running)
            return
        if binding.first_loop() is not running:
            # The second asyncio.run() on one client failed every call
            # with `RuntimeError: Event loop is closed` from the pooled connection.
            raise EventLoopChangedError(
                f"{method.upper()} {safe_url(str(self._display_url(url)))} was not sent: "
                "this client was first used on a different event loop, and its "
                "connections belong to that loop. Create one SVIClient per event "
                "loop, or make every call inside one asyncio.run()."
            )

    def _intercepted(
        self, method: str, url: str | httpx2.URL, kwargs: Mapping[str, Any]
    ) -> httpx2.Response | None:
        """Hand a ``request()`` call to the active interceptor, if there is one.

        The request is built the way HTTPX would send it, so the interceptor
        sees the headers the wire carries (the client's defaults, the user
        agent and the operation's own) and the encoded body of a ``data=`` or
        ``files=`` call. The URL, query and JSON body are passed as the
        operation gave them, so the preview keeps their original values.

        Args:
            method: HTTP method as handed to ``request``.
            url: URL as handed to ``request``.
            kwargs: Keyword arguments as handed to ``request``.

        Returns:
            The interceptor's response, or ``None`` when nothing intercepts.
        """
        interceptor = _REQUEST_INTERCEPTOR.get()
        if interceptor is None:
            return None
        # Only the operation's own kwargs reached the preview, so a curl
        # rendered from it lacked default_headers, User-Agent and Accept, and a
        # data= or files= body was shown as no body at all.
        built = cast(Any, self).build_request(
            method, url, **{key: kwargs[key] for key in _BUILD_REQUEST_KWARGS if key in kwargs}
        )
        if "files" in kwargs:
            # A multipart body is rendered on send. Render it now: nothing is
            # sent, and HTTPX rewinds a file object before each rendering.
            built.read()
        return interceptor.intercept(
            method=method,
            url=str(url),
            params=kwargs.get("params"),
            headers=_preview_headers(built),
            json=kwargs.get("json"),
            base_url=str(cast(Any, self).base_url).rstrip("/"),
            content=_request_content(built),
        )

    def _intercepted_send(self, request: httpx2.Request) -> httpx2.Response | None:
        """Hand a direct ``send()`` or ``stream()`` call to the active interceptor.

        Args:
            request: The built request.

        Returns:
            The interceptor's response, or ``None`` when nothing intercepts.
        """
        interceptor = _REQUEST_INTERCEPTOR.get()
        if interceptor is None:
            return None
        return interceptor.intercept(
            method=request.method,
            url=str(request.url),
            params=None,
            headers=_preview_headers(request),
            json=None,
            base_url=str(cast(Any, self).base_url).rstrip("/"),
            content=_request_content(request),
        )

    def _build_redirect_request(
        self, request: httpx2.Request, response: httpx2.Response
    ) -> httpx2.Request:
        """Build the next request of a redirect, refusing a plaintext body resend.

        Args:
            request: The request that produced the redirect.
            response: The redirect response.

        Returns:
            The request HTTPX will send next.

        Raises:
            InvalidBaseURLError: When the redirect would resend a request body
                from ``https://`` to ``http://`` on a host that is not loopback.
                Nothing has been sent to that host.
        """
        redirected = cast(
            httpx2.Request, cast(Any, super())._build_redirect_request(request, response)
        )
        # Credentials were stripped on this downgrade, but a 307
        # or 308 keeps the method and body, so an opted-in follow_redirects sent
        # the body itself in plaintext to whatever http:// host the server named.
        if (
            request.url.scheme == "https"
            and redirected.url.scheme == "http"
            and not _is_loopback_host(redirected.url.host)
            and _carries_body(redirected)
        ):
            raise InvalidBaseURLError(
                f"{response.status_code} redirect from {safe_url(request.url)} to "
                f"{safe_url(redirected.url)} would resend the request body over plaintext "
                "HTTP. Refused; nothing was sent to that URL."
            )
        return redirected

    def _redirect_headers(
        self, request: httpx2.Request, url: httpx2.URL, method: str
    ) -> httpx2.Headers:
        """Return redirect headers with cross-origin credentials removed.

        Args:
            request: The request that produced the redirect.
            url: Target URL of the redirect.
            method: Method the redirect request will use.

        Returns:
            Headers for the redirect request.
        """
        headers = cast(httpx2.Headers, cast(Any, super())._redirect_headers(request, url, method))
        return _strip_cross_origin_credentials(
            headers,
            original=request.url,
            target=url,
            # The operator's effective vocabulary, not the module default.
            vocabulary=self._http_logging_config.redacted_headers,
        )

    def _display_url(self, url: str | httpx2.URL) -> str | httpx2.URL:
        """Return the absolute request URL when the client can resolve one.

        Generated operations pass service-relative paths, which alone do not
        tell an operator which tenant failed.

        Args:
            url: URL as handed to ``request``.

        Returns:
            The absolute URL, or ``url`` unchanged when it cannot be merged.
        """
        try:
            return cast(httpx2.URL, cast(Any, self)._merge_url(url))
        except Exception:  # noqa: BLE001 - display only; never mask the failure
            return url

    def _request_headers(self, kwargs: Mapping[str, Any]) -> dict[str, str]:
        headers = dict(cast(Any, self).headers)
        request_headers = kwargs.get("headers")
        if isinstance(request_headers, Mapping):
            headers.update({str(key): str(value) for key, value in request_headers.items()})
        # Authorization is added by httpx2 auth flow AFTER this
        # snapshot is taken, so it should never appear here. Pop defensively
        # (case-insensitive) so a future refactor moving logging into an
        # httpx2 event hook cannot silently leak the bearer header.
        for key in [k for k in headers if k.lower() == "authorization"]:
            headers.pop(key, None)
        return headers

    def _begin_attempt(
        self,
        method: str,
        url: str | httpx2.URL,
        kwargs: Mapping[str, Any],
        *,
        attempt: int,
        deadline: float | None,
        prior_uncertain: bool = False,
    ) -> tuple[Mapping[str, Any], float | None]:
        """Log one attempt and bound its timeouts by the budget that is left.

        Args:
            method: HTTP method of the request.
            url: URL as handed to ``request``.
            kwargs: Keyword arguments for the request.
            attempt: Zero-based index of the attempt about to start.
            deadline: Absolute ``time.monotonic()`` deadline, or ``None``.
            prior_uncertain: Whether an earlier attempt may have been applied.

        Returns:
            The kwargs for this attempt and the seconds left, ``None`` when no
            deadline applies.

        Raises:
            DeadlineExceededError: When the budget ran out before the attempt.
            ValidationError: When a per-call timeout disables a phase or is not
                a finite positive number.
        """
        if attempt == 0:
            _check_call_timeouts(kwargs)
        kwargs = _complete_extension_timeout(kwargs, cast(Any, self).timeout)
        # Only build the per-attempt header snapshot + case-insensitive
        # Authorization scan when HTTP logging is on. log_http_request
        # short-circuits on a disabled config, so computing the snapshot on
        # every attempt of every request is pure waste when logging is off.
        headers: Mapping[str, str] = (
            self._request_headers(kwargs) if self._http_logging_config.enabled else {}
        )
        log_http_request(
            logger,
            self._http_logging_config,
            service_name=self._service_name,
            method=method,
            url=url,
            attempt=attempt + 1,
            headers=headers,
            kwargs=kwargs,
        )
        _ACTIVE_ATTEMPT.set(attempt + 1)
        if deadline is None:
            return kwargs, None
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            # This exit reported outcome_unknown=False after a read
            # timeout or a 5xx on a write, when the retry was scheduled just
            # inside the deadline and the sleep woke late. The uncertainty must
            # survive the whole logical call.
            raise _deadline_error(
                deadline_seconds=self._request_deadline_seconds,
                method=method,
                url=self._display_url(url),
                attempts=attempt,
                outcome_unknown=prior_uncertain,
            )
        return _attempt_kwargs(kwargs, cast(Any, self).timeout, remaining), remaining

    def _interrupted(
        self,
        method: str,
        url: str | httpx2.URL,
        *,
        attempt: int,
        started: float,
        deadline: float | None,
        exc: TimeoutError | DeadlineExceededError,
    ) -> SVIError:
        """Type and log an attempt that a timeout cut short. It is never retried.

        The async loop read every builtin ``TimeoutError`` as its own
        wall-clock cap firing. With no deadline configured the caller got
        "Request deadline of Nones exhausted"; the sync loop let the builtin
        escape untyped. A ``TimeoutError`` is the deadline only when one is set
        and has passed. Anything else is a local failure the SDK did not cause
        and cannot place, so it reports ``outcome_unknown=True``.

        Args:
            method: HTTP method of the request.
            url: URL as handed to ``request``.
            attempt: Zero-based index of the attempt that was cut short.
            started: ``time.perf_counter()`` reading from before the attempt.
            deadline: Absolute ``time.monotonic()`` deadline, or ``None``.
            exc: The timeout, or the deadline failure raised while the body
                was read.

        Returns:
            The error to raise from ``exc``.
        """
        duration_ms = (time.perf_counter() - started) * 1000
        shown = self._display_url(url)
        error: SVIError
        if isinstance(exc, DeadlineExceededError):
            error = exc
        elif deadline is not None and time.monotonic() >= deadline:
            error = _deadline_error(
                deadline_seconds=self._request_deadline_seconds,
                method=method,
                url=shown,
                attempts=attempt + 1,
                outcome_unknown=True,
            )
        else:
            detail = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
            error = NetworkError(
                f"{method.upper()} {safe_url(shown)} stopped on attempt {attempt + 1} with a "
                f"local timeout that is not the request deadline. {detail}",
                outcome_unknown=True,
                method=method.upper(),
                url=safe_url(shown),
                attempts=attempt + 1,
            )
        log_http_transport_error(
            logger,
            self._http_logging_config,
            service_name=self._service_name,
            method=method,
            url=url,
            attempt=attempt + 1,
            duration_ms=duration_ms,
            error=exc,
            outcome="final:error",
        )
        return error

    def _settle_attempt(
        self,
        method: str,
        url: str | httpx2.URL,
        *,
        attempt: int,
        started: float,
        deadline: float | None,
        guarded: bool,
        prior_uncertain: bool,
        replayable: bool = True,
        exc: Exception | None = None,
        response: httpx2.Response | None = None,
    ) -> _Decision:
        """Decide what follows one finished attempt, and log it.

        Args:
            method: HTTP method of the request.
            url: URL as handed to ``request``.
            attempt: Zero-based index of the attempt that just finished.
            started: ``time.perf_counter()`` reading from before the attempt.
            deadline: Absolute ``time.monotonic()`` deadline, or ``None``.
            guarded: Whether the request must not be resent after an uncertain
                outcome.
            prior_uncertain: Whether an earlier attempt may have been applied.
            replayable: Whether a second send would carry the same body.
            exc: The failure the attempt raised, when it raised one.
            response: The response the attempt returned, when it returned one.

        Returns:
            The decision from :func:`_decide`.
        """
        duration_ms = (time.perf_counter() - started) * 1000
        attempt_number = attempt + 1
        decision = _decide(
            policy=self._policy,
            method=method,
            shown_url=self._display_url(url),
            attempt=attempt,
            guarded=guarded,
            deadline=deadline,
            now=time.monotonic(),
            exc=exc,
            response=response,
            # Looked up per call so a test can pin the jitter.
            jitter=_jittered,
            prior_uncertain=prior_uncertain,
            replayable=replayable,
        )
        if (
            isinstance(decision, _Return)
            and decision.prior_outcome_unknown
            and response is not None
        ):
            logger.warning(
                "DELETE %s returned 404 on attempt %s after an attempt whose outcome is "
                "unknown. The earlier attempt may have deleted the resource.",
                safe_url(url),
                attempt_number,
            )
            response.extensions[PRIOR_ATTEMPT_UNKNOWN_EXTENSION] = True
        if isinstance(decision, _Raise) and decision.tls_warning:
            logger.warning(
                "TLS error during %s %s; refusing to retry. "
                "Investigate certificate trust or pinning configuration: %s",
                method.upper(),
                safe_url(url),
                exc,
            )
        if exc is not None:
            log_http_transport_error(
                logger,
                self._http_logging_config,
                service_name=self._service_name,
                method=method,
                url=url,
                attempt=attempt_number,
                duration_ms=duration_ms,
                error=exc,
                outcome=decision.log_outcome,
            )
        elif response is not None:
            # This used to repeat the declared-size check and raise
            # its own ResponseTooLargeError with different wording. The budget
            # is now enforced in `send`, which runs before this loop sees
            # a response at all, so the branch was unreachable -- two messages
            # for one condition, one of them untested.
            log_http_response(
                logger,
                self._http_logging_config,
                service_name=self._service_name,
                method=method,
                url=url,
                attempt=attempt_number,
                response=response,
                duration_ms=duration_ms,
                outcome=decision.log_outcome,
            )
        if isinstance(decision, _Retry):
            logger.debug(
                "Retrying %s %s after %s%s on attempt %s/%s",
                method.upper(),
                safe_url(url),
                self._LOG_KIND,
                "transport error" if response is None else f"HTTP {response.status_code}",
                attempt_number,
                self._policy.max_retries + 1,
            )
        return decision


class RetryingClient(_RetryingMixin, httpx2.Client):
    """HTTPX client with retry handling for retryable SDK requests.

    Backoff is exponential with proportional jitter, and a ``Retry-After``
    header on a retryable response is honored when it asks for a longer wait.

    Args:
        max_retries: Maximum number of retry attempts after the initial call.
        retry_statuses: HTTP status codes that should trigger a retry.
        retry_methods: HTTP methods eligible for retry behavior.
        retry_backoff_seconds: Base backoff interval used for exponential
            sleeps between attempts.
        max_response_bytes: Optional cap on the response body, in bytes. A
            body that passes it raises ResponseTooLargeError.
        **kwargs: Additional arguments forwarded to ``httpx2.Client``.
    """

    # Retries ignored Retry-After. Nothing bounded the size of a response.

    def send(
        self,
        request: httpx2.Request,
        *,
        stream: bool = False,
        **kwargs: Any,
    ) -> httpx2.Response:
        """Send a request, bounding the body read when a cap is configured.

        With a cap configured the body is read in chunks and counted, so an
        oversize response is rejected before it is buffered whole, whether or
        not it declared a ``Content-Length``. The same chunked read runs when a
        request deadline is active, so the clock is checked between chunks.

        When neither a cap nor a deadline is active, or the caller asked for a
        stream, this is HTTPX's own behaviour unchanged.

        Args:
            request: The request to send.
            stream: Whether the caller wants to read the body itself.
            **kwargs: Remaining arguments forwarded to HTTPX.

        Returns:
            The response, fully read unless ``stream`` is set.

        Raises:
            ResponseTooLargeError: When the body passes the configured cap.
            DeadlineExceededError: When the deadline passed mid-body.
        """
        # ``max_response_bytes`` used to be checked against ``Content-Length``
        # *after* HTTPX had already buffered the whole body, so an accurately declared
        # oversize response was in memory before it was rejected, and a response with no
        # declared length was not bounded at all. Reading in chunks and counting makes the
        # cap a read budget rather than a header assertion.
        #
        # The same chunked read runs when a request deadline is active, so the
        # clock is checked between chunks.
        self._ensure_usable(request.method, request.url)
        # Answered before the auth flow runs, so a preview fetches no token.
        intercepted = self._intercepted_send(request)
        if intercepted is not None:
            return intercepted
        budget = self._body_budget(request, stream=stream)
        if budget is None:
            return super().send(request, stream=stream, **kwargs)

        response = super().send(request, stream=True, **kwargs)
        declared = budget.declared_violation(response)
        if declared is not None:
            _close_quietly(response)
            raise declared
        decoder = _bounded_decoder(response, budget)
        # The body iterator is held until the finally below. A loop over a bare
        # response.iter_raw() dropped it when the cap raised, and its own finally
        # closed the response first: a failing close became an "Exception ignored"
        # warning and _close_quietly found the response already closed.
        body = response.iter_bytes() if decoder is None else response.iter_raw()
        try:
            if decoder is None:
                for chunk in body:
                    budget.add(response, chunk)
            else:
                # Decoded in pieces the cap bounds; see _BoundedDecoder.
                try:
                    for raw in body:
                        for piece in decoder.decode(raw, budget.room):
                            budget.add(response, piece)
                    budget.add(response, decoder.flush())
                except zlib.error as exc:
                    raise httpx2.DecodingError(str(exc), request=request) from exc
        finally:
            _close_quietly(response)
        _attach_body(response, budget.body())
        return response

    def _sleep(self, delay: float) -> None:
        if delay > 0:
            time.sleep(delay)

    def request(
        self, method: str, url: str | httpx2.URL, *args: Any, **kwargs: Any
    ) -> httpx2.Response:
        """Send a request with retry/backoff behavior for configured failures.

        Args:
            method: HTTP method to send.
            url: Relative or absolute request URL.
            *args: Positional arguments forwarded to ``httpx2.Client.request``.
            **kwargs: Keyword arguments forwarded to ``httpx2.Client.request``.

        Returns:
            The final HTTP response after any retry attempts.

        Raises:
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            ValidationError: When the request itself cannot be sent.
            MalformedResponseError: When the response could not be read.
            DeadlineExceededError: When ``request_deadline_seconds`` was
                configured on the retry policy and the deadline elapsed before
                the next attempt could begin.
        """
        self._ensure_usable(method, url)
        # A preview in this context answers the call. Nothing is sent, and
        # no other thread or task is affected.
        intercepted = self._intercepted(method, url, kwargs)
        if intercepted is not None:
            return intercepted
        # Resolve one absolute deadline for the whole call and publish it,
        # so a nested client (token acquisition inside the auth flow) inherits it
        # instead of starting a fresh budget of its own.
        deadline = _resolve_deadline(self._request_deadline_seconds)
        token = _ACTIVE_DEADLINE.set(deadline)
        attempt_token = _ACTIVE_ATTEMPT.set(1)
        kwargs = _with_call_timeout(kwargs)
        try:
            return self._request_within_deadline(method, url, *args, deadline=deadline, **kwargs)
        finally:
            _ACTIVE_ATTEMPT.reset(attempt_token)
            _ACTIVE_DEADLINE.reset(token)

    @contextmanager
    def stream(
        self, method: str, url: str | httpx2.URL, **kwargs: Any
    ) -> Generator[httpx2.Response, None, None]:
        """Send a request and yield its response with the body unread.

        A stream is sent once: the retry loop and the response budget do not
        apply, so the caller bounds the body as it reads it.

        Args:
            method: HTTP method to send.
            url: Relative or absolute request URL.
            **kwargs: Keyword arguments forwarded to ``httpx2.Client.stream``.

        Yields:
            The response, open until the block ends.
        """
        # A stream ignored the per-call timeout that _call_timeout sets,
        # so a streamed export or download ran under the client-wide default
        # while the same request sent buffered got the caller's budget.
        with super().stream(method, url, **_with_call_timeout(kwargs)) as response:
            yield response

    def _request_within_deadline(
        self,
        method: str,
        url: str | httpx2.URL,
        *args: Any,
        deadline: float | None,
        **kwargs: Any,
    ) -> httpx2.Response:
        """Run the retry loop for one request under an absolute deadline."""
        # Decided once per request. The headers do not change per attempt.
        state: dict[str, Any] = {
            "deadline": deadline,
            "guarded": _is_guarded(method, kwargs),
            "prior_uncertain": False,
            "replayable": _replayable_body(kwargs),
        }
        if not state["replayable"]:
            kwargs = _mark_one_shot(kwargs)
        for attempt in range(self._policy.max_retries + 1):
            attempt_kwargs, _remaining = self._begin_attempt(
                method,
                url,
                kwargs,
                attempt=attempt,
                deadline=deadline,
                prior_uncertain=state["prior_uncertain"],
            )
            started = time.perf_counter()
            response: httpx2.Response | None = None
            try:
                response = super().request(method, url, *args, **attempt_kwargs)
            except (TimeoutError, DeadlineExceededError) as cut_short:
                error = self._interrupted(
                    method, url, attempt=attempt, started=started, deadline=deadline, exc=cut_short
                )
                # A deadline that fired mid-body is raised as itself;
                # chaining it from itself made ``__cause__`` a cycle.
                if error is cut_short:
                    raise
                raise error from cut_short
            except (httpx2.HTTPError, httpx2.InvalidURL, NetworkError) as raw_exc:
                decision = self._settle_attempt(
                    method, url, attempt=attempt, started=started, exc=raw_exc, **state
                )
            else:
                decision = self._settle_attempt(
                    method, url, attempt=attempt, started=started, response=response, **state
                )
            if isinstance(decision, _Return):
                # Only a response produces _Return, so one is always present.
                return cast(httpx2.Response, response)
            if response is not None:
                _close_quietly(response)
            if isinstance(decision, _Raise):
                raise decision.error from decision.cause
            state["prior_uncertain"] = state["prior_uncertain"] or decision.uncertain
            self._sleep(decision.delay)

        # Surface as SVIError subclass so catch-all handlers in
        # downstream products treat this like every other SDK transport error.
        # Reachable only by constructing the client with max_retries < 0;
        # SVIConfig rejects that, a direct constructor call does not.
        raise SVIError("retry loop exited unexpectedly")


class RetryingAsyncClient(_RetryingMixin, httpx2.AsyncClient):
    """Async HTTPX client with retry handling for retryable SDK requests.

    Backoff is exponential with proportional jitter, and a ``Retry-After``
    header on a retryable response is honored when it asks for a longer wait.

    Args:
        max_retries: Maximum number of retry attempts after the initial call.
        retry_statuses: HTTP status codes that should trigger a retry.
        retry_methods: HTTP methods eligible for retry behavior.
        retry_backoff_seconds: Base backoff interval used for exponential
            sleeps between attempts.
        max_response_bytes: Optional cap on the response body, in bytes. A
            body that passes it raises ResponseTooLargeError.
        **kwargs: Additional arguments forwarded to ``httpx2.AsyncClient``.
    """

    # See RetryingClient.

    _LOG_KIND = "async "
    _LOOP_BOUND = True

    async def send(
        self,
        request: httpx2.Request,
        *,
        stream: bool = False,
        **kwargs: Any,
    ) -> httpx2.Response:
        """Asynchronously send a request, bounding the body read.

        With a cap configured the body is read in chunks and counted, so an
        oversize response is rejected before it is buffered whole, whether or
        not it declared a ``Content-Length``. The same chunked read runs when a
        request deadline is active, so the clock is checked between chunks.

        When neither a cap nor a deadline is active, or the caller asked for a
        stream, this is HTTPX's own behaviour unchanged.

        Args:
            request: The request to send.
            stream: Whether the caller wants to read the body itself.
            **kwargs: Remaining arguments forwarded to HTTPX.

        Returns:
            The response, fully read unless ``stream`` is set.

        Raises:
            ResponseTooLargeError: When the body passes the configured cap.
            DeadlineExceededError: When the deadline passed mid-body.
        """
        # ``max_response_bytes`` used to be checked against ``Content-Length``
        # *after* HTTPX had already buffered the whole body, so an accurately declared
        # oversize response was in memory before it was rejected, and a response with no
        # declared length was not bounded at all. Reading in chunks and counting makes the
        # cap a read budget rather than a header assertion.
        #
        # The same chunked read runs when a request deadline is active, so the
        # clock is checked between chunks.
        self._ensure_usable(request.method, request.url)
        # Answered before the auth flow runs, so a preview fetches no token.
        intercepted = self._intercepted_send(request)
        if intercepted is not None:
            return intercepted
        budget = self._body_budget(request, stream=stream)
        if budget is None:
            return await super().send(request, stream=stream, **kwargs)

        response = await super().send(request, stream=True, **kwargs)
        declared = budget.declared_violation(response)
        if declared is not None:
            await _aclose_quietly(response)
            raise declared
        decoder = _bounded_decoder(response, budget)
        # Held until the finally below, as in the sync send.
        body = response.aiter_bytes() if decoder is None else response.aiter_raw()
        try:
            if decoder is None:
                async for chunk in body:
                    budget.add(response, chunk)
            else:
                # Decoded in pieces the cap bounds; see _BoundedDecoder.
                try:
                    async for raw in body:
                        for piece in decoder.decode(raw, budget.room):
                            budget.add(response, piece)
                    budget.add(response, decoder.flush())
                except zlib.error as exc:
                    raise httpx2.DecodingError(str(exc), request=request) from exc
        finally:
            await _aclose_quietly(response)
        _attach_body(response, budget.body())
        return response

    async def _sleep(self, delay: float) -> None:
        if delay > 0:
            await asyncio.sleep(delay)

    async def request(
        self, method: str, url: str | httpx2.URL, *args: Any, **kwargs: Any
    ) -> httpx2.Response:
        """Send a request asynchronously with retry/backoff behavior.

        Args:
            method: HTTP method to send.
            url: Relative or absolute request URL.
            *args: Positional arguments forwarded to ``httpx2.AsyncClient.request``.
            **kwargs: Keyword arguments forwarded to
                ``httpx2.AsyncClient.request``.

        Returns:
            The final HTTP response after any retry attempts.

        Raises:
            NetworkError: When the request failed before a complete response
                arrived and retries (if any) were exhausted.
            ServiceUnreachableError: When the service could not be reached.
            TLSError: When TLS negotiation or certificate validation failed.
            ValidationError: When the request itself cannot be sent.
            MalformedResponseError: When the response could not be read.
            DeadlineExceededError: When ``request_deadline_seconds`` was
                configured on the retry policy and the deadline elapsed before
                the next attempt could begin.
        """
        self._ensure_usable(method, url)
        # A preview in this context answers the call. Nothing is sent, and
        # no other thread or task is affected.
        intercepted = self._intercepted(method, url, kwargs)
        if intercepted is not None:
            return intercepted
        # Async parity; see the sync client for why the deadline is
        # published rather than recomputed per nested client.
        deadline = _resolve_deadline(self._request_deadline_seconds)
        token = _ACTIVE_DEADLINE.set(deadline)
        attempt_token = _ACTIVE_ATTEMPT.set(1)
        kwargs = _with_call_timeout(kwargs)
        try:
            return await self._request_within_deadline(
                method, url, *args, deadline=deadline, **kwargs
            )
        finally:
            _ACTIVE_ATTEMPT.reset(attempt_token)
            _ACTIVE_DEADLINE.reset(token)

    @asynccontextmanager
    async def stream(
        self, method: str, url: str | httpx2.URL, **kwargs: Any
    ) -> AsyncGenerator[httpx2.Response, None]:
        """Send a request asynchronously and yield its response with the body unread.

        Args:
            method: HTTP method to send.
            url: Relative or absolute request URL.
            **kwargs: Keyword arguments forwarded to ``httpx2.AsyncClient.stream``.

        Yields:
            The response, open until the block ends.
        """
        # Async parity with the sync client.
        async with super().stream(method, url, **_with_call_timeout(kwargs)) as response:
            yield response

    async def _request_within_deadline(
        self,
        method: str,
        url: str | httpx2.URL,
        *args: Any,
        deadline: float | None,
        **kwargs: Any,
    ) -> httpx2.Response:
        """Run the async retry loop for one request under an absolute deadline."""
        # Decided once per request. The headers do not change per attempt.
        state: dict[str, Any] = {
            "deadline": deadline,
            "guarded": _is_guarded(method, kwargs),
            "prior_uncertain": False,
            "replayable": _replayable_body(kwargs),
        }
        if not state["replayable"]:
            kwargs = _mark_one_shot(kwargs)
        for attempt in range(self._policy.max_retries + 1):
            attempt_kwargs, remaining = self._begin_attempt(
                method,
                url,
                kwargs,
                attempt=attempt,
                deadline=deadline,
                prior_uncertain=state["prior_uncertain"],
            )
            started = time.perf_counter()
            response: httpx2.Response | None = None
            try:
                # Async can hold a real wall-clock cap: the attempt is
                # cancelled when the budget runs out, whatever phase it is in.
                # asyncio.timeout(None) never fires.
                async with asyncio.timeout(remaining):
                    response = await super().request(method, url, *args, **attempt_kwargs)
            except (TimeoutError, DeadlineExceededError) as cut_short:
                error = self._interrupted(
                    method, url, attempt=attempt, started=started, deadline=deadline, exc=cut_short
                )
                # A deadline that fired mid-body is raised as itself;
                # chaining it from itself made ``__cause__`` a cycle.
                if error is cut_short:
                    raise
                raise error from cut_short
            except (httpx2.HTTPError, httpx2.InvalidURL, NetworkError) as raw_exc:
                decision = self._settle_attempt(
                    method, url, attempt=attempt, started=started, exc=raw_exc, **state
                )
            else:
                decision = self._settle_attempt(
                    method, url, attempt=attempt, started=started, response=response, **state
                )
            if isinstance(decision, _Return):
                # Only a response produces _Return, so one is always present.
                return cast(httpx2.Response, response)
            if response is not None:
                await _aclose_quietly(response)
            if isinstance(decision, _Raise):
                raise decision.error from decision.cause
            state["prior_uncertain"] = state["prior_uncertain"] or decision.uncertain
            await self._sleep(decision.delay)

        # Surface as SVIError subclass so catch-all handlers in
        # downstream products treat this like every other SDK transport error.
        # Reachable only by constructing the client with max_retries < 0;
        # SVIConfig rejects that, a direct constructor call does not.
        raise SVIError("retry loop exited unexpectedly")


def resolve_ssl_context(
    verify: bool | str | ssl.SSLContext,
    *,
    trust_env: bool = True,
) -> ssl.SSLContext:
    """Turn a ``verify_ssl`` setting into the one TLS context a client shares.

    ``True`` and ``False`` go through :func:`httpx2.create_ssl_context`, so the
    result is the context httpx2 would have built itself. For ``True`` that is
    the operating system's trust store (through ``truststore``), the
    ``SSL_CERT_FILE`` and ``SSL_CERT_DIR`` variables, and certificate and
    hostname checks on. No default is weakened.

    Args:
        verify: ``True`` to verify against the default trust store, ``False`` to
            skip verification, a path to a CA bundle file or directory, or a
            ready ``ssl.SSLContext``, which is returned unchanged.
        trust_env: Whether ``SSL_CERT_FILE`` and ``SSL_CERT_DIR`` are honoured
            when ``verify`` is ``True``.

    Returns:
        The TLS context to hand to every HTTPX client as ``verify=``.
    """
    if isinstance(verify, ssl.SSLContext):
        return verify
    if isinstance(verify, str):
        # HTTPX 0.28 deprecates a string here and warned once per client,
        # 16 times for one SVIClient. This is the replacement its warning names.
        if os.path.isdir(verify):
            return ssl.create_default_context(capath=verify)
        return ssl.create_default_context(cafile=verify)
    return httpx2.create_ssl_context(verify=verify, trust_env=trust_env)


def _takes_shared_context(httpx_args: Mapping[str, Any]) -> bool:
    """Say whether a client built with these HTTPX arguments uses the shared context.

    A caller's ``transport`` makes HTTPX ignore ``verify``, a caller's
    ``verify`` wins outright, ``cert`` would load a client certificate into a
    context other clients share, and ``trust_env=False`` asks for a trust store
    the shared context was not built from. Those clients keep the plain
    ``verify_ssl`` setting.
    """
    if any(name in httpx_args for name in ("transport", "verify", "cert")):
        return False
    return httpx_args.get("trust_env", True) is not False


def shared_ssl_context(config: SVIConfig) -> ssl.SSLContext | None:
    """Build the TLS context the clients of one configuration share.

    Args:
        config: Shared SDK runtime configuration.

    Returns:
        One context resolved from ``config.verify_ssl``, or ``None`` when no
        client of this configuration would use it, for example when both HTTPX
        argument sets carry a ``transport``.
    """
    if _takes_shared_context(config.sync_httpx_args) or _takes_shared_context(
        config.async_httpx_args
    ):
        return resolve_ssl_context(config.verify_ssl)
    return None


def _client_tls_args(
    config: SVIConfig,
    httpx_args: Mapping[str, Any],
    ssl_context: ssl.SSLContext | None,
) -> dict[str, Any]:
    """Merge a caller's HTTPX arguments with the ``verify`` value for one client.

    Args:
        config: Shared SDK runtime configuration.
        httpx_args: The caller's extra HTTPX client arguments.
        ssl_context: The shared TLS context, or ``None`` to pass
            ``config.verify_ssl`` as it is.

    Returns:
        Keyword arguments for the HTTPX client constructor. A ``verify`` inside
        ``httpx_args`` is kept.
    """
    merged = dict(httpx_args)
    if "verify" not in merged:
        shared = ssl_context is not None and _takes_shared_context(merged)
        merged["verify"] = ssl_context if shared else config.verify_ssl
    return merged


#: Arguments of an HTTPX client that it hands to the transport it builds.
_TRANSPORT_ARGS = ("verify", "cert", "trust_env", "http1", "http2")


def _environment_proxied(httpx_args: Mapping[str, Any]) -> bool:
    """Say whether HTTPX would route a client built with these arguments through an env proxy."""
    if httpx_args.get("trust_env", True) is False:
        return False
    # The same lookup HTTPX makes: urllib's view of the environment (and, on
    # macOS and Windows, the system proxy settings) for these three schemes.
    proxies = urllib.request.getproxies()
    return any(proxies.get(scheme) for scheme in ("http", "https", "all"))


def _unshared_reason(httpx_args: Mapping[str, Any]) -> str | None:
    """Name why clients built with these arguments need their own transports, if they do."""
    for name in ("transport", "mounts", "proxy"):
        if name in httpx_args:
            return f"its HTTPX arguments carry {name}="
    if _environment_proxied(httpx_args):
        return "a proxy is set in the environment"
    return None


def _effective_limits(config: SVIConfig, httpx_args: Mapping[str, Any]) -> httpx2.Limits:
    """Return the pool limits: ``SVIConfig.limits``, else the HTTPX argument, else HTTPX's own."""
    if config.limits is not None:
        return config.limits
    limits = httpx_args.get("limits")
    # HTTPX's own default, the one a client without ``limits=`` gets.
    return (
        limits
        if limits is not None
        else httpx2.Limits(max_connections=100, max_keepalive_connections=20)
    )


def build_shared_pool(
    config: SVIConfig,
    ssl_context: ssl.SSLContext | None,
) -> SharedConnectionPool:
    """Build the connection pools every HTTPX client of one SVIClient sends through.

    Each pool is built from the same arguments an HTTPX client would have
    passed to its own transport, so TLS, HTTP/2 and limits behave as before,
    except that ``limits`` now bounds the whole client instead of each of its
    service clients. A side whose HTTPX arguments carry ``transport``,
    ``mounts`` or ``proxy``, or that would pick up a proxy from the
    environment, is not shared: its clients build their own transports exactly
    as they did before.

    Args:
        config: Shared SDK runtime configuration.
        ssl_context: The TLS context the clients share, or ``None``.

    Returns:
        The pools, one side ``None`` where clients keep their own.
    """
    # Each of the 16 HTTPX clients of an SVIClient kept its own pool, so
    # one operation touching four services paid four TLS handshakes, and a
    # caller's ``limits=`` capped each pool, eight times what they asked for.
    sides: dict[str, Any] = {}
    for side, httpx_args, transport_cls in (
        ("sync", config.sync_httpx_args, httpx2.HTTPTransport),
        ("async", config.async_httpx_args, httpx2.AsyncHTTPTransport),
    ):
        reason = _unshared_reason(httpx_args)
        if reason is not None:
            sides[side] = None
            if config.limits is not None:
                # The caller asked for a cap across the client; say that
                # this configuration cannot give one rather than drop it quietly.
                logger.warning(
                    "SVIConfig.limits applies to each %s HTTPX client separately, not "
                    "across the SVIClient, because %s.",
                    side,
                    reason,
                )
            continue
        merged = _client_tls_args(config, httpx_args, ssl_context)
        sides[side] = transport_cls(
            **{name: merged[name] for name in _TRANSPORT_ARGS if name in merged},
            limits=_effective_limits(config, httpx_args),
        )
    return SharedConnectionPool(sync_transport=sides["sync"], async_transport=sides["async"])


def _client_args(
    config: SVIConfig,
    httpx_args: Mapping[str, Any],
    ssl_context: ssl.SSLContext | None,
    shared_transport: httpx2.BaseTransport | httpx2.AsyncBaseTransport | None,
) -> dict[str, Any]:
    """Return the HTTPX constructor arguments for one client, on the shared pool if there is one.

    Args:
        config: Shared SDK runtime configuration.
        httpx_args: The caller's extra HTTPX client arguments.
        ssl_context: The shared TLS context, or ``None``.
        shared_transport: The shared pool's handle, or ``None`` for a client
            that builds its own transport.

    Returns:
        Keyword arguments for the HTTPX client constructor.
    """
    merged = _client_tls_args(config, httpx_args, ssl_context)
    if shared_transport is not None:
        merged["transport"] = shared_transport
    elif config.limits is not None:
        merged["limits"] = config.limits
    return merged


def build_generated_client(
    generated_client_cls: GeneratedClientFactory[GeneratedClientT],
    *,
    config: SVIConfig,
    service_name: str,
    default_path: str,
    token_provider: TokenProvider | None = None,
    ssl_context: ssl.SSLContext | None = None,
    connection_pool: SharedConnectionPool | None = None,
) -> GeneratedClientT:
    """Instantiate and wire one generated client with shared runtime settings.

    Args:
        generated_client_cls: Generated client class to instantiate.
        config: Shared SDK runtime configuration.
        service_name: Logical service name used to resolve service URLs.
        default_path: Default path suffix used when no explicit service URL is set.
        token_provider: Optional token provider used for bearer auth.
        ssl_context: TLS context shared with the caller's other clients. When
            omitted, one context is resolved here for the sync and async pair.
        connection_pool: Connection pools shared with the caller's other
            clients. When omitted, the sync and async clients each build their
            own.

    Returns:
        A generated client configured with retrying sync and async HTTPX
        transports.
    """
    base_url = config.service_url(service_name, default_path)
    headers = config.headers()
    auth = BearerTokenAuth(token_provider) if token_provider is not None else None
    logger.debug("Building %s generated client for %s", service_name, safe_url(base_url))
    # Every HTTPX client built its own ssl.SSLContext, 16 per SVIClient,
    # which was 95% of construction time (39 ms against 2 ms with one context).
    if ssl_context is None:
        ssl_context = shared_ssl_context(config)

    generated_client = generated_client_cls(
        base_url=base_url,
        headers=headers,
        timeout=config.timeout,
        verify_ssl=config.verify_ssl,
        follow_redirects=config.follow_redirects,
        raise_on_unexpected_status=config.raise_on_unexpected_status,
    )

    sync_client = RetryingClient(
        base_url=base_url,
        headers=headers,
        timeout=config.timeout,
        follow_redirects=config.follow_redirects,
        auth=auth,
        max_retries=config.max_retries,
        retry_statuses=config.retry_statuses,
        retry_methods=config.retry_methods,
        retry_backoff_seconds=config.retry_backoff_seconds,
        # Forward the optional total-deadline cap so the retry loop can
        # short-circuit before exceeding the caller's budget.
        request_deadline_seconds=getattr(config, "request_deadline_seconds", None),
        # Forward the optional declared-response-size cap.
        max_response_bytes=getattr(config, "max_response_bytes", None),
        service_name=service_name,
        http_logging_config=config.http_logging_config(),
        **_client_args(
            config,
            config.sync_httpx_args,
            ssl_context,
            None if connection_pool is None else connection_pool.sync_transport,
        ),
    )
    async_client = RetryingAsyncClient(
        base_url=base_url,
        headers=headers,
        timeout=config.timeout,
        follow_redirects=config.follow_redirects,
        auth=auth,
        max_retries=config.max_retries,
        retry_statuses=config.retry_statuses,
        retry_methods=config.retry_methods,
        retry_backoff_seconds=config.retry_backoff_seconds,
        request_deadline_seconds=getattr(config, "request_deadline_seconds", None),
        max_response_bytes=getattr(config, "max_response_bytes", None),
        service_name=service_name,
        http_logging_config=config.http_logging_config(),
        **_client_args(
            config,
            config.async_httpx_args,
            ssl_context,
            None if connection_pool is None else connection_pool.async_transport,
        ),
    )

    generated_client.set_httpx_client(sync_client)
    generated_client.set_async_httpx_client(async_client)
    return generated_client


def close_generated_client(generated_client: Any) -> None:
    """Close the sync HTTPX client owned by a generated client wrapper.

    Args:
        generated_client: Generated client instance created by
            :func:`build_generated_client`.
    """
    generated_client.get_httpx_client().close()


async def aclose_generated_client(generated_client: Any) -> None:
    """Close the async HTTPX client owned by a generated client wrapper.

    Args:
        generated_client: Generated client instance created by
            :func:`build_generated_client`.
    """
    await generated_client.get_async_httpx_client().aclose()

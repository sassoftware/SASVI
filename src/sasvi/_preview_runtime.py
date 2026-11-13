# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Universal preview entry points for any handwritten SDK call.

This module gives :class:`sasvi.SVIClient` two methods that let users
capture the wire request *any* handwritten SDK call would fire without
actually firing it:

* :meth:`SVIClient.preview_next` is a context manager. Wrap any call.
* :meth:`SVIClient.preview` is functional sugar. Pass the callable and args.

Both work for *every* handwritten method that wraps a single generated
openapi-python-client endpoint, across every domain (search, documents,
alerts, workflows, admin, insights, reference_lists). The capture is a request
interceptor held in a ``ContextVar`` that every SDK retrying client consults
before it sends, so there is no per-domain wiring, the shared clients are
never modified, and a preview in one thread or task does not touch the
requests of another.

Side effects (validation, ID minting, body normalization) still run. That is
deliberate, so the preview reflects what the live call would send. The HTTP
request itself never goes out: the capture records the first request and
hands back a stand-in empty response so the method keeps running, which is
what lets a genuine second request be detected.

Multi-call methods (bulk operations, fetch-then-update flows) raise
:class:`PreviewMultiCallError` on the second request, with a hint to use
the explicit ``*_preview`` method for that operation. Because the captured
first request resolves to a stand-in empty response, a method that fires a
second request *only conditionally* (e.g. a fallback on an empty result)
can also raise this even though it is single-call against a real response.
A method whose first request is a prerequisite read (entity metadata, a
lock, an ETag) and which then fails on the stand-in answer never reaches its
second request; it raises :class:`PreviewIncompleteError` instead, so the
read is never presented as the write.
"""

from __future__ import annotations

import inspect
import json as _json
import logging
import threading
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from contextvars import Token
from typing import Any
from urllib.parse import urlparse

import httpx2

from ._preview import RequestPreview
from ._runtime import _REQUEST_INTERCEPTOR, RequestInterceptor
from .errors import (
    PreviewIncompleteError,
    PreviewMultiCallError,
    PreviewNotCapturedError,
    SVIError,
    ValidationError,
)

logger = logging.getLogger(__name__)

__all__ = [
    "PreviewCapture",
    "PreviewIncompleteError",
    "PreviewMultiCallError",
    "PreviewNotCapturedError",
    "preview_call",
    "preview_session",
]


# ---------------------------------------------------------------------------
# Public errors
# ---------------------------------------------------------------------------

# The two preview errors were defined only here, in a private module, so
# `from sasvi.errors import PreviewMultiCallError` (the import the FAQ implied)
# raised ImportError. They live in sasvi.errors now and are re-exported here
# for callers that imported them from this module.
# PreviewIncompleteError lives there too and is re-exported from this module.


# ---------------------------------------------------------------------------
# Internal sentinel
# ---------------------------------------------------------------------------

#: A captured request with one of these methods is a read, never the write a
#: caller previews.
_READ_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


class _CapturedRequest(BaseException):
    """Sentinel raised by the preview httpx2 client to short-circuit the call.

    Inherits from ``BaseException`` (not ``Exception``) so handwritten
    try/except blocks for ``Exception`` don't swallow it before it
    reaches the preview context manager.

    Retained for backward compatibility: the capture path now returns a
    stand-in response for the first request (see :meth:`PreviewCapture.intercept`)
    rather than raising this, but :func:`preview_session` still tolerates
    it so external code that raises it keeps working.
    """


class _MultiCallDetected(BaseException):
    """Sentinel raised on the *second* captured request in a preview block.

    A handwritten method that fires a second HTTP request is a
    genuine multi-call method. This inherits from ``BaseException`` (not
    ``Exception``) so a handwritten ``except Exception`` block around the
    call (common in bulk-upsert loops) can't swallow the signal before it
    reaches :func:`preview_session`, which converts it into the public
    :class:`PreviewMultiCallError`.
    """


# ---------------------------------------------------------------------------
# Capture object yielded by preview_session()
# ---------------------------------------------------------------------------

#: Marks the stand-in response. The generated ``checked_parse`` reads this key
#: by its string name, because generated code imports nothing from ``sasvi``.
PREVIEW_STUB_EXTENSION = "sasvi_preview_stub"


class PreviewCapture:
    """Holds the :class:`RequestPreview` produced by a preview block.

    It is also the request interceptor for the block: the retrying clients
    hand it every request made in the block's context, and it records the
    first one and answers with a stand-in response.
    """

    # The capture patched the shared clients, so a preview in one thread swallowed the

    # requests of another.

    __slots__ = ("captured", "_extra_calls", "_lock", "_closed", "_outer")

    def __init__(self) -> None:
        """Initialize an empty capture with no request recorded yet."""
        self.captured: RequestPreview | None = None
        self._extra_calls: int = 0
        # Tasks and to_thread calls started inside the block share this capture,
        # so check-then-record has to be one step.
        self._lock = threading.Lock()
        self._closed = False
        self._outer: RequestInterceptor | None = None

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
        """Record the first request of the block and answer it with a stand-in.

        The first request is recorded and a stand-in response is returned
        so the previewed method keeps running. A second request stops the
        block, which then raises :class:`PreviewMultiCallError`.

        Args:
            method: HTTP method of the request.
            url: Relative or absolute URL as the caller passed it.
            params: Query parameters of the operation, or ``None``.
            headers: Headers of the operation, or ``None``.
            json: JSON body of the operation, or ``None``.
            base_url: Base URL of the client that received the request.
            content: Raw body of the operation, or ``None``.

        Returns:
            An empty ``418`` response marked as a preview stand-in.

        Raises:
            SVIError: When the preview block has already ended. A task started
                inside the block keeps the block's context, and its request is
                refused rather than dropped without a word.
        """
        # The first request used to abort the method, so a genuine second request was never
        # seen.
        if self._closed:
            raise SVIError(
                f"{method.upper()} {url} was not sent: it ran in the context of a "
                "preview block that has already ended. A task or thread started "
                "inside preview_next() keeps previewing. Start it outside the block."
            )

        # Decompose the URL into base + path + query.
        parsed = urlparse(url)
        if parsed.scheme:
            base_url = f"{parsed.scheme}://{parsed.netloc}"
            path = parsed.path
        else:
            path = url if url.startswith("/") else f"/{url}"

        # Never record Authorization, whatever case a caller wrote it in.
        resolved_headers = (
            {key: value for key, value in headers.items() if str(key).lower() != "authorization"}
            if isinstance(headers, Mapping)
            else {}
        )
        body_json, body_content = _captured_body(json, content, resolved_headers)
        preview = RequestPreview(
            method=method.upper(),
            base_url=base_url,
            path=path,
            query_params=_captured_query(url, base_url, params),
            headers=resolved_headers,
            body_dict=dict(body_json) if isinstance(body_json, dict) else None,
            body_model=None,
            body_json=body_json,
            body_content=body_content,
        )

        with self._lock:
            if self.captured is not None:
                self._extra_calls += 1
                raise _MultiCallDetected()
            self.captured = preview
        return _stub_response(httpx2.Request(method.upper(), f"{base_url}{path}"))


def _captured_query(url: str, base_url: str, params: Any) -> dict[str, Any]:
    """Return the query a request would carry: inline and explicit, repeats kept.

    Args:
        url: URL as the caller passed it, possibly with a query string.
        base_url: Base URL of the client, for a relative ``url``.
        params: Explicit query parameters, or ``None``.

    Returns:
        Parameter names to a value, or to a list of values when repeated.
    """
    # The query string of the URL was dropped, and a list value was
    # stored as one item. HTTPX builds the query the request would send, so the
    # preview reads it from there.
    absolute = (
        url if urlparse(url).scheme else f"{base_url}{url if url.startswith('/') else '/' + url}"
    )
    try:
        built = httpx2.Request("GET", absolute, params=params if params else None)
    except (TypeError, ValueError):
        return dict(params) if isinstance(params, Mapping) else {}
    query: dict[str, Any] = {}
    for key, value in built.url.params.multi_items():
        if key not in query:
            query[key] = value
        elif isinstance(query[key], list):
            query[key].append(value)
        else:
            query[key] = [query[key], value]
    # Keep the caller's own value (an int, a bool) where it encodes to what the
    # URL carries, so the preview matches one built from the operation itself.
    explicit = params if isinstance(params, Mapping) else {}
    for key, value in explicit.items():
        if key in query and _encoded(value) == query[key]:
            query[key] = value
    return query


def _encoded(value: Any) -> Any:
    if isinstance(value, list | tuple):
        return [_encoded(item) for item in value]
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _captured_body(json: Any, content: Any, headers: Mapping[str, Any]) -> tuple[Any, bytes | None]:
    """Return the JSON body, or the raw bytes of a body that is not JSON.

    Args:
        json: JSON body as the caller passed it, or ``None``.
        content: Raw body as the caller passed it, or ``None``.
        headers: The request headers, for the content type.

    Returns:
        ``(body_json, body_content)``; at most one is set. A streamed body is
        not read, so it is reported as neither.
    """
    # Only a dict body was kept, so a JSON Patch array, workflows.start's
    # context list and every content= body vanished from the preview.
    if json is not None:
        return json, None
    if isinstance(content, str):
        content = content.encode()
    if not isinstance(content, bytes | bytearray) or not content:
        return None, None
    raw = bytes(content)
    content_type = next(
        (str(value) for key, value in headers.items() if str(key).lower() == "content-type"), ""
    )
    if "json" in content_type.lower() or not content_type:
        try:
            return _json.loads(raw), None
        except (ValueError, UnicodeDecodeError):
            pass
    return None, raw


def _stub_response(request: httpx2.Request) -> httpx2.Response:
    """Return a benign stand-in response for a captured request.

    The previewed method must keep running after its first request
    (so a genuine second request can be detected), which means the capture
    has to hand a response back to the generated wrapper. A ``418`` status
    sits outside every generated ``_parse_response`` branch on purpose.

    The ``sasvi_preview_stub`` extension makes the generated
    ``checked_parse`` resolve it to ``None``. The session used to switch
    ``raise_on_unexpected_status`` off on the shared generated clients instead,
    which also silenced undocumented statuses for every other thread.

    Args:
        request: The request the stand-in answers.

    Returns:
        An empty ``httpx2.Response`` with an unhandled status code.
    """
    return httpx2.Response(
        status_code=418, request=request, extensions={PREVIEW_STUB_EXTENSION: True}
    )


# ---------------------------------------------------------------------------
# Session orchestration
# ---------------------------------------------------------------------------


def _leave(capture: PreviewCapture, token: Token[RequestInterceptor | None]) -> None:
    """Uninstall ``capture`` and leave no ended capture installed behind it."""
    capture._closed = True
    try:
        _REQUEST_INTERCEPTOR.reset(token)
    except ValueError as exc:
        # The block was left in a different context than it was entered in
        # (a generator resumed from another task). The token is useless there.
        logger.debug("preview: could not reset the interceptor token, clearing it: %r", exc)
        _REQUEST_INTERCEPTOR.set(None)
    # Sessions left out of order (A in, B in, A out, B out) would restore A's
    # ended capture, and every later request in this context would be answered
    # by it instead of being sent.
    current = _REQUEST_INTERCEPTOR.get()
    while isinstance(current, PreviewCapture) and current._closed:
        current = current._outer
        _REQUEST_INTERCEPTOR.set(current)


@contextmanager
def preview_session(api_namespace: Any = None) -> Generator[PreviewCapture, None, None]:
    """Context manager: capture the first request made in the calling context.

    The capture is installed in a ``ContextVar``, so it is scoped to the
    caller. Other threads and other tasks keep sending real requests. Tasks and
    ``asyncio.to_thread`` calls started inside the block copy its context and
    share its capture. A nested session shadows the outer one until it exits.
    Every SDK retrying client used in the context is covered, including
    ``client.custom`` and the SAS Logon token clients, so nothing is sent and
    no token is fetched.

    Args:
        api_namespace: Ignored. Kept so existing positional callers still work.

    Yields:
        A :class:`PreviewCapture` whose ``.captured`` becomes the
        :class:`RequestPreview` of the first HTTP request made in the block.

    Raises:
        PreviewMultiCallError: When the block makes a second request.
        PreviewIncompleteError: When the block captured a read and then
            raised before making the request it was asked about.
    """
    # See PreviewCapture.
    del api_namespace
    capture = PreviewCapture()
    capture._outer = _REQUEST_INTERCEPTOR.get()
    token = _REQUEST_INTERCEPTOR.set(capture)

    try:
        try:
            yield capture
        except _MultiCallDetected:
            # A second request fired — a genuine multi-call method.
            raise PreviewMultiCallError(
                "Preview captured one request but the SDK method tried to fire "
                "a second. Multi-call methods (bulk operations, fetch-then-update "
                "flows) can't be previewed with the universal preview_next() / "
                "preview() entry points. Note a method that fires a second "
                "request only conditionally, such as a fallback when the first "
                "response is empty, can also trip this, because the captured "
                "first request returns a stand-in empty response under preview. "
                "Use the explicit *_preview method for that operation if it "
                "exists, or invoke the single underlying API call you want to "
                "inspect."
            ) from None
        except _CapturedRequest:
            # Legacy short-circuit signal — tolerated for compatibility.
            pass
        except Exception as exc:
            # After the request is captured, the method keeps running
            # and may raise while post-processing the stand-in response (it
            # tries to read a body we never sent). The request itself was
            # already captured, so surface the preview rather than that
            # downstream noise. If nothing was captured the error is genuine
            # (e.g. the call failed before firing) — re-raise it.
            if capture.captured is None:
                raise
            captured = capture.captured
            if captured.method in _READ_METHODS:
                # Document.update reads entity metadata, then takes a
                # lock, then sends the PATCH. Under preview the read got the
                # stand-in answer, the update raised while validating against
                # it, and this branch returned the GET as the request update
                # "would send", with no signal above DEBUG. A captured read
                # followed by a failure means the write was never built.
                raise PreviewIncompleteError(
                    f"Preview captured {captured.method} {captured.path} and the "
                    f"method then raised {type(exc).__name__}: {exc}. That read is "
                    "a prerequisite of the operation, not the operation itself, "
                    "so there is no request to show. Use the explicit *_preview "
                    "method for this operation if one exists, or preview the "
                    "single underlying API call. The captured read is on "
                    "`.captured`.",
                    captured=captured,
                ) from exc
            # A captured write that raises afterwards (its wrapper tried to
            # read a body the stand-in never carried) is still the right
            # answer. Log the error at DEBUG so a genuine post-capture defect
            # is not fully invisible to a developer inspecting a preview.
            logger.debug(
                "preview: ignoring post-capture error while previewing "
                "(request already captured): %r",
                exc,
            )
    finally:
        _leave(capture, token)


def preview_call(
    api_namespace: Any, callable_: Callable[..., Any], *args: Any, **kwargs: Any
) -> RequestPreview:
    """Functional sugar around :func:`preview_session`.

    Calls ``callable_(*args, **kwargs)`` inside a preview session and
    returns the captured :class:`RequestPreview`.

    Args:
        api_namespace: Ignored. Kept so existing positional callers still work.
        callable_: The sync SDK method or bound callable to preview.
        *args: Positional arguments forwarded to ``callable_``.
        **kwargs: Keyword arguments forwarded to ``callable_``.

    Returns:
        The :class:`RequestPreview` of the request the call would send.

    Raises:
        ValidationError: When ``callable_`` is a coroutine function such as an
            ``*_async`` method; await it inside ``preview_next()`` instead.
        PreviewNotCapturedError: When the call completed without firing any
            HTTP request.
        PreviewMultiCallError: When the call fired a second request.
        PreviewIncompleteError: When the call captured a read and then failed.
    """
    with preview_session(api_namespace) as capture:
        result = callable_(*args, **kwargs)
        if inspect.isawaitable(result):
            # An *_async method returned its coroutine unawaited, so
            # nothing ran, and the caller got "returned without firing any HTTP
            # request" plus a "coroutine was never awaited" RuntimeWarning.
            if inspect.iscoroutine(result):
                result.close()
            name = getattr(callable_, "__qualname__", repr(callable_))
            raise ValidationError(
                f"{name!r} is a coroutine function; preview() cannot await it. "
                "Await it inside the context manager instead:\n"
                "    with client.preview_next() as capture:\n"
                f"        await {name.rsplit('.', 1)[-1]}(...)\n"
                "    capture.captured"
            )
    if capture.captured is None:
        raise PreviewNotCapturedError(
            f"{getattr(callable_, '__qualname__', callable_)!r} returned "
            "without firing any HTTP request, so there is nothing to preview."
        )
    return capture.captured

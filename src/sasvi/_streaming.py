# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Read a generated operation's streamed response under the SDK's guarantees.

The generated ``stream()`` / ``stream_async()`` functions yield the response
with its body unread and nothing checked (code under ``_generated`` may not
import the SDK). A stream is sent once and skips the retry loop of
``RetryingClient.request``, which is where a buffered body is counted against
``max_response_bytes`` and a transport failure becomes an SDK error. This
module applies both to a stream:

- a status other than 200 raises the caller's error, built from at most
  64 KiB of the error body;
- a ``Content-Length`` over the cap is refused before anything is read;
- every chunk is counted, and the read stops once the cap is passed;
- an ``httpx2`` failure on open or mid-read becomes the SDK's typed error.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, AsyncIterator, Callable, Generator, Iterator
from contextlib import (
    AbstractAsyncContextManager,
    AbstractContextManager,
    asynccontextmanager,
    contextmanager,
)
from typing import Any

import httpx2

from ._logging import safe_url
from ._runtime import _declared_size_violation, _too_large, _transport_failure
from .errors import ResponseTooLargeError

STREAM_CHUNK_BYTES = 256 * 1024
"""Default largest chunk a stream yields."""

ERROR_BODY_BYTES = 64 * 1024
"""Most of a failed response's body read to build its error."""

StatusFailure = Callable[[int, bytes], Exception]
"""Builds the error for a failed status from the status and the error body."""


def response_cap(generated_client: Any) -> int | None:
    """Return the ``max_response_bytes`` of a generated client's hardened HTTP client.

    Args:
        generated_client: A generated service client (``client.api.<svc>._client``).

    Returns:
        The cap, or ``None`` when the client has none. Nothing is sent.
    """
    cap = getattr(generated_client.get_httpx_client(), "_max_response_bytes", None)
    return cap if isinstance(cap, int) and not isinstance(cap, bool) else None


class CheckedStream:
    """A streamed response whose status and declared size have been checked."""

    def __init__(self, response: httpx2.Response, max_bytes: int | None) -> None:
        """Wrap ``response``, counting what is read against ``max_bytes``.

        Args:
            response: The open response, status 200.
            max_bytes: The response cap, or ``None`` for no cap.
        """
        self._response = response
        self._max_bytes = max_bytes
        self._read = 0

    @property
    def response(self) -> httpx2.Response:
        """The open response, for its headers."""
        return self._response

    def _count(self, chunk: bytes) -> bytes:
        self._read += len(chunk)
        if self._max_bytes is not None and self._read > self._max_bytes:
            request = self._response.request
            raise _too_large(
                read=self._read,
                max_bytes=self._max_bytes,
                method=request.method,
                url=request.url,
                status_code=self._response.status_code,
            )
        return chunk

    def iter_bytes(self, chunk_size: int | None = None) -> Iterator[bytes]:
        """Yield the body in chunks, counting each against the cap.

        Args:
            chunk_size: Largest chunk to yield, 256 KiB by default.

        Yields:
            The body's bytes, in order.

        Raises:
            ResponseTooLargeError: When the body passes the cap.
        """
        for chunk in self._response.iter_bytes(chunk_size or STREAM_CHUNK_BYTES):
            yield self._count(chunk)

    async def iter_bytes_async(self, chunk_size: int | None = None) -> AsyncIterator[bytes]:
        """Async variant of :meth:`iter_bytes`.

        Args:
            chunk_size: Largest chunk to yield, 256 KiB by default.

        Yields:
            The body's bytes, in order.

        Raises:
            ResponseTooLargeError: When the body passes the cap.
        """
        async for chunk in self._response.aiter_bytes(chunk_size or STREAM_CHUNK_BYTES):
            yield self._count(chunk)


def _check_declared_size(response: httpx2.Response, max_bytes: int | None) -> None:
    declared = _declared_size_violation(response, max_bytes)
    if declared is not None:
        request = response.request
        raise ResponseTooLargeError(
            f"Response for {request.method.upper()} {safe_url(request.url)} declares "
            f"Content-Length {declared} bytes, exceeding max_response_bytes={max_bytes}.",
            status_code=response.status_code,
        )


def _error_body(response: httpx2.Response) -> bytes:
    body = b""
    for chunk in response.iter_bytes():
        body += chunk
        if len(body) >= ERROR_BODY_BYTES:
            break
    return body[:ERROR_BODY_BYTES]


async def _error_body_async(response: httpx2.Response) -> bytes:
    body = b""
    async for chunk in response.aiter_bytes():
        body += chunk
        if len(body) >= ERROR_BODY_BYTES:
            break
    return body[:ERROR_BODY_BYTES]


@contextmanager
def checked_stream(
    opener: Callable[[], AbstractContextManager[httpx2.Response]],
    *,
    method: str,
    url: str,
    max_bytes: int | None,
    failure: StatusFailure,
) -> Generator[CheckedStream, None, None]:
    """Open a generated stream and yield its body once the status is 200.

    Args:
        opener: Zero-argument callable returning the generated ``stream()``
            context manager.
        method: HTTP method, for transport errors.
        url: Request path, for transport errors.
        max_bytes: The response cap, or ``None`` for no cap.
        failure: Builds the error raised for a status other than 200.

    Yields:
        The checked body.

    Raises:
        ResponseTooLargeError: When the declared or the read size passes the cap.
        NetworkError: When the transfer fails on open or mid-read, including
            ``ServiceUnreachableError`` and ``TLSError``.
    """
    try:
        with opener() as response:
            if response.status_code != 200:
                raise failure(response.status_code, _error_body(response))
            _check_declared_size(response, max_bytes)
            yield CheckedStream(response, max_bytes)
    except httpx2.HTTPError as exc:
        # A stream skips the retry loop that maps transport failures,
        # so they are mapped here. A stream is never retried.
        raise _transport_failure(exc, method=method, url=url, attempts=1) from exc


@asynccontextmanager
async def checked_stream_async(
    opener: Callable[[], AbstractAsyncContextManager[httpx2.Response]],
    *,
    method: str,
    url: str,
    max_bytes: int | None,
    failure: StatusFailure,
) -> AsyncGenerator[CheckedStream, None]:
    """Async variant of :func:`checked_stream`.

    Args:
        opener: Zero-argument callable returning the generated
            ``stream_async()`` context manager.
        method: HTTP method, for transport errors.
        url: Request path, for transport errors.
        max_bytes: The response cap, or ``None`` for no cap.
        failure: Builds the error raised for a status other than 200.

    Yields:
        The checked body.

    Raises:
        ResponseTooLargeError: When the declared or the read size passes the cap.
        NetworkError: When the transfer fails on open or mid-read, including
            ``ServiceUnreachableError`` and ``TLSError``.
    """
    try:
        async with opener() as response:
            if response.status_code != 200:
                raise failure(response.status_code, await _error_body_async(response))
            _check_declared_size(response, max_bytes)
            yield CheckedStream(response, max_bytes)
    except httpx2.HTTPError as exc:
        raise _transport_failure(exc, method=method, url=url, attempts=1) from exc

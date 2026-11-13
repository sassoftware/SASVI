# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Read a generated operation's reply as status, body and headers.

A generated ``*_detailed`` call either returns a ``Response`` or raises the
service's ``UnexpectedStatus`` / ``MalformedResponse``, depending on the status,
on whether its body parsed, and on the client's ``raise_on_unexpected_status``
flag. A handwritten caller that owns the status and body handling needs the same
three facts in every case, so this module collapses the outcomes into one value.
The parsed model is ignored on purpose: with ``raise_on_unexpected_status=False``
it is ``None`` for an undocumented status, a server error included.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from types import ModuleType
from typing import Any, cast

import httpx2


@dataclass(frozen=True)
class GeneratedReply:
    """The status, body and headers of one generated operation's reply."""

    status_code: int
    content: bytes
    headers: Mapping[str, str] = field(default_factory=dict)

    def as_response(self) -> httpx2.Response:
        """Return the reply as an ``httpx2.Response`` with no request attached.

        Returns:
            A response carrying this reply's status, body and headers, for the
            handwritten status and body readers that take one.
        """
        return httpx2.Response(self.status_code, content=self.content, headers=dict(self.headers))


def _reply_errors(errors: ModuleType) -> tuple[type[BaseException], ...]:
    return (errors.UnexpectedStatus, errors.MalformedResponse)


def _reply_from_error(exc: BaseException) -> GeneratedReply:
    failed = cast(Any, exc)
    # A body the parser refused keeps its media type, so a sign-in page that
    # answered 200 can still be named as HTML, and its entity tag, so a read
    # whose body drifted from the model still yields the If-Match a later write
    # needs.
    headers = {
        name: value
        for name, value in (
            ("Content-Type", getattr(failed, "content_type", "")),
            ("ETag", getattr(failed, "etag", "")),
        )
        if value
    }
    return GeneratedReply(int(failed.status_code), bytes(failed.content), headers)


def generated_reply(call: Callable[[], Any], errors: ModuleType) -> GeneratedReply:
    """Run a generated ``sync_detailed`` call and return its reply.

    Args:
        call: Zero-argument callable that runs the generated ``sync_detailed``.
        errors: The generated service's ``errors`` module, whose
            ``UnexpectedStatus`` and ``MalformedResponse`` carry the status and
            body of a reply the operation did not model or could not parse.

    Returns:
        The reply. When the operation raised, its headers hold at most the
        ``Content-Type`` and ``ETag`` of a body the parser refused.
    """
    try:
        response = call()
    except _reply_errors(errors) as exc:
        return _reply_from_error(exc)
    return GeneratedReply(int(response.status_code), response.content, response.headers)


async def generated_reply_async(
    call: Callable[[], Awaitable[Any]], errors: ModuleType
) -> GeneratedReply:
    """Run a generated ``asyncio_detailed`` call and return its reply.

    Args:
        call: Zero-argument callable returning the generated ``asyncio_detailed``
            awaitable.
        errors: The generated service's ``errors`` module.

    Returns:
        The reply, as :func:`generated_reply` describes it.
    """
    try:
        response = await call()
    except _reply_errors(errors) as exc:
        return _reply_from_error(exc)
    return GeneratedReply(int(response.status_code), response.content, response.headers)

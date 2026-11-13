# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Redact credentials from HTTP text and headers before they are shown or logged.

These are the rules the SDK applies to its own HTTP logs and error messages,
exposed for code that prints responses itself, such as ``sasvi raw``.
"""

from __future__ import annotations

from collections.abc import Mapping

from ._logging import DEFAULT_REDACTED_HEADERS, _redact_body_text
from ._logging import redact_headers as _redact_headers

__all__ = ["DEFAULT_REDACTED_HEADERS", "redact_headers", "redact_text"]


def redact_text(text: str, *, content_type: str = "text/plain") -> str:
    """Return ``text`` with credentials replaced by ``<redacted>``.

    Masks the values of credential-named keys (``password``, ``access_token``,
    ``client_secret`` and the rest of the SDK's vocabulary) in JSON, form and
    plain text, and bearer, Basic and JWT values that appear without a key.
    A JSON body that does not parse is replaced whole rather than shown.

    Args:
        text: A response or request body, or any message.
        content_type: The body's media type. ``json`` and
            ``x-www-form-urlencoded`` bodies are parsed; anything else is
            treated as text.

    Returns:
        The redacted text.
    """
    return _redact_body_text(text, content_type)


def redact_headers(
    headers: Mapping[str, str],
    *,
    redacted_headers: frozenset[str] = DEFAULT_REDACTED_HEADERS,
) -> dict[str, str]:
    """Return a copy of ``headers`` with credential-bearing values replaced.

    Args:
        headers: HTTP headers.
        redacted_headers: Lower-case header names whose values are hidden.
            Defaults to the SDK's list (``authorization``, ``cookie``,
            ``set-cookie``, ``x-api-key`` and others).

    Returns:
        A new dict with the same names.
    """
    return _redact_headers(headers, redacted_headers=redacted_headers)

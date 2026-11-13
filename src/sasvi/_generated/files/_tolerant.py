# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Helpers that let a generated parser survive a value the spec does not know.

Written by tools/generate_sdk (P-47). This module imports nothing from
the handwritten ``sasvi`` package: the dependency runs one way.
"""

from __future__ import annotations

import logging
import threading

from .types import UNSET, Unset

_LOGGER = logging.getLogger(__name__)
_LOCK = threading.Lock()
_SEEN: set[tuple[str, str, str]] = set()
_SEEN_LIMIT = 1024


def _first_sighting(kind: str, name: str, rendered: str) -> bool:
    """Return True the first time a key is seen, and False once the set is full."""
    key = (kind, name, rendered)
    with _LOCK:
        if key in _SEEN or len(_SEEN) >= _SEEN_LIMIT:
            return False
        _SEEN.add(key)
        full = len(_SEEN) == _SEEN_LIMIT
    if full:
        _LOGGER.warning(
            "Response drift log is full after %d distinct entries; "
            "later unknown values are accepted without a log line",
            _SEEN_LIMIT,
        )
    return True


def unknown_enum(enum_name: str, value: object) -> str:
    """Accept an enum value the spec does not list, and say so once.

    One unknown value used to fail the whole response, so a tenant one release
    ahead of the spec broke every listing that contained it. The raw value is
    returned unchanged. ``repr`` keeps control characters out of the log line.
    """
    rendered = repr(value)[:80]
    if _first_sighting("enum", enum_name, rendered):
        _LOGGER.warning(
            "Response carries %s value %s that the API spec does not list; "
            "the SDK passes it through unchanged",
            enum_name,
            rendered,
        )
    return value  # type: ignore[return-value]


def null_as_unset(model_name: str, key: str) -> Unset:
    """Read an explicit null on a key the spec calls non-null as an absent key."""
    if _first_sighting("null", model_name, key):
        _LOGGER.debug(
            "Response carries null for %s.%s, which the API spec calls non-null; "
            "the SDK reads it as absent",
            model_name,
            key,
        )
    return UNSET


__all__ = ["null_as_unset", "unknown_enum"]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Persistent cache for tokens obtained via ``sasvi auth login``.

The implementation is in the SDK (``sasvi._token_store``), because
:func:`sasvi.settings.resolve_settings` reads the cache and the SDK must not
import the CLI. This module re-exports it under the CLI's import path.
"""

from __future__ import annotations

from .._token_store import (
    CachedToken,
    canonical_base_url,
    default_token_path,
    delete,
    load,
    same_base_url,
    save,
    token_path_for,
)

__all__ = [
    "CachedToken",
    "canonical_base_url",
    "default_token_path",
    "delete",
    "load",
    "same_base_url",
    "save",
    "token_path_for",
]

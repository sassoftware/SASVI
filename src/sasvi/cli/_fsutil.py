# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Filesystem helpers shared by CLI commands.

Anything the CLI writes on a user's behalf (token caches, reference list
exports) may contain tenant data or credentials, so files are created
owner-read/write (``0600``) from the first byte regardless of the umask.

The implementation is in :mod:`sasvi._fsutil`, so SDK export paths use the same
writer. This module re-exports it.
"""
# CLI files were created with the umask's mode. The writer moved to ``sasvi._fsutil``
# and the CLI import path is unchanged.

from __future__ import annotations

from .._fsutil import SymlinkRefused, write_private_bytes, write_private_text

__all__ = ["SymlinkRefused", "write_private_bytes", "write_private_text"]

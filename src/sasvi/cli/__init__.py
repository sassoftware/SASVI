# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi` command-line interface.

The CLI is an optional install: `pip install 'sasvi[cli]'` pulls `typer` and
`rich`. The console script entry point is :func:`sasvi.cli.app.main`; importing
this package without the extras installed is supported and silently no-ops.

:func:`maybe_inject_cached_token` is a supported integration hook: programs
that embed the SDK (e.g. the svi-mcp / svi-admin-mcp servers) call it to reuse
the token cached by ``sasvi auth login`` before falling back to env-based auth.
It injects once. A long-running process passes :func:`cached_token_provider`
as ``auth=`` instead, which reads the cache again when its token expires.
"""

from .app import app
from .client import cached_token_provider, maybe_inject_cached_token

__all__ = ["app", "cached_token_provider", "maybe_inject_cached_token"]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``sasvi version``: the SDK version and what this release was verified against."""
# This lived in ``doctor.py``, which imports the client for its checks, so printing a
# version string loaded the whole SDK. This module imports only the version and the compatibility
# record, which `sasvi` resolves without the client.

from __future__ import annotations

import typer

from sasvi import __version__, compatibility

from ..context import CLIContext, cli_context
from ..errors import install_error_boundary
from ..output import render_dict, stdout


def version_cmd(ctx: typer.Context) -> None:
    """Show the installed SDK version."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(run_version, lambda: cli_ctx)(cli_ctx)


def run_version(ctx: CLIContext) -> None:
    """Print the SDK version and what this release was built and verified against.

    Args:
        ctx: The CLI context, which selects JSON or human output.
    """
    info = compatibility()
    payload = {"version": __version__, "compatibility": info.to_dict()}
    if ctx.is_json or ctx.is_quiet:
        render_dict(payload, ctx)
        return
    cadences = ", ".join(
        f"{c.track} {c.version}"
        + (f" (live-verified {c.live_verified_on.isoformat()})" if c.live_verified_on else "")
        for c in info.viya_cadences
    )
    services = ", ".join(f"{s.service} v{s.major}" for s in info.services)
    console = stdout()
    console.print(f"sasvi [bold]{__version__}[/bold]", highlight=False)
    console.print(f"SAS Viya cadences: {cadences or 'none recorded'}", highlight=False)
    console.print(f"Service APIs: {services}", highlight=False, soft_wrap=True)
    console.print(f"Python (running): {info.running_python}", highlight=False)

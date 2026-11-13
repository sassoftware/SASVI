# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Per-invocation CLI state passed via Typer's ``ctx.obj``."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any


class OutputMode(StrEnum):
    """Output rendering modes selected by global flags."""

    HUMAN = "human"
    JSON = "json"
    QUIET = "quiet"


@dataclass
class CLIContext:
    """State the root callback prepares for every command.

    Args:
        output_mode: Rendering mode for results and errors.
        verbose: Whether to enable HTTP request/response logging.
        debug: Whether to print Python tracebacks on classified errors.
        env_file: Optional ``.env`` file to load before constructing a client.
        profile: The ``--profile`` name, or ``None`` to fall back to
            ``SASVI_PROFILE`` and then the default in ``profiles.toml``.
        command: The running command's path after ``sasvi``, such as
            ``"refs list"``. It names the ``--json`` schema.
    """

    output_mode: OutputMode = OutputMode.HUMAN
    verbose: bool = False
    debug: bool = False
    env_file: Path | None = None
    profile: str | None = None
    command: str | None = None
    extra: dict[str, object] = field(default_factory=dict)

    @property
    def is_json(self) -> bool:
        """Return ``True`` when output should be rendered as JSON."""
        return self.output_mode is OutputMode.JSON

    @property
    def is_quiet(self) -> bool:
        """Return ``True`` when human-readable chrome should be suppressed."""
        return self.output_mode is OutputMode.QUIET


def cli_context(ctx: Any) -> CLIContext:
    """Return the :class:`CLIContext` on a Typer context, creating one when absent.

    The root callback stores the context on ``ctx.obj``; a command invoked
    without it (tests, a sub-app run on its own) gets a default one. The
    command's path is recorded on it, so ``--json`` output names its schema.

    Args:
        ctx: The ``typer.Context`` of the running command.

    Returns:
        The per-invocation CLI state.
    """
    obj = ctx.obj
    if obj is None:
        obj = CLIContext()
        ctx.obj = obj
    path = str(getattr(ctx, "command_path", "") or "").split()
    if len(path) > 1:
        # The first word is the program name, which a test runner may change.
        obj.command = " ".join(path[1:])
    return obj  # type: ignore[no-any-return]

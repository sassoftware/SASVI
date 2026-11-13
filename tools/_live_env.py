# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared environment plumbing for the live tooling CLIs.

`.env` autoload plus argparse/environment reconciliation, shared so every
live tool (run, drift, coverage, provision, janitor, perf) resolves
connection settings identically.

The file that is autoloaded is the repository root ``.env``, whatever the
current directory, or the file named by ``SASVI_DOTENV`` when that variable is
set. A line may start with ``export `` and may carry a trailing ``# comment``
after an unquoted value; a quoted value is taken verbatim.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

#: The ``.env`` every live tool reads when ``SASVI_DOTENV`` is not set.
REPO_DOTENV = Path(__file__).resolve().parent.parent / ".env"

#: Environment variable naming another ``.env`` to load instead of the repo one.
DOTENV_OVERRIDE = "SASVI_DOTENV"

_QUOTES = {'"', "'"}


def default_dotenv_path() -> Path:
    """Return the ``.env`` the tools autoload: ``SASVI_DOTENV`` or the repo root file."""
    override = os.environ.get(DOTENV_OVERRIDE)
    return Path(override) if override else REPO_DOTENV


def parse_dotenv_line(raw_line: str) -> tuple[str, str] | None:
    """Parse one ``.env`` line into ``(key, value)``, or ``None`` for a non-assignment.

    ``export KEY=value`` is the same assignment as ``KEY=value``. After an
    unquoted value a ``#`` preceded by whitespace starts a comment that is
    dropped; a quoted value keeps everything between the quotes.
    """
    line = raw_line.strip()
    if not line or line.startswith("#") or "=" not in line:
        return None
    if line.startswith("export ") or line.startswith("export\t"):
        line = line[len("export") :].lstrip()
    key, value = line.split("=", 1)
    key = key.strip()
    if not key:
        return None
    parsed = value.strip()
    if len(parsed) >= 2 and parsed[0] == parsed[-1] and parsed[0] in _QUOTES:
        return key, parsed[1:-1]
    for marker in (" #", "\t#"):
        cut = parsed.find(marker)
        if cut != -1:
            parsed = parsed[:cut].rstrip()
    return key, parsed


def _load_dotenv(path: Path | None = None) -> None:
    # The default used to be ``Path.cwd() / ".env"`` while every tool
    # docstring promised the repo-root file, so a run from a subdirectory
    # loaded nothing and asked for --base-url; ``export`` lines set a key named
    # ``export SASVI_...`` and an inline comment became part of the value.
    dotenv_path = path or default_dotenv_path()
    if not dotenv_path.is_file():
        return
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        parsed = parse_dotenv_line(raw_line)
        if parsed is None:
            continue
        key, value = parsed
        if key in os.environ:
            continue
        os.environ[key] = value


def _env(name: str, current: str | None, *, aliases: tuple[str, ...] = ()) -> str | None:
    if current is not None:
        return current
    for candidate in (name, *aliases):
        value = os.environ.get(candidate)
        if value is not None:
            return value
    return None


def _apply_env_overrides(args: argparse.Namespace) -> None:
    overrides = {
        "SASVI_BASE_URL": args.base_url,
        "SASVI_USERNAME": args.username,
        "SASVI_PASSWORD": args.password,
        "SASVI_VERIFY_SSL": args.verify_ssl,
        "SASVI_TIMEOUT": args.timeout,
    }
    for key, value in overrides.items():
        if value is not None:
            os.environ[key] = str(value)


__all__ = [
    "DOTENV_OVERRIDE",
    "REPO_DOTENV",
    "_apply_env_overrides",
    "_env",
    "_load_dotenv",
    "default_dotenv_path",
    "parse_dotenv_line",
]

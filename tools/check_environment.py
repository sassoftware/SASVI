# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Fail the gate when the environment carries packages the lock does not.

Three consecutive reviews reported that ``tools.verify`` stops at mypy
with ``numpy/__init__.pyi:737: Type statement is only supported in Python 3.12
and greater``, and all three read it as a defect in this repository. It is not.
``pandas`` was installed by hand into one long-lived developer venv; it pulled
in NumPy; mypy analyses installed stubs, and NumPy's use a 3.12 ``type``
statement under the repository's 3.11 checking target. CI installs with
``uv sync --frozen`` and has never seen it.

The error named NumPy, which is not in ``uv.lock``, is not in
``pyproject.toml`` and is imported nowhere in ``src``, ``tests`` or ``tools``.
Nothing pointed at the package that actually pulled it in. This check does.
"""

from __future__ import annotations

import re
import sys
import tomllib
from collections.abc import Mapping
from importlib.metadata import distributions
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_LOCK_NAME = re.compile(r'^name = "([^"]+)"', re.MULTILINE)

# Installed by the interpreter or the packaging toolchain rather than the lock.
_ALWAYS_ALLOWED = frozenset({"pip", "setuptools", "wheel", "uv", "sasvi"})


def _normalize(name: str) -> str:
    """Return a distribution name in the form the lock uses.

    Args:
        name: Raw distribution name.

    Returns:
        Lowercased name with separators normalized to hyphens.
    """
    return re.sub(r"[-_.]+", "-", name).lower()


def locked_distributions(root: Path = ROOT) -> set[str]:
    """Return every distribution name ``uv.lock`` pins.

    Args:
        root: Repository root.

    Returns:
        Normalized distribution names, empty when the lock is unreadable.
    """
    lock = root / "uv.lock"
    if not lock.exists():
        return set()
    return {_normalize(name) for name in _LOCK_NAME.findall(lock.read_text(encoding="utf-8"))}


def locked_versions(root: Path = ROOT) -> dict[str, set[str]]:
    """Return the version(s) ``uv.lock`` pins for every distribution.

    A lock can pin one package at two versions under different markers, so the
    value is a set.

    Args:
        root: Repository root.

    Returns:
        Normalized distribution name to its pinned versions, empty when the
        lock is unreadable.
    """
    lock = root / "uv.lock"
    if not lock.exists():
        return {}
    try:
        packages = tomllib.loads(lock.read_text(encoding="utf-8")).get("package", [])
    except tomllib.TOMLDecodeError:
        return {}
    versions: dict[str, set[str]] = {}
    for package in packages:
        if isinstance(package, dict) and "name" in package and "version" in package:
            versions.setdefault(_normalize(str(package["name"])), set()).add(
                str(package["version"])
            )
    return versions


def installed_versions() -> dict[str, str]:
    """Return the version of every installed distribution, by normalized name."""
    found: dict[str, str] = {}
    for dist in distributions():
        if dist.metadata and dist.metadata["Name"]:
            found[_normalize(dist.metadata["Name"])] = str(dist.version)
    return found


def version_mismatches(root: Path = ROOT, installed: Mapping[str, str] | None = None) -> list[str]:
    """Return the locked distributions that run at a version the lock does not pin.

    The advisory compared names only, so a venv running pytest-benchmark
    5.3.0 against the lock's 5.2.3 was reported as carrying nothing outside
    the lock, and the gate result depended on an unlocked version while
    claiming otherwise.

    Args:
        root: Repository root.
        installed: Name to installed version; read from the environment when
            omitted.

    Returns:
        Sorted ``name installed (lock pins x)`` lines.
    """
    locked = locked_versions(root)
    present = installed_versions() if installed is None else installed
    lines: list[str] = []
    for raw_name, version in sorted(present.items()):
        name = _normalize(raw_name)
        pinned = locked.get(name)
        if pinned is None or name in _ALWAYS_ALLOWED or version in pinned:
            continue
        lines.append(f"{name} {version} (lock pins {', '.join(sorted(pinned))})")
    return lines


def _ships_type_information(dist: object) -> bool:
    """Return whether a distribution ships stubs that mypy will analyse.

    Only typed packages can break the type check, so only typed packages are
    worth failing the gate over. An untyped extra in the environment is noise.

    Args:
        dist: An ``importlib.metadata.Distribution``.

    Returns:
        ``True`` when the distribution ships ``py.typed`` or ``.pyi`` files.
    """
    files = getattr(dist, "files", None) or []
    return any(str(entry).endswith((".pyi", "py.typed", "py.typed.txt")) for entry in files)


def ambient_typed_distributions(root: Path = ROOT) -> list[str]:
    """Return installed, type-bearing distributions the lock does not pin.

    Args:
        root: Repository root.

    Returns:
        Sorted names of typed packages present in the environment but not the
        lock.
    """
    locked = locked_distributions(root)
    if not locked:
        return []
    extra: set[str] = set()
    for dist in distributions():
        if not dist.metadata or not dist.metadata["Name"]:
            continue
        name = _normalize(dist.metadata["Name"])
        if name in locked or name in _ALWAYS_ALLOWED:
            continue
        if _ships_type_information(dist):
            extra.add(name)
    return sorted(extra)


def advisory_message(root: Path = ROOT) -> str | None:
    """Return the warning for typed packages outside the lock, or ``None``.

    Args:
        root: Repository root.

    Returns:
        A multi-line warning naming the packages, or ``None`` when the
        environment carries none.
    """
    extra = ambient_typed_distributions(root)
    drifted = version_mismatches(root)
    if not extra and not drifted:
        return None
    parts: list[str] = []
    if extra:
        parts.append(
            "this environment carries typed packages uv.lock does not pin:\n"
            f"  {', '.join(extra)}\n"
            "mypy analyses their stubs, so a type error inside site-packages below "
            "may have nothing to do with your change."
        )
    if drifted:
        parts.append(
            "this environment runs locked packages at versions uv.lock does not pin:\n  "
            + "\n  ".join(drifted)
            + "\nthe gate result then depends on a version the lock never checked."
        )
    parts.append(
        "For a gate result you can trust, build a clean environment:\n"
        "  git worktree add -b <branch> ../svi-sdk-<branch> dev\n"
        "  cd ../svi-sdk-<branch>\n"
        "  uv venv .venv && uv pip install --python .venv/bin/python -e '.[dev]'"
    )
    return "\n".join(parts)


def main() -> int:
    """Report typed packages installed outside the lock.

    Returns:
        ``0`` when the environment carries none, ``1`` otherwise. The gate runs
        this as a report-only advisory; the exit code is for running it alone.
    """
    message = advisory_message()
    if message is None:
        print("Environment carries no typed package outside uv.lock, and every locked ")
        print("package runs at its locked version.")
        return 0
    print(message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

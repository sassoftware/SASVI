# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Vendor hygiene for ``tests/live_fixtures/_provision`` — the svi_admin_mcp core copy.

Offline-only guarantees:

- Vendored modules carry no ``svi_admin`` references (the rename in the sync
  procedure ran to completion); only the package ``__init__.py`` may name the
  source repo in its provenance docstring.
- ``VENDOR_COMMIT`` is a full 40-char commit SHA so the copy is traceable.
- Modules deliberately dropped from the vendor set never creep back in.
- The shipped ``sasvi`` package never imports the test-only fixture harness.
- ``build_fixture_map`` works with no client, no env, no network.
"""

from __future__ import annotations

import re
from pathlib import Path

from tests.live_fixtures._provision import VENDOR_COMMIT
from tests.live_fixtures.provision import load_manifest
from tests.live_fixtures.session import FixtureMap, build_fixture_map

_REPO_ROOT = Path(__file__).resolve().parent.parent
_PROVISION_DIR = _REPO_ROOT / "tests" / "live_fixtures" / "_provision"
_SRC_SASVI = _REPO_ROOT / "src" / "sasvi"

# Removed on purpose when vendoring (UI/agent-side concerns the harness never
# needs); their reappearance means a sync copied too much.
_DROPPED_MODULES = (
    "icons.py",
    "fields.py",
    "client.py",
    "config.py",
    "store.py",
    "graph_data.py",
    "suggestions.py",
)


def _python_sources(root: Path) -> list[Path]:
    files = sorted(root.rglob("*.py"))
    assert files, f"no Python sources found under {root}"
    return files


def test_no_svi_admin_references_in_vendored_modules() -> None:
    """The svi_admin_mcp -> tests.live_fixtures._provision rename left no residue.

    The package ``__init__.py`` is exempt: it documents the vendor source and
    sync procedure, which legitimately name ``svi_admin``.
    """
    metadata_init = _PROVISION_DIR / "__init__.py"
    offenders = [
        str(path.relative_to(_REPO_ROOT))
        for path in _python_sources(_PROVISION_DIR)
        if path != metadata_init and "svi_admin" in path.read_text(encoding="utf-8")
    ]
    assert not offenders, f"vendored modules still reference svi_admin: {offenders}"


def test_vendor_commit_is_full_sha() -> None:
    assert re.fullmatch(r"[0-9a-f]{40}", VENDOR_COMMIT), (
        f"VENDOR_COMMIT must be a 40-char lowercase hex SHA, got {VENDOR_COMMIT!r}"
    )


def test_dropped_modules_stay_dropped() -> None:
    present = [
        str(candidate.relative_to(_REPO_ROOT))
        for name in _DROPPED_MODULES
        for candidate in (_PROVISION_DIR / name, _PROVISION_DIR / "admin" / name)
        if candidate.exists()
    ]
    assert not present, f"modules dropped from the vendor set have reappeared: {present}"


def test_src_sasvi_never_imports_live_fixtures() -> None:
    """The published package must not depend on the test-only harness."""
    offenders = [
        str(path.relative_to(_REPO_ROOT))
        for path in _python_sources(_SRC_SASVI)
        if "live_fixtures" in path.read_text(encoding="utf-8")
    ]
    assert not offenders, f"src/sasvi modules reference tests.live_fixtures: {offenders}"


def test_build_fixture_map_is_offline_safe() -> None:
    """`build_fixture_map` needs no client/env; verify=None means nothing verified."""
    fixture_map = build_fixture_map(load_manifest(), None, tier=2, run_id="x")

    assert isinstance(fixture_map, FixtureMap)
    assert fixture_map.tier == 2
    assert fixture_map.run_id == "x"
    assert fixture_map.verified is False
    assert fixture_map.entities, "manifest should declare at least one entity"
    assert all(entity.verified is False for entity in fixture_map.entities.values())
    assert all(child.child.verified is False for child in fixture_map.children.values())
    assert all(rel.verified is False for rel in fixture_map.relationships.values())

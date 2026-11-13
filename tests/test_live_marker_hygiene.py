# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Marker hygiene for the live suite (offline, import-only).

Every test in ``tests/live`` must carry exactly one tier marker
(``live_read`` / ``live_data`` / ``live_config``) — the tier marker
auto-implies ``live`` at collection time (see ``tests/conftest.py``), so a
tier-marked test is always live-gated, and exactly one tier makes the
required tier unambiguous. Walks the modules via import; no pytest
collection, no network, no env.
"""

from __future__ import annotations

import importlib
import inspect
from pathlib import Path

LIVE_DIR = Path(__file__).resolve().parent / "live"
PERF_DIR = Path(__file__).resolve().parent / "perf"
TIER_MARKERS = frozenset({"live_read", "live_data", "live_config"})


def _mark_names(obj: object) -> set[str]:
    marks = getattr(obj, "pytestmark", [])
    if not isinstance(marks, (list, tuple)):
        marks = [marks]
    return {mark.name for mark in marks}


def _iter_tests(module) -> list[tuple[str, set[str]]]:
    """(test id, effective mark names) for every test in `module`.

    Effective marks are the union of module-level ``pytestmark``, class-level
    ``pytestmark`` (for ``Test*`` classes), and per-function marks — the same
    layers pytest merges at collection time.
    """
    module_marks = _mark_names(module)
    found: list[tuple[str, set[str]]] = []
    for name, obj in vars(module).items():
        if getattr(obj, "__module__", None) != module.__name__:
            continue
        if inspect.isfunction(obj) and name.startswith("test"):
            found.append((name, module_marks | _mark_names(obj)))
        elif inspect.isclass(obj) and name.startswith("Test"):
            class_marks = module_marks | _mark_names(obj)
            for method_name, method in vars(obj).items():
                if inspect.isfunction(method) and method_name.startswith("test"):
                    found.append((f"{name}::{method_name}", class_marks | _mark_names(method)))
    return found


def test_every_live_test_is_tiered() -> None:
    # The live perf benchmarks write to the tenant too, and carried no
    # tier marker, so a read-tier --run-live-perf session ran their writes.
    module_paths = sorted([*LIVE_DIR.glob("test_*.py"), *PERF_DIR.glob("test_live_*.py")])
    assert module_paths, f"no live test modules found under {LIVE_DIR}"

    problems: list[str] = []
    total = 0
    for path in module_paths:
        module = importlib.import_module(f"tests.{path.parent.name}.{path.stem}")
        tests = _iter_tests(module)
        if not tests:
            continue
        for test_id, marks in tests:
            total += 1
            tiers = sorted(marks & TIER_MARKERS)
            if len(tiers) != 1:
                problems.append(
                    f"tests/{path.parent.name}/{path.name}::{test_id}: expected exactly one "
                    "tier marker "
                    f"(live_read/live_data/live_config), found {tiers or 'none'}"
                )
            # A tier marker is required above, and tests/conftest.py auto-adds
            # ``live`` for any tier-marked item at collection time (verified by
            # tests/test_live_tier_gating.py::test_tier_only_test_is_gated_offline),
            # so a tiered test is always live-gated.

    assert total > 0, "no live tests discovered — marker hygiene has nothing to check"
    assert not problems, "live-suite marker hygiene violations:\n- " + "\n- ".join(problems)

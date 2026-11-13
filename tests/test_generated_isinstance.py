# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""No generated module calls ``isinstance`` with a subscripted generic.

``isinstance(body, list[Model])`` raises ``TypeError`` at call time. The
generator emits it for list request bodies, and patch P-48 rewrites it, but
patches are registered per file: the by-name workflow start was patched and the
by-id start was not, so ``workflows.start(definition_id=...)`` raised before
sending (launch audit NEW-1). This scans every generated file, so a new
operation with a list body fails here instead of in a caller's hands.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[1] / "src" / "sasvi"
_GENERATED = sorted([*(_SRC / "_generated").rglob("*.py"), *(_SRC / "api").rglob("*.py")])


def _subscripted_isinstance(source: str) -> list[int]:
    lines: list[int] = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "isinstance"):
            continue
        if len(node.args) != 2:
            continue
        target = node.args[1]
        candidates = target.elts if isinstance(target, ast.Tuple) else [target]
        if any(isinstance(candidate, ast.Subscript) for candidate in candidates):
            lines.append(node.lineno)
    return lines


def test_the_scan_covers_the_generated_tree() -> None:
    assert len(_GENERATED) > 100


def test_the_scan_finds_the_pattern() -> None:
    assert _subscripted_isinstance(
        "isinstance(body, list[int])\nisinstance(x, (str, dict[str, int]))"
    )
    assert not _subscripted_isinstance("isinstance(body, list)\nisinstance(x, (str, int))")


@pytest.mark.parametrize("path", _GENERATED, ids=lambda p: str(p.relative_to(_SRC)))
def test_no_generated_isinstance_against_a_subscripted_generic(path: Path) -> None:
    hits = _subscripted_isinstance(path.read_text(encoding="utf-8"))
    assert not hits, (
        f"{path.relative_to(_SRC)} lines {hits}: isinstance() with a subscripted generic raises "
        "TypeError. Register patch_list_isinstance_checks for this file in "
        "tools/generate_sdk/_patches.py and regenerate."
    )

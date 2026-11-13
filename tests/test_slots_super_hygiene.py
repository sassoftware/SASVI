# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""No zero-argument ``super()`` inside a ``slots=True`` dataclass.

``@dataclass(slots=True)`` builds a new class object. Before Python 3.14 the
``__class__`` cell that zero-argument ``super()`` relies on still points at the
original class, so the call raises ``TypeError: super(type, obj)``. Nine typed
administration inputs did this; they worked on 3.14, where the gate runs, and
failed on 3.11-3.13 for every caller. This check runs on any interpreter, so the
gate catches the pattern even though only older interpreters show the failure.
"""

from __future__ import annotations

import ast
from pathlib import Path

_SRC = Path(__file__).resolve().parent.parent / "src" / "sasvi"
_SKIPPED = ("_generated", "api")


def _is_slots_dataclass(node: ast.ClassDef) -> bool:
    for decorator in node.decorator_list:
        if not isinstance(decorator, ast.Call):
            continue
        name = decorator.func
        if not (
            (isinstance(name, ast.Name) and name.id == "dataclass")
            or (isinstance(name, ast.Attribute) and name.attr == "dataclass")
        ):
            continue
        for keyword in decorator.keywords:
            if keyword.arg == "slots" and isinstance(keyword.value, ast.Constant):
                return bool(keyword.value.value)
    return False


def _zero_argument_super_calls(node: ast.ClassDef) -> list[int]:
    lines: list[int] = []
    for child in ast.walk(node):
        if (
            isinstance(child, ast.Call)
            and isinstance(child.func, ast.Name)
            and child.func.id == "super"
            and not child.args
        ):
            lines.append(child.lineno)
    return lines


def _violations() -> list[str]:
    found: list[str] = []
    for path in sorted(_SRC.rglob("*.py")):
        relative = path.relative_to(_SRC)
        if relative.parts[0] in _SKIPPED:
            continue
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and _is_slots_dataclass(node):
                found += [f"{relative}:{line}" for line in _zero_argument_super_calls(node)]
    return found


def test_no_slots_dataclass_uses_zero_argument_super() -> None:
    assert _violations() == []


def test_the_check_finds_the_pattern() -> None:
    source = (
        "from dataclasses import dataclass\n"
        "@dataclass(frozen=True, slots=True)\n"
        "class Input(Base):\n"
        "    def to_payload(self):\n"
        "        return super().to_payload()\n"
    )
    node = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.ClassDef))
    assert _is_slots_dataclass(node)
    assert _zero_argument_super_calls(node) == [5]

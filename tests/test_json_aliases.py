# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One definition behind each JSON alias name.

``sasvi.types.JsonObject`` was ``dict[str, Any]`` while the ``JsonObject`` that the
public methods are annotated with (``sasvi._typing``) is ``dict[str, JsonValue]``.
A caller who annotated a variable with the public alias and read
``Document.checkout_state()`` into it got the wide type, and the two
``JsonValue`` and ``JsonScalar`` definitions disagreed the same way. The public
names are now the private ones, re-exported.
"""

from __future__ import annotations

import ast
import pathlib

import pytest

import sasvi._typing as private
import sasvi.types as public

_SOURCE = pathlib.Path(__file__).resolve().parent.parent / "src" / "sasvi"
_NAMES = ("JsonScalar", "JsonValue", "JsonObject")


@pytest.mark.parametrize("name", _NAMES)
def test_the_public_alias_is_the_private_one(name: str) -> None:
    assert getattr(public, name) is getattr(private, name)
    assert name in public.__all__


def test_each_alias_is_assigned_in_one_handwritten_module() -> None:
    """A second definition is how the two drifted apart."""
    definitions: dict[str, list[str]] = {name: [] for name in _NAMES}
    for path in sorted(_SOURCE.rglob("*.py")):
        relative = path.relative_to(_SOURCE)
        if relative.parts[0] in {"_generated", "api"}:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            targets: list[ast.expr] = []
            if isinstance(node, ast.AnnAssign):
                targets = [node.target]
            elif isinstance(node, ast.Assign):
                targets = list(node.targets)
            for target in targets:
                if isinstance(target, ast.Name) and target.id in definitions:
                    definitions[target.id].append(relative.as_posix())
    assert definitions == {name: ["_typing.py"] for name in _NAMES}

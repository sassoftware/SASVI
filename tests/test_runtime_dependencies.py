# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The runtime dependency list is exactly what ``src/sasvi`` imports.

PyYAML sat in ``[project] dependencies`` although nothing under ``src/sasvi``
imports it; every ``pip install sasvi`` pulled a C-extension package (and its
supply-chain surface) for the generator and the tests, and the README's licence
table told users it was part of the SDK. The converse defect, an import that
only a transitive dependency provides, is the one caught in the CLI.
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src" / "sasvi"

#: Distribution name -> import name, where the two differ.
_IMPORT_NAMES = {"pyyaml": "yaml"}


def _declared_runtime_dependencies() -> set[str]:
    project = tomllib.loads((_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    names = {
        re.split(r"[<>=!~;\[ ]", requirement, maxsplit=1)[0].lower().replace("-", "_")
        for requirement in project["dependencies"]
    }
    return {_IMPORT_NAMES.get(name, name) for name in names}


def _imported_third_party_roots() -> dict[str, str]:
    found: dict[str, str] = {}
    for path in sorted(_SRC.rglob("*.py")):
        if "cli" in path.relative_to(_SRC).parts:
            continue  # the CLI extra has its own test
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                roots = [alias.name.split(".", 1)[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                roots = [node.module.split(".", 1)[0]]
            else:
                continue
            for root in roots:
                if root != "sasvi" and root not in sys.stdlib_module_names:
                    found.setdefault(root, f"{path.relative_to(_ROOT)}:{node.lineno}")
    return found


def test_the_scan_sees_the_core_imports() -> None:
    assert {"httpx2", "pydantic", "attrs"} <= set(_imported_third_party_roots())


def test_every_declared_runtime_dependency_is_imported() -> None:
    unused = _declared_runtime_dependencies() - set(_imported_third_party_roots())
    assert not unused, (
        f"declared under [project] dependencies but imported nowhere in src/sasvi: "
        f"{sorted(unused)}; move it to the extra that needs it"
    )


def test_every_core_import_is_a_declared_runtime_dependency() -> None:
    declared = _declared_runtime_dependencies()
    undeclared = {
        name: where
        for name, where in _imported_third_party_roots().items()
        if name.lower() not in declared
    }
    assert not undeclared, f"imported by sasvi but not declared as a dependency: {undeclared}"

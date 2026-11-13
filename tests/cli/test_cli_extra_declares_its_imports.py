# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Every third-party package the CLI imports is declared by the ``cli`` extra.

``sasvi.cli`` imported ``click`` while the extra listed only typer and rich. It
worked because typer depended on click, until typer 0.27 stopped. A fresh
install then failed at ``import click``. An import that only a transitive
dependency provides is an install that breaks when that dependency changes.
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_CLI = _ROOT / "src" / "sasvi" / "cli"


def _declared(extra: str) -> set[str]:
    project = tomllib.loads((_ROOT / "pyproject.toml").read_text())["project"]
    requirements = [*project["dependencies"], *project["optional-dependencies"][extra]]
    names = {re.split(r"[<>=!~;\[ ]", requirement, maxsplit=1)[0] for requirement in requirements}
    return {name.lower().replace("-", "_") for name in names}


def _third_party_imports() -> dict[str, str]:
    found: dict[str, str] = {}
    for path in sorted(_CLI.rglob("*.py")):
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


def test_the_scan_sees_the_cli_imports() -> None:
    assert {"typer", "rich", "click"} <= set(_third_party_imports())


def test_every_cli_import_is_declared_by_the_cli_extra() -> None:
    declared = _declared("cli")
    # PyYAML installs as ``yaml``.
    declared |= {"yaml"}
    undeclared = {
        name: where
        for name, where in _third_party_imports().items()
        if name.lower() not in declared
    }
    assert not undeclared, f"imported by the CLI but not declared by sasvi[cli]: {undeclared}"

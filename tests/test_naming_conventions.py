# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Repo-level lint pinning the public delete/remove naming conventions.

The handwritten service/manager/handle surface uses one set of mutation verbs
and return types:

- ``delete``/``remove`` resource operations return ``None`` or a concrete typed
  record — never the untyped ``object`` / ``object | None`` generated response
  payload (that was the defect).
- an id-like parameter on a ``delete``/``remove`` operation is keyword-only.

This test scans the handwritten source (excluding the generated layers) so the
inconsistencies cannot silently regress. It is deliberately narrow — it only
constrains methods literally named ``delete``/``delete_async``/``remove``/
``remove_async`` — so legitimate ``object | None`` values elsewhere (e.g. a
variable's ``default_value``) are untouched.
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC_ROOT = Path("src/sasvi")

# Generated and raw-transport layers are out of scope: the generated bindings
# are machine-authored, and custom.py / _preview_runtime.py expose raw HTTP
# verbs (``delete`` returning an ``httpx2.Response``/``Any``) rather than
# resource-delete operations.
_EXCLUDED_PARTS = {"_generated", "api"}
_EXCLUDED_FILES = {
    Path("src/sasvi/custom.py"),
    Path("src/sasvi/_preview_runtime.py"),
    Path("src/sasvi/_preview.py"),
}

_DELETE_REMOVE_NAMES = {"delete", "delete_async", "remove", "remove_async"}
_BANNED_RETURNS = {"object | None", "object", "object | builtins.object"}
# id-like parameter names that must be keyword-only on a delete/remove op.
_ID_SUFFIXES = ("_id", "_ids")
_ID_NAMES = {"id", "code", "name"}


def _handwritten_files() -> list[Path]:
    files: list[Path] = []
    for path in sorted(SRC_ROOT.rglob("*.py")):
        if any(part in _EXCLUDED_PARTS for part in path.parts):
            continue
        if path in _EXCLUDED_FILES:
            continue
        files.append(path)
    return files


def _delete_remove_methods() -> list[tuple[Path, str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    found: list[tuple[Path, str, ast.FunctionDef | ast.AsyncFunctionDef]] = []
    for path in _handwritten_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            for item in node.body:
                if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if item.name in _DELETE_REMOVE_NAMES:
                    found.append((path, f"{node.name}.{item.name}", item))
    return found


def test_delete_remove_ops_do_not_return_bare_object() -> None:
    """delete/remove resource ops must return None or a concrete type."""
    failures: list[str] = []
    for path, qualified_name, node in _delete_remove_methods():
        returns = node.returns
        if returns is None:
            continue
        rendered = ast.unparse(returns)
        if rendered in _BANNED_RETURNS:
            failures.append(f"{path}:{qualified_name} -> {rendered}")

    assert not failures, (
        "delete/remove operations must return None or a concrete typed record, "
        "not the untyped generated payload:\n" + "\n".join(failures)
    )


def test_delete_remove_id_parameters_are_keyword_only() -> None:
    """An id-like parameter on a delete/remove op must be keyword-only."""
    failures: list[str] = []
    for path, qualified_name, node in _delete_remove_methods():
        positional = node.args.posonlyargs + node.args.args
        for argument in positional:
            arg_name = argument.arg
            if arg_name in {"self", "cls"}:
                continue
            is_id = arg_name in _ID_NAMES or arg_name.endswith(_ID_SUFFIXES)
            if is_id:
                failures.append(f"{path}:{qualified_name}({arg_name})")

    assert not failures, (
        "id-like parameters on delete/remove operations must be keyword-only "
        ":\n" + "\n".join(failures)
    )


def test_lint_flags_a_reintroduced_object_delete() -> None:
    """The checker fails on a delete that returns object | None (fixture)."""
    source = (
        "class BadService:\n"
        "    def delete(self, *, thing_id: str) -> object | None:\n"
        "        return None\n"
    )
    tree = ast.parse(source)
    banned: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if item.name in _DELETE_REMOVE_NAMES and item.returns is not None:
                        if ast.unparse(item.returns) in _BANNED_RETURNS:
                            banned.append(item.name)
    assert banned == ["delete"]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
(
    """Authoritative docstring-coverage gate for the handwritten ``sasvi`` surface.

Ruff's ``D`` (pydocstyle) rules are enforced in the lint gate, but its ``D1xx``
coverage rules follow pydocstyle's publicity rule, not the policy below: a name
is only checked when its module is public (no ``_``-prefixed component in the
path) and, when the module defines ``__all__``, only when the name is in it.
Nearly every public class in this SDK lives in a private module
(``documents/_managers.py``, ``search/_search.py``), so ruff reports
nothing there, whatever the module's size. This AST-based checker applies the
policy to every handwritten file: it is the source of truth for the "every
public symbol is documented" contract (full pydocstyle, Google style).

An empty docstring (``"""
    """``) is a missing one. ``ast.get_docstring`` returns
the empty string for it, and ruff's ``D419`` is the only other thing that
would notice.

Policy — a docstring is required on:

* every handwritten module,
* every public class, function, and method (name not ``_``-prefixed),
* every ``@property`` accessor,
* ``__init__`` and every dunder method defined on a public class/module.

Exempt: ``src/sasvi/_generated`` and ``src/sasvi/api`` (generated), the
``src/sasvi/types`` re-export shims (no handwritten symbols),
and any member of a private (``_``-prefixed) class.

A second rule covers what a docstring may say. ``F-<n>`` numbers are this
repository's internal names for hardening fixes, and the API reference is
generated from docstrings, so a number in a public docstring is published to
readers who cannot follow it. The docstring of a public module, class or
callable, and the attribute docstring of a public name, must not contain
``F-`` followed by digits as a whole word. The number belongs in a ``#``
comment. Private names are exempt. This rule also covers the re-export shims,
because ``sasvi.types`` is in the reference.

Run ``python -m tools.check_docstrings`` (defaults to ``src/sasvi``); exits 1 and
prints ``path:line: symbol`` for each undocumented symbol and each docstring
that carries a fix number.
"""
)

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TARGET = ROOT / "src" / "sasvi"

# Directory names (anywhere in the relative path) that are generated / exempt.
EXEMPT_DIR_PARTS = {"_generated", "api"}
# Relative path prefixes (from src/sasvi) that are re-export shims.
EXEMPT_PREFIXES = ("types/",)

# Internal fix numbers in public docstrings rendered into the published API reference, where
# they point at nothing a reader can open.
FIX_NUMBER = re.compile(r"\bF-\d+\b")
FIX_NUMBER_HINT = "names an internal fix number; say what the code does in plain words instead"


def _is_public_name(name: str) -> bool:
    """Return whether a symbol name is part of the documented public surface.

    Dunders (``__x__``) are included — full pydocstyle documents them — while
    single-underscore private names are not.

    Args:
        name: The symbol name to classify.

    Returns:
        ``True`` when the name must carry a docstring under the policy.
    """
    if name.startswith("__") and name.endswith("__"):
        return True
    return not name.startswith("_")


def _iter_gaps(tree: ast.Module) -> list[tuple[int, str]]:
    """Collect undocumented public symbols in one parsed module.

    Args:
        tree: The parsed module AST.

    Returns:
        A list of ``(lineno, symbol_name)`` pairs; ``lineno`` 0 / ``"<module>"``
        denotes a missing module docstring.
    """
    gaps: list[tuple[int, str]] = []
    if _undocumented(tree):
        gaps.append((0, "<module>"))

    def _is_overload(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        # @overload stubs must NOT carry docstrings (ruff D418 forbids it), so
        # they are exempt from the coverage requirement — only the concrete
        # implementation needs documenting.
        for dec in node.decorator_list:
            if isinstance(dec, ast.Name) and dec.id == "overload":
                return True
            if isinstance(dec, ast.Attribute) and dec.attr == "overload":
                return True
        return False

    def walk(node: ast.AST, in_private_class: bool) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                if (
                    _is_public_name(child.name)
                    and not in_private_class
                    and not _is_overload(child)
                    and _undocumented(child)
                ):
                    gaps.append((child.lineno, child.name))
            elif isinstance(child, ast.ClassDef):
                child_private = in_private_class or (
                    child.name.startswith("_") and not child.name.startswith("__")
                )
                if _is_public_name(child.name) and not in_private_class and _undocumented(child):
                    gaps.append((child.lineno, child.name))
                walk(child, child_private)

    walk(tree, False)
    return gaps


def _undocumented(node: ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    (
        """Return whether a node has no docstring, or one that says nothing.

    ``ast.get_docstring(node) is None`` accepted ``"""
        """``, so an empty
    docstring passed the gate that calls itself authoritative.
    """
    )
    return (ast.get_docstring(node) or "").strip() == ""


def _is_private_name(name: str) -> bool:
    """Return whether a name is single-underscore private.

    Args:
        name: The symbol name to classify.

    Returns:
        ``True`` for ``_x``, ``False`` for ``x`` and for dunders.
    """
    return not _is_public_name(name)


def _docstring_node(body: list[ast.stmt], index: int) -> ast.Constant | None:
    """Return the string-literal statement at ``body[index]``, when there is one.

    Args:
        body: A module, class or function body.
        index: Position to look at.

    Returns:
        The string constant, or ``None`` when that statement is anything else.
    """
    if index >= len(body):
        return None
    stmt = body[index]
    if (
        isinstance(stmt, ast.Expr)
        and isinstance(stmt.value, ast.Constant)
        and isinstance(stmt.value.value, str)
    ):
        return stmt.value
    return None


def _iter_fix_numbers(tree: ast.Module) -> list[tuple[int, str]]:
    """Collect public docstrings that mention an internal fix number.

    Args:
        tree: The parsed module AST.

    Returns:
        A list of ``(lineno, symbol_name)`` pairs. ``"<module>"`` denotes the
        module docstring, and an attribute docstring is reported under the name
        it documents.
    """
    hits: list[tuple[int, str]] = []

    def check(node: ast.Constant | None, name: str) -> None:
        if node is not None and FIX_NUMBER.search(node.value):
            hits.append((node.lineno, name))

    def attribute_docstrings(body: list[ast.stmt], prefix: str) -> None:
        for index, stmt in enumerate(body):
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                target: ast.expr = stmt.targets[0]
            elif isinstance(stmt, ast.AnnAssign):
                target = stmt.target
            else:
                continue
            if isinstance(target, ast.Name) and not _is_private_name(target.id):
                check(_docstring_node(body, index + 1), prefix + target.id)

    def walk(node: ast.Module | ast.ClassDef, prefix: str) -> None:
        attribute_docstrings(node.body, prefix)
        for child in node.body:
            if not isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                continue
            if _is_private_name(child.name):
                continue
            check(_docstring_node(child.body, 0), prefix + child.name)
            if isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + ".")

    check(_docstring_node(tree.body, 0), "<module>")
    walk(tree, "")
    return hits


def _is_generated(path: Path, target_root: Path) -> bool:
    """Return whether a file sits in a generated package.

    Args:
        path: The file being considered.
        target_root: The root the scan started from (``src/sasvi`` by default).

    Returns:
        ``True`` under ``_generated`` or ``api``, relative to the scan root.
    """
    try:
        rel = path.relative_to(target_root)
    except ValueError:
        rel = path
    return bool(set(rel.parts) & EXEMPT_DIR_PARTS)


def _is_exempt(path: Path, target_root: Path) -> bool:
    """Return whether a file is outside the documented handwritten surface.

    Args:
        path: The file being considered.
        target_root: The root the scan started from (``src/sasvi`` by default).

    Returns:
        ``True`` for generated packages and re-export shims.
    """
    # Compute the exemption against the path RELATIVE to the
    # scan root, not the absolute path. Using absolute parts meant cloning the
    # repo under any directory named ``api``/``_generated`` (e.g.
    # /home/runner/work/api/svi-sdk) exempted every file and silently disabled
    # the whole gate.
    try:
        rel = path.relative_to(target_root)
    except ValueError:
        rel = path
    if set(rel.parts) & EXEMPT_DIR_PARTS:
        return True
    return rel.as_posix().startswith(EXEMPT_PREFIXES)


def find_undocumented(target: Path) -> dict[str, list[tuple[int, str]]]:
    """Scan a file or directory for undocumented public symbols.

    Args:
        target: A ``.py`` file or a directory to walk recursively.

    Returns:
        A mapping of repo-relative path to its list of ``(lineno, name)`` gaps;
        files with no gaps are omitted.
    """
    files = [target] if target.is_file() else sorted(target.rglob("*.py"))
    scan_root = target if target.is_dir() else target.parent
    results: dict[str, list[tuple[int, str]]] = {}
    for path in files:
        if _is_exempt(path, scan_root):
            continue
        gaps = _iter_gaps(ast.parse(path.read_text()))
        if gaps:
            try:
                key = path.relative_to(ROOT).as_posix()
            except ValueError:
                key = path.as_posix()
            results[key] = gaps
    return results


def find_fix_numbers(target: Path) -> dict[str, list[tuple[int, str]]]:
    """Scan a file or directory for public docstrings that name a fix number.

    Generated packages are skipped. The re-export shims are not, because
    ``sasvi.types`` is rendered into the API reference.

    Args:
        target: A ``.py`` file or a directory to walk recursively.

    Returns:
        A mapping of repo-relative path to its list of ``(lineno, name)`` hits;
        files with no hits are omitted.
    """
    files = [target] if target.is_file() else sorted(target.rglob("*.py"))
    scan_root = target if target.is_dir() else target.parent
    results: dict[str, list[tuple[int, str]]] = {}
    for path in files:
        if _is_generated(path, scan_root):
            continue
        hits = _iter_fix_numbers(ast.parse(path.read_text()))
        if hits:
            try:
                key = path.relative_to(ROOT).as_posix()
            except ValueError:
                key = path.as_posix()
            results[key] = hits
    return results


def main(argv: list[str] | None = None) -> int:
    """Run the docstring-coverage check over the given targets.

    Args:
        argv: Optional argument list; defaults to ``src/sasvi``.

    Returns:
        Process exit code: 0 when fully documented and free of fix numbers, 1
        otherwise.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "targets",
        nargs="*",
        type=Path,
        default=[DEFAULT_TARGET],
        help="Files or directories to check (default: src/sasvi).",
    )
    args = parser.parse_args(argv)

    total = 0
    for target in args.targets:
        for rel, gaps in find_undocumented(target).items():
            for lineno, name in gaps:
                print(f"{rel}:{lineno}: undocumented public symbol {name!r}")
                total += 1
    numbered = 0
    for target in args.targets:
        for rel, hits in find_fix_numbers(target).items():
            for lineno, name in hits:
                print(f"{rel}:{lineno}: docstring of {name!r} {FIX_NUMBER_HINT}")
                numbered += 1
    if total:
        print(f"\n{total} undocumented public symbol(s).", file=sys.stderr)
    if numbered:
        print(f"\n{numbered} public docstring(s) with a fix number.", file=sys.stderr)
    return 1 if total or numbered else 0


if __name__ == "__main__":
    raise SystemExit(main())

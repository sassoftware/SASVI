# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The handwritten public surface must stay typed and documented.

This scan used to name 27 files by hand, and four of them were re-export shims
with no code in them at all: ``documents/service.py``, ``alerts/service.py``,
``admin/service.py`` and ``_document_runtime.py`` only forward names. So the
contract held over 781 callables while reporting coverage of the whole surface,
and ``documents/_implementation.py`` — the largest handwritten module in the
repo — was never read. The list is gone. Discovery now walks the same surface
``tools.check_docstrings`` gates, which reaches 1,924 public callables.

``cli/`` is the one extra exemption. Typer commands carry their parameter
documentation in ``help=`` strings rather than in the docstring, so the
parameter rule below would report 185 misses that are not misses.

Two contracts:

* No public callable returns ``Any``. Detected on the annotation's AST, so
  ``Company`` and ``AnyOf`` no longer count as hits the way a substring did.
* Every public callable documents each parameter with its own entry in a
  Google-style ``Args:`` section, ``*args`` and ``**kwargs`` included. A name
  that only appears in the prose does not count, and there is no list of
  exceptions.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from tools.check_docstrings import EXEMPT_DIR_PARTS, EXEMPT_PREFIXES

REPO_ROOT = Path(__file__).resolve().parents[1]
HANDWRITTEN_ROOT = REPO_ROOT / "src" / "sasvi"

# The docstring gate's exemptions, plus the CLI (see the module docstring).
SKIP_DIR_PARTS = EXEMPT_DIR_PARTS | {"cli"}
SKIP_PREFIXES = EXEMPT_PREFIXES

SERIALIZER_NAMES = {"raw_dict", "to_dict", "to_vi_dict"}

# Modules that must stay in the scan. Every one of them is where a service's
# real code lives, and each has a same-named public shim that would silently
# take its place if the discovery rule ever regressed to a hand-kept list.
REQUIRED_MODULES = (
    "src/sasvi/_client.py",
    "src/sasvi/_document_runtime_core.py",
    "src/sasvi/_document_runtime_children.py",
    "src/sasvi/_runtime.py",
    "src/sasvi/_service_utils.py",
    "src/sasvi/admin/_implementation.py",
    "src/sasvi/alerts/_alert.py",
    "src/sasvi/alerts/_audit.py",
    "src/sasvi/alerts/_dispositions.py",
    "src/sasvi/alerts/_inputs.py",
    "src/sasvi/alerts/_records.py",
    "src/sasvi/alerts/_scenario_events.py",
    "src/sasvi/alerts/_scorecard.py",
    "src/sasvi/alerts/_services.py",
    "src/sasvi/documents/_children.py",
    "src/sasvi/documents/_document.py",
    "src/sasvi/documents/_bulk.py",
    "src/sasvi/reference_lists/service.py",
    "src/sasvi/search/_expressions.py",
    "src/sasvi/search/_search.py",
    "src/sasvi/search/results.py",
    "src/sasvi/workflows/service.py",
)

# The scan covered 781 callables while four of its files held none; the floor
# is a tripwire for a change that quietly shrinks it back.
MINIMUM_PUBLIC_CALLABLES = 1_800

# A Google-style section header, such as ``Args:`` or ``Returns:``, on a line
# of its own at the docstring's left margin.
_SECTION_HEADER_RE = re.compile(r"[A-Z][A-Za-z ]*:")
# One ``Args:`` entry: ``name:``, ``name (type):``, ``*args:`` or ``**kwargs:``.
_ARGS_ENTRY_RE = re.compile(r"\*{0,2}([A-Za-z_]\w*)\s*(?:\([^)]*\))?:")


def handwritten_modules() -> list[Path]:
    """Return every handwritten module the contract covers.

    Returns:
        Repo-relative paths, sorted, with generated packages, the re-export
        shims, and the CLI removed.
    """
    modules: list[Path] = []
    for path in sorted(HANDWRITTEN_ROOT.rglob("*.py")):
        relative = path.relative_to(HANDWRITTEN_ROOT)
        if set(relative.parts) & SKIP_DIR_PARTS:
            continue
        if relative.as_posix().startswith(SKIP_PREFIXES):
            continue
        modules.append(path)
    return modules


def _is_overload_stub(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for decorator in node.decorator_list:
        if isinstance(decorator, ast.Name) and decorator.id == "overload":
            return True
        if isinstance(decorator, ast.Attribute) and decorator.attr == "overload":
            return True
    return False


def _public_parameters(arguments: ast.arguments) -> list[str]:
    names = [
        argument.arg for argument in arguments.posonlyargs + arguments.args + arguments.kwonlyargs
    ]
    if arguments.vararg is not None:
        names.append(arguments.vararg.arg)
    if arguments.kwarg is not None:
        names.append(arguments.kwarg.arg)
    return [name for name in names if name not in {"self", "cls"}]


def _annotation_mentions_any(node: ast.expr) -> bool:
    """Whether an annotation names ``Any`` anywhere inside it.

    The old check asked whether the rendered text contained ``"Any"``, which
    also matched ``Company`` and ``AnyOf``. This walks the tree instead, and
    parses string annotations so a quoted forward reference is read too.

    Args:
        node: The annotation expression.

    Returns:
        ``True`` when ``Any`` appears as a name or attribute in the annotation.
    """
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and child.id == "Any":
            return True
        if isinstance(child, ast.Attribute) and child.attr == "Any":
            return True
        if isinstance(child, ast.Constant) and isinstance(child.value, str):
            try:
                quoted = ast.parse(child.value, mode="eval")
            except SyntaxError:
                continue
            if _annotation_mentions_any(quoted.body):
                return True
    return False


def _iter_public_callables() -> list[tuple[str, str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    """Collect the public callables of every handwritten module.

    Module-level functions and the methods of public classes count; private
    names, private classes and ``@overload`` stubs do not.

    Returns:
        ``(module, qualified_name, node)`` triples, where ``module`` is the
        repo-relative path.
    """
    items: list[tuple[str, str, ast.FunctionDef | ast.AsyncFunctionDef]] = []
    for path in handwritten_modules():
        module = path.relative_to(REPO_ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                for member in node.body:
                    if not isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        continue
                    if _is_overload_stub(member) or member.name.startswith("_"):
                        continue
                    items.append((module, f"{node.name}.{member.name}", member))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("_") or _is_overload_stub(node):
                    continue
                items.append((module, node.name, node))
    return items


def _documented_arguments(docstring: str) -> set[str]:
    """Return the parameter names a docstring's ``Args:`` section has entries for.

    Args:
        docstring: The cleaned docstring, as ``ast.get_docstring`` returns it.

    Returns:
        The names of the entries at the section's first indent level, with any
        leading ``*`` or ``**`` dropped. Continuation lines are not read.
    """
    names: set[str] = set()
    in_args = False
    entry_indent: int | None = None
    for line in docstring.splitlines():
        stripped = line.strip()
        if not line.startswith((" ", "\t")) and _SECTION_HEADER_RE.fullmatch(stripped):
            in_args = stripped == "Args:"
            entry_indent = None
            continue
        if not in_args or not stripped:
            continue
        if not line.startswith((" ", "\t")):
            in_args = False
            continue
        indent = len(line) - len(line.lstrip())
        if entry_indent is None:
            entry_indent = indent
        if indent == entry_indent:
            match = _ARGS_ENTRY_RE.match(stripped)
            if match:
                names.add(match.group(1))
    return names


def _undocumented_parameters() -> dict[str, set[str]]:
    """Return the parameters each public callable has no ``Args:`` entry for.

    Returns:
        A mapping of ``"<module>::<qualified name>"`` to the undocumented
        parameter names; callables with nothing missing are omitted. A
        callable with no docstring at all is reported as ``<docstring>``.
    """
    misses: dict[str, set[str]] = {}
    for module, qualified_name, node in _iter_public_callables():
        parameters = _public_parameters(node.args)
        if not parameters and node.name not in SERIALIZER_NAMES:
            continue
        docstring = ast.get_docstring(node)
        if not docstring:
            misses.setdefault(f"{module}::{qualified_name}", set()).add("<docstring>")
            continue
        documented = _documented_arguments(docstring)
        for parameter in parameters:
            if parameter not in documented:
                misses.setdefault(f"{module}::{qualified_name}", set()).add(parameter)
    return misses


def test_documented_arguments_reads_only_args_entries() -> None:
    docstring = """Do a thing with ``alpha`` and beta.

Args:
    gamma: The first.
    *rest (str): Extra values.
        delta: a continuation line, not an entry.
    **options: Passed through.

Returns:
    epsilon: not an argument.
"""
    assert _documented_arguments(docstring) == {"gamma", "rest", "options"}


def test_discovery_reads_the_real_modules_not_the_shims() -> None:
    # The hand-kept list named four re-export shims and no
    # `_implementation` module, so the contract read none of their code.
    scanned = {path.relative_to(REPO_ROOT).as_posix() for path in handwritten_modules()}
    assert not set(REQUIRED_MODULES) - scanned, (
        f"contract scan lost: {sorted(set(REQUIRED_MODULES) - scanned)}"
    )
    for shim in ("src/sasvi/documents/service.py", "src/sasvi/alerts/service.py"):
        assert shim in scanned, f"{shim} should still be scanned, it is just empty of code"

    callables = _iter_public_callables()
    assert len(callables) >= MINIMUM_PUBLIC_CALLABLES, (
        f"contract covers only {len(callables)} public callables; "
        f"expected at least {MINIMUM_PUBLIC_CALLABLES}"
    )


def test_public_handwritten_callables_are_annotated() -> None:
    missing = [
        f"{module}:{qualified_name}"
        for module, qualified_name, node in _iter_public_callables()
        if node.returns is None
    ]
    assert not missing, "Public handwritten callables with no return annotation:\n" + "\n".join(
        missing
    )


def test_public_handwritten_callables_do_not_return_any() -> None:
    failures = [
        f"{module}:{qualified_name} -> {ast.unparse(node.returns)}"
        for module, qualified_name, node in _iter_public_callables()
        if node.returns is not None and _annotation_mentions_any(node.returns)
    ]
    assert not failures, (
        "Public handwritten callables returning Any-style annotations:\n" + "\n".join(failures)
    )


def test_public_handwritten_methods_document_inputs_and_serializers() -> None:
    # The debt list frozen when the scan started reading the real modules
    # is paid off and gone. Every parameter now needs its own ``Args:`` entry.
    misses = [
        f"{key} does not document `{name}`"
        for key, names in sorted(_undocumented_parameters().items())
        for name in sorted(names)
    ]
    assert not misses, (
        "Public handwritten callables with parameters missing from `Args:`:\n" + "\n".join(misses)
    )

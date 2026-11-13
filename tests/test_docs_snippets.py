# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The documentation must not teach an API the SDK does not have.

Three snippets shipped that could never have run: two passed a `retry=` keyword
`SVIClient` has never accepted, and the troubleshooting page told readers to
inspect a `BulkUpsertReport` that does not exist. Nothing checked them, because
the docs build only validates links.

These checks parse every python block under `website/docs/` and hold it to what the
package actually exposes.
"""

from __future__ import annotations

import ast
import builtins
import importlib
import inspect
import pkgutil
import re
import sys
from typing import Any

import pytest

import sasvi
from tests.doc_fences import DOC_PAGES, REPO_ROOT, Fence, python_fences

# Builtins and stdlib exceptions read like SDK types but are not ours.
_NOT_OURS = frozenset(dir(builtins)) | {"JSONDecodeError"}

# Names that read as SDK types in prose. A backticked name ending in one of
# these must exist, or the docs are describing something imaginary.
_TYPE_SUFFIXES = (
    "Error",
    "Report",
    "Record",
    "Handle",
    "Service",
    "Manager",
    "Policy",
    "Provider",
    "Config",
)

# Calls whose keywords are checked against the real signature.
_CHECKED_CALLS = {
    "SVIClient": sasvi.SVIClient,
    "sasvi.SVIClient": sasvi.SVIClient,
    "SVIConfig": sasvi.SVIConfig,
    "sasvi.SVIConfig": sasvi.SVIConfig,
}

_ALL_FENCES = [fence for path in DOC_PAGES for fence in python_fences(path)]
_PAGE_IDS = [str(path.relative_to(REPO_ROOT)) for path in DOC_PAGES]


def _exposed_names() -> tuple[frozenset[str], frozenset[str]]:
    """Return ``(public, private_only)``: names the package exposes, by module kind.

    A name that only a private module defines has no import path a
    reader can use. The FAQ named ``PreviewMultiCallError``, defined solely in
    ``sasvi._preview_runtime``, and this gate counted it as existing.
    """
    public: set[str] = set()
    private: set[str] = set()
    for module_info in pkgutil.walk_packages(sasvi.__path__, prefix="sasvi."):
        name = module_info.name
        if "._generated" in name or name.startswith("sasvi.api") or ".cli" in name:
            continue
        try:
            module = importlib.import_module(name)
        except Exception:  # noqa: BLE001 - a module we cannot import has no names
            continue
        target = private if any(part.startswith("_") for part in name.split(".")[1:]) else public
        target.update(attribute for attribute in vars(module) if not attribute.startswith("_"))
    public.update(attribute for attribute in vars(sasvi) if not attribute.startswith("_"))
    return frozenset(public), frozenset(private - public)


_PUBLIC_NAMES, _PRIVATE_ONLY_NAMES = _exposed_names()


def _call_name(node: ast.Call) -> str | None:
    target = node.func
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
        return f"{target.value.id}.{target.attr}"
    return None


def _parsed(fence: Fence) -> ast.Module | None:
    try:
        return ast.parse(fence.source)
    except SyntaxError as exc:  # pragma: no cover - reported by the test below
        pytest.fail(f"{fence.location}: snippet does not parse: {exc}")
        return None


@pytest.mark.parametrize("fence", _ALL_FENCES, ids=[fence.location for fence in _ALL_FENCES])
def test_every_documented_snippet_parses(fence: Fence) -> None:
    if fence.is_before_snippet:
        # "# Before" blocks illustrate an API that is gone, ellipsis and all.
        return
    _parsed(fence)


@pytest.mark.parametrize("fence", _ALL_FENCES, ids=[fence.location for fence in _ALL_FENCES])
def test_documented_imports_resolve(fence: Fence) -> None:
    if fence.is_before_snippet:
        return
    tree = _parsed(fence)
    assert tree is not None
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or not (node.module or "").startswith("sasvi"):
            continue
        try:
            module = importlib.import_module(node.module or "sasvi")
        except ImportError as exc:
            pytest.fail(f"{fence.location}: cannot import {node.module!r}: {exc}")
        for alias in node.names:
            if alias.name == "*":
                continue
            resolved = hasattr(module, alias.name)
            if not resolved:
                # A submodule import is legitimate too.
                try:
                    importlib.import_module(f"{node.module}.{alias.name}")
                    resolved = True
                except ImportError:
                    resolved = False
            assert resolved, f"{fence.location}: {node.module}.{alias.name} does not exist"


# Third-party modules a documented snippet may import: the SDK's own
# dependencies, plus the tools the testing and MCP guides are about.
_DOCUMENTED_THIRD_PARTY = frozenset({
    "httpx2",
    "pydantic",
    "attrs",
    "typer",
    "click",
    "rich",
    "pytest",  # mock-sasvi-for-pytest.md
    "vcr",  # mock-sasvi-for-pytest.md
    "mcp",  # mcp-auth-and-clients.md: the official MCP Python SDK
    "dotenv",  # the example notebooks' .env loader
})


@pytest.mark.parametrize("fence", _ALL_FENCES, ids=[fence.location for fence in _ALL_FENCES])
def test_documented_third_party_imports_are_real_packages(fence: Fence) -> None:
    """A snippet must not import a package a reader cannot install.

    Two guides began with ``from sasram.mcp import tool``; no such
    package exists, and the import gate above only looked at ``sasvi``.
    """
    if fence.is_before_snippet:
        return
    tree = _parsed(fence)
    assert tree is not None
    unknown: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots = [alias.name.split(".", 1)[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots = [node.module.split(".", 1)[0]]
        else:
            continue
        unknown.update(
            root
            for root in roots
            if root != "sasvi"
            and root not in sys.stdlib_module_names
            and root not in _DOCUMENTED_THIRD_PARTY
        )
    assert not unknown, f"{fence.location}: imports packages that do not exist: {sorted(unknown)}"


@pytest.mark.parametrize("fence", _ALL_FENCES, ids=[fence.location for fence in _ALL_FENCES])
def test_documented_client_calls_match_the_real_signature(fence: Fence) -> None:
    if fence.is_before_snippet:
        return
    tree = _parsed(fence)
    assert tree is not None
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        target = _CHECKED_CALLS.get(_call_name(node) or "")
        if target is None:
            continue
        if any(keyword.arg is None for keyword in node.keywords):
            continue  # `**kwargs` in a snippet: nothing to check
        if any(
            isinstance(argument, ast.Constant) and argument.value is Ellipsis
            for argument in node.args
        ):
            continue  # `SVIClient(...)` is a placeholder, not a call
        signature = inspect.signature(target)
        arguments: dict[str, Any] = {
            keyword.arg: None for keyword in node.keywords if keyword.arg is not None
        }
        try:
            signature.bind_partial(*[None] * len(node.args), **arguments)
        except TypeError as exc:
            pytest.fail(f"{fence.location}: {_call_name(node)}(...) would raise TypeError: {exc}")
        # `config=` wins over the flat connection keywords, which are then
        # silently ignored; the docs must not teach that combination.
        if "config" in arguments:
            flat = sorted(
                name
                for name in arguments
                if name != "config" and name in inspect.signature(sasvi.SVIConfig).parameters
            )
            assert not flat, (
                f"{fence.location}: {_call_name(node)}(config=..., {', '.join(flat)}=...) "
                "ignores the flat keywords; move them into SVIConfig"
            )


@pytest.mark.parametrize("path", DOC_PAGES, ids=_PAGE_IDS)
def test_backticked_sdk_type_names_exist(path: Any) -> None:
    text = path.read_text(encoding="utf-8")
    names = {
        match.group(1)
        # Two words or more: a bare `Error` or `Config` is prose, not a type.
        for match in re.finditer(r"`([A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]*)+)`", text)
        if match.group(1).endswith(_TYPE_SUFFIXES) and match.group(1) not in _NOT_OURS
    }
    # A handle type (manager, record, ...) is something a reader receives, so a
    # private home is fine; an exception is something a reader imports to
    # catch, so it needs a public import path.
    missing = sorted(
        name
        for name in names
        if name not in _PUBLIC_NAMES and (name.endswith("Error") or name not in _PRIVATE_ONLY_NAMES)
    )
    assert not missing, (
        f"{path.relative_to(REPO_ROOT)} references SDK types that do not exist "
        f"or have no public import path: {missing}"
    )


def test_an_error_defined_only_in_a_private_module_has_no_public_name() -> None:
    """The gate must not count a private-only exception as existing."""
    assert "PreviewMultiCallError" in _PUBLIC_NAMES
    assert "PreviewMultiCallError" not in _PRIVATE_ONLY_NAMES

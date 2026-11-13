# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A union-returning operation is type-checked, not cast.

The generated parser for a ``oneOf`` success body tries each variant in
turn and falls through on a mismatch. Handwritten code then did
``cast(ExpectedModel, result)``, so a body that failed the expected variant came
back as a different model under the expected type. ``reference_lists.get()``
returned a record wrapping a ``ReferenceListSummaryCollection``: ``label`` read
as ``None`` and the first write failed with "has no id".

The wire tests pin the reference-list fix. The AST guard reads the union
operations out of the generated tree and fails on a handwritten ``cast`` of one
of their results to a member model.
"""

from __future__ import annotations

import ast
import asyncio
import re
from pathlib import Path

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider
from sasvi.errors import MalformedResponseError

_SRC = Path(__file__).resolve().parents[1] / "src" / "sasvi"
_GENERATED_DIRS = ("_generated", "api")
_SUCCESS_PARSER = re.compile(r"_parse_response_2\d\d")
_OP_SUFFIXES = ("", "_async", "_detailed", "_detailed_async")

# Sites the guard would flag in files another change owns. Each entry is
# ``"<path relative to src/sasvi>::<function>"`` with the reason it is still a
# cast. Empty today: the only offenders were in reference_lists/service.py.
_ALLOWLIST: dict[str, str] = {}

# The item is missing the required ``archived`` key, so ``ReferenceList`` fails
# to parse and the generated parser falls through to the summary collection.
_FALLTHROUGH_BODY = {
    "id": 7,
    "name": "colors",
    "label": "Colors",
    "archived": False,
    "maxCodeLength": 10,
    "alphabeticalSort": False,
    "items": [{"id": 1, "code": "R", "label": "Red", "displayIndex": 0}],
}


def _client(body: dict[str, object]) -> sasvi.SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json=body, headers={"ETag": '"v1"'})

    transport = httpx2.MockTransport(handler)
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_get_refuses_a_body_that_parsed_as_the_other_variant(mode: str) -> None:
    lists = _client(_FALLTHROUGH_BODY).admin.reference_lists
    with pytest.raises(MalformedResponseError) as caught:
        if mode == "sync":
            lists.get(name="colors")
        else:
            asyncio.run(lists.get_async(name="colors"))
    message = str(caught.value)
    assert "get_reference_list_or_lists" in message
    assert "ReferenceListSummaryCollection" in message


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_refresh_refuses_a_body_that_parsed_as_the_other_variant(mode: str) -> None:
    from sasvi.reference_lists.service import ReferenceListRecord

    api = _client(_FALLTHROUGH_BODY).api.datahub
    record = ReferenceListRecord(datahub_api=api, name="colors")
    with pytest.raises(MalformedResponseError, match="ReferenceListSummaryCollection"):
        if mode == "sync":
            record.refresh()
        else:
            asyncio.run(record.refresh_async())


# ---------------------------------------------------------------------------
# AST guard
# ---------------------------------------------------------------------------


def _names(node: ast.AST) -> set[str]:
    found = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
    found |= {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}
    # Quoted annotations: cast("ReferenceList | None", ...).
    for n in ast.walk(node):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            found |= set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", n.value))
    return found


def _union_operations() -> dict[str, frozenset[str]]:
    """Map each union-returning operation name to its success member models."""
    operations: dict[str, frozenset[str]] = {}
    for path in sorted((_SRC / "_generated").glob("*/api/**/*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef) or node.returns is None:
                continue
            if not _SUCCESS_PARSER.fullmatch(node.name):
                continue
            if not isinstance(node.returns, ast.BinOp):
                continue
            members = frozenset(
                n.id for n in ast.walk(node.returns) if isinstance(n, ast.Name) and n.id != "list"
            )
            for suffix in _OP_SUFFIXES:
                operations[path.stem + suffix] = members
    return operations


def _sources(node: ast.AST, operations: dict[str, frozenset[str]]) -> set[str]:
    """Return the union operations an expression calls or names as a string."""
    found: set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute) and n.attr in operations:
            found.add(n.attr)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in operations:
            found.add(n.value)
    return found


def _violations_in(tree: ast.AST, operations: dict[str, frozenset[str]]) -> list[tuple[str, int]]:
    """Find ``cast(<member model>, <union operation result>)`` in one module.

    A name assigned from an expression that calls a union operation carries
    that operation, as does any name assigned from it, so the two-step form
    ``result = api.op(...); cast(Model, result)`` is caught too.
    """
    violations: list[tuple[str, int]] = []
    functions = [
        n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    for function in functions:
        tainted: dict[str, set[str]] = {}

        def origin(node: ast.AST, tainted: dict[str, set[str]] = tainted) -> set[str]:
            found = _sources(node, operations)
            for n in ast.walk(node):
                if isinstance(n, ast.Name):
                    found |= tainted.get(n.id, set())
            return found

        statements = sorted(
            (n for n in ast.walk(function) if isinstance(n, (ast.Assign, ast.AnnAssign))),
            key=lambda n: n.lineno,
        )
        for statement in statements:
            if statement.value is None:
                continue
            ops = origin(statement.value)
            if not ops:
                continue
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            for target in targets:
                for n in ast.walk(target):
                    if isinstance(n, ast.Name):
                        tainted.setdefault(n.id, set()).update(ops)
        for call in ast.walk(function):
            if not (
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Name)
                and call.func.id == "cast"
                and len(call.args) == 2
            ):
                continue
            target_names = _names(call.args[0])
            for op in origin(call.args[1]):
                if target_names & operations[op]:
                    violations.append((function.name, call.lineno))
                    break
    return violations


def _handwritten_modules() -> list[Path]:
    return [
        path
        for path in sorted(_SRC.rglob("*.py"))
        if path.relative_to(_SRC).parts[0] not in _GENERATED_DIRS
    ]


def test_the_generated_tree_still_has_the_union_operations() -> None:
    """The guard is only worth its name while it finds operations to guard."""
    operations = _union_operations()
    assert operations["get_reference_list_or_lists"] == {
        "ReferenceList",
        "ReferenceListSummaryCollection",
    }
    assert "get_relationship_link_or_links_detailed_async" in operations


def test_no_handwritten_cast_on_a_union_operation_result() -> None:
    operations = _union_operations()
    found: dict[str, int] = {}
    for path in _handwritten_modules():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for function, line in _violations_in(tree, operations):
            found[f"{path.relative_to(_SRC).as_posix()}::{function}"] = line
    unexpected = {site: line for site, line in found.items() if site not in _ALLOWLIST}
    assert not unexpected, (
        "cast() applied to the result of a union-returning operation. The generated "
        "parser falls through to the next variant on a mismatch, so check the type "
        "with isinstance and raise MalformedResponseError: "
        + ", ".join(f"{site} (line {line})" for site, line in sorted(unexpected.items()))
    )
    stale = sorted(set(_ALLOWLIST) - set(found))
    assert not stale, f"allowlist entries that no longer match a cast, remove them: {stale}"


def test_the_guard_catches_both_cast_shapes() -> None:
    operations = {"get_thing": frozenset({"Thing", "ThingCollection"})}
    direct = "def f(api):\n    return cast(Thing, ensure(api.get_thing(name='x')))\n"
    two_step = (
        "def g(api):\n"
        "    result = ensure(api.get_thing(name='x'))\n"
        "    return cast('Thing | None', result)\n"
    )
    by_name = (
        "def h(api):\n"
        "    op = getattr(api, 'get_thing')\n"
        "    response = op()\n"
        "    return cast(Thing, response.parsed)\n"
    )
    checked = (
        "def ok(api):\n"
        "    result = api.get_thing()\n"
        "    items = cast(list[Item], result.items)\n"
        "    return items\n"
    )
    assert [name for name, _ in _violations_in(ast.parse(direct), operations)] == ["f"]
    assert [name for name, _ in _violations_in(ast.parse(two_step), operations)] == ["g"]
    assert [name for name, _ in _violations_in(ast.parse(by_name), operations)] == ["h"]
    assert _violations_in(ast.parse(checked), operations) == []

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The dependency direction inside ``src/sasvi``, enforced.

The transport layer does not import feature implementations and never
has, but nothing said so. W11 wants the four largest handwritten modules split
along their responsibilities, and a split with no boundary check does not hold:
the next change re-crosses it and the tests still pass. This is the guard that
makes the splits durable, so it lands before them.

The rule is one-directional. Foundation knows nothing. Transport knows
foundation. Features know transport. The client assembles features. The CLI
sits on top of everything.

The first version of this guard resolved a relative import from the
importing *module's* name rather than its package, so ``from .._preview import
x`` inside ``alerts/_implementation.py`` became ``alerts._preview``. 554 of its
756 edges named modules that do not exist, every one of them looked like a
feature importing a feature, and the guard passed whatever a submodule
imported. The scan below resolves from the package, proves each target is a
file on disk, reads plain ``import`` statements too, and refuses a module it
has not been told how to classify.
"""

from __future__ import annotations

import ast
import json
import pathlib
from collections import defaultdict
from dataclasses import dataclass

import pytest

_SOURCE = pathlib.Path(__file__).resolve().parent.parent / "src" / "sasvi"
_CYCLES = pathlib.Path(__file__).resolve().parent / "snapshots" / "import_cycles.json"

FOUNDATION = "foundation"
TRANSPORT = "transport"
FEATURE = "feature"
ASSEMBLY = "assembly"
CLI = "cli"

_ORDER = [FOUNDATION, TRANSPORT, FEATURE, ASSEMBLY, CLI]

# Every top-level name under ``src/sasvi`` appears in exactly one of these. A new
# module fails ``test_every_module_is_classified`` until someone decides where
# it belongs; the old guard filed anything unknown under FEATURE, so a new core
# helper was never held to the transport rule.
_EXEMPT = frozenset({"_generated", "api"})
_LAYERS: dict[str, frozenset[str]] = {
    FOUNDATION: frozenset({
        "_typing",
        "_version",
        "_deprecation",
        "_logging",
        "handles",
        "errors",
        "_errors_build",
        "values",
        "_compatibility",
        "_filters",
        "_fsutil",
        "redaction",
    }),
    # ``_preview`` holds the RequestPreview dataclass and its builder. It imports
    # only ``_typing`` and ``errors``, and the alert and search services import
    # it, so it sits below them. ``_preview_runtime`` is the part that needs the
    # assembled client.
    TRANSPORT: frozenset({
        "_runtime",
        "config",
        "auth",
        "custom",
        "_service_utils",
        "_generated_reply",
        "_streaming",
        "_preview",
        # The settings resolver and the two files it reads: the profiles file
        # and the `sasvi auth login` cache. The client and the CLI both resolve
        # through them, so they sit below the client.
        "_token_store",
        "profiles",
        "settings",
    }),
    FEATURE: frozenset({
        "documents",
        "alerts",
        "search",
        "workflows",
        "admin",
        "reference_lists",
        "insights",
        "entities",
        "types",
        "_protocols",
        "_condition_records",
        "_job_handle",
        "_admin_scope",
        "_relationship_types",
        "_entity_metadata",
        "_document_write",
        "_document_runtime",
        "_document_runtime_attachments",
        "_document_runtime_base",
        "_document_runtime_children",
        "_document_runtime_comments",
        "_document_runtime_conditions",
        "_document_runtime_core",
        "_document_runtime_files",
        "_document_runtime_history",
        "_document_runtime_metadata",
        "_document_runtime_relationships",
        "_document_runtime_sheet_builders",
        "_document_runtime_sheet_ops",
        "_document_runtime_sheets",
        "_document_runtime_state",
        "_document_runtime_workspace_graph",
    }),
    ASSEMBLY: frozenset({"_client", "__init__", "_preview_runtime"}),
    # ``__main__`` is ``python -m sasvi``. It only calls ``sasvi.cli.app.main``.
    CLI: frozenset({"cli", "__main__"}),
}

TOP = "top"
DEFERRED = "deferred"
TYPING = "typing"


@dataclass(frozen=True)
class Edge:
    """One internal import.

    Attributes:
        importer: Dotted name of the importing module, relative to the package.
        imported: Dotted name of the imported module, relative to the package.
        kind: ``top`` for a module-level import, ``deferred`` for one inside a
            function, ``typing`` for one under ``if TYPE_CHECKING``.
        line: Line of the import statement.
    """

    importer: str
    imported: str
    kind: str
    line: int


def _layer(module: str, layers: dict[str, frozenset[str]] | None = None) -> str | None:
    """Return the layer a module belongs to, or ``None`` when it is exempt.

    Args:
        module: Dotted module path relative to the package.
        layers: Layer table to use; the repository's own by default.

    Returns:
        One of the layer names, or ``None`` for generated and raw-facade code.

    Raises:
        KeyError: When the module's top-level name is in no layer.
    """
    head = module.split(".", 1)[0]
    if head in _EXEMPT:
        return None
    for name, members in (layers or _LAYERS).items():
        if head in members:
            return name
    raise KeyError(f"{module!r} is not classified in tests/test_import_layers.py")


def _modules(source: pathlib.Path) -> dict[str, tuple[pathlib.Path, bool]]:
    """Map every module under ``source`` to its file and whether it is a package.

    Args:
        source: Package root to scan.

    Returns:
        Dotted name (``__init__`` for the root package) to ``(path, is_package)``.
    """
    found: dict[str, tuple[pathlib.Path, bool]] = {}
    for path in sorted(source.rglob("*.py")):
        parts = list(path.relative_to(source).with_suffix("").parts)
        is_package = parts[-1] == "__init__"
        if is_package:
            parts = parts[:-1]
        found[".".join(parts) or "__init__"] = (path, is_package)
    return found


def _is_type_checking_guard(test: ast.expr) -> bool:
    """Return whether an ``if`` test is exactly ``TYPE_CHECKING`` or ``typing.TYPE_CHECKING``.

    The scanner used to treat any test whose source merely
    contained ``TYPE_CHECKING`` as typing-only, so ``if not TYPE_CHECKING:``,
    ``if TYPE_CHECKING or True:`` and a name like ``MY_TYPE_CHECKING`` hid
    imports that run. Only the bare guard is false at runtime.

    Args:
        test: The ``if`` statement's condition.

    Returns:
        ``True`` only for the bare name or the ``typing`` attribute.
    """
    if isinstance(test, ast.Name):
        return test.id == "TYPE_CHECKING"
    return (
        isinstance(test, ast.Attribute)
        and test.attr == "TYPE_CHECKING"
        and isinstance(test.value, ast.Name)
        and test.value.id == "typing"
    )


class _ImportReader:
    """Collect the internal imports of one module."""

    def __init__(
        self,
        *,
        importer: str,
        package: list[str],
        root: str,
        modules: dict[str, tuple[pathlib.Path, bool]],
        edges: list[Edge],
        unresolved: list[str],
    ) -> None:
        self._importer = importer
        self._package = package
        self._root = root
        self._modules = modules
        self._edges = edges
        self._unresolved = unresolved

    def _record(self, target: str, kind: str, line: int) -> None:
        if target not in self._modules:
            self._unresolved.append(f"{self._importer}:{line} -> {target}")
            return
        self._edges.append(Edge(self._importer, target, kind, line))

    def _read(self, node: ast.AST, kind: str) -> None:
        if isinstance(node, ast.ImportFrom):
            named = node.module.split(".") if node.module else []
            if node.level == 0:
                if not named or named[0] != self._root:
                    return
                base = named[1:]
            else:
                # Level 1 is the importer's own *package*; each further level
                # climbs one more. Starting from the module name instead resolves
                # one level too deep.
                climb = node.level - 1
                if climb > len(self._package):
                    self._unresolved.append(
                        f"{self._importer}:{node.lineno} -> beyond the package root"
                    )
                    return
                base = self._package[: len(self._package) - climb] + named
            for alias in node.names:
                submodule = ".".join([*base, alias.name])
                # ``from pkg import name`` names a submodule when one exists,
                # and otherwise an attribute of the package itself.
                target = submodule if submodule in self._modules else ".".join(base) or "__init__"
                self._record(target, kind, node.lineno)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == self._root or alias.name.startswith(f"{self._root}."):
                    target = alias.name[len(self._root) + 1 :] or "__init__"
                    self._record(target, kind, node.lineno)

    def walk(self, node: ast.AST, kind: str = TOP) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.If) and _is_type_checking_guard(child.test):
                for guarded in child.body:
                    self._read(guarded, TYPING)
                    self.walk(guarded, TYPING)
                for other in child.orelse:
                    self._read(other, kind)
                    self.walk(other, kind)
                continue
            inner = kind
            if kind == TOP and isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                inner = DEFERRED
            self._read(child, inner)
            self.walk(child, inner)


def _scan(source: pathlib.Path, *, root: str = "sasvi") -> tuple[list[Edge], list[str]]:
    """Return every internal import under ``source`` and any unresolvable target.

    Args:
        source: Package root to scan.
        root: Importable name of that package, for absolute imports.

    Returns:
        The edges, and a description of each import that named no file on disk.
    """
    modules = _modules(source)
    edges: list[Edge] = []
    unresolved: list[str] = []
    for name, (path, is_package) in modules.items():
        if name.split(".", 1)[0] in _EXEMPT:
            continue
        if name == "__init__":
            package: list[str] = []
        else:
            package = name.split(".") if is_package else name.split(".")[:-1]
        _ImportReader(
            importer=name,
            package=package,
            root=root,
            modules=modules,
            edges=edges,
            unresolved=unresolved,
        ).walk(ast.parse(path.read_text(encoding="utf-8")))
    return edges, unresolved


def _violations(edges: list[Edge], layers: dict[str, frozenset[str]] | None = None) -> list[str]:
    found: set[str] = set()
    for edge in edges:
        source_layer = _layer(edge.importer, layers)
        target_layer = _layer(edge.imported, layers)
        if source_layer is None or target_layer is None:
            continue
        if _ORDER.index(target_layer) > _ORDER.index(source_layer):
            found.add(
                f"{edge.importer}:{edge.line} ({source_layer}) imports "
                f"{edge.imported} ({target_layer})"
            )
    return sorted(found)


def _cycles(edges: list[Edge]) -> list[list[str]]:
    """Return the import cycles that exist at runtime, largest first.

    A ``typing`` edge never executes, so it cannot close a cycle. A ``deferred``
    edge can: it only postpones the import until the function runs.

    Args:
        edges: Internal imports, as returned by :func:`_scan`.

    Returns:
        Each strongly connected component with more than one module, sorted.
    """
    graph: dict[str, set[str]] = defaultdict(set)
    for edge in edges:
        if edge.kind != TYPING and edge.importer != edge.imported:
            graph[edge.importer].add(edge.imported)
            graph.setdefault(edge.imported, set())

    index: dict[str, int] = {}
    low: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    components: list[list[str]] = []

    def enter(node: str) -> tuple[str, list[str]]:
        index[node] = low[node] = len(index)
        stack.append(node)
        on_stack.add(node)
        return node, sorted(graph[node])

    # Iterative Tarjan: the handwritten graph is deep enough that the recursive
    # form would depend on the interpreter's recursion limit.
    for start in sorted(graph):
        if start in index:
            continue
        work = [enter(start)]
        while work:
            node, pending = work[-1]
            if pending:
                successor = pending.pop()
                if successor not in index:
                    work.append(enter(successor))
                elif successor in on_stack:
                    low[node] = min(low[node], index[successor])
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                component: list[str] = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                if len(component) > 1:
                    components.append(sorted(component))
    return sorted(components, key=lambda component: (-len(component), component))


@pytest.fixture(scope="module")
def scanned() -> tuple[list[Edge], list[str]]:
    return _scan(_SOURCE)


def test_the_scan_sees_the_imports_it_is_meant_to_police(
    scanned: tuple[list[Edge], list[str]],
) -> None:
    """A layering guard that reads nothing passes for the wrong reason."""
    edges, _ = scanned
    assert len(edges) > 1000, len(edges)
    assert any(edge.importer.startswith("documents.") for edge in edges)
    assert {edge.kind for edge in edges} == {TOP, DEFERRED, TYPING}
    # An import the first version of this guard resolved to ``alerts._preview``.
    assert any(
        edge.importer == "alerts._services" and edge.imported == "_preview" for edge in edges
    )


def test_every_import_resolves_to_a_file(scanned: tuple[list[Edge], list[str]]) -> None:
    """An edge to a module that does not exist is a bug in this scanner."""
    _, unresolved = scanned
    assert not unresolved, "imports the scanner could not resolve:\n  " + "\n  ".join(unresolved)


def test_every_module_is_classified() -> None:
    """A new top-level module must be placed in a layer before it can land."""
    classified = set().union(*_LAYERS.values()) | _EXEMPT
    present = {name.split(".", 1)[0] for name in _modules(_SOURCE)}
    assert present - classified == set(), (
        f"add these to a layer in tests/test_import_layers.py: {sorted(present - classified)}"
    )
    assert classified - present == set(), (
        f"these are classified but no longer exist: {sorted(classified - present)}"
    )
    names = [name for members in _LAYERS.values() for name in members]
    assert len(names) == len(set(names)), "a module is listed in two layers"


def test_no_module_imports_a_layer_above_itself(scanned: tuple[list[Edge], list[str]]) -> None:
    """Dependencies point one way: foundation, transport, feature, client, CLI."""
    edges, _ = scanned
    violations = _violations(edges)
    assert not violations, (
        "these imports point the wrong way through the layering:\n  " + "\n  ".join(violations)
    )


def test_the_transport_layer_knows_nothing_about_features(
    scanned: tuple[list[Edge], list[str]],
) -> None:
    """Transport wiring must stay usable without importing any feature module.

    This is the boundary W11's module splits rely on: if transport can reach a
    feature implementation, splitting that implementation changes transport.
    """
    edges, _ = scanned
    leaked = sorted({
        f"{edge.importer}:{edge.line} -> {edge.imported}"
        for edge in edges
        if _layer(edge.importer) in {FOUNDATION, TRANSPORT}
        and _layer(edge.imported) in {FEATURE, ASSEMBLY, CLI}
    })
    assert not leaked, f"transport and foundation must not import feature code: {leaked}"


def test_no_feature_module_imports_the_cli(scanned: tuple[list[Edge], list[str]]) -> None:
    """The SDK must work with the CLI extra uninstalled."""
    edges, _ = scanned
    leaked = sorted({
        f"{edge.importer}:{edge.line} -> {edge.imported}"
        for edge in edges
        if _layer(edge.importer) in {FOUNDATION, TRANSPORT, FEATURE, ASSEMBLY}
        and _layer(edge.imported) == CLI
    })
    assert not leaked, f"the SDK must not depend on its own CLI: {leaked}"


# The search modules that turn clauses into SAND request bodies, and what they
# must not reach: the builders that send, response handling, the API facade
# and the transport.
_SEARCH_REQUEST_BUILDING = frozenset({
    "search._wire",
    "search._expressions",
    "search._order",
    "search._selection",
    "search._request",
})
_SEARCH_SENDING = frozenset({
    "search",
    "search._search",
    "search._pattern",
    "search._responses",
    "search.results",
    "api",
    "_runtime",
    "_client",
})


def test_search_request_building_reaches_no_client(
    scanned: tuple[list[Edge], list[str]],
) -> None:
    """W11: every body a search sends can be built and tested without a client.

    The expression, order, selection and request modules compile clauses into
    SAND request bodies. If one of them imports the builder that sends, the API
    facade or the transport, a body can no longer be built on its own.
    """
    edges, _ = scanned
    assert _SEARCH_REQUEST_BUILDING <= {edge.importer for edge in edges}
    leaked = sorted({
        f"{edge.importer}:{edge.line} -> {edge.imported}"
        for edge in edges
        if edge.importer in _SEARCH_REQUEST_BUILDING
        and (edge.imported in _SEARCH_SENDING or edge.imported.startswith("api."))
    })
    assert not leaked, f"search request building must not reach a client: {leaked}"


def test_runtime_import_cycles_match_the_recorded_ones(
    scanned: tuple[list[Edge], list[str]],
) -> None:
    """Import cycles may shrink, on purpose, and may never grow.

    Function-level imports held two cycles apart. Hoisting any one of them
    turned ``import sasvi`` into an ``ImportError``, and a module split inside the
    larger cycle could not be done one module at a time. The 14-module one is
    gone. The recorded cycles are a debt list: a new or larger
    cycle fails here, and so does a smaller one, so the file is tightened in the
    same change that removes an edge.
    """
    edges, _ = scanned
    recorded = json.loads(_CYCLES.read_text(encoding="utf-8"))["cycles"]
    assert _cycles(edges) == recorded, (
        "runtime import cycles changed. If a cycle shrank, update "
        f"tests/snapshots/{_CYCLES.name}; if one grew or appeared, remove the new edge."
    )


# --- The scanner itself, on packages built to break the old one -------------


def _write(root: pathlib.Path, files: dict[str, str]) -> pathlib.Path:
    for relative, body in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    return root


_TOY_LAYERS: dict[str, frozenset[str]] = {
    FOUNDATION: frozenset({"errors"}),
    TRANSPORT: frozenset({"_runtime"}),
    FEATURE: frozenset({"alerts"}),
    ASSEMBLY: frozenset({"__init__", "_client"}),
    # ``__main__`` is ``python -m sasvi``. It only calls ``sasvi.cli.app.main``.
    CLI: frozenset({"cli", "__main__"}),
}


def test_a_submodule_reaching_above_its_layer_is_caught(tmp_path: pathlib.Path) -> None:
    """``from .._client import x`` in a feature submodule resolves to ``_client``."""
    source = _write(
        tmp_path / "pkg",
        {
            "__init__.py": "",
            "errors.py": "",
            "_runtime.py": "",
            "_client.py": "",
            "cli/__init__.py": "",
            "alerts/__init__.py": "from ._implementation import thing\n",
            "alerts/_implementation.py": "from .._client import SVIClient\nthing = 1\n",
        },
    )

    edges, unresolved = _scan(source, root="pkg")

    assert unresolved == []
    assert Edge("alerts._implementation", "_client", TOP, 1) in edges
    assert Edge("alerts", "alerts._implementation", TOP, 1) in edges
    assert _violations(edges, _TOY_LAYERS) == [
        "alerts._implementation:1 (feature) imports _client (assembly)"
    ]


def test_plain_deferred_and_typing_imports_are_all_read(tmp_path: pathlib.Path) -> None:
    source = _write(
        tmp_path / "pkg",
        {
            "__init__.py": "",
            "errors.py": "",
            "_client.py": "",
            "cli/__init__.py": "",
            "alerts/__init__.py": "",
            "_runtime.py": (
                "from typing import TYPE_CHECKING\n"
                "import pkg.cli\n"
                "if TYPE_CHECKING:\n"
                "    from . import alerts\n"
                "def later():\n"
                "    from . import _client\n"
            ),
        },
    )

    edges, unresolved = _scan(source, root="pkg")

    assert unresolved == []
    assert {(edge.imported, edge.kind) for edge in edges if edge.importer == "_runtime"} == {
        ("cli", TOP),
        ("alerts", TYPING),
        ("_client", DEFERRED),
    }
    assert len(_violations(edges, _TOY_LAYERS)) == 3


_GUARD_PRELUDE = "import typing\nfrom typing import TYPE_CHECKING\nMY_TYPE_CHECKING = False\n"


@pytest.mark.parametrize(
    ("guard", "expected"),
    [
        ("if TYPE_CHECKING:", TYPING),
        ("if typing.TYPE_CHECKING:", TYPING),
        ("if not TYPE_CHECKING:", TOP),
        ("if TYPE_CHECKING or True:", TOP),
        ("if MY_TYPE_CHECKING:", TOP),
        ("if not typing.TYPE_CHECKING:", TOP),
    ],
)
def test_only_an_exact_type_checking_guard_is_typing_only(
    tmp_path: pathlib.Path, guard: str, expected: str
) -> None:
    """A condition that merely mentions ``TYPE_CHECKING`` can run."""
    source = _write(
        tmp_path / "pkg",
        {
            "__init__.py": "",
            "alerts/__init__.py": "",
            "_runtime.py": f"{_GUARD_PRELUDE}{guard}\n    from . import alerts\n",
        },
    )

    edges, unresolved = _scan(source, root="pkg")

    assert unresolved == []
    assert {(edge.imported, edge.kind) for edge in edges if edge.importer == "_runtime"} == {
        ("alerts", expected)
    }


def test_the_else_of_a_type_checking_guard_runs(tmp_path: pathlib.Path) -> None:
    """Only the guard's body is typing-only, never its ``else``."""
    source = _write(
        tmp_path / "pkg",
        {
            "__init__.py": "",
            "errors.py": "",
            "alerts/__init__.py": "",
            "_runtime.py": (
                f"{_GUARD_PRELUDE}"
                "if TYPE_CHECKING:\n"
                "    from . import errors\n"
                "else:\n"
                "    from . import alerts\n"
            ),
        },
    )

    edges, _ = _scan(source, root="pkg")

    assert {(edge.imported, edge.kind) for edge in edges if edge.importer == "_runtime"} == {
        ("errors", TYPING),
        ("alerts", TOP),
    }


def test_an_import_of_a_missing_module_is_reported(tmp_path: pathlib.Path) -> None:
    source = _write(
        tmp_path / "pkg",
        {"__init__.py": "", "alerts/__init__.py": "from ..nowhere import x\n"},
    )

    _, unresolved = _scan(source, root="pkg")

    assert unresolved == ["alerts:1 -> nowhere"]


def test_a_deferred_import_closes_a_cycle_and_a_typing_import_does_not(
    tmp_path: pathlib.Path,
) -> None:
    source = _write(
        tmp_path / "pkg",
        {
            "__init__.py": "",
            "a.py": "from . import b\n",
            "b.py": "def later():\n    from . import a\n",
            "c.py": "from . import d\n",
            "d.py": "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from . import c\n",
        },
    )

    edges, _ = _scan(source, root="pkg")

    assert _cycles(edges) == [["a", "b"]]


def test_an_unclassified_module_is_refused() -> None:
    with pytest.raises(KeyError, match="not classified"):
        _layer("brand_new_helper")

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Gate that diffs every handwritten sync method against its ``_async`` twin.

The handwritten layer keeps about 630 sync/async method pairs by hand. A fix
applied to one twin and not the other is invisible to the type checker and to
most tests, because each twin works on its own. Three such drifts had
shipped (an alert refresh that could set its snapshot to ``None`` in async
only, two async path searches that lost their next-page fetcher).

The check normalizes both twins and compares them. Normalizing removes what
must differ between a sync and an async function: ``await``, ``async def``,
``async for``, ``async with``, the ``_async`` / ``Async`` name tokens, the
async dunder names, docstrings, decorators and annotations. Each pair is then
one of:

* identical: the normalized sources match.
* thread bridge: the async twin calls ``asyncio.to_thread``. Reported, never
  failed, because such a twin has no body to compare. A bridge that is meant
  to stay is listed with a ``reason`` and no ``sha``, and the report marks it
  allowlisted.
* differing: the normalized sources differ. The pair must be listed in
  ``tools/twins_allowlist.json`` under ``"module:Qual.name"`` with the ``sha``
  of its normalized diff and a ``reason`` that says why the difference is
  harmless.

* unpaired: an ``async def`` with no sync function of the twin name in its
  module. It must be listed with a ``reason`` and no ``sha``, because a helper
  that only the async side has is exactly where a fix lands on one side only.

The check fails on a differing pair that is not listed, on a listed pair whose
diff hash changed, on an unlisted unpaired ``async def``, on a listed thread
bridge with no reason, and on a stale entry (the pair is now identical, is now
a thread bridge while its entry pins a diff ``sha``, or no longer exists).

A twin whose async spelling does not follow the ``_async`` convention is named
in ``_EXPLICIT_TWINS``: ``_aexecute_raw`` is the twin of ``_execute_raw``, and
``async_auth_flow`` of ``sync_auth_flow``.

Run ``python -m tools.check_twins``. ``--show KEY`` prints the normalized diff
of one pair, ``--list`` prints every differing pair with its hash.
"""

from __future__ import annotations

import argparse
import ast
import copy
import difflib
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TARGET = ROOT / "src" / "sasvi"
DEFAULT_ALLOWLIST = ROOT / "tools" / "twins_allowlist.json"

# Directory names (anywhere in the relative path) that are generated.
EXEMPT_DIR_PARTS = {"_generated", "api"}

IDENTICAL = "identical"
THREAD_BRIDGE = "thread-bridge"
DIFFERING = "differing"
UNPAIRED = "unpaired"

_DUNDER_TWINS = {
    "__aenter__": "__enter__",
    "__aexit__": "__exit__",
    "__aiter__": "__iter__",
    "__anext__": "__next__",
}

FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef


_HTTPX_READER_TWINS = {
    "aiter_bytes": "iter_bytes",
    "aiter_text": "iter_text",
    "aiter_lines": "iter_lines",
    "aiter_raw": "iter_raw",
    "aread": "read",
}


# Twins whose async spelling is an ``a`` prefix or a ``sync``/``async``
# word pair. ``normalize_name`` knew only the ``_async`` convention, so these
# four never paired: a fix applied to ``Search._execute_raw`` (every sync
# search) and not to ``_aexecute_raw`` (every async search), or to
# ``BearerTokenAuth.sync_auth_flow`` and not ``async_auth_flow`` (where the
# bearer token is injected and a 401 retried) passed the gate without a word.
# Matched as whole dotted components, so ``_aexecute_raw_cache`` is untouched.
_EXPLICIT_TWINS = {
    "_aexecute_raw": "_execute_raw",
    "_afind_paths_one_hop": "_find_paths_one_hop",
    "async_auth_flow": "sync_auth_flow",
    # ``submit_async_job`` submits a server-side "async job"; its ``async`` is
    # part of the noun, not the twin token. Without these two entries the
    # ``_async_`` rule rewrote both names to ``submit_job`` and the coroutine
    # ``submit_async_job_async`` found no twin.
    "submit_async_job": "submit_async_job",
    "submit_async_job_async": "submit_async_job",
    # The generator names an operation's async twin ``asyncio_detailed`` beside
    # ``sync_detailed``. Handwritten code that calls a generated module directly
    # differs only there.
    "asyncio_detailed": "sync_detailed",
}


def normalize_name(name: str) -> str:
    """Map an async identifier onto the name its sync twin carries.

    Args:
        name: An identifier, attribute name or string constant.

    Returns:
        The name with ``_async`` / ``Async`` tokens removed and async dunders,
        ``aclose``, the httpx2 readers and the ``_EXPLICIT_TWINS`` mapped to
        their sync spelling.
    """
    if "." in name:
        return ".".join(normalize_name(part) for part in name.split("."))
    explicit = _EXPLICIT_TWINS.get(name)
    if explicit is not None:
        return explicit
    name = re.sub(r"_async\b", "", name)
    name = re.sub(r"_async_", "_", name)
    name = name.replace("Async", "")
    for async_name, sync_name in _DUNDER_TWINS.items():
        name = name.replace(async_name, sync_name)
    name = name.replace("aclose", "close")
    # HTTPX spells its async body readers with an ``a`` prefix. They are the
    # same read, so a twin that differs only here is not a difference. Matched
    # as whole names, because a prefix rule would also rewrite ``aread_only``.
    return _HTTPX_READER_TWINS.get(name, name)


class _Normalizer(ast.NodeTransformer):
    """Rewrite a function so that a faithful async twin equals its sync twin."""

    def visit_Await(self, node: ast.Await) -> ast.AST:
        """Replace ``await x`` with ``x``."""
        return self.visit(node.value)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
        """Turn ``async def`` into ``def``."""
        new = ast.FunctionDef(**{field: getattr(node, field) for field in node._fields})
        return self.visit_FunctionDef(ast.copy_location(new, node))

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        """Drop the docstring, decorators and return annotation."""
        node.name = normalize_name(node.name)
        node.returns = None
        node.decorator_list = []
        if (
            node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)
        ):
            node.body = node.body[1:] or [ast.Pass()]
        self.generic_visit(node)
        return node

    def visit_AsyncFor(self, node: ast.AsyncFor) -> ast.AST:
        """Turn ``async for`` into ``for``."""
        new = ast.For(**{field: getattr(node, field) for field in node._fields})
        return self.generic_visit(ast.copy_location(new, node))

    def visit_AsyncWith(self, node: ast.AsyncWith) -> ast.AST:
        """Turn ``async with`` into ``with``."""
        new = ast.With(**{field: getattr(node, field) for field in node._fields})
        return self.generic_visit(ast.copy_location(new, node))

    def visit_Name(self, node: ast.Name) -> ast.AST:
        """Normalize a bare identifier."""
        node.id = normalize_name(node.id)
        return node

    def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
        """Normalize an attribute name."""
        # ``await asyncio.sleep(x)`` is the async spelling of ``time.sleep(x)``.
        if node.attr == "sleep" and isinstance(node.value, ast.Name) and node.value.id == "asyncio":
            node.value.id = "time"
        node.attr = normalize_name(node.attr)
        self.generic_visit(node)
        return node

    def visit_keyword(self, node: ast.keyword) -> ast.AST:
        """Normalize a keyword-argument name."""
        if node.arg is not None:
            node.arg = normalize_name(node.arg)
        self.generic_visit(node)
        return node

    def visit_arg(self, node: ast.arg) -> ast.AST:
        """Drop a parameter annotation."""
        node.arg = normalize_name(node.arg)
        node.annotation = None
        return node

    def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST | None:
        """Turn an annotated assignment into a plain one."""
        self.generic_visit(node)
        if node.value is None:
            return None
        return ast.copy_location(ast.Assign(targets=[node.target], value=node.value), node)

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        """Normalize a string constant, so log and error text may name the twin."""
        if isinstance(node.value, str):
            node.value = normalize_name(node.value)
        return node

    def _visit_comprehension(self, node: ast.AST) -> ast.AST:
        """Turn an async comprehension into a sync one."""
        self.generic_visit(node)
        for generator in getattr(node, "generators", []):
            generator.is_async = 0
        return node

    visit_ListComp = _visit_comprehension
    visit_SetComp = _visit_comprehension
    visit_DictComp = _visit_comprehension
    visit_GeneratorExp = _visit_comprehension


def normalized_source(function: FunctionNode) -> str:
    """Return the normalized source of one function.

    Args:
        function: The function node. It is copied, not mutated.

    Returns:
        Unparsed source after normalization.
    """
    tree = _Normalizer().visit(copy.deepcopy(function))
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)


def _calls_to_thread(function: FunctionNode) -> bool:
    """Return whether a function body calls ``asyncio.to_thread``.

    Args:
        function: The async twin.

    Returns:
        ``True`` when any call in the body targets a name or attribute
        ``to_thread``.
    """
    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue
        target = node.func
        if isinstance(target, ast.Attribute) and target.attr == "to_thread":
            return True
        if isinstance(target, ast.Name) and target.id == "to_thread":
            return True
    return False


def _functions(tree: ast.Module) -> dict[str, FunctionNode]:
    """Collect module-level functions and methods by qualified name.

    Functions nested inside a function are part of their parent's body and are
    compared with it.

    Args:
        tree: A parsed module.

    Returns:
        Qualified name (``Class.method`` or ``function``) to node.
    """
    found: dict[str, FunctionNode] = {}

    def walk(body: list[ast.stmt], prefix: str) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found.setdefault(f"{prefix}{node.name}", node)
            elif isinstance(node, ast.ClassDef):
                walk(node.body, f"{prefix}{node.name}.")

    walk(tree.body, "")
    return found


@dataclass(frozen=True)
class Pair:
    """One sync/async twin pair and its classification.

    Attributes:
        key: ``"module:Qual.name"`` of the sync twin.
        path: Source path relative to the scanned root's parent.
        sync_line: Line of the sync twin.
        async_line: Line of the async twin.
        status: ``identical``, ``thread-bridge``, ``differing`` or ``unpaired``
            (an ``async def`` with no sync twin; ``sync_line`` is then 0).
        diff: Normalized unified diff, empty unless the pair differs.
        sha: SHA-256 of ``diff`` without its hunk line numbers, empty unless
            the pair differs.
    """

    key: str
    path: str
    sync_line: int
    async_line: int
    status: str
    diff: str = ""
    sha: str = ""


def diff_sha(diff: str) -> str:
    """Hash a unified diff so that only a change to the difference moves it.

    Hunk headers carry line numbers, which move when an unrelated line above
    the difference is added. They are replaced by a bare ``@@`` first.

    Args:
        diff: Unified diff text.

    Returns:
        Hex SHA-256 digest.
    """
    stable = "\n".join("@@" if line.startswith("@@") else line for line in diff.splitlines())
    return hashlib.sha256(stable.encode("utf-8")).hexdigest()


def _module_name(path: Path, target: Path) -> str:
    """Return the dotted module name of a file under the scanned package.

    Args:
        path: The source file.
        target: The scanned package directory (or a single file).

    Returns:
        Dotted name rooted at the package directory's own name.
    """
    base = target.parent if target.is_dir() else path.parent
    parts = list(path.relative_to(base).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _is_async_name(qualname: str) -> bool:
    """Return whether a qualified name belongs to the async side of a pair."""
    return normalize_name(qualname) != qualname


def _is_async_side(qualname: str, node: FunctionNode) -> bool:
    """Return whether a function is the async side of a pair, by name or by kind.

    Pairing by name alone let an ``async def`` with no async token in its
    name (``_settle``) fall outside the gate. A coroutine function is the
    async side whatever it is called.
    """
    return _is_async_name(qualname) or isinstance(node, ast.AsyncFunctionDef)


def find_pairs(target: Path = DEFAULT_TARGET) -> list[Pair]:
    """Pair and classify every sync/async twin under a package.

    A pair is two functions in one module whose qualified names are equal once
    normalized: ``Alert.refresh`` with ``Alert.refresh_async``, ``Pager.next``
    with ``AsyncPager.next``, ``Stream.__enter__`` with ``Stream.__aenter__``.

    Args:
        target: Package directory or single file to scan.

    Returns:
        Pairs sorted by key.
    """
    files = sorted(target.rglob("*.py")) if target.is_dir() else [target]
    pairs: list[Pair] = []
    for path in files:
        relative = path.relative_to(target) if target.is_dir() else Path(path.name)
        if EXEMPT_DIR_PARTS.intersection(relative.parts):
            continue
        functions = _functions(ast.parse(path.read_text(encoding="utf-8")))
        module = _module_name(path, target)
        for qualname, async_node in functions.items():
            if not _is_async_side(qualname, async_node):
                continue
            shown = str(Path(target.name) / relative) if target.is_dir() else path.name
            sync_node = functions.get(normalize_name(qualname))
            if sync_node is None or sync_node is async_node:
                if not isinstance(async_node, ast.AsyncFunctionDef):
                    # A plain def whose name carries an async token is not a
                    # coroutine and has nothing to pair with.
                    continue
                # An async def with no sync twin was skipped without a
                # word, so the one place every async search executes had no
                # gate at all. It is reported and must be allowlisted.
                pairs.append(Pair(f"{module}:{qualname}", shown, 0, async_node.lineno, UNPAIRED))
                continue
            key = f"{module}:{normalize_name(qualname)}"
            common = (key, shown, sync_node.lineno, async_node.lineno)
            if _calls_to_thread(async_node):
                pairs.append(Pair(*common, THREAD_BRIDGE))
                continue
            sync_source = normalized_source(sync_node)
            async_source = normalized_source(async_node)
            if sync_source == async_source:
                pairs.append(Pair(*common, IDENTICAL))
                continue
            diff = "\n".join(
                difflib.unified_diff(
                    sync_source.splitlines(),
                    async_source.splitlines(),
                    "sync",
                    "async",
                    lineterm="",
                    n=1,
                )
            )
            pairs.append(Pair(*common, DIFFERING, diff, diff_sha(diff)))
    return sorted(pairs, key=lambda pair: pair.key)


def load_allowlist(path: Path) -> dict[str, dict[str, str]]:
    """Read the allowlist file.

    Args:
        path: JSON file mapping a pair key to ``{"sha": ..., "reason": ...}``.

    Returns:
        The mapping, empty when the file does not exist.
    """
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {key: value for key, value in data.items() if not key.startswith("_")}


def check(pairs: list[Pair], allowlist: dict[str, dict[str, str]]) -> list[str]:
    """Compare classified pairs with the allowlist.

    Args:
        pairs: Output of :func:`find_pairs`.
        allowlist: Output of :func:`load_allowlist`.

    Returns:
        One message per failure. Empty when the check passes.
    """
    failures: list[str] = []
    by_key = {pair.key: pair for pair in pairs}
    for pair in pairs:
        if pair.status == THREAD_BRIDGE:
            # A bridge kept on purpose is listed with a reason and no sha. An
            # entry with a sha described a differing pair and is stale (below).
            entry = allowlist.get(pair.key)
            if entry is not None and not entry.get("sha"):
                if not str(entry.get("reason", "")).strip():
                    failures.append(
                        f"{pair.path}: the allowlist entry for {pair.key} has no reason"
                    )
            continue
        if pair.status == UNPAIRED:
            entry = allowlist.get(pair.key)
            if entry is None:
                failures.append(
                    f"{pair.path}:{pair.async_line}: {pair.key} is an async def with no sync "
                    f"twin. Name its twin in _EXPLICIT_TWINS, give it one, or add an allowlist "
                    f"entry with a reason and no sha."
                )
            elif entry.get("sha"):
                failures.append(
                    f"{pair.path}:{pair.async_line}: {pair.key} has no sync twin, but its "
                    f"allowlist entry carries a sha. Remove the sha."
                )
            elif not str(entry.get("reason", "")).strip():
                failures.append(f"{pair.path}: the allowlist entry for {pair.key} has no reason")
            continue
        if pair.status != DIFFERING:
            continue
        where = f"{pair.path}:{pair.sync_line}/{pair.async_line}"
        entry = allowlist.get(pair.key)
        if entry is None:
            failures.append(
                f"{where}: {pair.key} differs from its async twin and is not allowlisted "
                f"(sha {pair.sha}). Make the twins match, or add an entry with a specific "
                f"reason.\n{pair.diff}"
            )
        elif entry.get("sha") != pair.sha:
            failures.append(
                f"{where}: {pair.key} is allowlisted, but its difference changed "
                f"(listed {entry.get('sha')}, now {pair.sha}). Review the diff and update "
                f"the entry.\n{pair.diff}"
            )
        elif not str(entry.get("reason", "")).strip():
            failures.append(f"{where}: the allowlist entry for {pair.key} has no reason")
    for key in sorted(allowlist):
        listed = by_key.get(key)
        if listed is None:
            failures.append(f"stale allowlist entry {key}: no such twin pair. Remove the entry.")
        elif listed.status not in (DIFFERING, UNPAIRED, THREAD_BRIDGE) or (
            listed.status == THREAD_BRIDGE and allowlist[key].get("sha")
        ):
            failures.append(
                f"stale allowlist entry {key}: the pair is now {listed.status}. Remove the entry."
            )
    return failures


def main(argv: list[str] | None = None) -> int:
    """Run the twin check.

    Args:
        argv: Optional argument list.

    Returns:
        Process exit code: 0 when every differing pair is allowlisted with a
        current hash and no entry is stale, 1 otherwise.
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    parser.add_argument("--allowlist", type=Path, default=DEFAULT_ALLOWLIST)
    parser.add_argument("--list", action="store_true", help="Print every differing pair.")
    parser.add_argument("--show", metavar="KEY", help="Print the normalized diff of one pair.")
    args = parser.parse_args(argv)

    pairs = find_pairs(args.target)
    if args.show:
        for pair in pairs:
            if pair.key == args.show:
                print(f"{pair.key} [{pair.status}] {pair.sha}\n{pair.diff}")
                return 0
        print(f"no twin pair {args.show!r}", file=sys.stderr)
        return 1
    if args.list:
        for pair in pairs:
            if pair.status == DIFFERING:
                print(f"{pair.sha}  {pair.key}  {pair.path}:{pair.sync_line}/{pair.async_line}")
        return 0

    counts = {status: 0 for status in (IDENTICAL, THREAD_BRIDGE, DIFFERING, UNPAIRED)}
    for pair in pairs:
        counts[pair.status] += 1
    print(
        f"twin pairs={len(pairs)} identical={counts[IDENTICAL]} "
        f"thread-bridge={counts[THREAD_BRIDGE]} differing={counts[DIFFERING]} "
        f"unpaired={counts[UNPAIRED]}"
    )
    allowlist = load_allowlist(args.allowlist)
    for pair in pairs:
        if pair.status == THREAD_BRIDGE:
            kept = " (allowlisted)" if pair.key in allowlist else ""
            print(f"  thread bridge: {pair.key}{kept}")
        elif pair.status == UNPAIRED:
            print(f"  unpaired async: {pair.key}")
    failures = check(pairs, allowlist)
    for failure in failures:
        print(f"FAIL {failure}", file=sys.stderr)
    if failures:
        print(f"\n{len(failures)} twin check failure(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

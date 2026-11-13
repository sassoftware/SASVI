# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Every raw-HTTP escape site is inventoried, and reuses the hardened transport.

Sixteen places in the handwritten layer send a request outside the
generated bindings. All of them reuse the hardened client, and about ten carry
an at-site reason; none of that was written down anywhere a reader could find
it, and nothing stopped a new one appearing with neither.

Two guards here. One keeps ``internal/raw-http-escapes.md`` honest about which
modules escape. The other is the property that actually matters: no handwritten
module may build its own HTTP client, because that is how a request loses auth,
TLS settings, the retry policy, the request deadline, the response budget and
header redaction all at once.

The second guard used to look only inside files whose text contained
``get_httpx_client()``, with a regex for ``httpx2.Client(``. A new module that
built a client, called ``httpx2.get(...)`` or imported ``requests`` was never
read, and ``from httpx2 import Client`` slipped past the regex. The scan now
parses every handwritten module with ``ast``.
"""

from __future__ import annotations

import ast
import pathlib
import re

import pytest

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_SOURCE = _ROOT / "src" / "sasvi"
_INVENTORY = _ROOT / "internal" / "raw-http-escapes.md"

# Generated trees are not handwritten; `tools/generate_sdk` owns what they call.
_GENERATED = frozenset({"_generated", "api"})

_HARDENED_ACCESSORS = frozenset({"get_httpx_client", "get_async_httpx_client"})
_CLIENT_CLASSES = frozenset({"httpx2.Client", "httpx2.AsyncClient"})
_HTTPX_VERBS = frozenset({
    "get",
    "post",
    "put",
    "patch",
    "delete",
    "head",
    "options",
    "request",
    "stream",
})
_OTHER_HTTP_STACKS = ("requests", "urllib.request", "urllib3", "aiohttp", "http.client")

# Modules allowed to talk HTTP on their own, each with the reason. An entry that
# stops offending fails `test_the_allowlist_has_no_stale_entries`.
_ALLOWED: dict[str, str] = {
    "_runtime.py": (
        "builds the hardened clients: RetryingClient and RetryingAsyncClient subclass "
        "httpx2.Client and httpx2.AsyncClient here"
    ),
}


def _handwritten_modules(root: pathlib.Path) -> list[pathlib.Path]:
    return [
        path
        for path in sorted(root.rglob("*.py"))
        if path.relative_to(root).parts[0] not in _GENERATED
    ]


def _is_other_stack(module: str) -> bool:
    return any(module == name or module.startswith(name + ".") for name in _OTHER_HTTP_STACKS)


class _HttpScan(ast.NodeVisitor):
    """Collect own-client findings and hardened-accessor calls in one module."""

    def __init__(self) -> None:
        self.findings: list[tuple[int, str]] = []
        self.escape_lines: list[int] = []
        self._httpx_modules: set[str] = set()
        self._httpx_names: dict[str, str] = {}

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            if alias.name == "httpx2":
                self._httpx_modules.add(alias.asname or "httpx2")
            elif _is_other_stack(alias.name):
                self.findings.append((node.lineno, f"imports {alias.name}"))

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        module = node.module or ""
        if node.level:
            return
        for alias in node.names:
            qualified = f"{module}.{alias.name}"
            if module == "httpx2":
                self._httpx_names[alias.asname or alias.name] = qualified
            elif _is_other_stack(module) or _is_other_stack(qualified):
                self.findings.append((node.lineno, f"imports {qualified}"))

    def _resolve(self, node: ast.expr) -> str | None:
        if isinstance(node, ast.Name):
            return self._httpx_names.get(node.id)
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id in self._httpx_modules
        ):
            return f"httpx2.{node.attr}"
        return None

    def visit_Call(self, node: ast.Call) -> None:
        target = self._resolve(node.func)
        if target in _CLIENT_CLASSES:
            self.findings.append((node.lineno, f"builds its own {target}"))
        elif target is not None and target.removeprefix("httpx2.") in _HTTPX_VERBS:
            self.findings.append((node.lineno, f"calls {target}() on the bare httpx2 module"))
        if isinstance(node.func, ast.Attribute) and node.func.attr in _HARDENED_ACCESSORS:
            self.escape_lines.append(node.lineno)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for base in node.bases:
            target = self._resolve(base)
            if target in _CLIENT_CLASSES:
                self.findings.append((node.lineno, f"subclasses {target}"))
        self.generic_visit(node)


def _scan(path: pathlib.Path) -> _HttpScan:
    scan = _HttpScan()
    scan.visit(ast.parse(path.read_text(encoding="utf-8"), filename=str(path)))
    return scan


def _own_http_findings(root: pathlib.Path, allowed: dict[str, str]) -> list[str]:
    """Return every place a handwritten module under ``root`` talks HTTP by itself.

    Args:
        root: Package directory to scan.
        allowed: Module paths relative to ``root`` that are exempt, with reasons.

    Returns:
        One ``module:line: finding`` string per offence.
    """
    offenders: list[str] = []
    for path in _handwritten_modules(root):
        relative = path.relative_to(root).as_posix()
        if relative in allowed:
            continue
        offenders.extend(
            f"{relative}:{line}: {finding}" for line, finding in sorted(_scan(path).findings)
        )
    return offenders


def _escape_modules() -> set[str]:
    """Return every handwritten module that reaches for a hardened HTTP client.

    Returns:
        Module paths relative to ``src/sasvi``.
    """
    return {
        path.relative_to(_SOURCE).as_posix()
        for path in _handwritten_modules(_SOURCE)
        if path.name != "_runtime.py" and _scan(path).escape_lines
    }


#: Every handwritten module that still reaches for a hardened client. The rest
#: moved onto generated operations; what is left either sends
#: nothing (a base URL or the response cap is read) or has no spec operation.
_EXPECTED_ESCAPE_MODULES = {
    "_document_runtime_attachments.py",
    "_streaming.py",
    "admin/_transport.py",
    "auth.py",
    "documents/insights.py",
}


def test_the_scan_finds_the_escape_sites_it_is_meant_to_guard() -> None:
    """A guard that finds nothing passes for the wrong reason, so the set is exact."""
    assert _escape_modules() == _EXPECTED_ESCAPE_MODULES


def _inventory_text() -> str:
    """Return the escape inventory, skipping when it is not in this checkout.

    ``internal/`` is stripped by ``scripts/promote.sh`` and does not exist on
    the lean production ``main`` branch, so these two guards raised
    ``FileNotFoundError`` there. They are dev-branch guards; on ``main`` there
    is nothing to enforce. The third test in this file reads only ``src/``, so
    the property that actually matters is still checked on both branches.

    Returns:
        The inventory's text.
    """
    if not _INVENTORY.is_file():
        pytest.skip("internal/raw-http-escapes.md not present (lean/production checkout)")
    return _INVENTORY.read_text(encoding="utf-8")


def test_every_escape_site_is_in_the_inventory() -> None:
    """A new raw-HTTP call must come with its reason and a removal condition."""
    inventory = _inventory_text()
    missing = sorted(module for module in _escape_modules() if module not in inventory)
    assert not missing, (
        "these modules send requests outside the generated bindings and are not "
        f"in internal/raw-http-escapes.md: {missing}\n"
        "Add a row naming why it escapes and what would let it stop."
    )


def test_the_inventory_gives_every_site_a_removal_condition() -> None:
    """An escape with no exit is a permanent second SDK."""
    inventory = _inventory_text()
    rows = [
        line for line in inventory.splitlines() if line.startswith("| `") and line.count("|") >= 4
    ]
    assert rows, "the inventory table has no rows"
    for row in rows:
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        assert cells[1], f"no reason recorded: {row}"
        assert cells[2], f"no removal condition recorded: {row}"


_COUNT_WORDS = {
    word: number
    for number, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen "
        "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
    )
}


def test_the_inventory_states_its_own_row_count() -> None:
    """The prose count drifted from the table once ("sixteen" over fifteen rows)."""
    inventory = _inventory_text()
    rows = [
        line for line in inventory.splitlines() if line.startswith("| `") and line.count("|") >= 4
    ]
    match = re.search(r"The table has (\w+) rows", inventory)
    assert match, "state the row count as 'The table has <n> rows'"
    assert _COUNT_WORDS[match.group(1)] == len(rows), (match.group(1), len(rows))


def test_the_locked_document_writes_no_longer_escape() -> None:
    """The PUT and the sheet PATCH run through generated operations: nothing is sent by hand."""
    source = (_SOURCE / "_document_write.py").read_text(encoding="utf-8")
    assert _scan(_SOURCE / "_document_write.py").escape_lines == []
    for call in (
        "_put_document_op.sync_detailed(",
        "_put_document_op.asyncio_detailed(",
        "_patch_document_op.sync_detailed(",
        "_patch_document_op.asyncio_detailed(",
    ):
        assert call in source, call


@pytest.mark.parametrize("module", ["admin/_indexing.py", "admin/_synonyms.py"])
def test_the_sand_index_and_synonym_writes_no_longer_escape(module: str) -> None:
    """The SAND index and synonym writes run through the generated operations."""
    assert _scan(_SOURCE / module).escape_lines == []


def test_no_handwritten_module_talks_http_by_itself() -> None:
    """Reusing the hardened client is what keeps every guarantee attached.

    A module that constructs ``httpx2.Client()``, calls ``httpx2.get()`` or brings
    in another HTTP stack loses bearer auth, the configured TLS settings, the
    retry policy, the deadline, the response budget and
    ``sasvi._logging`` redaction in one step. This test reads only ``src/``, so it
    runs on the lean ``main`` branch too.
    """
    offenders = _own_http_findings(_SOURCE, _ALLOWED)
    assert not offenders, (
        "handwritten modules must borrow the hardened client through "
        "get_httpx_client() / get_async_httpx_client():\n  " + "\n  ".join(offenders)
    )


def test_the_allowlist_has_no_stale_entries() -> None:
    """An exemption that no longer exempts anything hides the next offender."""
    for module, reason in _ALLOWED.items():
        assert reason
        assert (_SOURCE / module).is_file(), module
        assert _scan(_SOURCE / module).findings, f"{module} no longer needs its exemption"


@pytest.mark.parametrize(
    ("source", "finding"),
    [
        ("import httpx2\n\nhttpx2.get('https://example.test')\n", "calls httpx2.get()"),
        (
            "import httpx2 as h\n\nh.stream('GET', 'https://example.test')\n",
            "calls httpx2.stream()",
        ),
        ("from httpx2 import Client\n\nClient()\n", "builds its own httpx2.Client"),
        ("from httpx2 import AsyncClient as A\n\nA()\n", "builds its own httpx2.AsyncClient"),
        ("import httpx2\n\nclient = httpx2.Client(verify=False)\n", "builds its own httpx2.Client"),
        ("import httpx2\n\nclass Mine(httpx2.Client):\n    pass\n", "subclasses httpx2.Client"),
        ("import requests\n", "imports requests"),
        ("from urllib.request import urlopen\n", "imports urllib.request.urlopen"),
        ("from urllib import request\n", "imports urllib.request"),
        ("import urllib3\n", "imports urllib3"),
        ("import aiohttp\n", "imports aiohttp"),
        ("import http.client\n", "imports http.client"),
    ],
    ids=lambda value: value.replace("\n", " ")[:40] if "\n" in value else None,
)
def test_the_scan_flags_a_module_that_talks_http_by_itself(
    tmp_path: pathlib.Path, source: str, finding: str
) -> None:
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "offender.py").write_text(source, encoding="utf-8")

    offenders = _own_http_findings(tmp_path, {})

    assert len(offenders) == 1, offenders
    assert offenders[0].startswith("sub/offender.py:")
    assert finding in offenders[0]


def test_the_scan_ignores_strings_borrowed_clients_and_generated_trees(
    tmp_path: pathlib.Path,
) -> None:
    (tmp_path / "template.py").write_text(
        'import httpx2\n\nCODE = "async with httpx2.AsyncClient() as client:"\n'
        "def send(generated: object) -> httpx2.Response:\n"
        "    return generated.get_httpx_client().get('/x')\n",
        encoding="utf-8",
    )
    (tmp_path / "_generated").mkdir()
    (tmp_path / "_generated" / "client.py").write_text(
        "import httpx2\n\nhttpx2.Client()\n", encoding="utf-8"
    )

    assert _own_http_findings(tmp_path, {}) == []
    assert _scan(tmp_path / "template.py").escape_lines == [5]


def test_the_child_attachment_module_sends_nothing_by_hand() -> None:
    """The child ETag read, image delete and upload are generated calls."""
    assert _scan(_SOURCE / "_document_runtime_children.py").escape_lines == []


def test_the_parent_attachment_module_only_reads_the_base_url() -> None:
    """The one accessor left reads ``base_url`` and sends nothing."""
    source = (_SOURCE / "_document_runtime_attachments.py").read_text(encoding="utf-8")
    assert len(_scan(_SOURCE / "_document_runtime_attachments.py").escape_lines) == 1
    assert source.count("self._httpx_client()") == 1
    assert 'getattr(self._httpx_client(), "base_url", None)' in source

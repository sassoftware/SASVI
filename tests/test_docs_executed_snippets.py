# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Run the documented pytest examples against the real SDK.

The mock-transport examples in the testing guide and the pytest recipe only
parsed. Run, they failed: one broad URL suffix answered both the alerts and the
Data Hub request with snake_case fields, so ``current_score`` came back
``None``, and the retry example counted the hydration request as a retry.

A fence preceded by ``<!-- executed: <group> -->`` is run: every fence of a
group, in page order, becomes one test module that pytest runs in a
subprocess, and every test in it must pass.
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest

from tests.doc_fences import DOC_PAGES, REPO_ROOT, Fence, python_fences

_MARKER = re.compile(r"<!--\s*executed:\s*(?P<group>[\w-]+)\s*-->")


def _groups() -> dict[str, list[Fence]]:
    groups: dict[str, list[Fence]] = defaultdict(list)
    for page in DOC_PAGES:
        lines = page.read_text(encoding="utf-8").splitlines()
        for fence in python_fences(page):
            # fence.line is the first code line; the fence opener sits above it
            # and the marker above that.
            marker = _MARKER.search(lines[fence.line - 3]) if fence.line >= 3 else None
            if marker:
                groups[marker.group("group")].append(fence)
    return dict(groups)


_GROUPS = _groups()
#: Groups whose fences define pytest tests; the others are exercised below.
_TEST_GROUPS = sorted(
    group
    for group, fences in _GROUPS.items()
    if any(re.search(r"^(?:async )?def test_", fence.source, re.M) for fence in fences)
)


def test_the_documented_examples_are_marked_for_execution() -> None:
    assert {"mock-transport", "testing-guide", "mcp-session-store"} <= set(_GROUPS)


@pytest.mark.parametrize("group", _TEST_GROUPS)
def test_documented_pytest_examples_pass(group: str, tmp_path: Path) -> None:
    fences = _GROUPS[group]
    module = tmp_path / f"test_doc_{group.replace('-', '_')}.py"
    module.write_text("\n\n".join(fence.source for fence in fences), encoding="utf-8")
    expected = sum(len(re.findall(r"^(?:async )?def test_", f.source, re.M)) for f in fences)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", str(module), "-q", "-p", "no:cacheprovider"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    locations = ", ".join(fence.location for fence in fences)
    assert result.returncode == 0, f"{locations}\n{result.stdout[-3000:]}{result.stderr[-1000:]}"
    assert f"{expected} passed" in result.stdout, result.stdout[-1000:]


def test_the_repository_root_is_where_the_pages_are() -> None:
    assert all(page.is_relative_to(REPO_ROOT) for page in DOC_PAGES)


# --- the MCP session store ---------------------------------------------------


def _session_store() -> tuple[dict[str, object], list[object]]:
    """Exec the documented store with a client class that records each close."""
    namespace: dict[str, object] = {}
    exec(compile(_GROUPS["mcp-session-store"][0].source, "mcp-session-store", "exec"), namespace)
    closed: list[object] = []
    base = namespace["SVIClient"]

    class RecordingClient(base):  # type: ignore[misc, valid-type]
        def close(self) -> None:
            closed.append(self)
            super().close()

    namespace["SVIClient"] = RecordingClient
    return namespace, closed


def _key(namespace: dict[str, object], session: str, token: str = "t1") -> object:
    return namespace["ClientCacheKey"](  # type: ignore[operator]
        session_id=session,
        user_id="u",
        base_url="https://viya.example.test",
        token_fingerprint=token,
    )


def test_the_documented_session_store_closes_what_it_drops() -> None:
    """The lru_cache example dropped evicted clients without closing them."""
    namespace, closed = _session_store()
    store = namespace["SessionClients"](maxsize=2)  # type: ignore[operator]
    clients = {}
    for session in ("a", "b", "c"):  # "a" is evicted when "c" arrives
        with store.client(_key(namespace, session), "token") as client:
            clients[session] = client
    assert closed == [clients["a"]]

    with store.client(_key(namespace, "b", token="t2"), "new-token") as replaced:
        pass  # a new token for session "b" replaces its client
    assert closed == [clients["a"], clients["b"]]

    store.end_session("c")
    store.close()
    assert closed == [clients["a"], clients["b"], clients["c"], replaced]
    assert len(closed) == len({id(client) for client in closed})


def test_the_documented_session_store_never_closes_a_client_in_use() -> None:
    namespace, closed = _session_store()
    store = namespace["SessionClients"](maxsize=1)  # type: ignore[operator]
    with store.client(_key(namespace, "a"), "token") as busy:
        with store.client(_key(namespace, "b"), "token"):
            assert closed == []  # "a" is evicted but its call is still running
        assert busy not in closed
    assert closed == [busy]
    store.close()

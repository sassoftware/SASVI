# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for ``tools/check_twins.py``, the sync/async twin gate.

The gate has to pass an identical pair, fail a behavioural difference, pass a
difference that the allowlist pins by hash, and fail an allowlist entry that no
longer matches a differing pair. One more test runs it over the real tree, so a
drift or a stale entry fails the offline suite as well as the gate.
"""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

import pytest

from tools import check_twins

IDENTICAL = '''
class Service:
    def get(self, item_id):
        """Read one item."""
        return self._api.read(item_id=item_id)

    async def get_async(self, item_id: str) -> object:
        """Asynchronously read one item."""
        return await self._api.read_async(item_id=item_id)

    def walk(self):
        with self._lock:
            for page in self._pages():
                yield [row for row in page]

    async def walk_async(self):
        async with self._lock:
            async for page in self._pages_async():
                yield [row async for row in page]
'''

DRIFTED = """
class Service:
    def refresh(self):
        found = self._api.read(item_id=self.id)
        if found is None:
            raise LookupError(self.id)
        self.snapshot = found

    async def refresh_async(self):
        found = await self._api.read_async(item_id=self.id)
        self.snapshot = found
"""

BRIDGED = """
import asyncio


class Service:
    def send(self, body):
        return self._api.send(body=body)

    async def send_async(self, body):
        return await asyncio.to_thread(self.send, body)
"""


def _package(tmp_path: Path, source: str) -> Path:
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "service.py").write_text(textwrap.dedent(source), encoding="utf-8")
    return package


def _allowlist(tmp_path: Path, entries: dict[str, dict[str, str]]) -> Path:
    path = tmp_path / "allow.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    return path


def _run(package: Path, allowlist: Path) -> int:
    return check_twins.main(["--target", str(package), "--allowlist", str(allowlist)])


def test_an_identical_pair_passes(tmp_path: Path) -> None:
    package = _package(tmp_path, IDENTICAL)

    pairs = check_twins.find_pairs(package)

    assert [(pair.key, pair.status) for pair in pairs] == [
        ("pkg.service:Service.get", check_twins.IDENTICAL),
        ("pkg.service:Service.walk", check_twins.IDENTICAL),
    ]
    assert _run(package, _allowlist(tmp_path, {})) == 0


def test_a_behavioural_difference_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    package = _package(tmp_path, DRIFTED)

    assert _run(package, _allowlist(tmp_path, {})) == 1

    err = capsys.readouterr().err
    assert "pkg.service:Service.refresh differs from its async twin" in err
    assert "-    if found is None:" in err


def test_an_allowlisted_difference_passes(tmp_path: Path) -> None:
    package = _package(tmp_path, DRIFTED)
    (pair,) = check_twins.find_pairs(package)
    allowlist = _allowlist(tmp_path, {pair.key: {"sha": pair.sha, "reason": "fixture"}})

    assert _run(package, allowlist) == 0


def test_an_allowlisted_pair_whose_difference_changed_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    package = _package(tmp_path, DRIFTED)
    (pair,) = check_twins.find_pairs(package)
    allowlist = _allowlist(tmp_path, {pair.key: {"sha": pair.sha, "reason": "fixture"}})
    source = package / "service.py"
    source.write_text(
        source.read_text(encoding="utf-8").replace("raise LookupError", "raise KeyError"),
        encoding="utf-8",
    )

    assert _run(package, allowlist) == 1
    assert "its difference changed" in capsys.readouterr().err


def test_an_entry_without_a_reason_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    package = _package(tmp_path, DRIFTED)
    (pair,) = check_twins.find_pairs(package)

    assert _run(package, _allowlist(tmp_path, {pair.key: {"sha": pair.sha, "reason": " "}})) == 1
    assert "has no reason" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("source", "key", "expected"),
    [
        (IDENTICAL, "pkg.service:Service.get", "the pair is now identical"),
        (BRIDGED, "pkg.service:Service.send", "the pair is now thread-bridge"),
        (IDENTICAL, "pkg.service:Service.gone", "no such twin pair"),
    ],
    ids=["now-identical", "now-bridged", "pair-gone"],
)
def test_a_stale_allowlist_entry_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], source: str, key: str, expected: str
) -> None:
    package = _package(tmp_path, source)
    allowlist = _allowlist(tmp_path, {key: {"sha": "0" * 64, "reason": "fixture"}})

    assert _run(package, allowlist) == 1
    assert expected in capsys.readouterr().err


def test_a_thread_bridge_is_reported_and_does_not_fail(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    package = _package(tmp_path, BRIDGED)

    assert _run(package, _allowlist(tmp_path, {})) == 0
    assert "thread bridge: pkg.service:Service.send" in capsys.readouterr().out


def test_a_thread_bridge_kept_on_purpose_is_listed_with_a_reason(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    package = _package(tmp_path, BRIDGED)
    key = "pkg.service:Service.send"

    assert _run(package, _allowlist(tmp_path, {key: {"reason": "single-flight lock"}})) == 0
    assert f"thread bridge: {key} (allowlisted)" in capsys.readouterr().out

    assert _run(package, _allowlist(tmp_path, {key: {"reason": " "}})) == 1
    assert "has no reason" in capsys.readouterr().err


def test_the_token_provider_bridges_are_the_listed_ones() -> None:
    """The password and authorization-code providers keep their bridge on purpose."""
    allowlist = check_twins.load_allowlist(check_twins.DEFAULT_ALLOWLIST)
    by_key = {pair.key: pair for pair in check_twins.find_pairs()}
    for key in (
        "sasvi.auth:UsernamePasswordTokenProvider.get_token",
        "sasvi.auth:AuthorizationCodeTokenProvider.get_token",
    ):
        assert by_key[key].status == check_twins.THREAD_BRIDGE, key
        assert "sha" not in allowlist[key]
        assert "single flight" in allowlist[key]["reason"]
    bridged_outside_documents = sorted(
        pair.key
        for pair in by_key.values()
        if pair.status == check_twins.THREAD_BRIDGE and not pair.key.startswith("sasvi.documents")
    )
    assert bridged_outside_documents == [
        "sasvi.auth:AuthorizationCodeTokenProvider.get_token",
        "sasvi.auth:UsernamePasswordTokenProvider.get_token",
    ]


def test_the_hash_ignores_lines_added_above_the_difference(tmp_path: Path) -> None:
    package = _package(tmp_path, DRIFTED)
    (before,) = check_twins.find_pairs(package)
    source = package / "service.py"
    text = source.read_text(encoding="utf-8")
    markers = ("        found = self._api.read(", "        found = await self._api.read_async(")
    for marker in markers:
        text = text.replace(marker, "        self.reads += 1\n        self.seen = True\n" + marker)
    source.write_text(text, encoding="utf-8")

    (after,) = check_twins.find_pairs(package)

    assert after.diff != before.diff
    assert after.sha == before.sha


def test_generated_packages_are_skipped(tmp_path: Path) -> None:
    package = _package(tmp_path, IDENTICAL)
    generated = package / "_generated"
    generated.mkdir()
    (generated / "ops.py").write_text(textwrap.dedent(DRIFTED), encoding="utf-8")

    assert all(pair.status == check_twins.IDENTICAL for pair in check_twins.find_pairs(package))


def test_the_handwritten_layer_passes_with_the_committed_allowlist() -> None:
    pairs = check_twins.find_pairs()
    allowlist = check_twins.load_allowlist(check_twins.DEFAULT_ALLOWLIST)

    assert len(pairs) > 300
    assert check_twins.check(pairs, allowlist) == []


def test_the_tool_and_its_allowlist_carry_no_machine_local_path() -> None:
    for path in (Path(check_twins.__file__), check_twins.DEFAULT_ALLOWLIST):
        text = path.read_text(encoding="utf-8")
        assert "/Users/" not in text
        assert "/home/" not in text


# ---------------------------------------------------------------------------
# A-prefixed twins pair, and an unpaired async def is a failure
# ---------------------------------------------------------------------------

PREFIXED = """
class Search:
    def _execute_raw(self, visualizations):
        payload = self._search_request_payload(visualizations)
        return self._api.search(body=payload)

    async def _aexecute_raw(self, visualizations):
        payload = self._search_request_payload(visualizations)
        return await self._api.search_async(body=payload)


class Auth:
    def sync_auth_flow(self, request):
        request.headers["Authorization"] = self._token()
        yield request

    async def async_auth_flow(self, request):
        request.headers["Authorization"] = self._token()
        yield request
"""

PREFIXED_DRIFT = """
class Search:
    def _execute_raw(self, visualizations):
        payload = self._search_request_payload(visualizations)
        return self._api.search(body=payload)

    async def _aexecute_raw(self, visualizations):
        return await self._api.search_async(body=visualizations)
"""

UNPAIRED = """
async def _settle(step):
    while not step.done():
        await step


def submit_async_job(api, body):
    return api.submit(body=body)
"""


def test_an_a_prefixed_twin_pairs_with_its_sync_function(tmp_path: Path) -> None:
    """``_aexecute_raw`` and ``async_auth_flow`` were never compared."""
    pairs = check_twins.find_pairs(_package(tmp_path, PREFIXED))
    assert {pair.key: pair.status for pair in pairs} == {
        "pkg.service:Search._execute_raw": check_twins.IDENTICAL,
        "pkg.service:Auth.sync_auth_flow": check_twins.IDENTICAL,
    }


def test_a_drift_in_an_a_prefixed_twin_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The packet's control, a payload line dropped from ``_aexecute_raw``."""
    package = _package(tmp_path, PREFIXED_DRIFT)

    assert _run(package, _allowlist(tmp_path, {})) == 1
    assert "Search._execute_raw differs from its async twin" in capsys.readouterr().err


def test_normalize_name_maps_explicit_twins_as_whole_components() -> None:
    assert check_twins.normalize_name("Search._aexecute_raw") == "Search._execute_raw"
    assert check_twins.normalize_name("async_auth_flow") == "sync_auth_flow"
    assert check_twins.normalize_name("_aexecute_raw_cache") == "_aexecute_raw_cache"
    assert check_twins.normalize_name("Pager.next_async") == "Pager.next"


def test_an_unpaired_async_def_fails_unless_allowlisted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An async def with no sync twin was skipped without a word.

    A plain ``def`` whose name carries an async token (``submit_async_job``)
    is not a coroutine and is not reported.
    """
    package = _package(tmp_path, UNPAIRED)
    pairs = check_twins.find_pairs(package)
    assert [(pair.key, pair.status, pair.sync_line) for pair in pairs] == [
        ("pkg.service:_settle", check_twins.UNPAIRED, 0)
    ]

    assert _run(package, _allowlist(tmp_path, {})) == 1
    captured = capsys.readouterr()
    assert "pkg.service:_settle is an async def with no sync twin" in captured.err
    assert "unpaired async: pkg.service:_settle" in captured.out

    listed = _allowlist(tmp_path, {"pkg.service:_settle": {"reason": "native-async-only wait"}})
    assert _run(package, listed) == 0

    with_sha = _allowlist(tmp_path, {"pkg.service:_settle": {"sha": "abc", "reason": "x"}})
    assert _run(package, with_sha) == 1
    assert "carries a sha" in capsys.readouterr().err

    no_reason = _allowlist(tmp_path, {"pkg.service:_settle": {"reason": " "}})
    assert _run(package, no_reason) == 1
    assert "has no reason" in capsys.readouterr().err


def test_an_unpaired_entry_whose_function_gained_a_twin_is_stale(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    package = _package(tmp_path, IDENTICAL)
    listed = _allowlist(tmp_path, {"pkg.service:Service.get": {"reason": "was unpaired"}})

    assert _run(package, listed) == 1
    assert "stale allowlist entry pkg.service:Service.get" in capsys.readouterr().err


def test_the_real_tree_pairs_the_four_a_prefixed_functions() -> None:
    """The four functions the audit found unpaired are gated now."""
    by_key = {pair.key: pair for pair in check_twins.find_pairs()}
    for key in (
        "sasvi.search._search:Search._execute_raw",
        "sasvi.search._pattern:SearchPattern._find_paths_one_hop",
        "sasvi.auth:BearerTokenAuth.sync_auth_flow",
    ):
        assert by_key[key].status == check_twins.IDENTICAL, key
    settle = by_key["sasvi.documents._managers:_settle"]
    assert settle.status == check_twins.UNPAIRED
    allowlist = check_twins.load_allowlist(check_twins.DEFAULT_ALLOWLIST)
    assert "sha" not in allowlist[settle.key]
    unpaired = [pair.key for pair in by_key.values() if pair.status == check_twins.UNPAIRED]
    assert unpaired == [settle.key]


SUBMIT_ASYNC_JOB = """
def submit_async_job(api, body):
    return api.submit(body=body)


async def submit_async_job_async(api, body):
    return await api.submit_async(body=body)


class Collection:
    def submit_async_job(self, body):
        return submit_async_job(self._api, body)

    async def submit_async_job_async(self, body):
        return await submit_async_job_async(self._api, body)
"""


def test_submit_async_job_pairs_with_its_async_twin(tmp_path: Path) -> None:
    # The "async" in ``submit_async_job`` names the server-side job, so the
    # ``_async_`` rule must not fold it away: the coroutine pairs with the sync
    # function, and the call inside each body normalizes to the same name.
    assert check_twins.normalize_name("submit_async_job") == "submit_async_job"
    assert check_twins.normalize_name("Collection.submit_async_job_async") == (
        "Collection.submit_async_job"
    )
    pairs = check_twins.find_pairs(_package(tmp_path, SUBMIT_ASYNC_JOB))
    assert {pair.key: pair.status for pair in pairs} == {
        "pkg.service:submit_async_job": check_twins.IDENTICAL,
        "pkg.service:Collection.submit_async_job": check_twins.IDENTICAL,
    }

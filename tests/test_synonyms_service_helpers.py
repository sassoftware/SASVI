# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient
from sasvi._generated.sand.models.synonym import Synonym as GeneratedSynonym
from sasvi.admin import Synonym, SynonymSyncPlan
from sasvi.admin._synonyms import DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS
from sasvi.auth import StaticTokenProvider
from sasvi.errors import (
    AdminNotFoundError,
    AdminOperationError,
    IncompleteListingError,
    NetworkError,
)
from tests import shared_loop


def _client(
    handler: Callable[[httpx2.Request], httpx2.Response] | None = None,
) -> SVIClient:
    handler = handler or (lambda r: httpx2.Response(500))
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )


def _synonym_write_recorder() -> tuple[
    list[httpx2.Request], Callable[[httpx2.Request], httpx2.Response]
]:
    """Record synonym writes and echo the posted collection back.

    Returns:
        The list the handler appends every synonym write to, and the handler.
    """
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/admin/config/synonyms") and request.method != "GET":
            seen.append(request)
            body = json.loads(request.content) if request.content else {"items": []}
            return httpx2.Response(201, json={"items": body.get("items", [])})
        return httpx2.Response(500)

    return seen, handler


def test_expansion_constructor_encodes_terms_with_commas() -> None:
    syn = Synonym.expansion(["bound", "hop", "leap", "jump"])
    assert syn.terms == "bound,hop,leap,jump"
    assert syn.kind == "expansion"
    assert syn.sources == ["bound", "hop", "leap", "jump"]
    assert syn.target is None


def test_contraction_constructor_encodes_arrow_and_target() -> None:
    syn = Synonym.contraction(sources=["bound", "hop", "leap"], target="jump")
    assert syn.terms == "bound,hop,leap=>jump"
    assert syn.kind == "contraction"
    assert syn.sources == ["bound", "hop", "leap"]
    assert syn.target == "jump"


@pytest.mark.parametrize(
    "factory,kwargs,match",
    [
        (Synonym.expansion, {"words": []}, "at least one term"),
        (Synonym.expansion, {"words": ["a", "a"]}, "duplicate"),
        (Synonym.expansion, {"words": ["a", ""]}, "empty"),
        (Synonym.expansion, {"words": ["a", "b,c"]}, "',' or '=>'"),
        (Synonym.contraction, {"sources": ["a", "b"], "target": ""}, "empty"),
        (Synonym.contraction, {"sources": [], "target": "x"}, "at least one term"),
        (Synonym.contraction, {"sources": ["a"], "target": "b,c"}, "',' or '=>'"),
    ],
)
def test_synonym_constructors_reject_invalid_inputs(
    factory: Any, kwargs: dict[str, Any], match: str
) -> None:
    with pytest.raises(AdminOperationError, match=match):
        factory(**kwargs)


def test_from_raw_parses_generated_payload_and_plain_string() -> None:
    payload = GeneratedSynonym(version=1, terms="a,b=>c")
    parsed = Synonym.from_raw(payload)
    assert parsed.terms == "a,b=>c"
    assert parsed.version == 1
    assert parsed.kind == "contraction"

    parsed_str = Synonym.from_raw("a,b,c")
    assert parsed_str.terms == "a,b,c"
    assert parsed_str.kind == "expansion"


def test_synonyms_list_paginates_until_empty_page() -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    pages: list[dict[str, Any]] = [
        {"items": [GeneratedSynonym(version=1, terms=f"a{i},b{i}") for i in range(100)]},
        {"items": [GeneratedSynonym(version=1, terms="x,y=>z")]},
        {"items": []},
    ]
    captured: list[dict[str, Any]] = []

    def _get(**kwargs: Any) -> Any:
        captured.append(kwargs)
        return pages.pop(0)

    sand_api.get_synonyms = _get

    results = client.admin.synonyms.list()
    assert len(results) == 101
    assert results[-1].kind == "contraction"
    assert captured[0]["start"] == 0
    assert captured[1]["start"] == 100


def test_synonyms_list_terminates_at_page_cap_with_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # A server that always returns a full page (never a short or empty
    # page) must not spin the pagination loop forever; the page cap has to stop
    # it and emit a WARNING.
    client = _client()
    sand_api = cast(Any, client.api.sand)
    calls = {"n": 0}

    def _get(**kwargs: Any) -> Any:
        base = calls["n"]
        calls["n"] += 1
        # Distinct terms each page, so only the page cap (not the repeated-page
        # detector) can terminate the loop.
        return {"items": [GeneratedSynonym(version=1, terms=f"a{base}-{i},b") for i in range(100)]}

    sand_api.get_synonyms = _get

    # The cap still bounds the loop, and the caller is told the listing
    # is incomplete rather than handed a short list that looks whole.
    with pytest.raises(IncompleteListingError) as raised:
        client.admin.synonyms.list()

    assert raised.value.reason == "page_cap"
    assert calls["n"] == 10_000  # bounded by the page cap, not unbounded


def test_synonyms_list_breaks_on_repeated_page_with_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # A server that ignores `start` and re-serves the identical full
    # page must be detected via the repeated-page guard, not looped forever.
    client = _client()
    sand_api = cast(Any, client.api.sand)
    calls = {"n": 0}

    def _get(**kwargs: Any) -> Any:
        calls["n"] += 1
        return {"items": [GeneratedSynonym(version=1, terms=f"a{i},b") for i in range(100)]}

    sand_api.get_synonyms = _get

    with pytest.raises(IncompleteListingError) as raised:
        client.admin.synonyms.list()

    assert calls["n"] == 2  # first page, then one repeat detected
    assert raised.value.reason == "repeated_page"


def test_synonyms_replace_serializes_collection_body() -> None:
    seen, handler = _synonym_write_recorder()
    client = _client(handler)

    items = [Synonym.expansion(["a", "b"]), Synonym.contraction(sources=["c"], target="d")]
    echoed = client.admin.synonyms.replace(items)
    assert [item.terms for item in echoed] == ["a,b", "c=>d"]
    assert len(seen) == 1
    posted = json.loads(seen[0].content)
    assert [entry["terms"] for entry in posted["items"]] == ["a,b", "c=>d"]
    assert seen[0].headers["Content-Type"] == "application/vnd.sas.collection+json"


def test_synonym_writes_carry_their_own_read_budget() -> None:
    # Rewriting the synonym list rebuilds the dependent analyzers before
    # the server answers (~48 s live), so the write must not inherit the much
    # shorter client-wide default read timeout.
    seen, handler = _synonym_write_recorder()
    client = _client(handler)

    client.admin.synonyms.replace([Synonym.expansion(["a", "b"])])
    assert seen[0].extensions["timeout"]["read"] == DEFAULT_SYNONYM_WRITE_TIMEOUT_SECONDS

    client.admin.synonyms.replace([Synonym.expansion(["a", "b"])], timeout=12.5)
    assert seen[1].extensions["timeout"]["read"] == 12.5

    with pytest.raises(ValueError):
        client.admin.synonyms.replace([Synonym.expansion(["a", "b"])], timeout=0)


def test_synonym_write_failure_keeps_the_typed_error_contract() -> None:
    # Borrowing the raw client for the longer timeout must not cost the
    # caller the typed subclass, the HTTP status or the server error code.
    client = _client(lambda r: httpx2.Response(503, text="gateway said no"))
    with pytest.raises(AdminOperationError) as raised:
        client.admin.synonyms.replace([Synonym.expansion(["a", "b"])])
    assert raised.value.status_code == 503

    rejected = _client(
        lambda r: httpx2.Response(400, json={"errorCode": "INVALID", "message": "bad terms"})
    )
    with pytest.raises(AdminOperationError) as invalid:
        rejected.admin.synonyms.replace([Synonym.expansion(["a", "b"])])
    assert invalid.value.status_code == 400
    assert invalid.value.error_code == "INVALID"

    missing = _client(lambda r: httpx2.Response(404, json={"message": "no synonyms resource"}))
    with pytest.raises(AdminNotFoundError):
        missing.admin.synonyms.clear()


def test_synonyms_sync_computes_diff_and_applies_when_not_dry_run() -> None:
    replace_calls, handler = _synonym_write_recorder()
    client = _client(handler)
    sand_api = cast(Any, client.api.sand)
    list_pages: list[dict[str, Any]] = [
        {
            "items": [
                GeneratedSynonym(version=1, terms="a,b"),
                GeneratedSynonym(version=1, terms="x=>y"),
            ]
        },
        {"items": []},
    ]
    sand_api.get_synonyms = lambda **kwargs: list_pages.pop(0)

    desired = [Synonym.expansion(["a", "b"]), Synonym.contraction(sources=["c"], target="d")]
    plan = client.admin.synonyms.sync(desired, dry_run=True)
    assert isinstance(plan, SynonymSyncPlan)
    assert [item.terms for item in plan.added] == ["c=>d"]
    assert [item.terms for item in plan.removed] == ["x=>y"]
    assert [item.terms for item in plan.unchanged] == ["a,b"]
    assert not plan.is_noop
    assert replace_calls == []

    # Reset list pages for the non-dry-run pass and apply.
    list_pages.extend([
        {
            "items": [
                GeneratedSynonym(version=1, terms="a,b"),
                GeneratedSynonym(version=1, terms="x=>y"),
            ]
        },
        {"items": []},
    ])
    plan_applied = client.admin.synonyms.sync(desired)
    assert not plan_applied.is_noop
    assert len(replace_calls) == 1
    posted = json.loads(replace_calls[0].content)
    assert [entry["terms"] for entry in posted["items"]] == ["a,b", "c=>d"]


def test_synonyms_add_skips_duplicate_and_remove_handles_missing() -> None:
    replace_calls, handler = _synonym_write_recorder()
    client = _client(handler)
    sand_api = cast(Any, client.api.sand)
    list_state: list[GeneratedSynonym] = [GeneratedSynonym(version=1, terms="a,b")]

    def _list(**kwargs: Any) -> Any:
        # one item, then empty page to terminate pagination
        if not list_state:
            return {"items": []}
        snapshot = list(list_state)
        # Mark as drained for next page request
        list_state.clear()
        return {"items": snapshot}

    sand_api.get_synonyms = _list

    # Adding existing synonym is a no-op (no replace call).
    client.admin.synonyms.add(Synonym.expansion(["a", "b"]))
    assert replace_calls == []

    # Re-seed list state and remove a missing entry → no replace call.
    list_state.append(GeneratedSynonym(version=1, terms="a,b"))
    client.admin.synonyms.remove(Synonym.expansion(["x", "y"]))
    assert replace_calls == []


# The synonym parsers and `sync` let malformed or duplicate entries
# through, and `clear` was resent after a read timeout while SAND rebuilt.


MODES = ["sync", "async"]

# live-waiver: SynonymsService.list_async, SynonymsService.replace_async,
# SynonymsService.clear_async, SynonymsService.add_async, SynonymsService.remove_async,
# SynonymsService.sync_async -- every synonym write rebuilds SAND's analyzers
# (~48 s) on the shared tenant; the twins send the same requests as the sync
# methods, pinned below over one MockTransport per mode and by tools.check_twins.


def _run(client: SVIClient, mode: str, method: str, *args: Any, **kwargs: Any) -> Any:
    target = client.admin.synonyms
    if mode == "sync":
        return getattr(target, method)(*args, **kwargs)
    return shared_loop.run(getattr(target, f"{method}_async")(*args, **kwargs))


@pytest.mark.parametrize("mode", MODES)
def test_clear_is_not_resent_after_a_read_timeout(mode: str) -> None:
    """A resent DELETE starts a second ~48 s SAND rebuild for nothing."""
    seen: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.method)
        if len(seen) == 1:
            raise httpx2.ReadTimeout("SAND still rebuilding", request=request)
        return httpx2.Response(204)

    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    with pytest.raises(NetworkError) as caught:
        _run(client, mode, "clear")

    assert caught.value.outcome_unknown is True
    assert seen == ["DELETE"]


@pytest.mark.parametrize("mode", MODES)
def test_list_add_and_remove_run_on_both_sides(mode: str) -> None:
    stored: list[dict[str, Any]] = [{"version": 1, "terms": "a,b"}]
    writes: list[tuple[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            start = int(request.url.params.get("start", 0))
            items = stored if start == 0 else []
            return httpx2.Response(200, json={"items": items, "count": len(stored)})
        body = json.loads(request.content) if request.content else None
        writes.append((request.method, body))
        if request.method == "POST":
            stored[:] = body["items"]
            return httpx2.Response(201, json={"items": stored})
        stored.clear()
        return httpx2.Response(204)

    client = _client(handler)
    assert [s.terms for s in _run(client, mode, "list")] == ["a,b"]
    after_add = _run(client, mode, "add", Synonym.contraction(sources=["c"], target="d"))
    assert [s.terms for s in after_add] == ["a,b", "c=>d"]
    after_remove = _run(client, mode, "remove", "a,b")
    assert [s.terms for s in after_remove] == ["c=>d"]
    assert [method for method, _ in writes] == ["POST", "POST"]
    assert writes[0][1]["items"] == [
        {"version": 1, "terms": "a,b"},
        {"version": 1, "terms": "c=>d"},
    ]


def test_from_raw_with_a_non_numeric_version_is_a_typed_error() -> None:
    with pytest.raises(AdminOperationError, match="version"):
        Synonym.from_raw({"terms": "a,b", "version": "latest"})
    with pytest.raises(AdminOperationError, match="version"):
        Synonym.from_raw(GeneratedSynonym(version=cast(Any, "latest"), terms="a,b"))


def test_from_raw_rejects_a_contraction_with_two_arrows() -> None:
    with pytest.raises(AdminOperationError, match="exactly one target"):
        Synonym.from_raw("a=>b=>c")


@pytest.mark.parametrize("mode", MODES)
def test_sync_posts_each_desired_entry_once(mode: str) -> None:
    """A duplicate in ``desired`` was planned once and posted twice."""
    posted: list[dict[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            return httpx2.Response(200, json={"items": [], "count": 0})
        posted.append(json.loads(request.content))
        return httpx2.Response(201, json=json.loads(request.content))

    client = _client(handler)
    entry = Synonym.expansion(["a", "b"])
    plan = _run(
        client,
        mode,
        "sync",
        [entry, entry, Synonym.contraction(sources=["c"], target="d")],
    )

    assert [item.terms for item in plan.added] == ["a,b", "c=>d"]
    assert [item["terms"] for item in posted[0]["items"]] == ["a,b", "c=>d"]


@pytest.mark.parametrize("mode", MODES)
def test_emptying_the_list_sends_a_delete_not_an_empty_post(mode: str) -> None:
    """SAND rejects an empty POST with 400, so emptying goes through DELETE."""
    stored: list[dict[str, Any]] = [{"version": 1, "terms": "a,b"}]
    writes: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            start = int(request.url.params.get("start", 0))
            items = stored if start == 0 else []
            return httpx2.Response(200, json={"items": items, "count": len(stored)})
        writes.append(request.method)
        if request.method == "POST":
            body = json.loads(request.content)
            if not body["items"]:
                return httpx2.Response(400, json={"message": "The list of synonyms is empty."})
            stored[:] = body["items"]
            return httpx2.Response(201, json={"items": stored})
        stored.clear()
        return httpx2.Response(204)

    client = _client(handler)
    plan = _run(client, mode, "sync", [])
    assert [item.terms for item in plan.removed] == ["a,b"]
    assert writes == ["DELETE"]
    assert stored == []

    stored.append({"version": 1, "terms": "c,d"})
    assert _run(client, mode, "remove", "c,d") == []
    assert _run(client, mode, "replace", []) == []
    assert writes == ["DELETE", "DELETE", "DELETE"]


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_rejected_synonym_write_raises_with_unexpected_statuses_off(mode: str) -> None:
    """With the flag off an undocumented 500 parses to ``None``.

    The writes read the reply's status, so the 500 still raises instead of
    reading as a written list.
    """
    client = SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        raise_on_unexpected_status=False,
        sync_httpx_args={"transport": httpx2.MockTransport(lambda r: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda r: httpx2.Response(500))},
    )
    synonyms = client.admin.synonyms
    for write in ("replace", "clear"):
        args: tuple[Any, ...] = ([Synonym.expansion(["a", "b"])],) if write == "replace" else ()
        with pytest.raises(AdminOperationError) as excinfo:
            if mode == "sync":
                getattr(synonyms, write)(*args)
            else:
                shared_loop.run(getattr(synonyms, f"{write}_async")(*args))
        assert excinfo.value.status_code == 500, write

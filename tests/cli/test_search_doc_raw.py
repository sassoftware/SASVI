# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import pytest


@dataclass
class _StubHit:
    """Mirrors the public attributes of :class:`sasvi.search.SearchHit`."""

    document_id: str
    entity_type_name: str
    label: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "entity_type_name": self.entity_type_name,
            "label": self.label,
            "fields": {},
        }


@dataclass
class _StubResults:
    items: list[_StubHit]

    def to_dict(self) -> dict[str, Any]:
        return {"total": len(self.items), "items": [h.to_dict() for h in self.items]}


class _StubSearchTerminal:
    def __init__(self, items: list[_StubHit]) -> None:
        self._items = items

    def summary(self, *, limit: int = 50, start: int = 1) -> _StubResults:
        return _StubResults(items=self._items[:limit])


class _StubSearchQuery:
    def __init__(self, items: list[_StubHit]) -> None:
        self._items = items

    def text(self, query: str, *, language: str = "lucene") -> _StubSearchTerminal:
        return _StubSearchTerminal(self._items)


class _StubSearch:
    def __init__(self, items: list[_StubHit]) -> None:
        self._items = items

    def types(self, *names: str) -> _StubSearchQuery:
        return _StubSearchQuery(self._items)


@dataclass
class _StubDocument:
    document_type: str
    document_id: str
    label: str
    checkout_state_calls: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_type": self.document_type,
            "document_id": self.document_id,
            "label": self.label,
            "fields": {},
        }

    def checkout_state(self) -> dict[str, Any]:
        # `sasvi doc get` fetches the lock explicitly now, because
        # to_dict() no longer issues requests of its own.
        self.checkout_state_calls += 1
        return {
            "is_checked_out_by_me": False,
            "checkout_status": "not_checked_out_by_me",
        }


class _StubDocuments:
    def __init__(self, document: _StubDocument | None) -> None:
        self._document = document

    def get(self, *, entity_type_name: str, document_id: str) -> _StubDocument | None:
        if self._document is None:
            return None
        if (
            self._document.document_type != entity_type_name
            or self._document.document_id != document_id
        ):
            return None
        return self._document


@dataclass
class _StubResponse:
    status_code: int
    text: str
    headers: dict[str, str]
    _payload: Any

    def json(self) -> Any:
        return self._payload


class _StubCustom:
    def __init__(self, response: _StubResponse) -> None:
        self._response = response

    def get(self, _path: str) -> _StubResponse:
        return self._response

    def request(self, _method: str, _path: str, **_kwargs: Any) -> _StubResponse:
        return self._response


class _StubClient:
    def __init__(
        self,
        *,
        search: _StubSearch | None = None,
        documents: _StubDocuments | None = None,
        custom: _StubCustom | None = None,
    ) -> None:
        self.search = search
        self.documents = documents
        self.custom = custom

    def close(self) -> None:
        return None

    def __enter__(self) -> _StubClient:
        return self

    def __exit__(self, *_args: Any) -> None:
        return None


def _install(monkeypatch, client) -> None:
    from sasvi.cli import client as cli_client

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: client)


def test_search_renders_hits(cli_runner, sasvi_app, monkeypatch, configured_env):
    hits = [
        _StubHit("doc-1", "supplier", "MJ Consulting"),
        _StubHit("doc-2", "supplier", "Other"),
    ]
    _install(monkeypatch, _StubClient(search=_StubSearch(hits)))
    result = cli_runner.invoke(sasvi_app, ["search", "supplier", "MJ"])
    assert result.exit_code == 0, result.output
    assert "MJ Consulting" in result.output
    assert "doc-1" in result.output


def test_search_json(cli_runner, sasvi_app, monkeypatch, configured_env):
    hits = [_StubHit("doc-1", "supplier", "Match")]
    _install(monkeypatch, _StubClient(search=_StubSearch(hits)))
    result = cli_runner.invoke(sasvi_app, ["--json", "search", "supplier", "anything"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload[0]["label"] == "Match"
    assert payload[0]["document_id"] == "doc-1"
    assert payload[0]["entity_type_name"] == "supplier"


def test_search_unknown_type_suggests_close_match(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    """A 404 'No alias was found' is converted into a Did-you-mean hint."""

    class _UnknownAliasError(Exception):
        def __init__(self) -> None:
            super().__init__('No alias was found with the name "sand__suplier".')
            self.status_code = 404

    @dataclass
    class _SearchTypeRecord:
        name: str

    class _AdminSearchTypes:
        def list_all(self):
            return [_SearchTypeRecord("supplier"), _SearchTypeRecord("alerts")]

    class _Admin:
        search_types = _AdminSearchTypes()

    class _Terminal:
        def summary(self, *, limit: int = 50, start: int = 1):
            raise _UnknownAliasError()

    class _Query:
        def text(self, q):
            return _Terminal()

        def query(self, q):
            return _Terminal()

    class _Search:
        def types(self, *names):
            return _Query()

    class _Client:
        search = _Search()
        admin = _Admin()

        def close(self):
            return None

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

    from sasvi.cli import client as cli_client

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: _Client())

    result = cli_runner.invoke(sasvi_app, ["search", "suplier", "MJ"])
    assert result.exit_code == 4, result.output
    combined = (result.stderr or "") + (result.output or "")
    assert "Did you mean" in combined
    assert "supplier" in combined


def test_search_lucene_flag(cli_runner, sasvi_app, monkeypatch, configured_env):
    """``--lucene`` must use the raw (un-escaped) query path."""

    captured: dict[str, Any] = {}

    class _CapturingSearch:
        def __init__(self, items):
            self._items = items

        def types(self, *names):
            captured["types"] = names
            return self

        def text(self, query):
            captured["text"] = query
            return self

        def query(self, q):
            captured["query"] = q
            return self

        def summary(self, *, limit=50):
            return _StubResults(items=self._items)

    hits = [_StubHit("doc-1", "supplier", "Acme")]
    _install(monkeypatch, _StubClient(search=_CapturingSearch(hits)))
    result = cli_runner.invoke(sasvi_app, ["search", "supplier", "*", "--lucene"])
    assert result.exit_code == 0, result.output
    # --lucene must take the raw Q.text() path, not the safe Search.text() path.
    assert "query" in captured
    assert "text" not in captured


class _ModeCapturingSearch:
    """Records the ``modes`` each search path receives."""

    def __init__(self, captured: dict[str, Any]) -> None:
        self._captured = captured

    def types(self, *names):
        return self

    def text(self, query, **kwargs):
        self._captured["text"] = (query, kwargs)
        return self

    def query(self, q):
        self._captured["query"] = q
        return self

    def summary(self, *, limit=50):
        return _StubResults(items=[_StubHit("doc-1", "person", "Smith")])


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        (["--mode", "synonym"], ["synonym"]),
        (["--mode", "standard", "--mode", "synonym"], ["standard", "synonym"]),
        (["--synonyms"], ["synonym"]),
        (["--phonetic"], ["phonetic"]),
        (["--mode", "synonym", "--synonyms", "--phonetic"], ["synonym", "phonetic"]),
    ],
)
def test_search_mode_flags_reach_the_text_path(
    cli_runner, sasvi_app, monkeypatch, configured_env, flags, expected
):
    captured: dict[str, Any] = {}
    _install(monkeypatch, _StubClient(search=_ModeCapturingSearch(captured)))
    result = cli_runner.invoke(sasvi_app, ["search", "person", "zqxbeta", *flags])
    assert result.exit_code == 0, result.output
    assert captured["text"] == ("zqxbeta", {"modes": expected})


def test_search_without_mode_flags_sends_no_modes(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    captured: dict[str, Any] = {}
    _install(monkeypatch, _StubClient(search=_ModeCapturingSearch(captured)))
    result = cli_runner.invoke(sasvi_app, ["search", "person", "smith"])
    assert result.exit_code == 0, result.output
    assert captured["text"] == ("smith", {})


def test_search_mode_flags_reach_the_lucene_path(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    captured: dict[str, Any] = {}
    _install(monkeypatch, _StubClient(search=_ModeCapturingSearch(captured)))
    result = cli_runner.invoke(
        sasvi_app, ["search", "person", "bio:smyth", "--lucene", "--phonetic", "--synonyms"]
    )
    assert result.exit_code == 0, result.output
    assert captured["query"].to_payload() == {
        "type": "text",
        "language": "lucene",
        "text": "bio:smyth",
        "modes": ["standard", "synonym", "phonetic"],
    }


def test_search_mode_rejects_an_unknown_choice(cli_runner, sasvi_app, monkeypatch, configured_env):
    captured: dict[str, Any] = {}
    _install(monkeypatch, _StubClient(search=_ModeCapturingSearch(captured)))
    result = cli_runner.invoke(sasvi_app, ["search", "person", "x", "--mode", "bogus"])
    assert result.exit_code == 2
    assert captured == {}


def test_doc_get_renders_snapshot(cli_runner, sasvi_app, monkeypatch, configured_env):
    doc = _StubDocument("supplier", "abc-123", "Acme")
    _install(monkeypatch, _StubClient(documents=_StubDocuments(doc)))
    result = cli_runner.invoke(sasvi_app, ["--json", "doc", "get", "supplier", "abc-123"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["document_id"] == "abc-123"
    # The lock state the command has always shown is still there, and the
    # request that produces it is made once, by the command rather than by
    # to_dict().
    assert payload["checkout_status"] == "not_checked_out_by_me"
    assert doc.checkout_state_calls == 1


def test_doc_get_missing_exits_4(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install(monkeypatch, _StubClient(documents=_StubDocuments(None)))
    result = cli_runner.invoke(sasvi_app, ["doc", "get", "supplier", "missing"])
    assert result.exit_code == 4, result.output


def test_raw_get_json(cli_runner, sasvi_app, monkeypatch, configured_env):
    response = _StubResponse(
        status_code=200,
        text='{"x": 1}',
        headers={"content-type": "application/json"},
        _payload={"x": 1, "y": [1, 2, 3]},
    )
    _install(monkeypatch, _StubClient(custom=_StubCustom(response)))
    result = cli_runner.invoke(
        sasvi_app, ["--json", "raw", "get", "/identities/users/@currentUser"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload == {"x": 1, "y": [1, 2, 3]}


def test_raw_get_text(cli_runner, sasvi_app, monkeypatch, configured_env):
    response = _StubResponse(
        status_code=200,
        text="hello world",
        headers={"content-type": "text/plain"},
        _payload=None,
    )
    _install(monkeypatch, _StubClient(custom=_StubCustom(response)))
    result = cli_runner.invoke(sasvi_app, ["raw", "get", "/health"])
    assert result.exit_code == 0, result.output
    assert "hello world" in result.output


def test_raw_get_error_status(cli_runner, sasvi_app, monkeypatch, configured_env):
    response = _StubResponse(
        status_code=500,
        text="boom",
        headers={"content-type": "text/plain"},
        _payload=None,
    )
    _install(monkeypatch, _StubClient(custom=_StubCustom(response)))
    result = cli_runner.invoke(sasvi_app, ["raw", "get", "/broken"])
    assert result.exit_code == 1, result.output
    assert "500" in result.stderr or "500" in result.output


@pytest.mark.parametrize("mode", [[], ["--quiet"]], ids=["human", "quiet"])
@pytest.mark.parametrize("body", ["hello [/red] world", "ok [draft]"])
def test_raw_get_text_body_is_printed_as_it_is(
    cli_runner, sasvi_app, monkeypatch, configured_env, mode, body
):
    """A text body was parsed as Rich markup: `[/red]` exited 70, `[draft]` vanished."""
    response = _StubResponse(
        status_code=200, text=body, headers={"content-type": "text/plain"}, _payload=None
    )
    _install(monkeypatch, _StubClient(custom=_StubCustom(response)))

    result = cli_runner.invoke(sasvi_app, [*mode, "raw", "get", "/x"])

    assert result.exit_code == 0, result.output
    assert body in result.output


def test_raw_get_panel_title_from_argv_is_not_markup(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    """`raw get '/x[/red]'` crashed on its own Panel title."""
    response = _StubResponse(
        status_code=200, text="{}", headers={"content-type": "application/json"}, _payload={"ok": 1}
    )
    _install(monkeypatch, _StubClient(custom=_StubCustom(response)))

    result = cli_runner.invoke(sasvi_app, ["raw", "get", "/x[/red]"])

    assert result.exit_code == 0, result.output
    assert "[/red]" in result.output


@pytest.mark.parametrize("mode", [[], ["--json"]], ids=["human", "json"])
def test_doc_get_keeps_the_document_when_the_lock_probe_fails(
    cli_runner, sasvi_app, monkeypatch, configured_env, mode
):
    """A 403 from the lock service discarded the document already fetched (exit 5)."""
    from sasvi.errors import DocumentOperationError

    class _LockedOut(_StubDocument):
        def checkout_state(self) -> dict[str, Any]:
            raise DocumentOperationError("locks: forbidden", status_code=403)

    doc = _LockedOut("supplier", "abc-123", "Acme")
    _install(monkeypatch, _StubClient(documents=_StubDocuments(doc)))

    result = cli_runner.invoke(sasvi_app, [*mode, "doc", "get", "supplier", "abc-123"])

    assert result.exit_code == 0, result.output
    assert "abc-123" in result.stdout
    if mode:
        payload = json.loads(result.stdout)["data"]
        assert payload["checkout_status"] == "unknown"
        assert payload["is_checked_out_by_me"] is None
        assert "forbidden" in payload["checkout_error"]
        assert result.stderr == ""
    else:
        assert "lock state unavailable" in result.stderr


@pytest.mark.parametrize("mode", [[], ["--json"], ["--quiet"]], ids=["human", "json", "quiet"])
def test_raw_get_redirect_is_a_failure_that_names_the_target(
    cli_runner, sasvi_app, monkeypatch, configured_env, mode
):
    """A 3xx was a success with an empty body; redirects are never followed."""
    response = _StubResponse(
        status_code=302,
        text="",
        headers={"content-type": "text/html", "location": "https://viya.example.com/SASLogon"},
        _payload=None,
    )
    _install(monkeypatch, _StubClient(custom=_StubCustom(response)))

    result = cli_runner.invoke(sasvi_app, [*mode, "raw", "get", "/moved"])

    assert result.exit_code == 1, result.output
    assert result.stdout == ""
    assert "302" in result.stderr
    assert "/SASLogon" in result.stderr
    if mode == ["--json"]:
        payload = json.loads(result.stderr)["error"]
        assert payload["status"] == 302
        assert payload["exit_code"] == 1


_ECHOED = "Bearer 3f9a1b2c4d5e6f708192a3b4c5d6e7f8"


@pytest.mark.parametrize("unsafe", [False, True])
def test_raw_redacts_an_error_body_unless_asked_not_to(
    cli_runner, sasvi_app, monkeypatch, configured_env, unsafe
):
    """An echoed bearer token in an error body was printed as received."""
    response = _StubResponse(
        status_code=401,
        text=f"invalid credentials: {_ECHOED}",
        headers={"content-type": "text/plain"},
        _payload=None,
    )
    _install(monkeypatch, _StubClient(custom=_StubCustom(response)))
    flags = ["--unsafe-show-secrets"] if unsafe else []
    result = cli_runner.invoke(sasvi_app, ["raw", "request", "/x", *flags])

    shown = (result.stderr or "") + result.output
    assert ("3f9a1b2c4d5e6f708192a3b4c5d6e7f8" in shown) is unsafe
    assert "invalid credentials" in shown


@pytest.mark.parametrize("unsafe", [False, True])
def test_raw_include_redacts_credential_headers(
    cli_runner, sasvi_app, monkeypatch, configured_env, unsafe
):
    response = _StubResponse(
        status_code=200,
        text="{}",
        headers={"content-type": "application/json", "set-cookie": "JSESSIONID=s3cr3t"},
        _payload={},
    )
    _install(monkeypatch, _StubClient(custom=_StubCustom(response)))
    flags = ["--unsafe-show-secrets"] if unsafe else []
    result = cli_runner.invoke(sasvi_app, ["--json", "raw", "request", "/x", "-i", *flags])

    assert result.exit_code == 0, result.output
    headers = json.loads(result.stdout)["data"]["headers"]
    assert headers["set-cookie"] == ("JSESSIONID=s3cr3t" if unsafe else "<redacted>")

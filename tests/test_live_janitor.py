# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for tools/live_janitor.py (the leftover sweeper).

Pure helpers (`parse_token_timestamp`, `find_expired`, `dedupe_by_id`) are
tested directly; the CLI is tested with the connection seam
(`tests.live.support`) and the documents, alerts and domains APIs faked, so no
env vars or network are needed.
"""

from __future__ import annotations

import datetime as dt
import inspect
import json
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.live import support as live_support
from tests.live_fixtures import provision
from tests.live_fixtures.session import MANAGED_TOKEN_PREFIXES, new_run_id, run_token
from tools import live_janitor

_ROOT = Path(__file__).resolve().parent.parent

UTC = dt.timezone.utc


# ──────────────────────────────────────────────────────────────────────────
# parse_token_timestamp
# ──────────────────────────────────────────────────────────────────────────


def test_parse_token_timestamp_sdk_live_token() -> None:
    stamp = live_janitor.parse_token_timestamp("sdk-live-20260701120000-abc123")
    assert stamp == dt.datetime(2026, 7, 1, 12, 0, 0, tzinfo=UTC)


def test_parse_token_timestamp_perf_token() -> None:
    stamp = live_janitor.parse_token_timestamp("perf-alert-20251231235959-deadbe")
    assert stamp == dt.datetime(2025, 12, 31, 23, 59, 59, tzinfo=UTC)


def test_parse_token_timestamp_result_is_utc_aware() -> None:
    stamp = live_janitor.parse_token_timestamp("sdk-live-20260101000000-aa")
    assert stamp is not None
    assert stamp.tzinfo is UTC


def test_parse_token_timestamp_run_token_output() -> None:
    """Tokens minted by the session helpers embed a parseable, recent stamp."""
    before = dt.datetime.now(UTC).replace(microsecond=0)
    token = run_token(new_run_id())
    after = dt.datetime.now(UTC)

    stamp = live_janitor.parse_token_timestamp(token)

    assert stamp is not None
    assert before <= stamp <= after


@pytest.mark.parametrize(
    "junk",
    [
        "",
        "no-timestamp-here",
        "sdk-live-",
        "sdk-live-2026-abc123",  # too few digits
        "sdk-live-123456789012345-x",  # 15 digits: no isolated 14-digit run
        "sdk-live-99999999999999-x",  # 14 digits but not a valid datetime
        "investigation-42",
    ],
)
def test_parse_token_timestamp_junk_returns_none(junk: str) -> None:
    assert live_janitor.parse_token_timestamp(junk) is None


def test_parse_token_timestamp_skips_invalid_run_and_takes_next() -> None:
    """An unparseable 14-digit run is skipped in favor of a later valid one."""
    stamp = live_janitor.parse_token_timestamp("x-99999999999999-20260101000000-y")
    assert stamp == dt.datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)


# ──────────────────────────────────────────────────────────────────────────
# find_expired
# ──────────────────────────────────────────────────────────────────────────

_NOW = dt.datetime(2026, 7, 2, 12, 0, 0, tzinfo=UTC)
_TTL = dt.timedelta(hours=24)


def _token(prefix: str, stamp: dt.datetime) -> str:
    return f"{prefix}-{stamp.strftime('%Y%m%d%H%M%S')}-abc123"


def test_find_expired_ttl_boundary() -> None:
    """Age >= TTL is expired (inclusive boundary); one second younger is not."""
    exactly_at_ttl = _token("sdk-live", _NOW - _TTL)
    one_second_past = _token("sdk-live", _NOW - _TTL - dt.timedelta(seconds=1))
    one_second_short = _token("sdk-live", _NOW - _TTL + dt.timedelta(seconds=1))

    expired = live_janitor.find_expired(
        [exactly_at_ttl, one_second_past, one_second_short], now=_NOW, ttl=_TTL
    )

    assert expired == [exactly_at_ttl, one_second_past]


def test_find_expired_prefix_filtering() -> None:
    old = _NOW - dt.timedelta(days=30)
    managed = [_token(prefix, old) for prefix in ("sdk-live", "perf")]
    unmanaged = [
        _token("user-record", old),  # foreign prefix, even though expired
        f"sdk-live{old.strftime('%Y%m%d%H%M%S')}",  # prefix not hyphen-delimited
        "sdk-live-not-a-timestamp",  # managed prefix but no stamp
    ]

    assert live_janitor.find_expired([*managed, *unmanaged], now=_NOW, ttl=_TTL) == managed


def test_find_expired_custom_prefixes() -> None:
    old = _NOW - dt.timedelta(days=2)
    names = [_token("sdk-live", old), _token("custom", old)]

    expired = live_janitor.find_expired(names, now=_NOW, ttl=_TTL, prefixes=("custom",))

    assert expired == [_token("custom", old)]


def test_find_expired_timezone_correctness() -> None:
    """`now` in a non-UTC zone compares against the UTC stamp by instant."""
    stamp = dt.datetime(2026, 7, 2, 12, 0, 0, tzinfo=UTC)
    token = _token("sdk-live", stamp)
    # Same instant as stamp + 25h, expressed at UTC+05:00.
    now_plus5 = (stamp + dt.timedelta(hours=25)).astimezone(dt.timezone(dt.timedelta(hours=5)))

    assert live_janitor.find_expired([token], now=now_plus5, ttl=_TTL) == [token]
    # At the very same instant (zero age) nothing is expired, whatever the zone.
    assert (
        live_janitor.find_expired([token], now=stamp.astimezone(now_plus5.tzinfo), ttl=_TTL) == []
    )


def test_find_expired_with_an_underscore_separator_matches_domain_ids() -> None:
    """``sdt_`` domain ids use underscores, which the hyphen rule never matched."""
    old = _NOW - dt.timedelta(days=2)
    stamp = old.strftime("%Y%m%d%H%M%S")
    domain = f"sdt_dom_{stamp}_abc123_def456"
    foreign = f"sdt-dom-{stamp}-abc123"

    assert live_janitor.find_expired(
        [domain, foreign], now=_NOW, ttl=_TTL, prefixes=("sdt",), separator="_"
    ) == [domain]


def test_default_prefixes_are_the_managed_token_prefixes() -> None:
    """The defaults named prefixes nothing mints and missed every perf token."""
    assert live_janitor.DEFAULT_PREFIXES == MANAGED_TOKEN_PREFIXES
    assert "probe" not in live_janitor.DEFAULT_PREFIXES
    assert "svi-dyn" not in live_janitor.DEFAULT_PREFIXES
    # The token helpers' defaults are covered ...
    for helper in (run_token, live_support.unique_token):
        default = inspect.signature(helper).parameters["prefix"].default
        assert default in live_janitor.DEFAULT_PREFIXES, helper.__name__
    # ... and so is every literal prefix the live and perf suites mint.
    minted: set[str] = set()
    sources = [*(_ROOT / "tests" / "perf").glob("*.py"), *(_ROOT / "tests" / "live").glob("*.py")]
    pattern = re.compile(r'unique_token\("([^"]+)"\)')
    for path in sources:
        minted.update(pattern.findall(path.read_text(encoding="utf-8")))
    assert minted, "no unique_token literals found: the scan is broken"
    markers = tuple(f"{prefix}-" for prefix in live_janitor.DEFAULT_PREFIXES)
    uncovered = sorted(
        literal
        for literal in minted
        if not f"{literal}-".startswith(markers)
        # Reference-list names are config, not documents; the janitor cannot
        # delete them (archive only), and the module docstring says so.
        and not literal.startswith("sdk_perf_reference_list")
    )
    assert uncovered == [], f"tokens the default sweep would never reclaim: {uncovered}"


def test_dedupe_by_id_keeps_the_first_of_each_id() -> None:
    """A server that ignores ``start`` returns the same page repeatedly."""
    first = _FakeDocument("doc-1", "a")
    again = _FakeDocument("doc-1", "a")
    other = _FakeDocument("doc-2", "b")
    unkeyed = _FakeDocument(None, "c")  # type: ignore[arg-type]

    assert live_janitor.dedupe_by_id([first, again, other, unkeyed, unkeyed]) == [
        first,
        other,
        unkeyed,
        unkeyed,
    ]


# ──────────────────────────────────────────────────────────────────────────
# CLI (main) with stubbed client + documents/alerts/domains APIs
# ──────────────────────────────────────────────────────────────────────────


class _FakeDocument:
    def __init__(self, document_id: str, label: str | None, *, fail_delete: bool = False) -> None:
        self.document_id = document_id
        self.label = label
        self.deleted = False
        self._fail_delete = fail_delete

    def delete(self) -> None:
        if self._fail_delete:
            raise RuntimeError("delete rejected")
        self.deleted = True


class _FakeDocumentsAPI:
    def __init__(self, docs_by_entity: dict[str, list[_FakeDocument]]) -> None:
        self._docs = docs_by_entity
        self.listed_entities: list[str] = []

    def list(self, *, entity_type_name: str, start: int, limit: int) -> list[_FakeDocument]:
        self.listed_entities.append(entity_type_name)
        docs = self._docs.get(entity_type_name, [])
        return docs[start : start + limit]


class _FakeAlert(_FakeDocument):
    """An alert as ``client.alerts.list`` returns it: a Data Hub document."""

    def __init__(
        self,
        document_id: str,
        trigger: str | None,
        *,
        fail_delete: bool = False,
        mode: str = "MANAGED",
    ):
        super().__init__(document_id, None, fail_delete=fail_delete)
        # The document column is ``alert_trigger_txt``; the fake used
        # the alerting-event name, which hid that the janitor never matched.
        # A real document exposes the column only through ``fields``.
        self.fields = {"alert_trigger_txt": trigger}
        self._mode = mode

    def fetch_entity_type_mode(self) -> str:
        return self._mode


class _FakeAlertsAPI:
    def __init__(self, alerts: list[_FakeAlert]) -> None:
        self._alerts = alerts
        self.pages: list[tuple[int, int]] = []

    def list(self, *, start: int, limit: int) -> list[_FakeAlert]:
        self.pages.append((start, limit))
        return self._alerts[start : start + limit]


@dataclass
class _FakeDomain:
    domain_id: str


class _FakeDomainsAPI:
    def __init__(self, domains: list[_FakeDomain]) -> None:
        self._domains = domains
        self.deleted: list[str] = []

    def list(self) -> list[_FakeDomain]:
        return list(self._domains)

    def delete(self, *, domain_id: str) -> None:
        if domain_id == "sdt_dom_broken":
            raise RuntimeError("domain delete rejected")
        self.deleted.append(domain_id)


class _FakeAdmin:
    def __init__(self, domains: list[_FakeDomain]) -> None:
        self.domains = _FakeDomainsAPI(domains)


class _FakeClient:
    def __init__(
        self,
        docs_by_entity: dict[str, list[_FakeDocument]],
        *,
        alerts: list[_FakeAlert] | None = None,
        domains: list[_FakeDomain] | None = None,
    ) -> None:
        self.documents = _FakeDocumentsAPI(docs_by_entity)
        self.alerts = _FakeAlertsAPI(alerts or [])
        self.admin = _FakeAdmin(domains or [])
        self.closed = False

    def close(self) -> None:
        self.closed = True


_ARGV = [
    "--base-url",
    "https://tenant.example.test",
    "--username",
    "janitor-user",
    "--password",
    "janitor-pass",
]


@pytest.fixture()
def wire_client(monkeypatch, tmp_path):
    """Neutralize env/.env and splice a fake client into the connection seam."""
    import tests.live.support as live_support

    monkeypatch.chdir(tmp_path)
    # The autoload reads the repo-root .env from any directory, so the
    # (absent) tmp file is named explicitly.
    monkeypatch.setenv("SASVI_DOTENV", str(tmp_path / ".env"))
    for key in (
        "SASVI_BASE_URL",
        "VIYA_URL",
        "SASVI_USERNAME",
        "SASVI_PASSWORD",
        "SASVI_VERIFY_SSL",
        "SASVI_TIMEOUT",
    ):
        monkeypatch.delenv(key, raising=False)

    def _wire(
        docs_by_entity: dict[str, list[_FakeDocument]],
        *,
        alerts: list[_FakeAlert] | None = None,
        domains: list[_FakeDomain] | None = None,
    ) -> _FakeClient:
        client = _FakeClient(docs_by_entity, alerts=alerts, domains=domains)
        monkeypatch.setattr(live_support, "live_settings_from_env", lambda: object())
        monkeypatch.setattr(live_support, "build_live_client", lambda settings: client)
        return client

    return _wire


def _labels(hours_old: float, prefix: str = "sdk-live") -> str:
    stamp = dt.datetime.now(UTC) - dt.timedelta(hours=hours_old)
    return f"{prefix}-{stamp.strftime('%Y%m%d%H%M%S')}-abc123"


def test_main_dry_run_default_lists_candidates_and_deletes_nothing(wire_client, capsys) -> None:
    expired = _FakeDocument("doc-1", _labels(48))
    fresh = _FakeDocument("doc-2", _labels(1))
    foreign = _FakeDocument("doc-3", "user-record-20200101000000")
    unlabeled = _FakeDocument("doc-4", None)
    client = wire_client({"investigation": [expired, fresh, foreign, unlabeled]})

    exit_code = live_janitor.main(_ARGV)

    assert exit_code == 0
    out, err = capsys.readouterr()
    assert "would delete" in out
    assert expired.label in out
    assert fresh.label not in out
    assert "dry-run: 1 candidate(s), 0 deleted, 0 failure(s)" in out
    assert not any(doc.deleted for doc in (expired, fresh, foreign, unlabeled))
    assert client.closed
    # Connection line is host-only and never leaks credentials.
    assert "tenant: tenant.example.test" in err
    assert "janitor-pass" not in out + err


def test_main_sweeps_manifest_entities_plus_investigation(wire_client) -> None:
    client = wire_client({})

    assert live_janitor.main(_ARGV) == 0

    manifest = provision.load_manifest()
    swept = set(client.documents.listed_entities)
    assert set(provision.entity_ids(manifest)) <= swept
    assert "investigation" in swept


def test_main_yes_deletes_only_expired_managed_docs(wire_client, capsys) -> None:
    expired_a = _FakeDocument("doc-1", _labels(30))
    expired_b = _FakeDocument("doc-2", _labels(200, prefix="perf-doc-create"))
    fresh = _FakeDocument("doc-3", _labels(23))
    foreign = _FakeDocument("doc-4", "case-20200101000000-abc123")
    client = wire_client({"investigation": [expired_a, expired_b, fresh, foreign]})

    exit_code = live_janitor.main([*_ARGV, "--yes", "--json"])

    assert exit_code == 0
    assert expired_a.deleted and expired_b.deleted
    assert not fresh.deleted and not foreign.deleted
    payload = json.loads(capsys.readouterr().out)
    assert payload["dry_run"] is False
    assert {record["id"] for record in payload["deleted"]} == {"doc-1", "doc-2"}
    assert payload["failures"] == []
    assert client.closed


def test_main_yes_collects_delete_failures_and_exits_nonzero(wire_client, capsys) -> None:
    broken = _FakeDocument("doc-1", _labels(48), fail_delete=True)
    fine = _FakeDocument("doc-2", _labels(48))
    client = wire_client({"investigation": [broken, fine]})

    exit_code = live_janitor.main([*_ARGV, "--yes", "--json"])

    assert exit_code == 1
    assert fine.deleted  # sweep continues past the failure
    payload = json.loads(capsys.readouterr().out)
    assert [record["id"] for record in payload["failures"]] == ["doc-1"]
    assert payload["failures"][0]["op"] == "delete"
    assert "RuntimeError" in payload["failures"][0]["error"]
    assert [record["id"] for record in payload["deleted"]] == ["doc-2"]
    assert client.closed


def test_main_collects_list_failures_and_keeps_sweeping(wire_client, capsys) -> None:
    doc = _FakeDocument("doc-1", _labels(48))
    client = wire_client({"investigation": [doc]})
    original_list = client.documents.list

    def _flaky_list(*, entity_type_name: str, start: int, limit: int):
        if entity_type_name != "investigation":
            raise RuntimeError("listing exploded")
        return original_list(entity_type_name=entity_type_name, start=start, limit=limit)

    client.documents.list = _flaky_list  # type: ignore[method-assign]

    exit_code = live_janitor.main([*_ARGV, "--yes", "--json"])

    assert exit_code == 1
    assert doc.deleted  # the healthy entity was still swept
    payload = json.loads(capsys.readouterr().out)
    assert all(failure["op"] == "list" for failure in payload["failures"])
    assert len(payload["failures"]) >= 1


def test_main_respects_ttl_prefix_and_entity_flags(wire_client) -> None:
    short_lived = _FakeDocument("doc-1", _labels(2, prefix="custom"))
    default_prefix = _FakeDocument("doc-2", _labels(2))
    extra = _FakeDocument("doc-3", _labels(2, prefix="custom"))
    client = wire_client({"investigation": [short_lived, default_prefix], "alert": [extra]})

    exit_code = live_janitor.main([
        *_ARGV,
        "--yes",
        "--ttl-hours",
        "1",
        "--prefix",
        "custom",
        "--entity",
        "alert",
    ])

    assert exit_code == 0
    assert short_lived.deleted and extra.deleted
    assert not default_prefix.deleted  # sdk-live is off the managed list once --prefix is given
    assert "alert" in client.documents.listed_entities


def test_main_sweeps_expired_managed_alerts_by_trigger_text(wire_client, capsys) -> None:
    """Alerts the suites create are reclaimed like documents."""
    expired = _FakeAlert("alert-1", _labels(48))
    expired_perf = _FakeAlert("alert-2", _labels(48, prefix="perf-alert"))
    fresh = _FakeAlert("alert-3", _labels(1))
    foreign = _FakeAlert("alert-4", "Suspicious transfer 20200101000000")
    untitled = _FakeAlert("alert-5", None)
    client = wire_client({}, alerts=[expired, expired_perf, fresh, foreign, untitled])

    exit_code = live_janitor.main([*_ARGV, "--yes", "--json"])

    assert exit_code == 0
    assert expired.deleted and expired_perf.deleted
    assert not fresh.deleted and not foreign.deleted and not untitled.deleted
    payload = json.loads(capsys.readouterr().out)
    assert payload["alerts"] is True
    assert {record["id"] for record in payload["deleted"]} == {"alert-1", "alert-2"}
    assert all(record["entity"] == "alerts" for record in payload["deleted"])
    assert client.alerts.pages == [(0, 100)]


def test_main_skips_expired_alerts_of_a_source_entity_type(wire_client, capsys) -> None:
    """A SOURCE alert cannot be deleted; the sweep reports it instead of failing."""
    expired = _FakeAlert("alert-1", _labels(48), fail_delete=True, mode="SOURCE")
    wire_client({}, alerts=[expired])

    assert live_janitor.main([*_ARGV, "--yes", "--json"]) == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["deleted"] == [] and payload["failures"] == []
    assert {"entity": "alerts", "expired": 1}.items() <= payload["skipped"][-1].items()


def test_main_no_alerts_flag_leaves_alerts_alone(wire_client, capsys) -> None:
    expired = _FakeAlert("alert-1", _labels(48))
    wire_client({}, alerts=[expired])

    assert live_janitor.main([*_ARGV, "--yes", "--json", "--no-alerts"]) == 0

    assert not expired.deleted
    payload = json.loads(capsys.readouterr().out)
    assert payload["alerts"] is False
    assert payload["candidates"] == []


def test_main_sweeps_expired_sdt_domains(wire_client, capsys) -> None:
    """A domain orphaned by a killed run is reclaimed by its token."""
    old = (dt.datetime.now(UTC) - dt.timedelta(hours=48)).strftime("%Y%m%d%H%M%S")
    new = (dt.datetime.now(UTC) - dt.timedelta(hours=1)).strftime("%Y%m%d%H%M%S")
    client = wire_client(
        {},
        domains=[
            _FakeDomain(f"sdt_dom_{old}_abc123_def456"),
            _FakeDomain(f"sdt_dom_{new}_abc123_def456"),
            _FakeDomain(f"aml_{old}"),  # foreign prefix
            _FakeDomain("sdt_legacy"),  # no stamp
        ],
    )

    exit_code = live_janitor.main([*_ARGV, "--yes", "--json"])

    assert exit_code == 0
    assert client.admin.domains.deleted == [f"sdt_dom_{old}_abc123_def456"]
    payload = json.loads(capsys.readouterr().out)
    assert payload["domains"] is True
    assert [record["entity"] for record in payload["deleted"]] == ["domains"]


def test_main_no_domains_flag_skips_the_domain_sweep(wire_client, capsys) -> None:
    old = (dt.datetime.now(UTC) - dt.timedelta(hours=48)).strftime("%Y%m%d%H%M%S")
    client = wire_client({}, domains=[_FakeDomain(f"sdt_dom_{old}_abc123_def456")])

    assert live_janitor.main([*_ARGV, "--yes", "--json", "--no-domains"]) == 0

    assert client.admin.domains.deleted == []
    assert json.loads(capsys.readouterr().out)["domains"] is False


def test_main_deletes_a_repeated_document_once(wire_client, capsys) -> None:
    """A server that ignores ``start`` must not produce one delete per page."""
    label = _labels(48)
    repeated = _FakeDocument("doc-1", label)
    client = wire_client({"investigation": [repeated] * 100})
    full_pages = [[repeated] * 100] * 3 + [[]]

    def _paged(*, entity_type_name: str, start: int, limit: int):
        client.documents.listed_entities.append(entity_type_name)
        return full_pages.pop(0) if entity_type_name == "investigation" else []

    client.documents.list = _paged  # type: ignore[method-assign]

    exit_code = live_janitor.main([*_ARGV, "--yes", "--json"])

    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert [record["id"] for record in payload["candidates"]] == ["doc-1"]


def test_main_without_base_url_fails_before_building_client(monkeypatch, tmp_path, capsys) -> None:
    import tests.live.support as live_support

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SASVI_DOTENV", str(tmp_path / ".env"))
    for key in ("SASVI_BASE_URL", "VIYA_URL"):
        monkeypatch.delenv(key, raising=False)

    def _boom(*args, **kwargs):
        raise AssertionError("must not build a client without a base URL")

    monkeypatch.setattr(live_support, "build_live_client", _boom)

    assert live_janitor.main([]) == 1
    assert "--base-url" in capsys.readouterr().err

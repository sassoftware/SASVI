# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the live capability report (`tests/live_fixtures/report.py`).

Covers the credential-free JSON serialization (host-only tenant identity),
the aligned terminal table, `write_report` file handling, and the plugin's
session-finish behavior. Everything here runs offline with zero environment
variables.

Schema 2 added the build and outcome fields a release record needs, and
changed when a report is written: every ``--run-live`` session writes one, even
one that collected nothing, because "no file" and "nothing ran" used to be
indistinguishable.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.live_fixtures import plugin as live_plugin
from tests.live_fixtures.report import (
    REPORT_KEY,
    CapabilityRecord,
    CapabilityReport,
    git_state,
    host_only,
    write_report,
)


def _report(records: list[CapabilityRecord] | None = None) -> CapabilityReport:
    return CapabilityReport(
        started="2026-07-02T10:00:00+00:00",
        finished="2026-07-02T10:05:00+00:00",
        base_url_host="tenant.example.com",
        tier=2,
        run_id="20260702100000-abc123",
        records=records or [],
    )


# ──────────────────────────────────────────────────────────────────────────
# host_only
# ──────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://tenant.example.com/sasvi", "tenant.example.com"),
        ("https://user:secret@tenant.example.com:8443/path", "tenant.example.com"),
        ("user:secret@tenant.example.com:8443", "tenant.example.com"),
        ("tenant.example.com", "tenant.example.com"),
        ("", ""),
        ("   ", ""),
    ],
)
def test_host_only_strips_scheme_creds_port_path(url: str, expected: str) -> None:
    assert host_only(url) == expected


# ──────────────────────────────────────────────────────────────────────────
# CapabilityReport.to_json
# ──────────────────────────────────────────────────────────────────────────


def test_to_json_parses_and_carries_schema_version() -> None:
    report = _report([
        CapabilityRecord(name="sdt_person", kind="entity", status="verified", tier=2)
    ])
    payload = json.loads(report.to_json())
    assert payload["schema_version"] == 2
    assert CapabilityReport.schema_version == 2
    assert payload["tier"] == 2
    assert payload["run_id"] == report.run_id
    assert payload["records"] == [
        {"name": "sdt_person", "kind": "entity", "status": "verified", "tier": 2, "reason": ""}
    ]


def test_to_json_records_the_build_and_how_the_session_ended() -> None:
    # A report from a half-failed run used to be indistinguishable from
    # a clean one, and named no commit, version or cadence.
    report = _report([
        CapabilityRecord(name="sdt_person", kind="entity", status="verified", tier=2),
        CapabilityRecord(
            name="tests/live/test_a_live.py::test_b", kind="test", status="passed", tier=1
        ),
        CapabilityRecord(
            name="tests/live/test_a_live.py::test_c", kind="test", status="failed", tier=1
        ),
        CapabilityRecord(
            name="tests/live/test_a_live.py::test_d", kind="test", status="tier-gated", tier=3
        ),
    ])
    report.declared_viya_cadence = "2025.09"
    report.selection = "--run-live -m live tests/live"
    report.exit_status = 1
    report.failed = ["tests/live/test_a_live.py::test_c"]

    payload = json.loads(report.to_json())

    assert payload["exit_status"] == 1
    assert payload["failed"] == ["tests/live/test_a_live.py::test_c"]
    assert payload["declared_viya_cadence"] == "2025.09"
    assert payload["selection"] == "--run-live -m live tests/live"
    assert payload["outcomes"] == {"failed": 1, "passed": 1, "tier-gated": 1, "verified": 1}
    # Only the tenant round-trips count as exercised.
    assert payload["exercised"] == 2
    assert payload["sdk_version"] and payload["python_version"]
    assert "git_commit" in payload and "git_dirty" in payload


def test_git_state_returns_unknown_outside_a_checkout(tmp_path: Path) -> None:
    commit, dirty = git_state(tmp_path)
    assert commit == "unknown"
    assert dirty is None


def test_to_json_never_leaks_scheme_or_credentials() -> None:
    """Even if a full URL with userinfo was stored, only the hostname survives."""
    report = _report()
    report.base_url_host = "https://alice:hunter2@tenant.example.com:8443/sasvi/api"
    text = report.to_json()
    payload = json.loads(text)
    assert payload["base_url_host"] == "tenant.example.com"
    assert "alice" not in text
    assert "hunter2" not in text
    assert "https" not in text
    assert "8443" not in text


# ──────────────────────────────────────────────────────────────────────────
# CapabilityReport.render_table
# ──────────────────────────────────────────────────────────────────────────


def test_render_table_empty_records() -> None:
    assert _report().render_table() == "(no live capability records)"


def test_render_table_aligns_columns_under_header() -> None:
    report = _report([
        CapabilityRecord(name="sdt_person", kind="entity", status="verified", tier=2),
        CapabilityRecord(
            name="a_much_longer_capability_name",
            kind="relationship",
            status="tier-gated",
            tier=3,
            reason="tier-gated: needs config",
        ),
    ])
    lines = report.render_table().split("\n")
    header, separator, *rows = lines
    assert len(rows) == 2
    assert header.startswith("name")
    # Every data cell starts at the same column index as its header.
    for column in ("name", "kind", "status", "tier", "reason"):
        start = header.index(column)
        assert separator[start] == "-"
        for row, record in zip(rows, report.records, strict=False):
            value = {
                "name": record.name,
                "kind": record.kind,
                "status": record.status,
                "tier": str(record.tier),
                "reason": record.reason,
            }[column]
            if value:
                assert row[start:].startswith(value)


def test_render_table_rows_have_no_trailing_whitespace() -> None:
    report = _report([
        CapabilityRecord(name="sdt_person", kind="entity", status="verified", tier=2)
    ])
    for line in report.render_table().split("\n"):
        assert line == line.rstrip()


# ──────────────────────────────────────────────────────────────────────────
# write_report
# ──────────────────────────────────────────────────────────────────────────


def test_write_report_creates_directory_and_returns_path(tmp_path: Path) -> None:
    directory = tmp_path / "artifacts" / "live"
    assert not directory.exists()
    report = _report([
        CapabilityRecord(name="sdt_person", kind="entity", status="provisioned", tier=3)
    ])
    path = write_report(report, directory)
    assert path == directory / "capability_report.json"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert text.endswith("\n")
    assert json.loads(text)["schema_version"] == 2


def test_write_report_keeps_a_copy_the_next_run_cannot_clobber(tmp_path: Path) -> None:
    # `capability_report.json` is overwritten by the next session, so a
    # release record cites the run_id copy.
    directory = tmp_path / "artifacts" / "live"
    report = _report([
        CapabilityRecord(name="sdt_person", kind="entity", status="provisioned", tier=3)
    ])
    write_report(report, directory)
    archived = directory / f"capability_report-{report.run_id}.json"
    assert archived.is_file()
    assert archived.read_text(encoding="utf-8") == (directory / "capability_report.json").read_text(
        encoding="utf-8"
    )


# ──────────────────────────────────────────────────────────────────────────
# plugin: pytest_sessionfinish writes only when live records exist
# ──────────────────────────────────────────────────────────────────────────


def _fake_session(*, run_live: bool = True) -> SimpleNamespace:
    """Minimal stand-in: the hook touches ``session.config`` stash and options."""
    config = SimpleNamespace(
        stash=pytest.Stash(),
        getoption=lambda name, default=False: run_live if name == "--run-live" else default,
        invocation_params=SimpleNamespace(args=("--run-live", "-m", "live", "tests/live")),
    )
    return SimpleNamespace(config=config)


def test_sessionfinish_writes_nothing_for_an_offline_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    written: list[CapabilityReport] = []
    monkeypatch.setattr(live_plugin, "write_report", written.append)
    live_plugin.pytest_sessionfinish(_fake_session(run_live=False), exitstatus=0)
    assert written == []


def test_sessionfinish_writes_even_when_the_live_session_collected_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # An absent file used to mean either "offline" or "live run that
    # found no tests". Only the first may be silent.
    written: list[CapabilityReport] = []
    monkeypatch.setattr(live_plugin, "write_report", written.append)
    live_plugin.pytest_sessionfinish(_fake_session(), exitstatus=5)
    assert len(written) == 1
    assert written[0].records == []
    assert written[0].exit_status == 5


def test_sessionfinish_with_records_writes_and_stamps_finished(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    written: list[CapabilityReport] = []
    monkeypatch.setattr(live_plugin, "write_report", written.append)
    session = _fake_session()
    report = _report([
        CapabilityRecord(name="sdt_person", kind="entity", status="verified", tier=2)
    ])
    report.finished = ""
    session.config.stash[REPORT_KEY] = report
    live_plugin.pytest_sessionfinish(session, exitstatus=0)
    assert written == [report]
    assert report.finished != ""
    assert report.exit_status == 0

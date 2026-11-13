# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the `sasvi alert` command group."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest

# --- Stub services -----------------------------------------------------------


class _Record:
    """Minimal record with attributes and ``to_dict`` (mirrors SDK handles)."""

    def __init__(self, **fields: Any) -> None:
        self._fields = fields
        for key, value in fields.items():
            setattr(self, key, value)

    def to_dict(self) -> dict[str, Any]:
        return dict(self._fields)


class _StubAudit:
    def __init__(self, calls: list[tuple[str, dict[str, Any]]]) -> None:
        self.calls = calls

    def actions(self, *, limit: int = 10, action_type: str | None = None) -> list[_Record]:
        self.calls.append(("audit.actions", {"limit": limit, "action_type": action_type}))
        return [
            _Record(
                action_sk="11",
                action_type="CHECKOUT",
                action="Checked out",
                created_by="videmo",
                created_at="2026-09-12T10:00:00Z",
                object_version=1,
            )
        ]

    def actions_all(self, *, action_type: str | None = None) -> list[_Record]:
        self.calls.append(("audit.actions_all", {"action_type": action_type}))
        return self.actions(action_type=action_type)[:1] * 2

    def action_types(self) -> list[_Record]:
        self.calls.append(("audit.action_types", {}))
        return [_Record(name="CHECKOUT", label="Checkout")]

    def versions(self) -> list[_Record]:
        self.calls.append(("audit.versions", {}))
        return [_Record(version=1, status_id="NEW", score=42, disposition_id=None)]


class _StubAlert(_Record):
    def __init__(self, calls: list[tuple[str, dict[str, Any]]], **fields: Any) -> None:
        super().__init__(**fields)
        self.audit = _StubAudit(calls)
        self._calls = calls

    def scorecard(self, *, include_labels: bool = False) -> _Record:
        self._calls.append(("scorecard", {"include_labels": include_labels}))
        return _Record(score=42, range_low=0, range_high=100, entity_scenarios=[])


class _StubEvents:
    def __init__(self, calls: list[tuple[str, dict[str, Any]]]) -> None:
        self.calls = calls

    def list(self, **kwargs: Any) -> list[_Record]:
        self.calls.append(("events.list", kwargs))
        return [_Record(id="ae-1", alert_id="alert-1", score=42)]


class _StubAlerts:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.events = _StubEvents(self.calls)

    def list(self, **kwargs: Any) -> list[_StubAlert]:
        self.calls.append(("list", kwargs))
        return [
            _StubAlert(self.calls, document_id="alert-1", alert_status_id="NEW", current_score=42)
        ]

    def get(self, *, alert_id: str) -> _StubAlert | None:
        self.calls.append(("get", {"alert_id": alert_id}))
        if alert_id == "missing":
            return None
        return _StubAlert(self.calls, document_id=alert_id, alert_status_id="NEW", current_score=42)


class _StubClient:
    def __init__(self, alerts: _StubAlerts) -> None:
        self.alerts = alerts
        self.admin = SimpleNamespace()

    def close(self) -> None:
        return None

    def __enter__(self) -> _StubClient:
        return self

    def __exit__(self, *_args: Any) -> None:
        return None


def _install(monkeypatch) -> _StubAlerts:
    from sasvi.cli import client as cli_client

    alerts = _StubAlerts()
    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: _StubClient(alerts))
    return alerts


# --- Tests -------------------------------------------------------------------


def test_alert_list_passes_typed_filters(cli_runner, sasvi_app, monkeypatch, configured_env):
    alerts = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app,
        [
            "--json",
            "alert",
            "list",
            "--limit",
            "5",
            "--queue",
            "q-1",
            "--status",
            "NEW",
            "--min-score",
            "10",
            "--max-score",
            "90",
            "--assigned-to",
            "alice",
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"][0]["document_id"] == "alert-1"
    assert alerts.calls == [
        (
            "list",
            {
                "limit": 5,
                "queue_id": "q-1",
                "status_id": "NEW",
                "min_score": 10,
                "max_score": 90,
                "assigned_user_id": "alice",
            },
        )
    ]


def test_alert_list_human_table(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["alert", "list"])
    assert result.exit_code == 0, result.output
    assert "alert-1" in result.output
    assert "NEW" in result.output


def test_alert_get_and_missing(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["--json", "alert", "get", "alert-1"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"]["current_score"] == 42
    assert cli_runner.invoke(sasvi_app, ["--json", "alert", "get", "missing"]).exit_code == 4


def test_alert_history_page_all_and_types(cli_runner, sasvi_app, monkeypatch, configured_env):
    alerts = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "alert", "history", "alert-1", "--limit", "3", "--type", "CHECKOUT"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"][0]["action_sk"] == "11"
    result = cli_runner.invoke(sasvi_app, ["--json", "alert", "history", "alert-1", "--all"])
    assert result.exit_code == 0, result.output
    assert len(json.loads(result.stdout)["data"]) == 2
    result = cli_runner.invoke(sasvi_app, ["--json", "alert", "history", "alert-1", "--types"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"] == [{"name": "CHECKOUT", "label": "Checkout"}]
    assert [call for call in alerts.calls if call[0].startswith("audit.")] == [
        ("audit.actions", {"limit": 3, "action_type": "CHECKOUT"}),
        ("audit.actions_all", {"action_type": None}),
        ("audit.actions", {"limit": 10, "action_type": None}),
        ("audit.action_types", {}),
    ]
    assert cli_runner.invoke(sasvi_app, ["--json", "alert", "history", "missing"]).exit_code == 4


def test_alert_versions_table(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["alert", "versions", "alert-1"])
    assert result.exit_code == 0, result.output
    assert "NEW" in result.output and "42" in result.output


def test_alert_scorecard_json(cli_runner, sasvi_app, monkeypatch, configured_env):
    alerts = _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["--json", "alert", "scorecard", "alert-1", "--labels"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"]["score"] == 42
    assert ("scorecard", {"include_labels": True}) in alerts.calls


def test_alert_events_filters(cli_runner, sasvi_app, monkeypatch, configured_env):
    alerts = _install(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app,
        ["--json", "alert", "events", "--alert", "alert-1", "--entity", "person/p-1", "--deep"],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"][0]["id"] == "ae-1"
    assert alerts.calls == [
        (
            "events.list",
            {
                "limit": 10,
                "alert_id": "alert-1",
                "actionable_entity_type": "person",
                "actionable_entity_id": "p-1",
                "deep": True,
            },
        )
    ]
    assert (
        cli_runner.invoke(sasvi_app, ["--json", "alert", "events", "--entity", "bad"]).exit_code
        == 2
    )


@pytest.mark.parametrize("value", ["0", "-5"])
@pytest.mark.parametrize(
    "command", [["alert", "list"], ["alert", "events"], ["alert", "history", "a-1"]]
)
def test_a_non_positive_limit_is_refused_before_any_request(
    cli_runner, sasvi_app, monkeypatch, configured_env, command, value
):
    """`--limit 0` and a negative limit were sent to the server."""
    alerts = _install(monkeypatch)

    result = cli_runner.invoke(sasvi_app, [*command, "--limit", value])

    assert result.exit_code == 2, result.output
    assert alerts.calls == []


def test_alert_events_entity_must_be_type_slash_id_with_one_slash(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    """`--entity` is parsed like workflow's `--document`: one slash, both halves present."""
    alerts = _install(monkeypatch)

    for value in ("person", "person/", "/p-1", "person/p/1"):
        result = cli_runner.invoke(sasvi_app, ["alert", "events", "--entity", value])
        assert result.exit_code == 2, (value, result.output)
    assert alerts.calls == []


def test_alert_versions_json(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["--json", "alert", "versions", "alert-1"])
    assert result.exit_code == 0, result.output
    document = json.loads(result.stdout)
    assert document["schema"] == "sasvi.alert.versions/1"
    assert isinstance(document["data"], list) and document["data"]

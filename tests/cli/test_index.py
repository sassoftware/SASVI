# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the `sasvi index` command group."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from sasvi.admin import (
    IndexFormatVersion,
    IndexingJob,
    IndexingRequest,
    IndexOperationResult,
    SearchIndex,
)

# --- Stub services -----------------------------------------------------------


class _StubIndexing:
    """Mirrors the public methods of :class:`sasvi.admin.IndexingService`."""

    def __init__(self, *, index_name_result: SearchIndex | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._index_name_result = index_name_result

    def start(self, *, request: IndexingRequest) -> IndexingJob:
        self.calls.append(("start", {"mode": request.mode, "request": request}))
        return IndexingJob(
            {"id": "job-1", "name": request.name, "status": "pending", "tasks": []},
            request=request,
        )

    def ensure_indices(self, *, searchable: bool = True) -> list[SearchIndex]:
        self.calls.append(("ensure_indices", {"searchable": searchable}))
        return [SearchIndex({"type": "person", "name": "sand__person__1", "version": 1})]

    def ensure_index(self, *, type_name: str, searchable: bool = True) -> SearchIndex:
        self.calls.append(("ensure_index", {"type_name": type_name, "searchable": searchable}))
        return SearchIndex({"type": type_name, "name": f"sand__{type_name}__1", "version": 1})

    def make_searchable(
        self, *, type_name: str | None = None, timeout: float | None = None
    ) -> IndexOperationResult:
        kwargs: dict[str, Any] = {"type_name": type_name}
        if timeout is not None:
            kwargs["timeout"] = timeout
        self.calls.append(("make_searchable", kwargs))
        return IndexOperationResult(
            operation="makeIndexSearchable",
            type_name=type_name,
            status_only=None,
            refresh_required=False,
            reindex_required=False,
        )

    def refresh_configuration(
        self,
        *,
        type_name: str | None = None,
        status_only: bool = False,
        wait: bool = False,
        timeout: float | None = None,
    ) -> IndexOperationResult:
        kwargs: dict[str, Any] = {"type_name": type_name, "status_only": status_only, "wait": wait}
        if timeout is not None:
            kwargs["timeout"] = timeout
        self.calls.append(("refresh_configuration", kwargs))
        return IndexOperationResult(
            operation="refreshConfiguration",
            type_name=type_name,
            status_only=status_only,
            refresh_required=True,
            reindex_required=False,
        )

    def index_name(self, *, type_name: str) -> SearchIndex | None:
        self.calls.append(("index_name", {"type_name": type_name}))
        return self._index_name_result

    def format_version(self) -> IndexFormatVersion:
        self.calls.append(("format_version", {}))
        return IndexFormatVersion(index_format_version=7, upgrade_required=False)


class _StubClient:
    def __init__(self, indexing: _StubIndexing) -> None:
        self.admin = SimpleNamespace(indexing=indexing)

    def close(self) -> None:
        return None

    def __enter__(self) -> _StubClient:
        return self

    def __exit__(self, *_args: Any) -> None:
        return None


def _install_client(monkeypatch, client) -> None:
    from sasvi.cli import client as cli_client

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: client)


def _install_no_client(monkeypatch) -> None:
    from sasvi.cli import client as cli_client

    def _fail(**_kw):
        raise AssertionError("build_client must not be called")

    monkeypatch.setattr(cli_client, "build_client", _fail)


# --- start -------------------------------------------------------------------


def test_index_start_dry_run_prints_plan_without_client(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    _install_no_client(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "start", "--full", "--dry-run", "--name", "nightly"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["status"] == "dry-run"
    assert payload["plan"]["mode"] == "full"
    assert payload["payload"]["parameters"]["type"] == "SEARCH_INDEX_LOADER"
    assert payload["payload"]["name"] == "nightly"


def test_index_start_full_requires_yes_in_json_mode(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(sasvi_app, ["--json", "index", "start", "--full"])
    assert result.exit_code == 2, result.output
    assert indexing.calls == []


def test_index_start_full_with_yes_calls_service(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(sasvi_app, ["--json", "index", "start", "--full", "--yes"])
    assert result.exit_code == 0, result.output
    assert [(name, kwargs["mode"]) for name, kwargs in indexing.calls] == [("start", "full")]
    payload = json.loads(result.stdout)["data"]
    assert payload["id"] == "job-1"
    assert payload["request"]["mode"] == "full"


def test_index_start_human_mode_reports_job(cli_runner, sasvi_app, monkeypatch, configured_env):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(sasvi_app, ["index", "start", "--full", "--yes"])
    assert result.exit_code == 0, result.output
    assert "Started indexing job job-1 (pending)" in result.output


def test_index_start_since_and_targets_builds_incremental(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(
        sasvi_app,
        [
            "--json",
            "index",
            "start",
            "--since",
            "2026-09-01T00:00:00+00:00",
            "--entity",
            "person",
            "--relationship",
            "person_to_vehicle:person",
            "--transaction",
            "payment",
            "--no-associated",
            "--yes",
        ],
    )
    assert result.exit_code == 0, result.output
    (call,) = indexing.calls
    request = call[1]["request"]
    assert request.mode == "incremental"
    assert request.since == datetime(2026, 9, 1, tzinfo=UTC)
    assert request.entities == ("person",)
    assert [(target.name, target.from_entity) for target in request.relationships] == [
        ("person_to_vehicle", "person")
    ]
    assert request.transactions == ("payment",)
    assert request.index_associated_objects is False


def test_index_start_targets_only_builds_scoped(cli_runner, sasvi_app, monkeypatch, configured_env):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "start", "--entity", "person", "--yes"]
    )
    assert result.exit_code == 0, result.output
    assert indexing.calls[0][1]["mode"] == "scoped"


def test_index_start_rejects_naive_since(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install_no_client(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "start", "--since", "2026-09-01T00:00:00", "--yes"]
    )
    assert result.exit_code == 2, result.output
    assert "UTC offset" in result.output


def test_index_start_rejects_full_with_targets(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install_no_client(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "start", "--full", "--entity", "person", "--yes"]
    )
    assert result.exit_code == 2, result.output


def test_index_start_rejects_no_mode(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install_no_client(monkeypatch)
    result = cli_runner.invoke(sasvi_app, ["--json", "index", "start", "--yes"])
    assert result.exit_code == 2, result.output
    assert "Nothing to index" in result.output


def test_index_start_rejects_malformed_relationship(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    _install_no_client(monkeypatch)
    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "start", "--relationship", "no_colon", "--yes"]
    )
    assert result.exit_code == 2, result.output
    assert "NAME:FROM_ENTITY" in result.output


# --- ensure / make-searchable / refresh-config -------------------------------


def test_index_ensure_lists_indices(cli_runner, sasvi_app, monkeypatch, configured_env):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(sasvi_app, ["--json", "index", "ensure"])
    assert result.exit_code == 0, result.output
    assert indexing.calls == [("ensure_indices", {"searchable": True})]
    assert json.loads(result.stdout)["data"] == [
        {"type_name": "person", "name": "sand__person__1", "version": 1}
    ]


def test_index_ensure_unsearchable_requires_yes(cli_runner, sasvi_app, monkeypatch, configured_env):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(sasvi_app, ["--json", "index", "ensure", "--unsearchable"])
    assert result.exit_code == 2, result.output
    assert indexing.calls == []


def test_index_ensure_type_unsearchable_with_yes(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "ensure", "--type", "person", "--unsearchable", "--yes"]
    )
    assert result.exit_code == 0, result.output
    assert indexing.calls == [("ensure_index", {"type_name": "person", "searchable": False})]
    assert json.loads(result.stdout)["data"]["name"] == "sand__person__1"


def test_index_make_searchable_requires_yes_then_calls(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    refused = cli_runner.invoke(sasvi_app, ["--json", "index", "make-searchable"])
    assert refused.exit_code == 2, refused.output
    assert indexing.calls == []

    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "make-searchable", "--type", "person", "--yes"]
    )
    assert result.exit_code == 0, result.output
    assert indexing.calls == [("make_searchable", {"type_name": "person"})]
    assert json.loads(result.stdout)["data"]["operation"] == "makeIndexSearchable"


def test_index_refresh_config_status_only(cli_runner, sasvi_app, monkeypatch, configured_env):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "refresh-config", "--status-only", "--wait"]
    )
    assert result.exit_code == 0, result.output
    assert indexing.calls == [
        ("refresh_configuration", {"type_name": None, "status_only": True, "wait": True})
    ]
    assert json.loads(result.stdout)["data"]["refresh_required"] is True


def test_index_timeouts_are_forwarded_only_when_given(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "make-searchable", "--yes", "--timeout", "45"]
    )
    assert result.exit_code == 0, result.output
    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "refresh-config", "--yes", "--timeout", "90"]
    )
    assert result.exit_code == 0, result.output
    assert indexing.calls == [
        ("make_searchable", {"type_name": None, "timeout": 45.0}),
        (
            "refresh_configuration",
            {"type_name": None, "status_only": False, "wait": False, "timeout": 90.0},
        ),
    ]


# --- name / version -----------------------------------------------------------


def test_index_name_found_and_missing(cli_runner, sasvi_app, monkeypatch, configured_env):
    found = _StubIndexing(
        index_name_result=SearchIndex({"type": "person", "name": "sand__person__3", "version": 3})
    )
    _install_client(monkeypatch, _StubClient(found))
    result = cli_runner.invoke(sasvi_app, ["--json", "index", "name", "person"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"]["name"] == "sand__person__3"

    missing = _StubIndexing(index_name_result=None)
    _install_client(monkeypatch, _StubClient(missing))
    result = cli_runner.invoke(sasvi_app, ["--json", "index", "name", "ghost"])
    assert result.exit_code == 4, result.output


def test_index_version_json(cli_runner, sasvi_app, monkeypatch, configured_env):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(sasvi_app, ["--json", "index", "version"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"] == {
        "index_format_version": 7,
        "upgrade_required": False,
    }


# --- usage validation and confirmation ----------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        ["make-searchable", "--yes", "--timeout", "0"],
        ["make-searchable", "--yes", "--timeout", "-3"],
        ["refresh-config", "--yes", "--timeout", "0"],
        ["refresh-config", "--status-only", "--timeout", "-1"],
    ],
)
def test_index_non_positive_timeout_is_usage_error(
    cli_runner, sasvi_app, monkeypatch, configured_env, args
):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    result = cli_runner.invoke(sasvi_app, ["index", *args])
    assert result.exit_code == 2, result.output
    assert "--timeout must be a positive" in result.output
    assert indexing.calls == []


def test_index_refresh_config_requires_yes_unless_status_only(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    indexing = _StubIndexing()
    _install_client(monkeypatch, _StubClient(indexing))
    refused = cli_runner.invoke(sasvi_app, ["--json", "index", "refresh-config"])
    assert refused.exit_code == 2, refused.output
    assert indexing.calls == []

    result = cli_runner.invoke(
        sasvi_app, ["--json", "index", "refresh-config", "--type", "person", "-y"]
    )
    assert result.exit_code == 0, result.output
    assert indexing.calls == [
        ("refresh_configuration", {"type_name": "person", "status_only": False, "wait": False})
    ]

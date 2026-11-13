# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""CLI commands driven through the real SDK over ``httpx2.MockTransport``.

The per-group test modules replace ``build_client`` with duck-typed stubs, so
they cover option parsing and rendering but no SDK code. These tests use the
``cli_transport`` fixture instead: the command builds a real ``SVIClient``,
the SDK sends real HTTPX requests, and the mock transport answers them. Each
command group gets one happy path and one HTTP error.
"""

from __future__ import annotations

import io
import json
import zipfile
from typing import Any

import httpx2
import pytest

from tests.cli.conftest import CLI_TRANSPORT_TOKEN, CliTransport


def _transport_zip_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("manifest.properties", "#\n.system.version.number=11.1\n")
        archive.writestr("svi-datahub/documents/person.json", "{}")
    return buffer.getvalue()


def _route_refs(transport: CliTransport) -> None:
    transport.route(
        "GET",
        "/svi-datahub/admin/lists",
        json={"count": 1, "items": [{"id": 1, "name": "colors", "label": "Colors"}]},
    )


def _route_entity(transport: CliTransport) -> None:
    transport.route(
        "GET",
        "/svi-datahub/admin/storedObjects/all",
        json=[{"id": 1, "name": "person", "label": "Person"}],
    )


def _route_relationship(transport: CliTransport) -> None:
    transport.route(
        "GET",
        "/svi-datahub/admin/relationships",
        json=[
            {
                "id": 1,
                "name": "knows",
                "label": "Knows",
                "fromObjectName": "person",
                "toObjectName": "person",
            }
        ],
    )


def _route_doc(transport: CliTransport) -> None:
    transport.route(
        "GET",
        "/svi-datahub/documents/person/1",
        json={"objectTypeName": "person", "id": "1", "fieldValues": {"name": "Ada"}},
    )
    transport.route("GET", "/svi-datahub/locks/documents", json=[])


def _route_workflow(transport: CliTransport) -> None:
    transport.route(
        "GET",
        "/svi-datahub/workflows/",
        json={"count": 1, "items": [{"id": "w1", "name": "triage"}]},
    )


def _route_alert(transport: CliTransport) -> None:
    transport.route(
        "GET",
        "/svi-alert/alerts/a1",
        json={"alertId": "a1", "score": 10, "alertStatusId": "OPEN"},
    )
    transport.route(
        "GET",
        "/svi-datahub/documents/alerts/a1",
        json={"objectTypeName": "alerts", "id": "a1", "fieldValues": {}},
    )


def _route_index(transport: CliTransport) -> None:
    transport.route(
        "GET",
        "/svi-sand/admin/indices/version",
        json={"indexFormatVersion": 7, "upgradeRequired": False},
    )


def _route_search(transport: CliTransport) -> None:
    transport.route(
        "POST",
        "/svi-sand/searches",
        json={
            "visualizations": [
                {
                    "type": "summary",
                    "hitCount": 1,
                    "results": [{"id": "1", "type": "person", "label": "Ada"}],
                }
            ]
        },
    )


def _route_raw(transport: CliTransport) -> None:
    transport.route("GET", "/svi-datahub/ping", json={"ok": True})


def _route_whoami(transport: CliTransport) -> None:
    transport.route("GET", "/identities/users/@currentUser", json={"id": "ada", "name": "Ada"})


def _route_config(transport: CliTransport) -> None:
    transport.route(
        "POST",
        "/svi-transport/v1/solution/exportAll",
        handler=lambda _request: httpx2.Response(
            200,
            content=_transport_zip_bytes(),
            headers={"content-type": "application/zip"},
        ),
    )


# (id, argv, route installer, expected wire call, text the JSON output carries)
_GROUPS: list[tuple[str, list[str], Any, tuple[str, str], str]] = [
    ("refs", ["refs", "list"], _route_refs, ("GET", "/svi-datahub/admin/lists"), "colors"),
    (
        "entity",
        ["entity", "list"],
        _route_entity,
        ("GET", "/svi-datahub/admin/storedObjects/all"),
        "person",
    ),
    (
        "relationship",
        ["relationship", "between", "person", "person"],
        _route_relationship,
        ("GET", "/svi-datahub/admin/relationships"),
        "knows",
    ),
    (
        "doc",
        ["doc", "get", "person", "1"],
        _route_doc,
        ("GET", "/svi-datahub/documents/person/1"),
        "Ada",
    ),
    (
        "workflow",
        ["workflow", "definitions", "list"],
        _route_workflow,
        ("GET", "/svi-datahub/workflows/"),
        "triage",
    ),
    ("alert", ["alert", "get", "a1"], _route_alert, ("GET", "/svi-alert/alerts/a1"), "a1"),
    (
        "index",
        ["index", "version"],
        _route_index,
        ("GET", "/svi-sand/admin/indices/version"),
        "7",
    ),
    ("search", ["search", "person", "ada"], _route_search, ("POST", "/svi-sand/searches"), "Ada"),
    ("raw", ["raw", "get", "/svi-datahub/ping"], _route_raw, ("GET", "/svi-datahub/ping"), "ok"),
    ("whoami", ["whoami"], _route_whoami, ("GET", "/identities/users/@currentUser"), "ada"),
    (
        "config",
        ["config", "export", "full.zip"],
        _route_config,
        ("POST", "/svi-transport/v1/solution/exportAll"),
        "full.zip",
    ),
]

_IDS = [f"group-{group[0]}" for group in _GROUPS]


@pytest.mark.parametrize(("_name", "argv", "install", "call", "expected"), _GROUPS, ids=_IDS)
def test_command_reads_through_the_real_sdk(
    cli_runner: Any,
    sasvi_app: Any,
    cli_transport: CliTransport,
    _name: str,
    argv: list[str],
    install: Any,
    call: tuple[str, str],
    expected: str,
) -> None:
    install(cli_transport)

    result = cli_runner.invoke(sasvi_app, ["--json", *argv])

    assert result.exit_code == 0, result.output
    assert call in cli_transport.calls
    assert expected in json.dumps(json.loads(result.stdout)["data"])
    # The SDK authenticated every request with the fixture's static token.
    assert {request.headers["authorization"] for request in cli_transport.requests} == {
        f"Bearer {CLI_TRANSPORT_TOKEN}"
    }


@pytest.mark.parametrize(("_name", "argv", "install", "call", "expected"), _GROUPS, ids=_IDS)
def test_http_error_from_the_real_sdk_is_a_classified_failure(
    cli_runner: Any,
    sasvi_app: Any,
    cli_transport: CliTransport,
    _name: str,
    argv: list[str],
    install: Any,
    call: tuple[str, str],
    expected: str,
) -> None:
    # 400 is not retried, so the command fails on the first response.
    cli_transport.fail_all(400, "tenant refused")

    result = cli_runner.invoke(sasvi_app, ["--json", *argv])

    assert call in cli_transport.calls
    # A tenant 400 is an SDK error the boundary classifies. It is never
    # success and never the exit-70 "internal error" path.
    assert result.exit_code not in (0, 70), result.output
    assert result.stdout == ""
    assert json.loads(result.stderr)["error"]["message"]


def test_unrouted_request_fails_loudly(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    result = cli_runner.invoke(sasvi_app, ["--json", "refs", "list"])

    assert result.exit_code != 0
    assert "no mock route" in json.loads(result.stderr)["error"]["message"]


def test_write_command_sends_the_body_through_the_real_sdk(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    cli_transport.route("POST", "/svi-datahub/echo", status=201, json={"created": True})

    result = cli_runner.invoke(
        sasvi_app,
        [
            "--json",
            "raw",
            "request",
            "/svi-datahub/echo",
            "-X",
            "POST",
            "--data",
            '{"name": "Ada"}',
        ],
    )

    assert result.exit_code == 0, result.output
    assert cli_transport.json_bodies() == [{"name": "Ada"}]


def _route_entity_types(transport: CliTransport, *, sand_status: int) -> None:
    types = [
        {
            "id": index,
            "name": f"type{index}",
            "label": f"Type {index}",
            "dataStoreName": "ds",
            "fields": [{"name": "f1", "label": "F1", "type": "string", "required": True}],
        }
        for index in range(3)
    ]
    transport.route("GET", "/svi-datahub/admin/storedObjects/all", json=types)
    transport.route(
        "GET",
        "/svi-datahub/admin/storedObjects",
        handler=lambda request: httpx2.Response(
            200, json=next(t for t in types if t["name"] == request.url.params.get("name"))
        ),
    )

    def _sand(_request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(sand_status, json={"httpStatusCode": sand_status, "message": "no"})

    transport.route("GET", "/svi-sand/admin/config/types/type0", handler=_sand)
    transport.route("GET", "/svi-sand/admin/config/types/type1", handler=_sand)
    transport.route("GET", "/svi-sand/admin/config/types/type2", handler=_sand)


@pytest.mark.parametrize("mode", [[], ["--json"], ["--quiet"]], ids=["human", "json", "quiet"])
def test_entity_list_sends_one_request_in_every_mode(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, mode: list[str]
) -> None:
    """`--json entity list` sent 1 + 4N requests and failed on a SAND 403."""
    _route_entity_types(cli_transport, sand_status=403)

    result = cli_runner.invoke(sasvi_app, [*mode, "entity", "list"])

    assert result.exit_code == 0, result.output
    assert cli_transport.calls == [("GET", "/svi-datahub/admin/storedObjects/all")]
    if mode == ["--json"]:
        rows = json.loads(result.stdout)["data"]
        assert [row["name"] for row in rows] == ["type0", "type1", "type2"]
        assert rows[0]["fields"][0]["name"] == "f1"
        assert "child_entity_type_names" not in rows[0]


@pytest.mark.parametrize("mode", [[], ["--json"]], ids=["human", "json"])
def test_entity_show_keeps_the_record_when_the_search_lookup_fails(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, mode: list[str]
) -> None:
    """A SAND 403 discarded the record Data Hub had already answered (exit 5)."""
    _route_entity_types(cli_transport, sand_status=403)

    result = cli_runner.invoke(sasvi_app, [*mode, "entity", "show", "type1"])

    assert result.exit_code == 0, result.output
    assert "type1" in result.stdout
    sand_calls = [call for call in cli_transport.calls if "/svi-sand/" in call[1]]
    assert len(sand_calls) == 1
    if mode:
        payload = json.loads(result.stdout)["data"]
        assert payload["name"] == "type1"
        assert "403" in payload["search_metadata_error"]
        assert result.stderr == ""
    else:
        assert "search metadata unavailable" in result.stderr


def test_entity_show_fetches_the_search_configuration_once(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    """The three `*_items()` readers each fetched the search type again."""
    _route_entity_types(cli_transport, sand_status=404)

    result = cli_runner.invoke(sasvi_app, ["--json", "entity", "show", "type1"])

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["location_items"] == [] and payload["time_items"] == []
    assert "search_metadata_error" not in payload
    sand_calls = [call for call in cli_transport.calls if "/svi-sand/" in call[1]]
    assert len(sand_calls) == 1

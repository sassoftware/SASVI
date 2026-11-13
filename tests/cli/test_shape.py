# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Offline tests for the `sasvi shape` command group.

`upload` runs through the real SDK over `httpx2.MockTransport`, so the request
bodies below are what `client.admin.shapes.create` puts on the wire.
"""

from __future__ import annotations

import builtins
import io
import json
import os
from pathlib import Path
from typing import Any

import httpx2
import pytest

from .conftest import CliTransport, error_body

_SQUARE = {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]}
_POINT = {"type": "Point", "coordinates": [8.5, 47.3]}


def _feature(name: str | None, geometry: Any = _SQUARE, key: str = "name") -> dict[str, Any]:
    properties = {} if name is None else {key: name}
    return {"type": "Feature", "geometry": geometry, "properties": properties}


def _write(tmp_path: Path, document: Any, name: str = "areas.geojson") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def _echo_created(request: httpx2.Request) -> httpx2.Response:
    body = json.loads(request.content)
    return httpx2.Response(201, json={**body, "id": f"id-{body['name']}"})


def _invoke(cli_runner: Any, sasvi_app: Any, *args: str) -> Any:
    return cli_runner.invoke(sasvi_app, list(args))


def test_upload_creates_one_shape_per_feature(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    cli_transport.route("POST", "/admin/config/shapes", handler=_echo_created)
    path = _write(
        tmp_path,
        {"type": "FeatureCollection", "features": [_feature("North"), _feature("South", _POINT)]},
    )

    result = _invoke(
        cli_runner,
        sasvi_app,
        "--json",
        "shape",
        "upload",
        str(path),
        "--group",
        "Districts",
        "--yes",
    )

    assert result.exit_code == 0, result.output
    assert cli_transport.calls == [("POST", "/svi-sand/admin/config/shapes")] * 2
    north, south = cli_transport.json_bodies()
    assert (north["name"], north["group"], north["shape"]) == ("North", "Districts", _SQUARE)
    assert (south["name"], south["group"], south["shape"]) == ("South", "Districts", _POINT)
    payload = json.loads(result.stdout)["data"]
    assert payload["status"] == "ok"
    assert payload["created"] == [
        {"id": "id-North", "name": "North"},
        {"id": "id-South", "name": "South"},
    ]
    assert payload["failed"] == []


def test_a_bare_geometry_is_named_after_the_file(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    cli_transport.route("POST", "/admin/config/shapes", handler=_echo_created)
    path = _write(tmp_path, _SQUARE, name="harbour.geojson")

    result = _invoke(cli_runner, sasvi_app, "shape", "upload", str(path), "--yes")

    assert result.exit_code == 0, result.output
    (body,) = cli_transport.json_bodies()
    assert (body["name"], body["shape"]) == ("harbour", _SQUARE)
    assert "Created 1 stored shape(s)" in result.output


def test_name_and_solution_reach_the_request(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    cli_transport.route("POST", "/admin/config/shapes", handler=_echo_created)
    path = _write(tmp_path, _feature("ignored"))

    result = _invoke(
        cli_runner,
        sasvi_app,
        "shape",
        "upload",
        str(path),
        "--name",
        "Harbour",
        "--solution",
        "fraud",
        "--yes",
    )

    assert result.exit_code == 0, result.output
    (body,) = cli_transport.json_bodies()
    assert (body["name"], body["solution"]) == ("Harbour", "fraud")


def test_name_property_picks_the_naming_property(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    cli_transport.route("POST", "/admin/config/shapes", handler=_echo_created)
    path = _write(
        tmp_path,
        {
            "type": "FeatureCollection",
            "features": [_feature("8001", key="plz"), _feature("8002", key="plz")],
        },
    )

    result = _invoke(
        cli_runner, sasvi_app, "shape", "upload", str(path), "--name-property", "plz", "--yes"
    )

    assert result.exit_code == 0, result.output
    assert [body["name"] for body in cli_transport.json_bodies()] == ["8001", "8002"]


def test_dry_run_prints_the_plan_and_sends_nothing(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    path = _write(tmp_path, {"type": "FeatureCollection", "features": [_feature("North")]})

    result = _invoke(cli_runner, sasvi_app, "--json", "shape", "upload", str(path), "--dry-run")

    assert result.exit_code == 0, result.output
    assert cli_transport.requests == []
    payload = json.loads(result.stdout)["data"]
    assert payload["status"] == "dry-run"
    assert payload["plan"]["shapes"] == [{"name": "North", "geometry_type": "Polygon"}]


def test_upload_without_yes_is_refused_when_it_cannot_prompt(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    path = _write(tmp_path, _SQUARE)

    result = _invoke(cli_runner, sasvi_app, "--json", "shape", "upload", str(path))

    assert result.exit_code == 2
    assert cli_transport.requests == []
    assert "--yes" in result.output


def test_every_problem_in_the_file_is_reported_before_any_request(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    path = _write(
        tmp_path,
        {
            "type": "FeatureCollection",
            "features": [
                _feature("North"),
                _feature(None),
                _feature("Empty", None),
                _feature("North"),
                _feature("Odd", {"type": "Circle", "coordinates": [0, 0]}),
            ],
        },
    )

    result = _invoke(cli_runner, sasvi_app, "--json", "shape", "upload", str(path), "--yes")

    assert result.exit_code == 2
    assert cli_transport.requests == []
    message = json.loads(result.stderr)["error"]["message"]
    assert "feature 1 has no 'name' property" in message
    assert "feature 2 has no geometry" in message
    assert "feature 3 repeats the name 'North'" in message
    assert "feature 4 has the geometry type 'Circle'" in message


@pytest.mark.parametrize(
    ("document", "expected"),
    [
        ([1, 2], "is not a GeoJSON object"),
        ({"type": "Topology"}, "has the GeoJSON type 'Topology'"),
        ({"type": "FeatureCollection", "features": []}, "no features"),
    ],
    ids=["array", "unknown-type", "empty-collection"],
)
def test_a_file_that_is_not_geojson_is_a_usage_error(
    cli_runner: Any,
    sasvi_app: Any,
    cli_transport: CliTransport,
    tmp_path: Path,
    document: Any,
    expected: str,
) -> None:
    path = _write(tmp_path, document)

    result = _invoke(cli_runner, sasvi_app, "--json", "shape", "upload", str(path), "--yes")

    assert result.exit_code == 2
    assert expected in json.loads(result.stderr)["error"]["message"]
    assert cli_transport.requests == []


def test_a_missing_or_unparseable_file_is_a_usage_error(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    missing = _invoke(cli_runner, sasvi_app, "shape", "upload", str(tmp_path / "nope.geojson"))
    broken_path = tmp_path / "broken.geojson"
    broken_path.write_text("{not json", encoding="utf-8")
    broken = _invoke(cli_runner, sasvi_app, "shape", "upload", str(broken_path), "--yes")

    assert missing.exit_code == 2
    assert "does not exist" in missing.output
    assert broken.exit_code == 2
    assert "as JSON" in broken.output
    assert cli_transport.requests == []


def _record_reads_of(monkeypatch: pytest.MonkeyPatch, target: Path) -> list[str]:
    """Record every attempt to read ``target``; the real read still happens.

    Covers each route the command could take to the bytes: ``open`` (builtin
    and ``io``), ``Path.open``, ``Path.read_text`` and ``Path.read_bytes``.
    """
    resolved = os.path.realpath(target)
    reads: list[str] = []

    def _is_target(candidate: object) -> bool:
        if not isinstance(candidate, (str, bytes, os.PathLike)):
            return False
        return os.path.realpath(os.fsdecode(candidate)) == resolved

    def _wrap(owner: Any, name: str, label: str) -> None:
        original = getattr(owner, name)

        def _observed(*args: Any, **kwargs: Any) -> Any:
            if args and _is_target(args[0]):
                reads.append(label)
            return original(*args, **kwargs)

        monkeypatch.setattr(owner, name, _observed)

    _wrap(builtins, "open", "open")
    _wrap(io, "open", "io.open")
    for name in ("open", "read_text", "read_bytes"):
        _wrap(Path, name, f"Path.{name}")
    return reads


def test_a_file_above_the_size_limit_is_refused_unread(
    cli_runner: Any,
    sasvi_app: Any,
    cli_transport: CliTransport,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The size check runs on ``stat`` before any byte is read.

    Asserting only the error message passed against a command that read and
    parsed the whole file first and checked its length afterwards; the read
    observer makes that ordering fail the test.
    """
    from sasvi.cli.commands import shape

    monkeypatch.setattr(shape, "_MAX_GEOJSON_BYTES", 10)
    path = _write(tmp_path, _SQUARE)
    reads = _record_reads_of(monkeypatch, path)

    result = _invoke(cli_runner, sasvi_app, "--json", "shape", "upload", str(path), "--yes")

    assert result.exit_code == 2
    assert "above the 10-byte limit" in json.loads(result.stderr)["error"]["message"]
    assert reads == [], f"the oversized file was read before it was refused: {reads}"
    assert cli_transport.requests == []


def test_the_read_observer_sees_a_file_within_the_limit_being_read(
    cli_runner: Any,
    sasvi_app: Any,
    cli_transport: CliTransport,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The observer above is live, so its empty list means something."""
    path = _write(tmp_path, _SQUARE)
    reads = _record_reads_of(monkeypatch, path)

    _invoke(cli_runner, sasvi_app, "--json", "shape", "upload", str(path), "--dry-run")

    assert reads, "the read observer did not see the command read the GeoJSON file"


def test_name_is_refused_for_a_file_with_several_features(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    path = _write(
        tmp_path, {"type": "FeatureCollection", "features": [_feature("A"), _feature("B")]}
    )

    result = _invoke(cli_runner, sasvi_app, "shape", "upload", str(path), "--name", "X", "--yes")

    assert result.exit_code == 2
    assert "--name names one shape" in result.output
    assert cli_transport.requests == []


def test_a_rejected_shape_does_not_hide_the_ones_that_were_stored(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    """The run reports every shape that failed, keeps going, and exits non-zero."""

    def _respond(request: httpx2.Request) -> httpx2.Response:
        if json.loads(request.content)["name"] == "Bad":
            return httpx2.Response(400, json=error_body(400, "invalid geometry"))
        return _echo_created(request)

    cli_transport.route("POST", "/admin/config/shapes", handler=_respond)
    path = _write(
        tmp_path,
        {
            "type": "FeatureCollection",
            "features": [_feature("North"), _feature("Bad"), _feature("South")],
        },
    )

    result = _invoke(cli_runner, sasvi_app, "--json", "shape", "upload", str(path), "--yes")

    assert result.exit_code == 1
    assert len(cli_transport.requests) == 3
    payload = json.loads(result.stdout)["data"]
    assert payload["status"] == "failed"
    assert [entry["name"] for entry in payload["created"]] == ["North", "South"]
    (failure,) = payload["failed"]
    assert failure["name"] == "Bad"
    assert "invalid geometry" in failure["error"]
    assert (
        "1 of 3 shape(s) were not created: 'Bad'" in json.loads(result.stderr)["error"]["message"]
    )


def test_list_renders_the_stored_shapes(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    cli_transport.route(
        "GET",
        "/admin/config/shapes",
        json={
            "count": 1,
            "items": [
                {
                    "id": "sh-1",
                    "name": "North",
                    "group": "Districts",
                    "solution": "default",
                    "shape": _SQUARE,
                }
            ],
        },
    )

    result = _invoke(cli_runner, sasvi_app, "--json", "shape", "list", "--group", "Dist")

    assert result.exit_code == 0, result.output
    (row,) = json.loads(result.stdout)["data"]
    assert row == {
        "id": "sh-1",
        "name": "North",
        "group": "Districts",
        "solution": "default",
        "geometry_type": "Polygon",
    }
    (request,) = cli_transport.requests
    assert request.url.params["filter"] == "contains(group,Dist)"


def test_a_file_nested_deeper_than_the_stack_is_a_usage_error(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport, tmp_path: Path
) -> None:
    """``json.loads`` raises RecursionError on this file, which exited 70."""
    deep = tmp_path / "deep.geojson"
    deep.write_text("[" * 200_000, encoding="utf-8")

    result = _invoke(cli_runner, sasvi_app, "shape", "upload", str(deep), "--dry-run")

    assert result.exit_code == 2, result.output
    assert "as JSON" in result.output
    assert cli_transport.requests == []

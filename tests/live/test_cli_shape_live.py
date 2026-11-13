# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live ``sasvi shape upload``: the tier-3 (``live_config``) twin of ``test_cli_live``.

Split out of ``test_cli_live`` because that module is ``live_read`` + ``smoke``
for every test, and an upload writes stored shapes to the tenant. The test
creates two ``sdt_``-prefixed shapes and deletes them in its cleanup.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

import pytest

from .test_cli_live import (  # noqa: F401 - fixtures are resolved by name
    _cli_env_propagation,
    _invoke_json,
    cli_runner,
    sasvi_app,
)

pytestmark = [pytest.mark.live, pytest.mark.live_config]

_SQUARE = {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]}
_POINT = {"type": "Point", "coordinates": [8.5, 47.3]}


def test_live_cli_shape_upload_creates_listable_shapes(
    cli_runner,  # noqa: F811 - pytest fixture imported above
    sasvi_app,  # noqa: F811
    live_client: Any,
    tmp_path: Path,
) -> None:
    """``sasvi shape upload`` stores one shape per feature, and ``shape list`` finds them."""
    token = f"sdt_shape_{uuid.uuid4().hex[:10]}"
    names = [f"{token}_area", f"{token}_point"]
    path = tmp_path / "areas.geojson"
    path.write_text(
        json.dumps({
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "geometry": _SQUARE, "properties": {"name": names[0]}},
                {"type": "Feature", "geometry": _POINT, "properties": {"name": names[1]}},
            ],
        }),
        encoding="utf-8",
    )
    shapes = live_client.admin.shapes
    created_ids: list[str] = []

    try:
        exit_code, plan = _invoke_json(
            cli_runner, sasvi_app, "shape", "upload", str(path), "--dry-run"
        )
        assert exit_code == 0, plan
        assert [entry["name"] for entry in plan["plan"]["shapes"]] == names
        assert shapes.list(name_contains=token) == []

        # Without --yes a non-interactive run sends nothing.
        exit_code, _ = _invoke_json(cli_runner, sasvi_app, "shape", "upload", str(path))
        assert exit_code == 2
        assert shapes.list(name_contains=token) == []

        exit_code, result = _invoke_json(
            cli_runner, sasvi_app, "shape", "upload", str(path), "--group", token, "--yes"
        )
        assert exit_code == 0, result
        created_ids.extend(entry["id"] for entry in result["created"])
        assert result["status"] == "ok"
        assert result["failed"] == []
        assert [entry["name"] for entry in result["created"]] == names
        assert all(entry["id"] for entry in result["created"])

        stored = shapes.get(shape_id=result["created"][0]["id"])
        assert stored is not None
        assert (stored.name, stored.group) == (names[0], token)
        assert stored.geometry is not None
        assert stored.geometry["type"] == "Polygon"

        exit_code, listed = _invoke_json(
            cli_runner, sasvi_app, "shape", "list", "--name-contains", token
        )
        assert exit_code == 0, listed
        assert sorted(row["name"] for row in listed) == sorted(names)
        assert {row["geometry_type"] for row in listed} == {"Polygon", "Point"}
        assert {row["group"] for row in listed} == {token}
        # The filter is case-sensitive and takes spaces and punctuation as given.
        assert shapes.list(name_contains=token.upper()) == []
        assert [shape.name for shape in shapes.list(group=token, name_contains="_point")] == [
            names[1]
        ]
    finally:
        # Delete by id first: the cleanup must not depend on the filter under test.
        leftovers = {shape.id for shape in shapes.list() if (shape.name or "").startswith(token)}
        for shape_id in {*created_ids, *leftovers}:
            shapes.delete(shape_id=shape_id)

    assert shapes.list(name_contains=token) == []

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi shape` commands for the stored GeoJSON shape library.

Wraps :class:`sasvi.admin.ShapesService` (``client.admin.shapes``):

- ``list`` shows the stored shapes a geo search can filter by.
- ``upload`` reads a GeoJSON file and stores each area in it as one shape.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer

from sasvi.errors import SVIError

from .. import client as client_mod
from ..context import CLIContext, cli_context
from ..errors import CLIAbort, install_error_boundary, usage_error
from ..output import Column, confirm_or_abort, render_dict, render_records, success

app = typer.Typer(no_args_is_help=True, help="List and upload stored GeoJSON shapes.")

_GEOMETRY_TYPES = frozenset({
    "Point",
    "MultiPoint",
    "LineString",
    "MultiLineString",
    "Polygon",
    "MultiPolygon",
    "GeometryCollection",
})

# The file is parsed whole, so a path that points at something huge is
# refused by size before it is read into memory.
_MAX_GEOJSON_BYTES = 64 * 1024 * 1024


@app.command("list")
def list_cmd(
    ctx: typer.Context,
    group: str | None = typer.Option(
        None, "--group", help="Only shapes whose group contains this."
    ),
    name_contains: str | None = typer.Option(
        None, "--name-contains", help="Only shapes whose name contains this."
    ),
    limit: int = typer.Option(100, "--limit", help="Maximum number of shapes to return.", min=1),
) -> None:
    """List stored shapes."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_list_impl, lambda: cli_ctx)(
        cli_ctx, group=group, name_contains=name_contains, limit=limit
    )


@app.command("upload")
def upload_cmd(
    ctx: typer.Context,
    path: Path = typer.Argument(
        ..., help="GeoJSON file: a geometry, a Feature, or a FeatureCollection."
    ),
    name: str | None = typer.Option(
        None,
        "--name",
        help="Shape name. Only for a file that holds one area; defaults to the file name.",
    ),
    name_property: str = typer.Option(
        "name",
        "--name-property",
        help="Feature property that holds each shape's name.",
    ),
    group: str | None = typer.Option(None, "--group", help="Group label stored on every shape."),
    solution: str | None = typer.Option(
        None, "--solution", help="Solution scope; the server defaults to 'default'."
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Read the file and print the shapes it would create without calling the API.",
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Skip the confirmation prompt (required for non-interactive runs).",
    ),
) -> None:
    """Upload the areas of a GeoJSON file as stored shapes."""
    cli_ctx = cli_context(ctx)
    install_error_boundary(_upload_impl, lambda: cli_ctx)(
        cli_ctx,
        path=path,
        name=name,
        name_property=name_property,
        group=group,
        solution=solution,
        dry_run=dry_run,
        yes=yes,
    )


# --- implementations ---------------------------------------------------------


def _list_impl(
    ctx: CLIContext, *, group: str | None, name_contains: str | None, limit: int
) -> None:
    columns = (
        Column("ID", "id"),
        Column("NAME", "name"),
        Column("GROUP", "group"),
        Column("SOLUTION", "solution"),
        Column("GEOMETRY", "geometry_type"),
    )
    with client_mod.build_client(ctx=ctx) as client:
        shapes = client.admin.shapes.list(group=group, name_contains=name_contains, max_items=limit)
    # The coordinates stay out of the listing: one district outline can run to megabytes.
    rows = [
        {
            "id": shape.id,
            "name": shape.name,
            "group": shape.group,
            "solution": shape.solution,
            "geometry_type": (shape.geometry or {}).get("type"),
        }
        for shape in shapes
    ]
    render_records(rows, columns, ctx, empty_message="(no shapes)")


def _load_geojson(path: Path) -> dict[str, Any]:
    """Read and parse the GeoJSON file, or abort with a usage error."""
    if not path.is_file():
        raise usage_error(f"GeoJSON file does not exist: {path}")
    size = path.stat().st_size
    if size > _MAX_GEOJSON_BYTES:
        raise usage_error(
            f"{path} is {size} bytes, above the {_MAX_GEOJSON_BYTES}-byte limit.",
            hint="Split the file, or create the shapes with `client.admin.shapes.create`.",
        )
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        # A GeoJSON nested deeper than the interpreter's stack raised
        # RecursionError out of json.loads and exited 70 as an internal error.
        raise usage_error(f"Cannot read {path} as JSON: {exc}") from exc
    if not isinstance(document, dict):
        raise usage_error(f"{path} is not a GeoJSON object.")
    return document


def _geometry_problem(geometry: Any) -> str | None:
    """Say why ``geometry`` is not a GeoJSON geometry, or return ``None``."""
    if not isinstance(geometry, dict):
        return "has no geometry"
    kind = geometry.get("type")
    if kind not in _GEOMETRY_TYPES:
        return f"has the geometry type {kind!r}, which is not a GeoJSON geometry"
    member = "geometries" if kind == "GeometryCollection" else "coordinates"
    if not isinstance(geometry.get(member), list):
        return f"has a {kind} geometry without {member}"
    return None


def _plan_shapes(
    document: dict[str, Any], *, path: Path, name: str | None, name_property: str
) -> list[tuple[str, dict[str, Any]]]:
    """Turn a GeoJSON document into the ``(name, geometry)`` pairs to create.

    Every problem in the file is collected and reported at once, so a file with
    three bad features is fixed in one pass.
    """
    kind = document.get("type")
    if kind == "FeatureCollection":
        features = document.get("features")
        if not isinstance(features, list) or not features:
            raise usage_error(f"{path} is a FeatureCollection with no features.")
    elif kind == "Feature":
        features = [document]
    elif kind in _GEOMETRY_TYPES:
        features = [{"type": "Feature", "geometry": document, "properties": {}}]
    else:
        raise usage_error(
            f"{path} has the GeoJSON type {kind!r}.",
            hint="Expected a geometry, a Feature, or a FeatureCollection.",
        )
    if name is not None and len(features) > 1:
        raise usage_error(
            f"--name names one shape, and {path} holds {len(features)} features.",
            hint="Drop --name and pick the naming property with --name-property.",
        )

    planned: list[tuple[str, dict[str, Any]]] = []
    problems: list[str] = []
    seen: set[str] = set()
    for index, feature in enumerate(features):
        label = f"feature {index}"
        if not isinstance(feature, dict):
            problems.append(f"{label} is not an object")
            continue
        geometry = feature.get("geometry")
        problem = _geometry_problem(geometry)
        if problem is not None or not isinstance(geometry, dict):
            problems.append(f"{label} {problem}")
            continue
        properties = feature.get("properties")
        own_name = properties.get(name_property) if isinstance(properties, dict) else None
        if name is not None:
            shape_name = name
        elif isinstance(own_name, str) and own_name.strip():
            shape_name = own_name.strip()
        elif len(features) == 1:
            shape_name = path.stem
        else:
            problems.append(f"{label} has no {name_property!r} property to name the shape")
            continue
        if shape_name in seen:
            problems.append(f"{label} repeats the name {shape_name!r}")
            continue
        seen.add(shape_name)
        planned.append((shape_name, geometry))
    if problems:
        raise usage_error(
            f"{path} cannot be uploaded: " + "; ".join(problems) + ".",
            hint="Nothing was sent. Fix the file, or pick another --name-property.",
        )
    return planned


def _upload_impl(
    ctx: CLIContext,
    *,
    path: Path,
    name: str | None,
    name_property: str,
    group: str | None,
    solution: str | None,
    dry_run: bool,
    yes: bool,
) -> None:
    planned = _plan_shapes(_load_geojson(path), path=path, name=name, name_property=name_property)
    plan = {
        "path": str(path),
        "group": group,
        "solution": solution,
        "shapes": [
            {"name": shape_name, "geometry_type": geometry["type"]}
            for shape_name, geometry in planned
        ],
    }
    if dry_run:
        render_dict({"status": "dry-run", "plan": plan}, ctx, title="shape upload")
        return

    confirm_or_abort(
        ctx,
        summary=f"Create {len(planned)} stored shape(s) from {path}?",
        yes=yes,
        refusal="Uploading shapes mutates the tenant.",
    )

    created: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    with client_mod.build_client(ctx=ctx) as client:
        for shape_name, geometry in planned:
            try:
                shape = client.admin.shapes.create(
                    name=shape_name, geometry=geometry, group=group, solution=solution
                )
            except SVIError as exc:
                # One rejected area must not hide the ones that were stored:
                # the summary below lists both, and the run exits non-zero.
                failed.append({"name": shape_name, "error": str(exc)})
                continue
            created.append({"id": shape.id, "name": shape.name or shape_name})

    result = {"status": "failed" if failed else "ok", "created": created, "failed": failed}
    if ctx.is_json:
        render_dict(result, ctx)
    if failed:
        names = ", ".join(repr(entry["name"]) for entry in failed)
        raise CLIAbort(
            f"{len(failed)} of {len(planned)} shape(s) were not created: {names}.",
            exit_code=1,
            hint="; ".join(f"{entry['name']}: {entry['error']}" for entry in failed),
        )
    success(f"Created {len(created)} stored shape(s) from {path}.", ctx)

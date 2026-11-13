# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient
from sasvi._generated.sand.models.error_2 import Error2
from sasvi._generated.sand.models.geo_json_shape import GeoJsonShape
from sasvi._generated.sand.models.geo_json_shape_shape import GeoJsonShapeShape
from sasvi._service_utils import _DEFAULT_PAGE_CAP
from sasvi.admin import Shape
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError, IncompleteListingError
from sasvi.search._expressions import GeoShapeFilterExpr
from tests import shared_loop


def _client() -> SVIClient:
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(lambda r: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda r: httpx2.Response(500))},
    )


def _make_payload(
    *,
    shape_id: str = "shape-1",
    name: str = "Colorado",
    group: str | None = "states",
    geometry: dict[str, Any] | None = None,
) -> GeoJsonShape:
    geometry_obj = GeoJsonShapeShape()
    geometry_obj.additional_properties = dict(
        geometry or {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}
    )
    payload = GeoJsonShape(id=shape_id, name=name, shape=geometry_obj)
    if group is not None:
        payload.group = group
    return payload


def test_shape_exposes_curated_fields_and_as_filter_round_trips_id() -> None:
    payload = _make_payload(shape_id="abc", name="AOI", group="zones")
    shape = Shape(payload)

    assert shape.id == "abc"
    assert shape.name == "AOI"
    assert shape.group == "zones"
    assert shape.geometry == payload.shape.to_dict()
    assert shape.version is None

    filter_expr = shape.as_filter("intersects")
    assert isinstance(filter_expr, GeoShapeFilterExpr)
    assert filter_expr.id == "abc"
    assert filter_expr.relation == "intersects"
    assert filter_expr.to_payload() == {"type": "shape", "relation": "intersects", "id": "abc"}


def test_shape_as_filter_rejects_unsaved_record() -> None:
    payload = _make_payload(shape_id="", name="x", group=None)
    payload.id = ""  # type: ignore[assignment]
    shape = Shape(payload)
    object.__setattr__(shape, "_raw", SimpleNamespace(id=None, name="x", group=None, shape=None))
    with pytest.raises(AdminOperationError, match="no id"):
        shape.as_filter()


def test_shapes_service_lists_with_pagination_and_filter_composition() -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    pages: list[dict[str, Any]] = [
        {"items": [_make_payload(shape_id=f"s-{i}", name=f"AOI-{i}") for i in range(50)]},
        {"items": [_make_payload(shape_id="s-50", name="AOI-50")]},
        {"items": []},
    ]
    captured: list[dict[str, Any]] = []

    def _get_shapes(**kwargs: Any) -> Any:
        captured.append(kwargs)
        return pages.pop(0)

    sand_api.get_shapes = _get_shapes

    results = client.admin.shapes.list(group="states", name_contains="Colo")
    assert len(results) == 51
    assert all(isinstance(item, Shape) for item in results)
    # SAND matches the text after the comma literally, so a quoted value never matched.
    assert captured[0]["filter_"] == "and(contains(group,states),contains(name,Colo))"
    assert captured[0]["start"] == 0
    assert captured[1]["start"] == 50


def test_shapes_list_raises_at_the_page_cap() -> None:
    # This loop has a page cap, and reaching it raises rather than truncating.
    # A server that always returns a full page must not spin forever,
    # and the caller must not be handed the first 5,000 rows of an unknown
    # number as if that were the whole library.
    client = _client()
    sand_api = cast(Any, client.api.sand)
    calls = {"n": 0}

    def _get_shapes(**kwargs: Any) -> Any:
        base = calls["n"]
        calls["n"] += 1
        # One distinct id per full page, so only the page cap (not the
        # repeated-page detector, and not a short page) can end the walk.
        return {"items": [_make_payload(shape_id=f"s-{base}")]}

    sand_api.get_shapes = _get_shapes

    with pytest.raises(IncompleteListingError) as excinfo:
        client.admin.shapes.list(page_size=1)

    assert excinfo.value.reason == "page_cap"
    assert "Shape" in (excinfo.value.label or "")
    # The bound is now the shared paginator's, not this module's old
    # local 100. That is the point of the migration; the number itself lives in
    # _service_utils._DEFAULT_PAGE_CAP.
    assert calls["n"] == _DEFAULT_PAGE_CAP
    # `partial` is documented as empty when the caller consumed an iterator;
    # `next_start` is the resume handle that matters.
    assert excinfo.value.next_start == _DEFAULT_PAGE_CAP
    assert excinfo.value.pages_fetched == _DEFAULT_PAGE_CAP + 1


def test_shapes_list_raises_when_the_server_re_serves_a_page() -> None:
    # A server that ignores `start` and re-serves the identical full page
    # used to end the listing with a WARNING and a plausible-looking list. Two
    # copies of page one is not a shape library, and a log line is not something
    # a caller can branch on.
    client = _client()
    sand_api = cast(Any, client.api.sand)
    calls = {"n": 0}

    def _get_shapes(**kwargs: Any) -> Any:
        calls["n"] += 1
        return {"items": [_make_payload(shape_id=f"s-{i}") for i in range(50)]}

    sand_api.get_shapes = _get_shapes

    with pytest.raises(IncompleteListingError) as excinfo:
        client.admin.shapes.list()

    assert excinfo.value.reason == "repeated_page"
    assert calls["n"] == 2  # first page, then one repeat detected
    assert excinfo.value.next_start == 50


def test_shapes_service_get_captures_etag_for_subsequent_update() -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    fetched = _make_payload(shape_id="shape-1")
    detailed_response = SimpleNamespace(
        parsed=fetched,
        headers={"ETag": "7"},
    )
    sand_api.get_shape_detailed = lambda **kwargs: detailed_response

    captured: dict[str, Any] = {}

    def _update_shape(**kwargs: Any) -> Any:
        captured.update(kwargs)
        return SimpleNamespace(
            parsed=_make_payload(shape_id="shape-1", name="Updated"), headers={"ETag": "8"}
        )

    sand_api.update_shape_detailed = _update_shape

    shape = client.admin.shapes.get(shape_id="shape-1")
    assert shape is not None
    assert shape.version == 7

    updated = client.admin.shapes.update(shape)
    assert updated.name == "Updated"
    assert captured["shape_id"] == "shape-1"
    assert captured["if_match"] == "7"
    assert updated.version == 8


def test_shapes_service_update_surfaces_precondition_failure_as_concurrent_modification() -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    fetched = _make_payload(shape_id="shape-1")
    detailed_response = SimpleNamespace(parsed=fetched, headers={"ETag": "3"})
    sand_api.get_shape_detailed = lambda **kwargs: detailed_response
    sand_api.update_shape_detailed = lambda **kwargs: SimpleNamespace(
        parsed=Error2(http_status_code=412, message="precondition failed"),
        headers={},
    )

    shape = client.admin.shapes.get(shape_id="shape-1")
    assert shape is not None
    with pytest.raises(AdminOperationError, match="Concurrent modification"):
        client.admin.shapes.update(shape)


def test_shapes_service_create_builds_geojson_body_and_returns_bound_record() -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    captured: dict[str, Any] = {}

    def _create_shape(**kwargs: Any) -> Any:
        captured.update(kwargs)
        body = kwargs["body"]
        # echo the input back with an assigned id, like the server
        return SimpleNamespace(
            parsed=_make_payload(
                shape_id="generated-1",
                name=body.name,
                group=body.group if body.group.__class__.__name__ != "Unset" else None,
            ),
            headers={},
        )

    sand_api.create_shape_detailed = _create_shape

    shape = client.admin.shapes.create(
        name="Test", geometry={"type": "Point", "coordinates": [0, 0]}, group="qa"
    )
    assert shape.id == "generated-1"
    body = captured["body"]
    assert body.name == "Test"
    assert body.group == "qa"
    assert body.shape.additional_properties == {"type": "Point", "coordinates": [0, 0]}


def test_shapes_service_get_returns_none_when_missing() -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    sand_api.get_shape_detailed = lambda **kwargs: SimpleNamespace(
        parsed=Error2(http_status_code=404, message="not found"),
        headers={},
    )
    assert client.admin.shapes.get(shape_id="nope") is None


def test_shapes_service_delete_and_delete_all_call_into_generated_api() -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    calls: list[tuple[str, dict[str, Any]]] = []

    def _delete_shape(**kwargs: Any) -> Any:
        calls.append(("delete_shape", kwargs))
        return None

    def _delete_shapes() -> Any:
        calls.append(("delete_shapes", {}))
        return None

    sand_api.delete_shape = _delete_shape
    sand_api.delete_shapes = _delete_shapes

    client.admin.shapes.delete(shape_id="shape-1")
    client.admin.shapes.delete_all()
    assert calls == [("delete_shape", {"shape_id": "shape-1"}), ("delete_shapes", {})]


# `update` reached the generated binding with no `If-Match`, with a
# mapping where the binding expected a model, and dropped the ETag the server
# sent back. These run the wire through MockTransport.

_WIRE_SHAPE = {"id": "s1", "name": "AOI", "shape": {"type": "Point", "coordinates": [0, 0]}}


def _wire_client(
    handler: Callable[[httpx2.Request], httpx2.Response],
) -> SVIClient:
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )


MODES = ["sync", "async"]

# live-waiver: ShapesService.list_async, ShapesService.get_async,
# ShapesService.create_async, ShapesService.update_async, ShapesService.delete_async,
# ShapesService.delete_all_async -- the twins run the same requests as the sync
# methods tests/live exercises through the shape CLI; parity is pinned below over
# one MockTransport per mode and by tools.check_twins.


def _run(client: SVIClient, mode: str, method: str, *args: Any, **kwargs: Any) -> Any:
    target = client.admin.shapes
    if mode == "sync":
        return getattr(target, method)(*args, **kwargs)
    return shared_loop.run(getattr(target, f"{method}_async")(*args, **kwargs))


@pytest.mark.parametrize("mode", MODES)
def test_shape_update_refuses_when_the_server_sends_no_etag(mode: str) -> None:
    """A re-read without an ETag is a typed refusal, not a bare TypeError."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=_WIRE_SHAPE)

    client = _wire_client(handler)
    shape = _run(client, mode, "get", shape_id="s1")
    assert shape is not None and shape.version is None

    with pytest.raises(AdminOperationError, match="no ETag") as caught:
        _run(client, mode, "update", shape)

    assert caught.value.remediation
    assert [request.method for request in seen] == ["GET", "GET"]


@pytest.mark.parametrize("mode", MODES)
def test_shape_update_accepts_a_mapping_backed_shape(mode: str) -> None:
    """`Shape(mapping)` is documented; the PUT must carry it as the model."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=_WIRE_SHAPE, headers={"ETag": "3"})

    client = _wire_client(handler)
    updated = _run(client, mode, "update", Shape(dict(_WIRE_SHAPE)))

    put = seen[-1]
    assert put.method == "PUT"
    assert put.headers["If-Match"] == "3"
    assert json.loads(put.content) == _WIRE_SHAPE
    assert updated.id == "s1"


@pytest.mark.parametrize("mode", MODES)
def test_shape_update_with_a_mapping_the_model_rejects_is_a_typed_error(mode: str) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=_WIRE_SHAPE, headers={"ETag": "3"})

    client = _wire_client(handler)
    with pytest.raises(AdminOperationError, match="GeoJsonShape"):
        _run(client, mode, "update", Shape({"id": "s1", "shape": 5}))

    assert [request.method for request in seen] == ["GET"]


@pytest.mark.parametrize("mode", MODES)
def test_shape_create_and_update_keep_the_etag_the_server_returns(mode: str) -> None:
    """The docstring promised a refreshed ETag; the service dropped it."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        etag = {"GET": "3", "PUT": "4", "POST": "9"}[request.method]
        return httpx2.Response(
            201 if request.method == "POST" else 200, json=_WIRE_SHAPE, headers={"ETag": etag}
        )

    client = _wire_client(handler)
    created = _run(
        client, mode, "create", name="AOI", geometry={"type": "Point", "coordinates": [0, 0]}
    )
    assert created.version == 9

    shape = _run(client, mode, "get", shape_id="s1")
    assert shape is not None and shape.version == 3
    updated = _run(client, mode, "update", shape)
    assert updated.version == 4


@pytest.mark.parametrize("mode", MODES)
def test_shape_list_and_deletes_run_on_both_sides(mode: str) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        if request.method == "DELETE":
            return httpx2.Response(204)
        start = int(request.url.params.get("start", 0))
        items = [_WIRE_SHAPE] if start == 0 else []
        return httpx2.Response(200, json={"items": items, "count": 1})

    client = _wire_client(handler)
    listed = _run(client, mode, "list", group="g")
    assert [shape.id for shape in listed] == ["s1"]
    assert seen[0].url.params["filter"] == "contains(group,g)"
    _run(client, mode, "delete", shape_id="s1")
    _run(client, mode, "delete_all")
    assert [(r.method, r.url.path) for r in seen[-2:]] == [
        ("DELETE", "/svi-sand/admin/config/shapes/s1"),
        ("DELETE", "/svi-sand/admin/config/shapes"),
    ]

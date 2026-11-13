# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Catalog and indexing services keep their contracts on odd server bodies.

``search_types.get`` read a 404's status out of the JSON body instead of the
response, so a 404 with a non-object body raised a bare ``TypeError`` and one
without ``httpStatusCode`` raised instead of returning ``None``.
``solutions.publish`` demanded a body the spec says is empty and returned a
plain dict with ``failed > 0`` buried in it. ``indexing.ensure_indices`` let a
200 that did not fit the collection model escape as a generated-model error.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient
from sasvi.admin._catalog import SolutionPublishRecord
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError, MalformedResponseError, SVIError
from tests import shared_loop

# live-waiver: SolutionPublishRecord, SolutionsService.publish_async -- publishing a
# solution rewrites tenant configuration; the result binding is pinned here over
# MockTransport and the sync `publish` has no live test either (same reason).


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> SVIClient:
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )


MODES = ["sync", "async"]


def _run(client: SVIClient, service: str, mode: str, method: str, **kwargs: Any) -> Any:
    target = getattr(client.admin, service)
    if mode == "sync":
        return getattr(target, method)(**kwargs)
    return shared_loop.run(getattr(target, f"{method}_async")(**kwargs))


# --- search_types 404 bodies -------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    "body",
    [[1, 2], 5, "gone", {"message": "no such type"}, {"httpStatusCode": 404, "message": "x"}],
    ids=["list", "int", "string", "object-without-status", "object-with-status"],
)
def test_search_type_get_returns_none_on_any_404_body(body: Any, mode: str) -> None:
    client = _client(lambda request: httpx2.Response(404, json=body))
    assert _run(client, "search_types", mode, "get", name="x") is None


@pytest.mark.parametrize("mode", MODES)
def test_search_type_get_returns_none_on_a_404_without_a_json_body(mode: str) -> None:
    client = _client(lambda request: httpx2.Response(404, text="<html>gone</html>"))
    assert _run(client, "search_types", mode, "get", name="x") is None


@pytest.mark.parametrize("mode", MODES)
def test_search_type_list_is_empty_on_a_404(mode: str) -> None:
    client = _client(lambda request: httpx2.Response(404, json=[1]))
    assert _run(client, "search_types", mode, "list") == []


# --- solutions.publish ---------------------------------------------------------


def _publish_handler(
    result: dict[str, Any], seen: list[httpx2.Request]
) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=result)

    return handler


_CLEAN = {"solutionName": "case", "successful": 3, "failed": 0, "results": []}
_PARTIAL = {
    "solutionName": "case",
    "successful": 2,
    "failed": 2,
    "results": [
        {"type": "ENTITY", "name": "person", "successful": 1, "failed": 0, "errors": []},
        {
            "type": "PAGE",
            "name": "person_page",
            "label": "Person",
            "successful": 0,
            "failed": 1,
            "errors": [{"name": "person_page", "message": "template missing"}],
        },
        {
            "type": "WORKFLOW",
            "name": "review",
            "successful": 0,
            "failed": 1,
            "errors": [{"message": "definition invalid"}],
        },
    ],
}


@pytest.mark.parametrize("mode", MODES)
def test_publish_needs_no_body_and_sends_an_empty_object(mode: str) -> None:
    seen: list[httpx2.Request] = []
    client = _client(_publish_handler(_CLEAN, seen))

    result = _run(client, "solutions", mode, "publish", solution_name="case")

    (request,) = seen
    assert request.method == "POST"
    assert request.url.path == "/svi-datahub/solutions/case/publish"
    assert json.loads(request.content) == {}
    assert isinstance(result, SolutionPublishRecord)
    assert (result.solution_name, result.successful, result.failed) == ("case", 3, 0)
    assert result.errors == []
    assert result.to_dict()["successful"] == 3
    assert result.raw_dict() == _CLEAN


@pytest.mark.parametrize("mode", MODES)
def test_publish_raises_naming_every_failed_item(mode: str) -> None:
    client = _client(_publish_handler(_PARTIAL, []))

    with pytest.raises(AdminOperationError) as caught:
        _run(client, "solutions", mode, "publish", solution_name="case")

    message = str(caught.value)
    assert "2 of 4" in message
    assert "PAGE 'person_page': template missing" in message
    assert "WORKFLOW 'review': definition invalid" in message
    assert len(caught.value.details) == 2
    assert caught.value.raw == _PARTIAL


# --- indexing: malformed 200 bodies ---------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_ensure_indices_on_a_body_that_does_not_fit_the_collection_is_typed(mode: str) -> None:
    client = _client(lambda request: httpx2.Response(200, json={"items": "x"}))

    with pytest.raises(MalformedResponseError) as caught:
        _run(client, "indexing", mode, "ensure_indices")

    assert isinstance(caught.value, SVIError)
    assert caught.value.status_code == 200


@pytest.mark.parametrize("mode", MODES)
def test_refresh_configuration_on_a_body_that_does_not_fit_the_response_is_typed(
    mode: str,
) -> None:
    client = _client(lambda request: httpx2.Response(200, json={"operation": 7, "results": "x"}))

    with pytest.raises(MalformedResponseError) as caught:
        _run(client, "indexing", mode, "refresh_configuration")

    assert caught.value.status_code == 200


# --- icons: async twins ------------------------------------------------------------

# live-waiver: IconsService.list_async, IconsService.get_async, IconsService.bytes_async,
# IconsService.bytes_by_name_async, IconsService.decoration_async -- the same GETs as
# the sync methods tests/live reads through `icons.list`; parity is pinned below over
# one MockTransport per mode and by tools.check_twins.

_ICON = {"id": "icon-1", "name": "person", "objectTypeName": "person"}


def _icon_handler(seen: list[httpx2.Request]) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        path = request.url.path
        if path.endswith("/icons"):
            return httpx2.Response(200, json={"items": [_ICON], "count": 1})
        if path.endswith("/content"):
            return httpx2.Response(
                200, content=b"icon-bytes", headers={"Content-Type": "image/png"}
            )
        if path.endswith("/decoration"):
            return httpx2.Response(200, json={"objectTypeName": "person", "color": "#fff"})
        return httpx2.Response(200, json=_ICON)

    return handler


@pytest.mark.parametrize("mode", MODES)
def test_icon_reads_run_on_both_sides(mode: str) -> None:
    seen: list[httpx2.Request] = []
    client = _client(_icon_handler(seen))

    listed = _run(client, "icons", mode, "list", object_type_name="person")
    assert [icon.name for icon in listed] == ["person"]
    assert seen[-1].url.params["objectTypeName"] == "person"
    assert _run(client, "icons", mode, "get", name="person").name == "person"
    assert _run(client, "icons", mode, "decoration", object_type_name="person") is not None
    paths = [request.url.path for request in seen]
    assert paths[0].endswith("/icons")
    assert paths[1].endswith("/icons/person")
    assert paths[2].endswith("/icons/decoration")
    assert seen[2].url.params["objectTypeName"] == "person"

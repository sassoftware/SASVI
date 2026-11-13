# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Admin services call the typed facade, and the wire did not move.

The admin services reached generated operations by string, so mypy could not
see a wrong keyword or a missing argument. They now pass the bound facade method
to `_invoke`, whose `ParamSpec` carries the operation's signature (queues,
strategies and domains moved first, the rest in a second pass).
`tests/type_checks/admin_typed_dispatch.py` holds the typing half, and
`tests/test_admin_operation_names.py` keeps string dispatch from coming back.

This half pins what must not change. The request is the same, including the
`start`, `limit` and `sortBy` defaults the facade fills in when the caller omits
them. A 404 on a read is `None`. A 404 and a 409 on a write raise the admin
error types, and so does a status the spec does not document. Where the second
pass had to convert a value to the facade's declared type, the query string is
pinned too.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminConflictError, AdminNotFoundError, AdminOperationError

MODES = ["sync", "async"]
# service, id keyword, list-path suffix
SERVICES = [
    ("queues", "queue_id", "/queues"),
    ("strategies", "strategy_id", "/strategies"),
    ("domains", "domain_id", "/domains"),
]


READABLE = SERVICES

# What the facade sends for a `list()` with no arguments. The values are the
# spec defaults the generated facade fills in, not anything the service passes.
_DEFAULT_QUERY = {
    "queues": {"start": "0", "limit": "10", "sortBy": "creationTimeStamp:descending"},
    "strategies": {"start": "0", "limit": "10", "sortBy": "creationTimeStamp:descending"},
    "domains": {"start": "0", "limit": "10"},
}


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def _run(client: sasvi.SVIClient, service: str, mode: str, method: str, **kwargs: Any) -> Any:
    target = getattr(client.admin, service)
    if mode == "sync":
        return getattr(target, method)(**kwargs)
    return asyncio.run(getattr(target, f"{method}_async")(**kwargs))


def _error(status: int) -> httpx2.Response:
    return httpx2.Response(
        status, json={"httpStatusCode": status, "message": f"status {status}", "errorCode": 1}
    )


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "suffix"), SERVICES, ids=[s[0] for s in SERVICES])
def test_an_unwindowed_list_still_sends_the_facade_defaults(
    service: str, id_kw: str, suffix: str, mode: str
) -> None:
    """Passing `UNSET` through would have dropped `start`, `limit` and `sortBy`."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"items": [], "count": 0})

    with _client(handler) as client:
        assert _run(client, service, mode, "list") == []

    (request,) = seen
    assert request.url.path.endswith(suffix)
    query = dict(request.url.params)
    assert query == _DEFAULT_QUERY[service]
    assert "accept-item" not in request.headers


@pytest.mark.parametrize("mode", MODES)
def test_a_caller_window_and_header_reach_the_wire(mode: str) -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"items": [], "count": 0})

    with _client(handler) as client:
        _run(
            client,
            "queues",
            mode,
            "list",
            start=20,
            limit=5,
            filter_="eq(queueName,'Ops')",
            accept_item="application/vnd.sas.fcs.tdc.queuesummary",
        )

    (request,) = seen
    query = dict(request.url.params)
    assert (query["start"], query["limit"]) == ("20", "5")
    assert query["filter"] == "eq(queueName,'Ops')"
    assert request.headers["accept-item"] == "application/vnd.sas.fcs.tdc.queuesummary"


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "suffix"), READABLE, ids=[s[0] for s in READABLE])
def test_a_missing_record_reads_as_none(service: str, id_kw: str, suffix: str, mode: str) -> None:
    with _client(lambda request: _error(404)) as client:
        assert _run(client, service, mode, "get", **{id_kw: "gone"}) is None


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("status", "expected"),
    [(404, AdminNotFoundError), (409, AdminConflictError), (400, AdminOperationError)],
)
@pytest.mark.parametrize(("service", "id_kw", "suffix"), SERVICES, ids=[s[0] for s in SERVICES])
def test_a_failed_write_raises_the_admin_error_type(
    service: str,
    id_kw: str,
    suffix: str,
    status: int,
    expected: type[AdminOperationError],
    mode: str,
) -> None:
    with _client(lambda request: _error(status)) as client, pytest.raises(expected) as raised:
        _run(client, service, mode, "delete", **{id_kw: "x"})

    assert type(raised.value) is expected
    assert raised.value.status_code == status


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "suffix"), READABLE, ids=[s[0] for s in READABLE])
def test_an_undocumented_status_stays_in_the_admin_family(
    service: str, id_kw: str, suffix: str, mode: str
) -> None:
    """The family follows the manager, so `_api` must stay the scoped proxy."""
    with (
        _client(lambda request: httpx2.Response(418, text="teapot")) as client,
        pytest.raises(AdminOperationError),
    ):
        _run(client, service, mode, "get", **{id_kw: "x"})


# The facade declares some parameters with a type the public methods do
# not take. The service converts the value, or passes it through typed for the
# facade, and each test below pins that the request did not change.


def _capture(
    seen: list[httpx2.Request], payload: Any
) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=payload, headers={"ETag": '"etag-2"'})

    return handler


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("include_internal", "wire"), [(True, "true"), (False, "false")])
def test_include_internal_reaches_the_wire_as_before(
    include_internal: bool, wire: str, mode: str
) -> None:
    """The facade types it `str`; httpx2 sent the old `bool` as `true` or `false`."""
    seen: list[httpx2.Request] = []
    with _client(_capture(seen, [])) as client:
        _run(client, "data_stores", mode, "list", include_internal=include_internal)

    (request,) = seen
    assert request.url.path.endswith("/admin/dataStores/all")
    assert request.url.params.multi_items() == [("includeInternal", wire)]


@pytest.mark.parametrize("mode", MODES)
def test_a_data_store_id_reaches_the_path_unchanged(mode: str) -> None:
    """The facade types the id `int` and formats it with `str()`; it is not parsed."""
    seen: list[httpx2.Request] = []
    with _client(_capture(seen, [])) as client:
        _run(client, "data_stores", mode, "table_names", data_store_id="ds-7")

    (request,) = seen
    assert request.url.path.endswith("/admin/dataStores/ds-7/tables")


@pytest.mark.parametrize("mode", MODES)
def test_alert_id_multiple_is_still_one_query_value(mode: str) -> None:
    """The facade types it `list[str]`; one string becomes a one-item list."""
    seen: list[httpx2.Request] = []
    with _client(_capture(seen, {})) as client:
        _run(
            client,
            "alert_dispositions",
            mode,
            "request",
            disposition_id="disp-1",
            alert_id_multiple="alert-1,alert-2",
        )

    (request,) = seen
    assert request.url.path.endswith("/alertDispositions/disp-1/request")
    assert request.url.params.multi_items() == [("alertIdMultiple", "alert-1,alert-2")]


@pytest.mark.parametrize("mode", MODES)
def test_a_search_type_etag_reaches_if_match_unchanged(mode: str) -> None:
    """SAND's spec types `If-Match` as `int`; a quoted ETag must pass through."""
    seen: list[httpx2.Request] = []
    with _client(_capture(seen, {"name": "account"})) as client:
        _run(
            client,
            "search_types",
            mode,
            "update",
            name="account",
            body={"name": "account"},
            if_match='"etag-1"',
        )

    (request,) = seen
    assert request.method == "PUT"
    assert request.headers["if-match"] == '"etag-1"'


@pytest.mark.parametrize("mode", MODES)
def test_an_unlisted_accept_item_reaches_the_header(mode: str) -> None:
    """The facade types `accept_item` as an enum; any media type still passes."""
    seen: list[httpx2.Request] = []
    with _client(_capture(seen, {"items": [], "count": 0})) as client:
        _run(client, "triage_definitions", mode, "list", accept_item="application/x-custom")

    (request,) = seen
    assert request.headers["accept-item"] == "application/x-custom"

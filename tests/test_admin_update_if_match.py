# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Alert-plane updates carry ``If-Match``.

Eight alert-service PUTs answer 412 and 428 in the spec but declared no
``If-Match`` header, so the generated operations could not send one and every
``update`` was a blind full-replace PUT: two admins editing one queue overwrote
each other silently. The generator now declares the header, ``get`` keeps the
``ETag`` on the record, and ``update`` sends it.

Each case runs against every one of the ten services, sync and async, over
``httpx2.MockTransport``. ``search_types.update`` has its own cases because SAND
requires the header there.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi._generated.sand.models.type_ import Type as SandType
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminConflictError, AdminNotFoundError, AdminOperationError
from tests import shared_loop

MODES = ["sync", "async"]

# service, id keyword, path of one record
SERVICES = [
    ("queues", "queue_id", "/svi-alert/queues/x1"),
    ("domains", "domain_id", "/svi-alert/domains/x1"),
    ("alert_dispositions", "disposition_id", "/svi-alert/alertDispositions/x1"),
    ("logic_expressions", "logic_expression_id", "/svi-alert/logicExpressions/x1"),
    ("triage_definitions", "triage_definition_id", "/svi-alert/triageDefinitions/x1"),
    ("routing_rules", "routing_rule_id", "/svi-alert/routingRules/x1"),
    ("enrichment_fields", "enrichment_field_id", "/svi-alert/enrichmentFields/x1"),
    ("scenario_tags", "scenario_tag_id", "/svi-alert/scenarioTags/x1"),
    # Strategies declared If-Match natively, so the If-Match pass skipped it and
    # the guard that followed covered "the eight"; its update stayed a blind PUT
    # until this row existed.
    ("strategies", "strategy_id", "/svi-alert/strategies/x1"),
    # The datahub twin of the same defect; `get` dropped the ETag and
    # `update` sent `if_match` as given with no pre-read and no `force`.
    ("data_stores", "data_store_id", "/svi-datahub/admin/dataStores/x1"),
]
_IDS = [entry[0] for entry in SERVICES]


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
    return shared_loop.run(getattr(target, f"{method}_async")(**kwargs))


class _Tenant:
    """A fake record endpoint that logs requests and answers GET and PUT."""

    def __init__(self, path: str, *, etag: str | None = '"v1"', put_status: int = 200) -> None:
        self.path = path
        self.etag = etag
        self.put_status = put_status
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        assert request.url.path == self.path, request.url.path
        if request.method == "PUT" and self.put_status != 200:
            return httpx2.Response(
                self.put_status,
                json={"httpStatusCode": self.put_status, "message": "stale", "errorCode": 1},
            )
        headers = {"ETag": self.etag} if self.etag is not None else {}
        return httpx2.Response(200, json={"id": "x1"}, headers=headers)

    @property
    def puts(self) -> list[httpx2.Request]:
        return [request for request in self.requests if request.method == "PUT"]

    @property
    def gets(self) -> list[httpx2.Request]:
        return [request for request in self.requests if request.method == "GET"]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "path"), SERVICES, ids=_IDS)
def test_get_keeps_the_etag_and_update_sends_it(
    service: str, id_kw: str, path: str, mode: str
) -> None:
    tenant = _Tenant(path)
    client = _client(tenant)

    record = _run(client, service, mode, "get", **{id_kw: "x1"})
    assert record.etag == '"v1"'
    _run(client, service, mode, "update", **{id_kw: "x1"}, body={"id": "x1"}, if_match=record.etag)

    (put,) = tenant.puts
    assert put.headers["If-Match"] == '"v1"'
    # The second GET checks the caller's ETag is still current. What a
    # changed ETag does is covered in tests/test_admin_update_stale_etag.py.
    assert len(tenant.gets) == 2


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "path"), SERVICES, ids=_IDS)
def test_update_fetches_an_etag_when_the_caller_gave_none(
    service: str, id_kw: str, path: str, mode: str
) -> None:
    tenant = _Tenant(path, etag='"v7"')

    _run(_client(tenant), service, mode, "update", **{id_kw: "x1"}, body={"id": "x1"})

    assert [request.method for request in tenant.requests] == ["GET", "PUT"]
    assert tenant.puts[0].headers["If-Match"] == '"v7"'


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "path"), SERVICES, ids=_IDS)
def test_force_sends_no_precondition_and_says_so(
    service: str, id_kw: str, path: str, mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    tenant = _Tenant(path)

    with caplog.at_level(logging.WARNING, logger="sasvi.admin._base"):
        _run(
            _client(tenant),
            service,
            mode,
            "update",
            **{id_kw: "x1"},
            body={"id": "x1"},
            if_match='"v1"',
            force=True,
        )

    assert [request.method for request in tenant.requests] == ["PUT"]
    assert "If-Match" not in tenant.puts[0].headers
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("force=True" in message and "'x1'" in message for message in warnings)


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "path"), SERVICES, ids=_IDS)
def test_a_412_from_the_service_raises_admin_conflict(
    service: str, id_kw: str, path: str, mode: str
) -> None:
    """A service that does enforce the header: the edit landed after the SDK's own check."""
    tenant = _Tenant(path, put_status=412)

    with pytest.raises(AdminConflictError) as caught:
        _run(
            _client(tenant),
            service,
            mode,
            "update",
            **{id_kw: "x1"},
            body={"id": "x1"},
            if_match='"v1"',
        )

    assert caught.value.status_code == 412
    assert "'x1'" in str(caught.value)


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "path"), SERVICES, ids=_IDS)
def test_a_server_without_etags_gets_an_unguarded_update_and_a_warning(
    service: str, id_kw: str, path: str, mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    tenant = _Tenant(path, etag=None)

    with caplog.at_level(logging.WARNING, logger="sasvi.admin._base"):
        _run(_client(tenant), service, mode, "update", **{id_kw: "x1"}, body={"id": "x1"})

    assert [request.method for request in tenant.requests] == ["GET", "PUT"]
    assert "If-Match" not in tenant.puts[0].headers
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("server returned no ETag; update is unguarded" in message for message in warnings)


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("service", "id_kw", "path"), SERVICES, ids=_IDS)
def test_a_missing_record_is_still_none_on_get(
    service: str, id_kw: str, path: str, mode: str
) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(404, json={"httpStatusCode": 404, "message": "gone", "errorCode": 1})

    assert _run(_client(handler), service, mode, "get", **{id_kw: "x1"}) is None


@pytest.mark.parametrize("mode", MODES)
def test_a_typed_logic_expression_update_guards_with_the_etag_of_its_own_read(mode: str) -> None:
    from sasvi.admin import LogicExpressionInput

    tenant = _Tenant("/svi-alert/logicExpressions/x1", etag='"m1"')

    _run(
        _client(tenant),
        "logic_expressions",
        mode,
        "update",
        logic_expression_id="x1",
        spec=LogicExpressionInput(
            routing_rule_id="r1", property_name="currentScore", condition_code="EQ"
        ),
    )

    # One GET serves both the merge and the precondition.
    assert [request.method for request in tenant.requests] == ["GET", "PUT"]
    assert tenant.puts[0].headers["If-Match"] == '"m1"'


# search_types: SAND marks If-Match required on `updateType`.

_TYPE_PATH = "/svi-sand/admin/config/types/person"
_TYPE_BODY = SandType.from_dict({"name": "person"})


@pytest.mark.parametrize("mode", MODES)
def test_search_type_update_fetches_the_etag_it_requires(mode: str) -> None:
    tenant = _Tenant(_TYPE_PATH, etag="12")

    _run(_client(tenant), "search_types", mode, "update", name="person", body=_TYPE_BODY)

    assert [request.method for request in tenant.requests] == ["GET", "PUT"]
    assert tenant.puts[0].headers["If-Match"] == "12"


@pytest.mark.parametrize("mode", MODES)
def test_search_type_get_keeps_the_etag_and_update_sends_it(mode: str) -> None:
    tenant = _Tenant(_TYPE_PATH, etag="12")
    client = _client(tenant)

    record = _run(client, "search_types", mode, "get", name="person")
    assert record.etag == "12"
    tenant.etag = "13"
    _run(
        client,
        "search_types",
        mode,
        "update",
        name="person",
        body=_TYPE_BODY,
        if_match=record.etag,
    )

    assert tenant.puts[0].headers["If-Match"] == "12"
    assert len(tenant.gets) == 1


@pytest.mark.parametrize("mode", MODES)
def test_search_type_update_maps_412_to_admin_conflict(mode: str) -> None:
    tenant = _Tenant(_TYPE_PATH, etag="12", put_status=412)

    with pytest.raises(AdminConflictError):
        _run(
            _client(tenant),
            "search_types",
            mode,
            "update",
            name="person",
            body=_TYPE_BODY,
        )


@pytest.mark.parametrize("mode", MODES)
def test_search_type_update_without_an_etag_to_read_says_what_to_pass(mode: str) -> None:
    tenant = _Tenant(_TYPE_PATH, etag=None)

    with pytest.raises(AdminOperationError, match="no ETag") as caught:
        _run(
            _client(tenant),
            "search_types",
            mode,
            "update",
            name="person",
            body=_TYPE_BODY,
        )

    assert tenant.puts == []
    assert "if_match" in (caught.value.remediation or "")


@pytest.mark.parametrize("mode", MODES)
def test_search_type_update_of_a_missing_type_is_not_found(mode: str) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(404, json={"httpStatusCode": 404, "message": "gone", "errorCode": 1})

    with pytest.raises(AdminNotFoundError):
        _run(
            _client(handler),
            "search_types",
            mode,
            "update",
            name="person",
            body=_TYPE_BODY,
        )

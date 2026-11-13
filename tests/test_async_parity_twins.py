# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Native async twins for the admin, alert and reference-list methods that had none.

An async caller (the MCP servers) had to bridge these to a thread or block the
event loop: the relationship-type, transaction-type and condition reads, the
alerts package and configuration bundle, the reference-list builders and record
reads, the scenario-fired-event and disposition-option helpers, and
``Alert.disposition_async``, which ran the sync method on a worker thread.

Each case drives the sync method and its ``_async`` twin over
``httpx2.MockTransport`` (or the facade fakes of ``tests/test_capabilities.py``)
and compares the requests, the result and the typed error.
"""

from __future__ import annotations

import asyncio
import json
import logging
import zipfile
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

import sasvi
from sasvi._generated.alerts.models.disposition_request import DispositionRequest
from sasvi.admin import AlertDispositionOption, ConfigurationImportResult
from sasvi.admin._dispositions import AlertDispositionDocumentFieldRequirement
from sasvi.admin._entity_types import EntityTypeFieldRecord
from sasvi.alerts import AlertsService
from sasvi.auth import StaticTokenProvider
from sasvi.errors import (
    AdminNotFoundError,
    AdminOperationError,
    AlertNotCheckedOutError,
    ConfigurationImportError,
    ReferenceListNotFoundError,
    ReferenceListValidationError,
    SVIError,
)
from sasvi.reference_lists import ReferenceListRecord
from tests import shared_loop
from tests.test_capabilities import FakeAlertDocumentsAPI, FakeAlertsAPI

BASE_URL = "https://viya.example.test"
MODES = ("sync", "async")

Handler = Callable[[httpx2.Request], httpx2.Response]
Sent = tuple[str, str, str, bytes]


def _client(handler: Handler) -> sasvi.SVIClient:
    transport = {"transport": httpx2.MockTransport(handler)}
    config = sasvi.SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        sync_httpx_args=transport,
        async_httpx_args=transport,
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def _call(client: sasvi.SVIClient, path: str, method: str, mode: str, *args: Any, **kwargs: Any):
    target: Any = client
    for part in path.split("."):
        target = getattr(target, part)
    function = getattr(target, method if mode == "sync" else f"{method}_async")
    result = function(*args, **kwargs)
    return shared_loop.run(result) if mode == "async" else result


def _drive(
    handler: Handler, path: str, method: str, mode: str, *args: Any, **kwargs: Any
) -> tuple[Any, list[Sent]]:
    """Run one method in one mode; return its result (or error) and what it sent."""
    sent: list[Sent] = []

    def recording(request: httpx2.Request) -> httpx2.Response:
        sent.append((
            request.method,
            request.url.path,
            request.url.query.decode(),
            request.read(),
        ))
        return handler(request)

    with _client(recording) as client:
        try:
            result = _call(client, path, method, mode, *args, **kwargs)
        except SVIError as exc:
            result = exc
    return result, sent


def _both(
    handler: Handler, path: str, method: str, *args: Any, **kwargs: Any
) -> tuple[Any, Any, list[Sent]]:
    """Run sync and async; assert they sent the same requests; return both results."""
    sync_result, sync_sent = _drive(handler, path, method, "sync", *args, **kwargs)
    async_result, async_sent = _drive(handler, path, method, "async", *args, **kwargs)
    assert async_sent == sync_sent
    if isinstance(sync_result, Exception):
        assert type(async_result) is type(sync_result)
        # A generated-layer error names the operation it called, `_async` included.
        assert str(async_result).replace("_async", "") == str(sync_result)
    return sync_result, async_result, sync_sent


def _json(status: int, payload: Any, **headers: str) -> httpx2.Response:
    return httpx2.Response(status, json=payload, headers=headers)


# -- relationship types -------------------------------------------------------

_RELATIONSHIPS = [
    {"id": 1, "name": "person_account", "fromObjectName": "person", "toObjectName": "account"},
    {"id": 2, "name": "account_txn", "fromObjectName": "account", "toObjectName": "txn"},
    {"id": 3, "name": "person_address", "fromObjectName": "person", "toObjectName": "address"},
]


def _relationships(payload: Any, status: int = 200) -> Handler:
    return lambda request: _json(status, payload)


def test_relationship_types_list_async_reads_and_parses_what_list_does() -> None:
    sync_records, async_records, sent = _both(
        _relationships(_RELATIONSHIPS), "admin.relationship_types", "list", type_="LINK"
    )

    assert sent == [("GET", "/svi-datahub/admin/relationships", "type=LINK", b"")]
    assert [record.name for record in async_records] == [record.name for record in sync_records]
    assert [record.name for record in sync_records] == [item["name"] for item in _RELATIONSHIPS]


def test_relationship_types_list_async_takes_a_single_object_as_one_member() -> None:
    _, async_records, _ = _both(
        _relationships(_RELATIONSHIPS[0]), "admin.relationship_types", "list"
    )

    assert [record.name for record in async_records] == ["person_account"]


@pytest.mark.parametrize(
    ("status", "payload", "error"),
    [
        (404, {"message": "no route", "httpStatusCode": 404}, AdminNotFoundError),
        (500, {"message": "boom", "httpStatusCode": 500}, AdminOperationError),
        (200, 42, SVIError),
    ],
    ids=["not-found", "server-error", "malformed"],
)
def test_relationship_types_list_async_raises_what_list_raises(
    status: int, payload: Any, error: type[Exception]
) -> None:
    sync_error, async_error, _ = _both(
        _relationships(payload, status), "admin.relationship_types", "list"
    )

    assert isinstance(sync_error, error)
    assert isinstance(async_error, error)
    assert async_error.status_code == sync_error.status_code == status


def test_relationship_types_list_async_warns_about_dropped_members(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING, logger="sasvi._relationship_types"):
        _, async_records, _ = _both(
            _relationships([_RELATIONSHIPS[0], "junk"]), "admin.relationship_types", "list"
        )

    assert [record.name for record in async_records] == ["person_account"]
    dropped = [record for record in caplog.records if "dropped 1 member" in record.getMessage()]
    assert len(dropped) == 2  # once per mode


def test_relationship_types_for_entity_type_async_filters_like_the_sync_twin() -> None:
    sync_records, async_records, _ = _both(
        _relationships(_RELATIONSHIPS),
        "admin.relationship_types",
        "for_entity_type",
        entity_type_name="person",
        other_entity_type_name="address",
    )

    assert [record.name for record in sync_records] == ["person_address"]
    assert [record.name for record in async_records] == ["person_address"]


def test_relationship_types_get_async_returns_none_on_404() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.params.get("qualifiedName") == "person_account":
            return _json(200, _RELATIONSHIPS[0])
        return _json(404, {"message": "missing", "httpStatusCode": 404})

    sync_found, async_found, sent = _both(
        handler, "admin.relationship_types", "get", qualified_name="person_account"
    )
    assert sent == [
        ("GET", "/svi-datahub/admin/relationships", "qualifiedName=person_account", b"")
    ]
    assert sync_found is not None and async_found is not None
    assert async_found.name == sync_found.name == "person_account"

    sync_missing, async_missing, _ = _both(
        handler, "admin.relationship_types", "get", qualified_name="gone"
    )
    assert sync_missing is None and async_missing is None


def test_relationship_types_reconstruct_async_posts_and_raises_like_the_sync_twin() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if "/relationships/1/" in request.url.path:
            return _json(200, _RELATIONSHIPS[0])
        return _json(404, {"message": "no such relationship", "httpStatusCode": 404})

    sync_record, async_record, sent = _both(
        handler, "admin.relationship_types", "reconstruct", relationship_type_id="1"
    )
    assert [(method, path) for method, path, _, _ in sent] == [
        ("POST", "/svi-datahub/admin/relationships/1/reconstruct")
    ]
    assert async_record.name == sync_record.name == "person_account"

    sync_error, async_error, _ = _both(
        handler, "admin.relationship_types", "reconstruct", relationship_type_id="9"
    )
    assert isinstance(sync_error, AdminNotFoundError)
    assert isinstance(async_error, AdminNotFoundError)


# -- conditions and transaction types -----------------------------------------


def test_conditions_evaluate_async_posts_the_same_body() -> None:
    body = {"requests": [{"conditionId": "c1", "objectTypeName": "person", "objectId": "p1"}]}
    result = {"responses": [{"requested": body["requests"][0], "result": True}]}

    sync_result, async_result, sent = _both(
        lambda request: _json(201, result), "admin.conditions", "evaluate", body=body
    )

    assert [(method, path) for method, path, _, _ in sent] == [
        ("POST", "/svi-datahub/conditionEvaluations")
    ]
    assert json.loads(sent[0][3]) == body
    assert async_result == sync_result


def test_conditions_evaluate_async_refuses_a_bad_body_and_a_rejection() -> None:
    sync_error, async_error, sent = _both(
        lambda request: _json(200, {}), "admin.conditions", "evaluate", body=42
    )
    assert isinstance(async_error, AdminOperationError)
    assert "Nothing was sent" in str(async_error)
    assert sent == []

    sync_error, async_error, _ = _both(
        lambda request: _json(400, {"message": "bad condition", "httpStatusCode": 400}),
        "admin.conditions",
        "evaluate",
        body={"requests": []},
    )
    assert isinstance(sync_error, AdminOperationError)
    assert isinstance(async_error, AdminOperationError)
    assert async_error.status_code == 400


_TRANSACTION_TYPE = {"id": 3, "name": "wire", "label": "Wire transfer"}


def _transaction_types(request: httpx2.Request) -> httpx2.Response:
    path = request.url.path
    if path == "/svi-datahub/admin/transactions/all":
        return _json(200, [_TRANSACTION_TYPE])
    if path == "/svi-datahub/admin/transactions/3" or request.url.params.get("name") == "wire":
        return _json(200, _TRANSACTION_TYPE)
    return _json(404, {"message": "missing", "httpStatusCode": 404})


@pytest.mark.parametrize(
    ("method", "kwargs", "expected"),
    [
        ("list", {}, ("GET", "/svi-datahub/admin/transactions/all", "")),
        ("get", {"transaction_type_id": "3"}, ("GET", "/svi-datahub/admin/transactions/3", "")),
        ("get_by_name", {"name": "wire"}, ("GET", "/svi-datahub/admin/transactions", "name=wire")),
    ],
)
def test_transaction_type_async_reads_send_what_the_sync_reads_send(
    method: str, kwargs: dict[str, Any], expected: tuple[str, str, str]
) -> None:
    sync_result, async_result, sent = _both(
        _transaction_types, "admin.transaction_types", method, **kwargs
    )

    assert [(verb, path, query) for verb, path, query, _ in sent] == [expected]
    sync_records = sync_result if isinstance(sync_result, list) else [sync_result]
    async_records = async_result if isinstance(async_result, list) else [async_result]
    assert [record.to_dict() for record in async_records] == [
        record.to_dict() for record in sync_records
    ]
    assert async_records[0].raw_dict()["name"] == "wire"


def test_transaction_type_async_reads_return_none_or_raise_like_the_sync_ones() -> None:
    sync_missing, async_missing, _ = _both(
        _transaction_types, "admin.transaction_types", "get", transaction_type_id="9"
    )
    assert sync_missing is None and async_missing is None

    sync_missing, async_missing, _ = _both(
        _transaction_types, "admin.transaction_types", "get_by_name", name="gone"
    )
    assert sync_missing is None and async_missing is None

    sync_error, async_error, _ = _both(
        lambda request: _json(500, {"message": "boom", "httpStatusCode": 500}),
        "admin.transaction_types",
        "list",
    )
    assert isinstance(sync_error, AdminOperationError)
    assert isinstance(async_error, AdminOperationError)


# -- alerts package and configuration bundle ----------------------------------

_ALERTS_ZIP = b"PK\x03\x04alerts-package"
_SAND_CONFIG = {"version": 1, "types": []}


class _ConfigTenant:
    """Serves the SAND and alerts configuration endpoints."""

    def __init__(self, *, sand_import_status: int = 200, alerts_import_status: int = 200) -> None:
        self._sand_import_status = sand_import_status
        self._alerts_import_status = alerts_import_status

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path, method = request.url.path, request.method
        if path == "/svi-sand/admin/config" and method == "GET":
            return _json(200, _SAND_CONFIG)
        if path == "/svi-sand/admin/config":
            if self._sand_import_status >= 400:
                return _json(
                    self._sand_import_status,
                    {"message": "sand refused", "httpStatusCode": self._sand_import_status},
                )
            return _json(200, _SAND_CONFIG)
        if path == "/svi-alert/config" and method == "GET":
            return httpx2.Response(
                200, content=_ALERTS_ZIP, headers={"content-type": "application/zip"}
            )
        if path.startswith("/svi-alert/config"):
            if self._alerts_import_status >= 400:
                return _json(
                    self._alerts_import_status,
                    {"message": "alerts refused", "httpStatusCode": self._alerts_import_status},
                )
            return _json(202 if path.endswith("/async") else 200, {})
        return _json(404, {"message": f"unrouted {method} {path}", "httpStatusCode": 404})


def test_alerts_package_export_async_returns_the_same_zip() -> None:
    sync_package, async_package, sent = _both(
        _ConfigTenant(), "admin.alerts_package", "export_package"
    )

    assert sent == [("GET", "/svi-alert/config", "", b"")]
    assert async_package.raw_bytes() == sync_package.raw_bytes() == _ALERTS_ZIP


def test_alerts_package_import_async_twins_post_the_same_zip() -> None:
    _, async_result, sent = _both(
        _ConfigTenant(), "admin.alerts_package", "import_package", body=_ALERTS_ZIP
    )
    assert [(method, path) for method, path, _, _ in sent] == [("POST", "/svi-alert/config")]
    assert _ALERTS_ZIP in sent[0][3]

    _, _, sent = _both(
        _ConfigTenant(),
        "admin.alerts_package",
        "import_package_job",
        body=_ALERTS_ZIP,
        job_id="j1",
        task_id="t1",
    )
    assert [(method, path, query) for method, path, query, _ in sent] == [
        ("POST", "/svi-alert/config/async", "jobId=j1&taskId=t1")
    ]


def test_alerts_package_async_twins_refuse_before_sending() -> None:
    _, async_error, sent = _both(
        _ConfigTenant(), "admin.alerts_package", "import_package", body={"not": "a zip"}
    )
    assert isinstance(async_error, AdminOperationError)
    assert sent == []

    _, async_error, sent = _both(
        _ConfigTenant(),
        "admin.alerts_package",
        "import_package_job",
        body=_ALERTS_ZIP,
        job_id="",
        task_id="t1",
    )
    assert isinstance(async_error, AdminOperationError)
    assert sent == []

    _, async_error, _ = _both(
        _ConfigTenant(alerts_import_status=400),
        "admin.alerts_package",
        "import_package",
        body=_ALERTS_ZIP,
    )
    assert isinstance(async_error, AdminOperationError)
    assert async_error.status_code == 400


def test_config_export_bundle_async_reads_both_components() -> None:
    sync_bundle, async_bundle, sent = _both(_ConfigTenant(), "admin.config", "export_bundle")

    assert [(method, path) for method, path, _, _ in sent] == [
        ("GET", "/svi-sand/admin/config"),
        ("GET", "/svi-alert/config"),
    ]
    assert async_bundle.components == sync_bundle.components == ("sand", "alerts")
    assert async_bundle.sand.raw_dict() == sync_bundle.sand.raw_dict()
    assert async_bundle.alerts.raw_bytes() == _ALERTS_ZIP

    _, async_error, sent = _both(
        _ConfigTenant(), "admin.config", "export_bundle", include=("nope",)
    )
    assert isinstance(async_error, AdminOperationError)
    assert sent == []


def test_config_export_bundle_zip_async_writes_the_bundle(tmp_path: Path) -> None:
    sync_path, async_path = tmp_path / "sync.zip", tmp_path / "async.zip"
    _, sync_sent = _drive(
        _ConfigTenant(), "admin.config", "export_bundle_zip", "sync", sync_path, include=("sand",)
    )
    bundle, async_sent = _drive(
        _ConfigTenant(), "admin.config", "export_bundle_zip", "async", async_path, include=("sand",)
    )

    assert async_sent == sync_sent == [("GET", "/svi-sand/admin/config", "", b"")]
    assert bundle.components == ("sand",)
    with zipfile.ZipFile(async_path) as archive, zipfile.ZipFile(sync_path) as expected:
        assert sorted(archive.namelist()) == sorted(expected.namelist())

    with pytest.raises(FileExistsError):
        _drive(_ConfigTenant(), "admin.config", "export_bundle_zip", "async", async_path)


def _bundle_bytes() -> bytes:
    with _client(_ConfigTenant()) as client:
        return client.admin.config.export_bundle().to_zip_bytes()


def test_config_import_bundle_async_imports_what_the_sync_import_does() -> None:
    source = _bundle_bytes()

    sync_result, async_result, sent = _both(
        _ConfigTenant(), "admin.config", "import_bundle", source
    )

    assert [(method, path) for method, path, _, _ in sent] == [
        ("POST", "/svi-sand/admin/config"),
        ("POST", "/svi-alert/config"),
    ]
    assert sent[1][3] == _ALERTS_ZIP
    assert isinstance(async_result, ConfigurationImportResult)
    assert async_result.to_dict() == sync_result.to_dict()
    assert async_result.success is True


def test_config_import_bundle_async_reports_a_queued_alerts_job() -> None:
    _, async_result, sent = _both(
        _ConfigTenant(),
        "admin.config",
        "import_bundle",
        _bundle_bytes(),
        include=("alerts",),
        alerts_async=True,
        job_id="j1",
        task_id="t1",
    )

    assert [(path, query) for _, path, query, _ in sent] == [
        ("/svi-alert/config/async", "jobId=j1&taskId=t1")
    ]
    assert async_result.pending is True
    assert async_result.alerts is not None and async_result.alerts.job_id == "j1"


def test_config_import_bundle_async_skips_alerts_when_only_validating() -> None:
    _, async_result, sent = _both(
        _ConfigTenant(), "admin.config", "import_bundle", _bundle_bytes(), validate_only=True
    )

    assert [path for _, path, _, _ in sent] == ["/svi-sand/admin/config"]
    assert async_result.sand is not None and async_result.sand.validated_only is True
    assert async_result.alerts is not None and async_result.alerts.skipped is True


def test_config_import_bundle_async_refuses_bad_arguments_before_sending() -> None:
    _, async_error, sent = _both(
        _ConfigTenant(), "admin.config", "import_bundle", _bundle_bytes(), alerts_async=True
    )
    assert isinstance(async_error, AdminOperationError)
    assert sent == []

    with pytest.raises(ValueError, match="timeout"):
        _drive(_ConfigTenant(), "admin.config", "import_bundle", "async", b"", timeout=0)


def test_config_import_bundle_async_carries_the_partial_result_on_a_rejection() -> None:
    sync_error, async_error, _ = _both(
        _ConfigTenant(alerts_import_status=409), "admin.config", "import_bundle", _bundle_bytes()
    )

    assert isinstance(async_error, ConfigurationImportError)
    assert async_error.status_code == 409
    # The component message quotes the failed operation, `_async` included.
    assert json.dumps(async_error.result.to_dict()).replace("_async", "") == json.dumps(
        sync_error.result.to_dict()
    )
    assert [component.component for component in async_error.result.components] == [
        "sand",
        "alerts",
    ]
    assert isinstance(async_error.__cause__, AdminOperationError)


def test_config_import_bundle_zip_async_loads_the_file(tmp_path: Path) -> None:
    path = tmp_path / "bundle.zip"
    path.write_bytes(_bundle_bytes())

    sync_result, async_result, _ = _both(
        _ConfigTenant(), "admin.config", "import_bundle_zip", path, include=("sand",)
    )

    assert async_result.to_dict() == sync_result.to_dict()
    assert [component.component for component in async_result.components] == ["sand"]


# -- reference lists ----------------------------------------------------------

_CREATED_LIST = {
    "id": 4,
    "name": "RiskLevels",
    "archived": False,
    "maxCodeLength": 50,
    "alphabeticalSort": False,
    "items": [],
}


def _created(request: httpx2.Request) -> httpx2.Response:
    return _json(201, _CREATED_LIST, ETag='"1"')


@pytest.mark.parametrize(
    ("method", "args", "kwargs"),
    [
        ("create_from_values", ("RiskLevels", ["High Risk", "Needs Review"]), {}),
        (
            "create_from_mapping",
            ("RiskLevels", {"HIGH": "High Risk", "LOW": "Low Risk"}),
            {"locale": None},
        ),
    ],
)
def test_reference_list_builders_async_post_the_same_list(
    method: str, args: tuple[Any, ...], kwargs: dict[str, Any]
) -> None:
    sync_record, async_record, sent = _both(
        _created, "admin.reference_lists", method, *args, alphabetical_sort=False, **kwargs
    )

    assert [(verb, path) for verb, path, _, _ in sent] == [("POST", "/svi-datahub/admin/lists")]
    body = json.loads(sent[0][3])
    assert body["name"] == "RiskLevels"
    assert [item["displayIndex"] for item in body["items"]] == [0, 1]
    assert async_record.name == sync_record.name == "RiskLevels"


def test_reference_list_builders_async_refuse_bad_codes_before_sending() -> None:
    _, async_error, sent = _both(
        _created,
        "admin.reference_lists",
        "create_from_values",
        "R",
        ["Too Long"],
        max_code_length=4,
    )
    assert isinstance(async_error, AdminOperationError)
    assert "exceeds max_code_length=4" in str(async_error)
    assert sent == []

    _, async_error, sent = _both(
        _created, "admin.reference_lists", "create_from_values", "R", ["x"], code_strategy="nope"
    )
    assert isinstance(async_error, ReferenceListValidationError)
    assert sent == []

    _, async_error, sent = _both(
        _created,
        "admin.reference_lists",
        "create_from_mapping",
        "R",
        {"TOOLONG": "x"},
        max_code_length=3,
    )
    assert isinstance(async_error, AdminOperationError)
    assert sent == []


_COLORS = {
    "id": 7,
    "name": "colors",
    "label": "Colors",
    "archived": False,
    "maxCodeLength": 10,
    "alphabeticalSort": False,
    "items": [
        {"id": 1, "code": "R", "label": "Red", "archived": False, "displayIndex": 0},
        {"id": 2, "code": "G", "label": "Green", "archived": False, "displayIndex": 1},
        {"id": 4, "code": "OLD", "label": "Deprecated", "archived": True, "displayIndex": 2},
    ],
}


def _colors(items: list[dict[str, Any]] | None = None, status: int = 200) -> Handler:
    payload = {**_COLORS, "items": items if items is not None else _COLORS["items"]}

    def handler(request: httpx2.Request) -> httpx2.Response:
        if status != 200:
            return _json(status, {"message": "missing", "httpStatusCode": status})
        return _json(200, payload, ETag='"v1"')

    return handler


def _record_reads(
    handler: Handler, mode: str, method: str, *args: Any, **kwargs: Any
) -> tuple[Any, list[Sent]]:
    """Call a record read on an unloaded record, then once more on the loaded one."""
    sent: list[Sent] = []

    def recording(request: httpx2.Request) -> httpx2.Response:
        sent.append((request.method, request.url.path, request.url.query.decode(), b""))
        return handler(request)

    with _client(recording) as client:
        record = ReferenceListRecord(
            datahub_api=client.admin.reference_lists._datahub_api, name="colors"
        )
        function = getattr(record, method if mode == "sync" else f"{method}_async")

        def call() -> Any:
            result = function(*args, **kwargs)
            return shared_loop.run(result) if mode == "async" else result

        try:
            first = call()
            second = call()
        except SVIError as exc:
            return exc, sent
    assert second == first or repr(second) == repr(first)
    return first, sent


@pytest.mark.parametrize(
    ("method", "args", "kwargs"),
    [
        ("item", ("OLD",), {}),
        ("item", ("missing",), {}),
        ("to_lookup", (), {}),
        ("to_lookup", (), {"by": "label", "include_archived": True}),
        ("validate_values", (["r", "r", "OLD", "x"],), {"case_sensitive": False}),
    ],
)
def test_reference_list_record_async_reads_load_once_and_read_like_the_sync_ones(
    method: str, args: tuple[Any, ...], kwargs: dict[str, Any]
) -> None:
    sync_result, sync_sent = _record_reads(_colors(), "sync", method, *args, **kwargs)
    async_result, async_sent = _record_reads(_colors(), "async", method, *args, **kwargs)

    # An unloaded record reads the list once; the second call uses what it holds.
    assert async_sent == sync_sent
    assert [verb for verb, _, _, _ in async_sent] == ["GET"]
    if hasattr(sync_result, "to_dict"):
        assert async_result.to_dict() == sync_result.to_dict()
    else:
        assert async_result == sync_result


def test_reference_list_record_async_reads_raise_like_the_sync_ones() -> None:
    for mode in MODES:
        error, sent = _record_reads(_colors(), mode, "to_lookup", by="id")
        assert isinstance(error, ReferenceListValidationError)
        assert sent == []

        error, sent = _record_reads(_colors(), mode, "validate_values", ["R"], by="id")
        assert isinstance(error, ReferenceListValidationError)
        assert sent == []

        error, _ = _record_reads(_colors(status=404), mode, "item", "R")
        assert isinstance(error, ReferenceListNotFoundError)

        duplicate = [
            *_COLORS["items"],
            {"id": 9, "code": "RR", "label": "Red", "archived": False, "displayIndex": 3},
        ]
        error, _ = _record_reads(_colors(duplicate), mode, "validate_values", ["Red"], by="label")
        assert isinstance(error, AdminOperationError)
        assert "duplicate label" in str(error)


# -- scenario-fired events and productivity options ---------------------------


def _alert(alerts_api: Any | None = None, **service_kwargs: Any) -> Any:
    service = AlertsService(
        alerts_api=cast(Any, alerts_api or FakeAlertsAPI()),
        datahub_api=cast(Any, FakeAlertDocumentsAPI()),
        **service_kwargs,
    )
    alert = service.get(alert_id="alert-1")
    assert alert is not None
    return alert


@pytest.mark.parametrize(
    "kwargs",
    [{}, {"filter_": "eq(scenarioId,'scenario-1')"}, {"start": 1, "limit": 1}],
    ids=["current-event", "api-filter", "window"],
)
def test_scenario_fired_events_list_async_lists_what_list_does(kwargs: dict[str, Any]) -> None:
    alert = _alert()

    listed = alert.scenario_fired_events.list(**kwargs)
    async_listed = shared_loop.run(alert.scenario_fired_events.list_async(**kwargs))

    assert [event.id for event in async_listed] == [event.id for event in listed]
    assert [event.to_dict() for event in async_listed] == [event.to_dict() for event in listed]


def test_scenario_fired_events_get_async_finds_what_get_finds() -> None:
    alert = _alert()
    manager = alert.scenario_fired_events

    for event_id in ("sfe-1", "missing"):
        found = manager.get(scenario_fired_event_id=event_id)
        async_found = shared_loop.run(manager.get_async(scenario_fired_event_id=event_id))
        assert (async_found is None) == (found is None)
        if found is not None:
            assert async_found.to_dict() == found.to_dict()


def test_scenario_fired_events_get_async_falls_back_to_the_paged_listing() -> None:
    class _NoCurrentEvent(FakeAlertsAPI):
        def get_alerting_event(self, **kwargs: Any) -> Any:
            self._record("get_alerting_event", kwargs)
            return None

        async def get_alerting_event_async(self, **kwargs: Any) -> Any:
            self._record("get_alerting_event_async", kwargs)
            return None

    api = _NoCurrentEvent()
    manager = _alert(api).scenario_fired_events
    api.calls.clear()

    found = shared_loop.run(manager.get_async(scenario_fired_event_id="sfe-1"))

    assert found is not None and found.id == "sfe-1"
    assert [name for name, _ in api.calls if name.endswith("_async")] == [
        "get_alerting_event_async",
        "get_extended_scenario_fired_events_async",
    ]


def test_productivity_options_async_and_reasons_async_match_the_sync_twins() -> None:
    event = _alert().scenario_fired_events.list()[0]

    options = event.productivity_options()
    async_options = shared_loop.run(event.productivity_options_async())

    assert [option.to_dict() for option in async_options] == [
        option.to_dict() for option in options
    ]
    for option, async_option in zip(options, async_options, strict=True):
        reasons = [item.code for item in option.reasons()]
        async_reasons = [item.code for item in shared_loop.run(async_option.reasons_async())]
        assert async_reasons == reasons
    assert [item.code for item in options[0].reasons()] == ["TRUE_POSITIVE", "FALSE_POSITIVE"]


def test_productivity_options_async_reads_the_domain_from_the_alert_document() -> None:
    api = FakeAlertsAPI()
    alert = _alert(api)
    event = alert.scenario_fired_events.list()[0]
    object.__setattr__(event, "_domain_id", None)
    api.calls.clear()

    async_options = shared_loop.run(event.productivity_options_async())

    assert async_options[0].reason_reference_list_name == "SFE_REASON_CODES"
    assert [name for name, _ in api.calls if name.endswith("_async")] == ["get_domain_async"]


def test_reasons_async_returns_nothing_without_a_list() -> None:
    from sasvi.alerts._records import ProductivityRatingOption

    assert shared_loop.run(ProductivityRatingOption(code="P", label="P").reasons_async()) == []


def test_rate_productivity_async_refreshes_the_event_like_the_sync_twin() -> None:
    sync_event = _alert().scenario_fired_events.list()[0]
    async_event = _alert().scenario_fired_events.list()[0]

    updated = sync_event.rate_productivity(
        resolution_code="NON_PRODUCTIVE", reason_code="FALSE_POSITIVE", comment="benign"
    )
    async_updated = shared_loop.run(
        async_event.rate_productivity_async(
            resolution_code="NON_PRODUCTIVE", reason_code="FALSE_POSITIVE", comment="benign"
        )
    )

    assert async_updated is async_event
    assert async_updated.to_dict() == updated.to_dict()


def test_rate_productivity_async_refuses_a_foreign_checkout() -> None:
    class _Held(FakeAlertsAPI):
        def get_alert(self, **kwargs: Any) -> Any:
            alert = super().get_alert(**kwargs)
            alert.checkout_user_id = "someone-else"
            return alert

    api = _Held()
    event = _alert(api, current_username="me").scenario_fired_events.list()[0]

    with pytest.raises(AlertNotCheckedOutError, match="someone-else"):
        shared_loop.run(event.rate_productivity_async(resolution_code="PRODUCTIVE"))
    assert not any("dispositions" in name for name, _ in api.calls)


# -- Alert.disposition_async --------------------------------------------------


def test_disposition_async_runs_on_the_event_loop_and_sends_what_disposition_sends(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sync_api, async_api = FakeAlertsAPI(), FakeAlertsAPI()
    sync_alert, async_alert = _alert(sync_api), _alert(async_api)
    sync_api.calls.clear()
    async_api.calls.clear()

    def no_threads(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("disposition_async must not bridge to a thread")

    monkeypatch.setattr(asyncio, "to_thread", no_threads)
    result = sync_alert.disposition(disposition_id="disp-1")
    async_result = shared_loop.run(async_alert.disposition_async(disposition_id="disp-1"))

    assert async_result.to_dict() == result.to_dict()
    # The fake's async methods delegate to its sync ones, so the async run
    # records the same sync calls, each led by the coroutine it awaited.
    assert [name for name, _ in async_api.calls if not name.endswith("_async")] == [
        name for name, _ in sync_api.calls
    ]
    assert [name for name, _ in async_api.calls if name.endswith("_async")] == [
        "get_dispositions_for_alert_async",
        "get_alert_disposition_request_async",
        "create_perform_dispositions_async",
    ]


def test_disposition_async_refuses_an_unknown_disposition() -> None:
    from sasvi.errors import AlertOperationError

    alert = _alert()
    with pytest.raises(AlertOperationError, match="matched"):
        shared_loop.run(alert.disposition_async(disposition_id="missing", resolution_code="X"))


# -- AlertDispositionOption and its requirements ------------------------------

_REQUEST = {
    "dispositionId": "disp-1",
    "promptForDocument": True,
    "documentTypeName": "sar",
    "dispositionReasonReferenceTableName": "reasons",
    "documentValidation": {
        "country_code": {
            "fieldDataType": "STRING",
            "required": True,
            "constrainingListName": "countries",
        }
    },
    "documentFields": {"country_code": "US"},
}


class _Code(str):
    """A code that reads like a reference-list item: a string with ``archived``."""

    archived = False


class _Items:
    def __init__(self, items: list[str]) -> None:
        self._items = [_Code(item) for item in items]

    def list(self) -> list[str]:
        return list(self._items)

    async def list_async(self) -> list[str]:
        return list(self._items)


class _ReferenceLists:
    def __init__(self, items: list[str] | None) -> None:
        self._items = items
        self.requested: list[str] = []

    def get(self, *, name: str) -> Any:
        self.requested.append(name)
        return None if self._items is None else SimpleNamespace(items=_Items(self._items))

    async def get_async(self, *, name: str) -> Any:
        self.requested.append(f"{name}:async")
        return self.get(name=name)


class _RequestAlertsAPI:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload
        self.calls: list[str] = []

    def get_alert_disposition_request(self, **kwargs: Any) -> DispositionRequest:
        self.calls.append("get_alert_disposition_request")
        return DispositionRequest.from_dict(self._payload)

    async def get_alert_disposition_request_async(self, **kwargs: Any) -> DispositionRequest:
        self.calls.append("get_alert_disposition_request_async")
        return DispositionRequest.from_dict(self._payload)


class _EntityTypes:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def _record(self) -> Any:
        field = SimpleNamespace(
            name="case_name",
            required=True,
            data_type="STRING",
            allow_multiple_selections=False,
            constraining_list_name=None,
            cascading_reference_data_filter_by_code=None,
            cascading_reference_data_filter_by_field=None,
        )
        return SimpleNamespace(fields=lambda writable_only: [field])

    def get(self, *, name: str) -> Any:
        self.calls.append(f"get:{name}")
        return self._record()

    async def get_async(self, *, name: str) -> Any:
        self.calls.append(f"get_async:{name}")
        return self._record()


def _option(
    payload: dict[str, Any] = _REQUEST, items: list[str] | None = None
) -> tuple[AlertDispositionOption, _RequestAlertsAPI, _ReferenceLists, _EntityTypes]:
    api = _RequestAlertsAPI(payload)
    reference_lists = _ReferenceLists(["reason-a", "reason-b"] if items is None else items)
    entity_types = _EntityTypes()
    option = AlertDispositionOption(
        {"alertDispositionId": "disp-1", "alertDispositionName": "File SAR"},
        alert_id="alert-1",
        alerts_api=api,
        reference_lists_service=cast(Any, reference_lists),
        entity_types_service=cast(Any, entity_types),
    )
    return option, api, reference_lists, entity_types


def test_request_async_awaits_the_first_read_and_shares_the_cache() -> None:
    option, api, _, _ = _option()

    request = shared_loop.run(option.request_async())
    assert shared_loop.run(option.request_async()) is request
    assert option.request() is request
    assert api.calls == ["get_alert_disposition_request_async"]

    refreshed = shared_loop.run(option.request_async(force_refresh=True))
    assert refreshed is not request
    assert option.request() is refreshed
    assert api.calls == ["get_alert_disposition_request_async"] * 2


def test_disposition_option_async_helpers_match_the_sync_ones() -> None:
    option, api, reference_lists, _ = _option()
    async_option, async_api, async_reference_lists, _ = _option()

    requirements = option.requirements()
    async_requirements = shared_loop.run(async_option.requirements_async())
    assert async_requirements.to_dict() == requirements.to_dict()

    assert shared_loop.run(async_option.reason_options_async()) == option.reason_options()
    assert [
        item.to_dict() for item in shared_loop.run(async_option.document_field_requirements_async())
    ] == [item.to_dict() for item in option.document_field_requirements()]
    assert shared_loop.run(
        async_option.reference_options_async("country_code")
    ) == option.reference_options("country_code")

    # Every helper read the request once, through the cache.
    assert api.calls == ["get_alert_disposition_request"]
    assert async_api.calls == ["get_alert_disposition_request_async"]
    assert reference_lists.requested == ["reasons", "countries"]
    assert async_reference_lists.requested == [
        "reasons:async",
        "reasons",
        "countries:async",
        "countries",
    ]


def test_document_field_requirements_async_falls_back_to_the_document_type() -> None:
    payload = {
        key: value
        for key, value in _REQUEST.items()
        if key not in {"documentValidation", "documentFields"}
    }
    option, _, _, entity_types = _option(payload)
    async_option, _, _, async_entity_types = _option(payload)

    fields = option.document_field_requirements()
    async_fields = shared_loop.run(async_option.document_field_requirements_async())

    assert [item.to_dict() for item in async_fields] == [item.to_dict() for item in fields]
    assert [item.name for item in async_fields] == ["case_name"]
    assert entity_types.calls == ["get:sar"]
    assert async_entity_types.calls == ["get_async:sar"]


def test_disposition_option_async_helpers_raise_like_the_sync_ones() -> None:
    unbound = AlertDispositionOption({"alertDispositionId": "disp-1"})
    with pytest.raises(AdminOperationError, match="only available for options"):
        shared_loop.run(unbound.requirements_async())

    nameless = AlertDispositionOption({}, alert_id="alert-1", alerts_api=_RequestAlertsAPI({}))
    with pytest.raises(AdminOperationError, match="missing an id"):
        shared_loop.run(nameless.request_async())

    option, _, _, _ = _option()
    with pytest.raises(AdminOperationError, match="does not define a prompted document field"):
        shared_loop.run(option.reference_options_async("missing"))

    no_lists = AlertDispositionOption(
        {"alertDispositionId": "disp-1"}, alert_id="alert-1", alerts_api=_RequestAlertsAPI(_REQUEST)
    )
    with pytest.raises(AdminOperationError, match="requires a bound ReferenceListsService"):
        shared_loop.run(no_lists.reason_options_async())


def test_document_field_requirement_reference_options_async_branches() -> None:
    assert (
        shared_loop.run(
            AlertDispositionDocumentFieldRequirement(name="note").reference_options_async()
        )
        == []
    )

    lists = _ReferenceLists(["US", "CA"])
    requirement = AlertDispositionDocumentFieldRequirement(
        name="country",
        constraining_list_name="countries",
        _reference_lists_service=cast(Any, lists),
        _field_values={"region": "west"},
        _cascading_reference_data_filter_by_field="region",
    )
    # The stored field value names a cascading parent, so no option applies.
    assert shared_loop.run(requirement.reference_options_async()) == []
    assert requirement.reference_options() == []


# -- entity-type field reference options --------------------------------------


@pytest.mark.parametrize(
    ("field", "items", "kwargs", "expected"),
    [
        ({"name": "note"}, ["US"], {}, []),
        ({"name": "city", "constrainingListName": "countries"}, None, {}, []),
        ({"name": "city", "constrainingListName": "countries"}, ["US", "CA"], {}, ["US", "CA"]),
        (
            {"name": "city", "constrainingListName": "countries"},
            ["US"],
            {"parent_code": "EU"},
            [],
        ),
        (
            {
                "name": "city",
                "constrainingListName": "cities",
                "cascadingReferenceDataFilterByField": "region",
            },
            ["US"],
            {"field_values": {"region": {"code": "west"}}},
            [],
        ),
    ],
    ids=["no-list", "missing-list", "items", "parent-code", "cascading-value"],
)
def test_resolve_reference_options_async_matches_the_sync_twin(
    field: dict[str, Any], items: list[str] | None, kwargs: dict[str, Any], expected: list[str]
) -> None:
    lists = _ReferenceLists(items)
    record = EntityTypeFieldRecord(field, reference_lists_service=cast(Any, lists))

    assert record.resolve_reference_options(**kwargs) == expected
    assert shared_loop.run(record.resolve_reference_options_async(**kwargs)) == expected


def test_resolve_reference_options_async_requires_a_bound_service() -> None:
    record = EntityTypeFieldRecord({"name": "city", "constrainingListName": "countries"})

    with pytest.raises(AdminOperationError, match="bound ReferenceListsService"):
        shared_loop.run(record.resolve_reference_options_async())

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""An ``Alert`` can do what a ``Document`` can.

``Alert`` subclasses ``Document``, but four hand-copied ``DocumentRuntime(...)``
builders in the alerts layer passed neither the Workflows namespace nor the
current username, so the inherited ``Alert.current_tasks()`` always raised
"requires workflows support". The copies had drifted once before.

Every public ``Document`` method is called here on an ``Alert`` from each of the
four construction paths. The completeness guard fails when ``Document`` gains a
method this table does not list, so a new method is exercised on alerts too.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.alerts import Alert
from sasvi.auth import StaticTokenProvider
from sasvi.documents import Document
from tests import shared_loop

BASE_URL = "https://viya.example.test"

# Every public callable of ``Document``, with the arguments to call it with.
_METHODS: dict[str, dict[str, Any]] = {
    "location_items": {},
    "location_items_async": {},
    "time_items": {},
    "time_items_async": {},
    "time_location_items": {},
    "time_location_items_async": {},
    "checkout_state": {},
    "checkout_state_async": {},
    "release_lock": {},
    "release_lock_async": {},
    "fetch_entity_type_mode": {},
    "fetch_entity_type_mode_async": {},
    "refresh": {},
    "refresh_async": {},
    "get_field": {"name": "title"},
    "require_field": {"name": "title"},
    "current_tasks": {},
    "current_tasks_async": {},
    "update": {"mapping": {"title": "new"}},
    "update_async": {"mapping": {"title": "new"}},
    # The two halves of ``update``. An empty patch writes nothing.
    "prepare_update": {"mapping": {"title": "new"}},
    "prepare_update_async": {"mapping": {"title": "new"}},
    "apply_update": {"operations": []},
    "apply_update_async": {"operations": []},
    "update_fields": {"title": "new"},
    "update_fields_async": {"title": "new"},
    "set_field": {"name": "title", "value": "new"},
    "set_field_async": {"name": "title", "value": "new"},
    "clear_fields": {},
    "clear_fields_async": {},
    "raw_dict": {},
    "to_dict": {},
    "delete": {},
    "delete_async": {},
}

# ``current_tasks_async`` lands on ``Document`` from a parallel change. Its row
# is here already so the two changes merge without touching this table. Remove
# the name from this set once ``Document`` has the method.
_NOT_YET_ON_DOCUMENT = {"current_tasks_async"} - set(vars(Document))

_MANAGERS = (
    "comments",
    "attachments",
    "images",
    "insights",
    "workspaces",
    "relationships",
    "conditions",
    "history",
    "children",
)

_PATHS = ("get", "get_async", "list", "create")


def _public_document_callables() -> set[str]:
    names = set()
    for klass in Document.__mro__:
        if klass is object:
            continue
        for name, value in vars(klass).items():
            if not name.startswith("_") and inspect.isfunction(value):
                names.add(name)
    return names


def test_the_table_lists_every_public_document_method() -> None:
    assert set(_METHODS) - _NOT_YET_ON_DOCUMENT == _public_document_callables()


_ALERT = {"alertId": "A1", "id": "A1", "version": 1}
_DOCUMENT = {
    "id": "A1",
    "objectTypeName": "alerts",
    "fieldValues": {"title": "old", "version": 1},
}
_EVENT = {"alertingEventId": "E1", "id": "E1", "alertId": "A1", "domainId": "dom"}


def _handler(request: httpx2.Request) -> httpx2.Response:
    path, method = request.url.path, request.method
    if path == "/svi-alert/alerts/A1":
        return httpx2.Response(200, json=_ALERT)
    if path == "/svi-alert/alerts":
        return httpx2.Response(200, json={"items": [_ALERT], "count": 1, "start": 0, "limit": 10})
    if path == "/svi-alert/alertingEvents" and method == "POST":
        return httpx2.Response(201, json={"items": [_EVENT], "count": 1})
    if path == "/svi-datahub/documents/alerts" and method == "POST":
        # alerts.list reads the page's documents in one by-id request.
        return httpx2.Response(200, json={"items": [_DOCUMENT], "count": 1})
    if path == "/svi-datahub/documents/alerts/A1":
        if method == "DELETE":
            return httpx2.Response(204)
        if method == "HEAD":
            return httpx2.Response(200, headers={"ETag": '"1"'})
        return httpx2.Response(200, json=_DOCUMENT, headers={"ETag": '"1"'})
    if path == "/svi-datahub/locks/documents":
        if method == "GET":
            return httpx2.Response(200, json=False)
        return httpx2.Response(201 if method == "POST" else 204)
    if path == "/svi-datahub/admin/storedObjects":
        return httpx2.Response(
            200,
            json={
                "name": "alerts",
                "type": "MANAGED",
                "fields": [{"name": "title", "dataType": "STRING"}],
            },
        )
    if path == "/svi-sand/admin/config/types/alerts":
        return httpx2.Response(200, json={"name": "alerts"})
    if "/tasks" in path:
        return httpx2.Response(200, json={"items": [], "count": 0})
    return httpx2.Response(404, json={"message": f"unrouted {method} {path}"})


def _client() -> SVIClient:
    transport = {"transport": httpx2.MockTransport(_handler)}
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args=transport,
        async_httpx_args=transport,
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def _alert(client: SVIClient, path: str) -> Alert:
    alert: Alert | None
    if path == "get":
        alert = client.alerts.get(alert_id="A1")
    elif path == "get_async":
        alert = shared_loop.run(client.alerts.get_async(alert_id="A1"))
    elif path == "list":
        (alert,) = client.alerts.list(limit=10)
    else:
        event = client.alerts.create(domain_id="dom", actionable_entity=("case", "c1"))
        alert = event.alert(wait=False)
    assert isinstance(alert, Alert)
    return alert


@pytest.mark.parametrize("path", _PATHS)
@pytest.mark.parametrize("method", sorted(_METHODS))
def test_an_alert_answers_every_document_method(path: str, method: str) -> None:
    if method in _NOT_YET_ON_DOCUMENT:
        pytest.skip(f"Document.{method} is not on this branch yet")
    with _client() as client:
        alert = _alert(client, path)
        result = getattr(alert, method)(**_METHODS[method])
        if inspect.iscoroutine(result):
            shared_loop.run(result)


@pytest.mark.parametrize("path", _PATHS)
def test_an_alert_carries_every_document_manager(path: str) -> None:
    with _client() as client:
        alert = _alert(client, path)
        for name in _MANAGERS:
            assert getattr(alert, name) is not None
        assert alert.scenario_fired_events is not None
        assert alert.audit is not None


def test_the_alerts_layer_reads_no_private_attribute_of_the_document_collection() -> None:
    """The seven private reads are what let the four copies drift."""
    source = Path(inspect.getsourcefile(Alert) or "").read_text(encoding="utf-8")
    private = {
        "_files_api",
        "_folders_api",
        "_sand_api",
        "_upload_folder_path",
        "_upload_folder_uri",
        "_upload_folder_uri_cache",
        "_workflows_api",
        "_current_username",
    }
    offenders = [
        f"line {node.lineno}: .{node.attr}"
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Attribute) and node.attr in private
    ]
    assert offenders == []

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import subprocess
import sys
from io import BytesIO

import httpx2

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.types.alerts import File as AlertFile
from sasvi.types.datahub import ReferenceList, ReferenceListSummaryCollection
from sasvi.types.transport import File as TransportFile


def build_config(handler) -> SVIConfig:
    transport = httpx2.MockTransport(handler)
    return SVIConfig(
        base_url="https://viya.example.test",
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )


def test_workflows_read_smoke() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "GET"
        assert request.url.path == "/svi-datahub/workflows/"
        return httpx2.Response(200, json={"count": 0, "items": []})

    client = SVIClient(config=build_config(handler), auth=StaticTokenProvider("token"))
    parsed = client.api.workflows.get_workflows()

    assert parsed is not None
    assert parsed.count == 0


def test_sand_read_smoke() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "GET"
        assert request.url.path == "/svi-sand/admin/config/types"
        return httpx2.Response(200, json={"count": 0, "items": []})

    client = SVIClient(config=build_config(handler), auth=StaticTokenProvider("token"))
    parsed = client.api.sand.get_types()

    assert parsed is not None
    assert parsed.count == 0


def test_alerts_read_smoke() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "GET"
        assert request.url.path == "/svi-alert/alerts"
        return httpx2.Response(200, json={"alertId": "alert-1"})

    client = SVIClient(config=build_config(handler), auth=StaticTokenProvider("token"))
    parsed = client.api.alerts.get_alerts()

    assert parsed is not None
    assert parsed.alert_id == "alert-1"


def test_datahub_read_and_write_smoke() -> None:
    recorded_methods: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        recorded_methods.append(request.method)
        if request.method == "GET":
            assert request.url.path == "/svi-datahub/admin/lists"
            return httpx2.Response(
                200,
                json={
                    "name": "referenceLists",
                    "count": 1,
                    "items": [
                        {
                            "name": "Priority",
                            "label": "Priority",
                            "description": "",
                        }
                    ],
                },
            )
        assert request.method == "POST"
        assert request.url.path == "/svi-datahub/admin/lists"
        return httpx2.Response(
            201,
            json={
                "name": "Priority",
                "archived": False,
                "maxCodeLength": 10,
                "alphabeticalSort": True,
            },
        )

    client = SVIClient(config=build_config(handler), auth=StaticTokenProvider("token"))
    reference_list = client.api.datahub.get_reference_list_or_lists()
    created = client.api.datahub.create_reference_list(
        body=ReferenceList(
            name="Priority",
            archived=False,
            max_code_length=10,
            alphabetical_sort=True,
        ),
    )

    assert recorded_methods == ["GET", "POST"]
    assert reference_list is not None
    assert isinstance(reference_list, ReferenceListSummaryCollection)
    assert reference_list.items[0].name == "Priority"
    assert created is not None
    assert created.name == "Priority"


def test_datahub_named_reference_list_returns_single_item() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "GET"
        assert request.url.path == "/svi-datahub/admin/lists"
        assert request.url.params["name"] == "Priority"
        return httpx2.Response(
            200,
            json={
                "name": "Priority",
                "archived": False,
                "maxCodeLength": 10,
                "alphabeticalSort": True,
            },
        )

    client = SVIClient(config=build_config(handler), auth=StaticTokenProvider("token"))
    parsed = client.api.datahub.get_reference_list_or_lists(name="Priority")

    assert isinstance(parsed, ReferenceList)
    assert parsed.name == "Priority"


def test_binary_upload_smoke() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == "/svi-alert/config/async"
        assert request.url.params["jobId"] == "job-1"
        assert request.url.params["taskId"] == "task-1"
        assert request.headers["Content-Type"] == "application/zip"
        assert request.content == b"zip-bytes"
        return httpx2.Response(202, content=b"")

    client = SVIClient(config=build_config(handler), auth=StaticTokenProvider("token"))
    response = client.api.alerts.create_handle_import_async_detailed(
        body=AlertFile(payload=BytesIO(b"zip-bytes")),
        job_id="job-1",
        task_id="task-1",
    )

    assert response.status_code == 202
    assert response.parsed is None


def test_transport_raw_binary_upload_smoke() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "POST"
        assert request.url.path == "/svi-transport/v1/solution/importAll"
        assert request.headers["Content-Type"] == "application/zip"
        assert request.content == b"zip-bytes"
        return httpx2.Response(200, json={"version": 1, "translatedMessages": [], "warnings": []})

    client = SVIClient(config=build_config(handler), auth=StaticTokenProvider("token"))
    response = client.api.transport.import_all_from_zip_detailed(
        body=TransportFile(payload=BytesIO(b"zip-bytes"))
    )

    assert response.status_code == 200
    assert response.parsed.translated_messages == []


def test_package_imports_in_fresh_interpreter() -> None:
    subprocess.run(
        [
            sys.executable,
            "-c",
            "from sasvi import SVIClient; import sasvi._generated.alerts.client",
        ],
        check=True,
    )

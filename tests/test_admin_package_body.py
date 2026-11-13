# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The alerts package round-trips as one type, and a mapping is refused.

``alerts_package.import_package(body=...)`` documented a "raw or generated"
payload, but the generated operation takes a ``File``: a mapping or bytes
raised a bare ``AttributeError`` from ``body.payload`` before anything was
sent. ``export_package()`` returned that same generated ``File`` wrapper,
while ``ConfigService`` built an ``AlertsConfigurationPackage`` from the same
bytes.
"""

from __future__ import annotations

import io
import zipfile
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.admin import AlertsConfigurationPackage
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError


def _zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("a.json", "{}")
    return buffer.getvalue()


ZIP = _zip()


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> sasvi.SVIClient:
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    return sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))


def _importer(seen: list[httpx2.Request]) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={})

    return handler


def test_export_package_returns_the_package_type() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path.endswith("/svi-alert/config")
        return httpx2.Response(200, content=ZIP, headers={"Content-Type": "application/zip"})

    with _client(handler) as client:
        package = client.admin.alerts_package.export_package()

    assert isinstance(package, AlertsConfigurationPackage)
    assert package.raw_bytes() == ZIP


@pytest.mark.parametrize(
    "body",
    [ZIP, bytearray(ZIP), io.BytesIO(ZIP), AlertsConfigurationPackage(ZIP)],
    ids=["bytes", "bytearray", "file", "package"],
)
def test_import_package_sends_the_zip_bytes(body: Any) -> None:
    seen: list[httpx2.Request] = []
    with _client(_importer(seen)) as client:
        client.admin.alerts_package.import_package(body=body)

    (request,) = seen
    assert request.url.path.endswith("/svi-alert/config")
    assert ZIP in request.content


def test_import_package_job_sends_the_zip_bytes() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(202, json={})

    with _client(handler) as client:
        client.admin.alerts_package.import_package_job(body=ZIP, job_id="j1", task_id="t1")

    (request,) = seen
    assert ZIP in request.content
    assert dict(request.url.params) == {"jobId": "j1", "taskId": "t1"}


@pytest.mark.parametrize("body", [{"package": "x"}, 42], ids=["mapping", "int"])
def test_import_package_refuses_what_it_cannot_send(body: Any) -> None:
    seen: list[httpx2.Request] = []
    with (
        _client(_importer(seen)) as client,
        pytest.raises(AdminOperationError, match="Nothing was sent") as caught,
    ):
        client.admin.alerts_package.import_package(body=body)

    assert seen == []
    assert "ZIP bytes" in str(caught.value)

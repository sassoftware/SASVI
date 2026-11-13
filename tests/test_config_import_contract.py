# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Bundle import and export keep the rejection's status, and say what they validated.

With ``raise_on_unexpected_status=False`` an undocumented status (401, 403,
409, 412, 429, 503) from SAND or the alerts service parsed to ``None`` and the
bundle paths raised a bare ``"... failed"`` with no ``status_code``,
``error_code`` or ``details``. A validate-only SAND import was indistinguishable
from an applied one, an alerts-only ``validate_only=True`` selection reported
``success=True`` having checked nothing, and a manifest component the SDK does
not know was dropped without a word.
"""

from __future__ import annotations

import io
import json
import logging
import zipfile
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.admin import ConfigurationBundle
from sasvi.admin._configuration import (
    CONFIGURATION_BUNDLE_FORMAT,
    CONFIGURATION_BUNDLE_FORMAT_VERSION,
)
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError, ConfigurationImportError

# live-waiver: ConfigurationComponentImportResult.validated_only,
# ConfigurationImportResult.validated_only -- derived from the validate_only flag
# the live bundle test already sends; no tenant round trip changes the value.


def _zip(entries: dict[str, bytes | str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buffer.getvalue()


BUNDLE = ConfigurationBundle(sand={"version": 1, "types": {}}, alerts=_zip({"a.json": "{}"}))


def _client(handler: Callable[[httpx2.Request], httpx2.Response], **config: Any) -> sasvi.SVIClient:
    return sasvi.SVIClient(
        config=sasvi.SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            sync_httpx_args={"transport": httpx2.MockTransport(handler)},
            **config,
        ),
        auth=StaticTokenProvider("t"),
    )


def _sand_answers(status: int) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if "svi-sand" in request.url.path:
            return httpx2.Response(
                status,
                json={"message": "sand is down", "httpStatusCode": status, "errorCode": 7},
            )
        return httpx2.Response(200, json={})

    return handler


def _alerts_config_answers(status: int) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/svi-alert/config"):
            return httpx2.Response(status, json={"message": "alerts down", "errorCode": 9})
        return httpx2.Response(200, json={"version": 1, "types": {}})

    return handler


@pytest.mark.parametrize("status", [401, 403, 409, 412, 429, 503])
def test_an_undocumented_sand_status_keeps_its_status_and_details(status: int) -> None:
    client = _client(_sand_answers(status), raise_on_unexpected_status=False)

    with pytest.raises(ConfigurationImportError) as caught:
        client.admin.config.import_bundle(BUNDLE, include=["sand"])

    assert caught.value.status_code == status
    assert "sand is down" in str(caught.value) or any(
        "sand is down" in detail for detail in caught.value.details
    )
    assert caught.value.result is not None
    assert caught.value.result.sand is not None
    assert caught.value.result.sand.status_code == status


def test_an_undocumented_alerts_import_status_keeps_its_status() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/svi-alert/config"):
            return httpx2.Response(503, json={"message": "alerts down"})
        return httpx2.Response(200, json={})

    client = _client(handler, raise_on_unexpected_status=False)

    with pytest.raises(ConfigurationImportError) as caught:
        client.admin.config.import_bundle(BUNDLE)

    assert caught.value.status_code == 503
    assert caught.value.result is not None
    assert caught.value.result.sand is not None
    assert caught.value.result.sand.success is True
    assert caught.value.result.alerts is not None
    assert caught.value.result.alerts.status_code == 503


def test_an_undocumented_alerts_export_status_keeps_its_status() -> None:
    client = _client(_alerts_config_answers(503), raise_on_unexpected_status=False)

    with pytest.raises(AdminOperationError) as caught:
        client.admin.config.export_bundle()

    assert caught.value.status_code == 503
    assert "export" in str(caught.value)


def test_a_validated_sand_component_says_so() -> None:
    client = _client(lambda request: httpx2.Response(200, json={}))

    result = client.admin.config.import_bundle(BUNDLE, validate_only=True)

    assert result.success is True
    assert result.validated_only is True
    assert result.sand is not None
    assert result.sand.validated_only is True
    assert result.sand.state == "validated"
    assert result.sand.to_dict()["validated_only"] is True
    assert result.alerts is not None
    assert result.alerts.skipped is True
    assert "validated" in repr(result)

    applied = client.admin.config.import_bundle(BUNDLE, include=["sand"])
    assert applied.validated_only is False
    assert applied.sand is not None
    assert applied.sand.validated_only is False
    assert applied.sand.state == "ok"


def test_an_alerts_only_validate_run_is_not_a_success() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={})

    client = _client(handler)

    result = client.admin.config.import_bundle(BUNDLE, include=["alerts"], validate_only=True)

    assert seen == [], "nothing was validated, so nothing may be sent"
    assert result.success is False
    assert result.pending is False
    assert result.alerts is not None
    assert result.alerts.skipped is True
    assert result.to_dict()["success"] is False


def test_an_unknown_manifest_component_is_named_in_a_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    manifest = {
        "format": CONFIGURATION_BUNDLE_FORMAT,
        "format_version": CONFIGURATION_BUNDLE_FORMAT_VERSION,
        "components": {
            "sand": {"path": "sand/config.json", "media_type": "x"},
            "workflows": {"path": "workflows/all.json", "media_type": "x"},
        },
    }
    data = _zip({
        "manifest.json": json.dumps(manifest),
        "sand/config.json": json.dumps({"version": 1, "types": {}}),
        "workflows/all.json": "[]",
    })

    with caplog.at_level(logging.WARNING, logger="sasvi.admin._configuration"):
        bundle = ConfigurationBundle.from_zip(data)

    assert bundle.components == ("sand",)
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("workflows" in message and "ignore" in message for message in warnings), warnings

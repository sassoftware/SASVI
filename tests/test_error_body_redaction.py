# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Resource error bodies are redacted before they reach an exception.

A gateway that echoes request headers into its error page, or a service message
that quotes a credential, became the exception message, ``details`` and ``raw``
verbatim, on both the raw-body path and the parsed-error-model path. The HTTP
log policy redacted the same body; the exception did not, so ``str(exc)``
carried the secret into every log that printed it.
"""

from __future__ import annotations

import json
from collections.abc import Callable

import httpx2
import pytest

from sasvi import SVIClient
from sasvi.auth import StaticTokenProvider
from sasvi.errors import (
    _ERROR_TEXT_MAX_CHARS,
    DocumentOperationError,
    _error_fields_from_content,
    _http_status_error,
)
from tests import shared_loop

PW = "Fict1onalPassw0rdCanary"
TOKEN = "Fict1onalAccessTokenCanary"

_JSON_BODY = json.dumps({
    "message": f"Rejected password={PW}",
    "details": [f'echoed {{"access_token": "{TOKEN}"}}', "plain detail"],
    "errors": [{"message": f"client_secret={PW}"}],
    "remediation": f"Retry without access_token={TOKEN}",
    "errorCode": 1234,
    "access_token": TOKEN,
}).encode()


def _assert_no_canary(error: Exception) -> None:
    rendered = " ".join([
        str(error),
        repr(getattr(error, "details", None)),
        repr(getattr(error, "remediation", None)),
    ])
    assert PW not in rendered
    assert TOKEN not in rendered
    raw = getattr(error, "raw", None)
    if isinstance(raw, bytes):
        assert PW.encode() not in raw
        assert TOKEN.encode() not in raw


def test_json_error_fields_are_redacted_and_stay_structured() -> None:
    fields = _error_fields_from_content(_JSON_BODY)
    assert fields["message"] == "Rejected password=<redacted>"
    assert fields["details"] == [
        'echoed {"access_token": "<redacted>"}',
        "plain detail",
        "client_secret=<redacted>",
    ]
    assert fields["remediation"] == "Retry without access_token=<redacted>"
    assert fields["error_code"] == "1234"


def test_a_non_json_body_is_redacted_before_it_is_truncated() -> None:
    page = "x" * (_ERROR_TEXT_MAX_CHARS - 10) + f" password={PW}"
    fields = _error_fields_from_content(page.encode())
    assert PW not in fields["details"][0]
    assert PW[:5] not in fields["details"][0]
    assert len(fields["details"][0]) == _ERROR_TEXT_MAX_CHARS


def test_a_long_json_message_is_capped() -> None:
    fields = _error_fields_from_content(json.dumps({"message": "m" * 5000}).encode())
    assert len(fields["message"]) == _ERROR_TEXT_MAX_CHARS


def test_the_typed_error_carries_no_credential_and_raw_stays_parseable() -> None:
    error = _http_status_error("document", "reading it", status_code=400, content=_JSON_BODY)
    _assert_no_canary(error)
    assert error.status_code == 400
    assert error.error_code == "1234"
    assert json.loads(error.raw)["access_token"] == "<redacted>"


def test_a_body_with_nothing_to_redact_keeps_raw_identical() -> None:
    body = b'{"message": "Not allowed", "errorCode": 7}'
    error = _http_status_error("document", "reading it", status_code=403, content=body)
    assert error.raw is body
    assert str(error).endswith("Not allowed")


def _client(handler: Callable[[httpx2.Request], httpx2.Response]) -> SVIClient:
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_document_read_error_is_redacted_end_to_end(mode: str) -> None:
    client = _client(
        lambda request: httpx2.Response(
            400, content=_JSON_BODY, headers={"content-type": "application/json"}
        )
    )
    with pytest.raises(DocumentOperationError) as caught:
        if mode == "sync":
            client.documents.get(entity_type_name="person", document_id="p1")
        else:
            shared_loop.run(client.documents.get_async(entity_type_name="person", document_id="p1"))
    _assert_no_canary(caught.value)
    assert caught.value.status_code == 400


def test_a_text_error_page_is_redacted_in_raw() -> None:
    page = f"<p>Upstream said password={PW} and more</p>".encode()
    error = _http_status_error("document", "reading it", status_code=502, content=page)
    _assert_no_canary(error)
    assert error.raw == b"<p>Upstream said password=<redacted> and more</p>"

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A failing cleanup never replaces the error that matters, or abandons other resources.

Four cleanup paths raised from inside their own failure handling: the client's
shutdown stopped at the first transport that failed to close, the body-budget
path let a close error replace ``ResponseTooLargeError``, ``PrivateFileWriter``
let an unlink error replace a download error, and an async download cancelled
while its worker thread created the temporary file left that file behind.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from pathlib import Path
from typing import Any

import httpx2
import pytest

import sasvi._client as client_module
from sasvi import SVIClient, SVIConfig
from sasvi._fsutil import PrivateFileWriter
from sasvi.auth import StaticTokenProvider
from sasvi.errors import ResponseTooLargeError


def _client(handler: Any = None, **config: Any) -> SVIClient:
    transport = httpx2.MockTransport(handler or (lambda request: httpx2.Response(200, json={})))
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example",
            max_retries=0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
            **config,
        ),
        auth=StaticTokenProvider("t"),
    )


def _fail_first_close(monkeypatch: pytest.MonkeyPatch, closed: list[Any]) -> None:
    original = client_module.close_generated_client

    def close(generated: Any) -> None:
        if not closed:
            closed.append("failed")
            raise OSError("first transport would not close")
        closed.append(generated)
        original(generated)

    monkeypatch.setattr(client_module, "close_generated_client", close)


def test_close_attempts_every_transport_and_raises_the_first_failure(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    closed: list[Any] = []
    _fail_first_close(monkeypatch, closed)
    client = _client()
    generated = len(client._generated_clients)
    with caplog.at_level(logging.WARNING), pytest.raises(OSError, match="would not close"):
        client.close()
    assert len(closed) == generated
    assert client.custom._client.is_closed  # type: ignore[attr-defined]
    assert "Closing the" in caplog.text


def test_a_with_block_exception_survives_a_failing_close(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fail_first_close(monkeypatch, [])
    with pytest.raises(ValueError, match="caller's error"), _client():
        raise ValueError("caller's error")


def test_close_async_still_closes_async_transports_after_a_sync_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fail_first_close(monkeypatch, [])
    closed_async: list[Any] = []
    original = client_module.aclose_generated_client

    async def aclose(generated: Any) -> None:
        closed_async.append(generated)
        await original(generated)

    monkeypatch.setattr(client_module, "aclose_generated_client", aclose)
    client = _client()

    with pytest.raises(OSError, match="would not close"):
        asyncio.run(client.close_async())
    assert len(closed_async) == len(client._generated_clients)


class _UnclosableStream(httpx2.SyncByteStream):
    def __iter__(self) -> Any:
        yield b"x" * 64

    def close(self) -> None:
        raise OSError("socket close failed")


def test_a_failing_response_close_does_not_replace_the_size_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, stream=_UnclosableStream())

    with (
        caplog.at_level(logging.WARNING),
        _client(handler, max_response_bytes=32) as client,
        pytest.raises(ResponseTooLargeError),
    ):
        client.custom.get("/x")
    assert "socket close failed" in caplog.text


def test_abort_logs_an_unlink_failure_instead_of_raising(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    writer = PrivateFileWriter(tmp_path / "out.bin")
    original_unlink = Path.unlink

    def unlink(self: Path, missing_ok: bool = False) -> None:
        if self.name.endswith(".tmp"):
            raise PermissionError("locked")
        original_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", unlink)
    with caplog.at_level(logging.WARNING):
        writer.abort()
    assert "delete it by hand" in caplog.text


def test_cancelling_an_async_download_while_the_file_is_created_leaves_no_temp_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sasvi.documents import _managers

    created = threading.Event()
    release = threading.Event()
    original_init = PrivateFileWriter.__init__

    def slow_init(self: PrivateFileWriter, path: Path, *, overwrite: bool = True) -> None:
        original_init(self, path, overwrite=overwrite)
        created.set()
        release.wait(5)

    monkeypatch.setattr(PrivateFileWriter, "__init__", slow_init)

    class _Runtime:
        async def iter_attachment_bytes_async(self, *, attachment_id: str) -> Any:
            yield b"data"

    manager = _managers.AttachmentsManager.__new__(_managers.AttachmentsManager)
    manager._runtime = _Runtime()  # type: ignore[attr-defined]
    target = tmp_path / "out.bin"

    async def run() -> None:
        task = asyncio.ensure_future(manager.download_to_async(target, attachment_id="a1"))
        while not created.is_set():
            await asyncio.sleep(0.01)
        task.cancel()
        threading.Timer(0.05, release.set).start()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())
    assert list(tmp_path.iterdir()) == []

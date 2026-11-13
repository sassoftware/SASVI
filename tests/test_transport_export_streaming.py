# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""An export can stream to a file, and the SDK can load what it exported.

``export_all`` buffered the whole archive, and peaked at twice its size
while the chunks were joined. ``TransportArchive.from_zip`` and
``ConfigurationBundle.from_zip`` refused any source above a hardcoded 256 MiB,
although the client accepts responses up to ``max_response_bytes`` (1 GiB by
default), so the SDK could export an archive it then refused to load or import.
"""

from __future__ import annotations

import io
import os
import stat
import tracemalloc
import zipfile
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig, TransportArchive
from sasvi.admin import ConfigurationBundle
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError, NetworkError, ResponseTooLargeError
from tests import shared_loop

BASE = "https://viya.example.test"
MODES = ["sync", "async"]
CHUNK = 64 * 1024
MIB = 1024 * 1024


def _transport_zip(blob_bytes: int) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr("manifest.properties", ".system.version.number=11.1\n")
        archive.writestr("svi-datahub/blob.bin", os.urandom(blob_bytes))
    return buffer.getvalue()


ARCHIVE = _transport_zip(5 * MIB)
SMALL = _transport_zip(1024)


class _Body(httpx2.SyncByteStream, httpx2.AsyncByteStream):
    """Serve ``payload`` in 64 KiB chunks, to a sync or an async client."""

    def __init__(self, payload: bytes, *, fail_after: int | None = None) -> None:
        self._payload = payload
        self._fail_after = fail_after

    def _chunks(self) -> Iterator[bytes]:
        for index, start in enumerate(range(0, len(self._payload), CHUNK)):
            if self._fail_after is not None and index >= self._fail_after:
                raise httpx2.ReadError("connection reset")
            yield self._payload[start : start + CHUNK]

    def __iter__(self) -> Iterator[bytes]:
        return self._chunks()

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for chunk in self._chunks():
            yield chunk


def _client(response: Any, **config: Any) -> SVIClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/solution/exportAll"):
            return response()
        if request.url.path.endswith("/solution/importAll"):
            return httpx2.Response(
                200,
                json={"numberComponentServicesInvoked": 1, "numberComponentServicesSuccessful": 1},
            )
        return httpx2.Response(404, json={})

    transport = httpx2.MockTransport(handler)
    return SVIClient(
        config=SVIConfig(
            base_url=BASE,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
            **config,
        ),
        auth=StaticTokenProvider("token"),
    )


def _chunked(payload: bytes, **kwargs: Any) -> Any:
    return lambda: httpx2.Response(
        200, stream=_Body(payload, **kwargs), headers={"Content-Type": "application/zip"}
    )


def _export(mode: str, client: SVIClient, **kwargs: Any) -> Any:
    transport = client.admin.transport
    if mode == "sync":
        return transport.export_all(**kwargs)
    return shared_loop.run(transport.export_all_async(**kwargs))


def _leftovers(directory: Path) -> list[str]:
    return sorted(entry.name for entry in directory.iterdir())


@pytest.mark.parametrize("mode", MODES)
def test_the_streamed_export_sends_accept_zip_under_its_timeout(mode: str, tmp_path: Path) -> None:
    """The stream is the generated exportAll, with patch P-60's Accept header.

    The timeout reaches it through _call_timeout, which a stream once ignored.
    """
    seen: list[httpx2.Request] = []
    client = _client(_chunked(SMALL))
    transport = client.admin.transport
    client.api.transport._client.get_httpx_client().event_hooks["request"].append(seen.append)
    client.api.transport._client.get_async_httpx_client().event_hooks["request"].append(
        _async_recorder(seen)
    )
    if mode == "sync":
        transport.export_all(to_path=tmp_path / "a.zip", timeout=42.0)
    else:
        shared_loop.run(transport.export_all_async(to_path=tmp_path / "a.zip", timeout=42.0))

    (request,) = seen
    assert request.method == "POST"
    assert request.headers["Accept"] == "application/zip"
    assert request.extensions["timeout"]["read"] == 42.0


def _async_recorder(seen: list[httpx2.Request]) -> Any:
    async def record(request: httpx2.Request) -> None:
        seen.append(request)

    return record


@pytest.mark.parametrize("mode", MODES)
def test_a_streamed_export_never_holds_the_archive_in_memory(mode: str, tmp_path: Path) -> None:
    client = _client(_chunked(ARCHIVE))
    target = tmp_path / "out" / "full.zip"
    # Build the client's HTTP stack before measuring, so only the export counts.
    _export(mode, _client(_chunked(SMALL)), to_path=tmp_path / "warmup.zip")

    tracemalloc.start()
    try:
        baseline = tracemalloc.get_traced_memory()[0]
        written = _export(mode, client, to_path=target)
        peak = tracemalloc.get_traced_memory()[1] - baseline
    finally:
        tracemalloc.stop()

    assert written == target
    assert target.read_bytes() == ARCHIVE
    assert len(ARCHIVE) > 5 * MIB
    assert peak < len(ARCHIVE) / 4, f"peak {peak} bytes for a {len(ARCHIVE)}-byte archive"
    if os.name == "posix":
        assert stat.S_IMODE(target.stat().st_mode) == 0o600
    assert TransportArchive.from_zip(target).system_version == "11.1"


def test_the_buffered_export_is_what_the_streamed_one_is_measured_against(tmp_path: Path) -> None:
    client = _client(_chunked(ARCHIVE))

    tracemalloc.start()
    try:
        baseline = tracemalloc.get_traced_memory()[0]
        archive = client.admin.transport.export_all()
        peak = tracemalloc.get_traced_memory()[1] - baseline
    finally:
        tracemalloc.stop()

    assert archive.byte_size == len(ARCHIVE)
    assert peak >= len(ARCHIVE)


@pytest.mark.parametrize("mode", MODES)
def test_a_body_that_is_not_a_transport_archive_never_reaches_the_destination(
    mode: str, tmp_path: Path
) -> None:
    client = _client(lambda: httpx2.Response(200, content=b"<html>sign in</html>"))
    target = tmp_path / "full.zip"
    target.write_bytes(b"previous export")

    with pytest.raises(AdminOperationError, match="not a valid ZIP"):
        _export(mode, client, to_path=target, overwrite=True)

    assert target.read_bytes() == b"previous export"
    assert _leftovers(tmp_path) == ["full.zip"]


@pytest.mark.parametrize("mode", MODES)
def test_a_rejected_export_raises_the_admin_error_and_writes_nothing(
    mode: str, tmp_path: Path
) -> None:
    client = _client(lambda: httpx2.Response(403, json={"message": "no export for you"}))

    with pytest.raises(AdminOperationError, match="no export for you") as caught:
        _export(mode, client, to_path=tmp_path / "full.zip")

    assert caught.value.status_code == 403
    assert _leftovers(tmp_path) == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("declared", [True, False], ids=["declared-length", "chunked"])
def test_the_streamed_export_stays_under_the_response_byte_budget(
    mode: str, declared: bool, tmp_path: Path
) -> None:
    response = (lambda: httpx2.Response(200, content=ARCHIVE)) if declared else _chunked(ARCHIVE)
    client = _client(response, max_response_bytes=MIB)

    with pytest.raises(ResponseTooLargeError, match="max_response_bytes=1048576"):
        _export(mode, client, to_path=tmp_path / "full.zip")

    assert _leftovers(tmp_path) == []


@pytest.mark.parametrize("mode", MODES)
def test_a_connection_lost_mid_stream_is_a_network_error_and_leaves_no_file(
    mode: str, tmp_path: Path
) -> None:
    client = _client(_chunked(ARCHIVE, fail_after=3))

    with pytest.raises(NetworkError) as caught:
        _export(mode, client, to_path=tmp_path / "full.zip")

    assert isinstance(caught.value.__cause__, httpx2.ReadError)
    assert _leftovers(tmp_path) == []


@pytest.mark.parametrize("mode", MODES)
def test_an_existing_destination_is_kept_unless_overwrite_is_set(mode: str, tmp_path: Path) -> None:
    target = tmp_path / "full.zip"
    target.write_bytes(b"previous export")

    with pytest.raises(FileExistsError, match="overwrite=True"):
        _export(mode, _client(_chunked(SMALL)), to_path=target)
    assert target.read_bytes() == b"previous export"

    _export(mode, _client(_chunked(SMALL)), to_path=target, overwrite=True)
    assert target.read_bytes() == SMALL
    assert _leftovers(tmp_path) == ["full.zip"]


@pytest.mark.skipif(os.name != "posix", reason="POSIX links")
@pytest.mark.parametrize("mode", MODES)
def test_a_planted_link_does_not_capture_the_streamed_export(mode: str, tmp_path: Path) -> None:
    """The symlink refusal and the hard-link replacement hold on the streaming path."""
    client = _client(_chunked(SMALL))
    elsewhere = tmp_path / "attacker.txt"
    elsewhere.write_bytes(b"attacker")

    symlink = tmp_path / "symlink.zip"
    symlink.symlink_to(elsewhere)
    with pytest.raises(OSError, match="symbolic link"):
        _export(mode, client, to_path=symlink, overwrite=True)

    hardlink = tmp_path / "hardlink.zip"
    os.link(elsewhere, hardlink)
    _export(mode, client, to_path=hardlink, overwrite=True)

    assert hardlink.read_bytes() == SMALL
    assert elsewhere.read_bytes() == b"attacker"


def test_a_previewed_streaming_export_is_captured_and_writes_nothing(tmp_path: Path) -> None:
    client = _client(_chunked(SMALL))

    with client.preview_next() as preview:
        client.admin.transport.export_all(to_path=tmp_path / "full.zip")

    assert preview.captured is not None
    assert preview.captured.path.endswith("/solution/exportAll")
    assert _leftovers(tmp_path) == []


def test_to_path_is_reachable_from_the_config_service(tmp_path: Path) -> None:
    written = _client(_chunked(SMALL)).admin.config.export_archive(to_path=tmp_path / "a.zip")

    assert written == tmp_path / "a.zip"
    assert written.read_bytes() == SMALL


# --- loading what was exported ------------------------------------------------


def test_from_zip_takes_the_source_cap_as_a_keyword(tmp_path: Path) -> None:
    path = tmp_path / "full.zip"
    path.write_bytes(SMALL)

    with pytest.raises(AdminOperationError, match="above the 100-byte limit"):
        TransportArchive.from_zip(path, max_bytes=100)
    with pytest.raises(AdminOperationError, match="above the 100-byte limit"):
        TransportArchive.from_zip(SMALL, max_bytes=100)
    assert TransportArchive.from_zip(path, max_bytes=len(SMALL)).byte_size == len(SMALL)


def test_the_bundle_loader_takes_the_source_cap_as_a_keyword(tmp_path: Path) -> None:
    data = ConfigurationBundle(sand={"version": 1, "types": {}}).to_zip_bytes()

    with pytest.raises(AdminOperationError, match="above the 100-byte limit"):
        ConfigurationBundle.from_zip(data, max_bytes=100)
    assert ConfigurationBundle.from_zip(data, max_bytes=len(data)).components == ("sand",)


def test_a_client_loads_and_imports_any_archive_it_could_have_exported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Shrink the fallback constant instead of writing a 256 MiB file.
    monkeypatch.setattr("sasvi.admin._transport._ARCHIVE_MAX_SOURCE_BYTES", 100)
    path = tmp_path / "full.zip"
    path.write_bytes(SMALL)
    client = _client(_chunked(SMALL), max_response_bytes=len(SMALL))

    with pytest.raises(AdminOperationError, match="above the 100-byte limit"):
        TransportArchive.from_zip(path)

    assert client.admin.config.load_archive(path).byte_size == len(SMALL)
    assert client.admin.transport.import_all(path).success is True
    assert shared_loop.run(client.admin.transport.import_all_async(path)).success is True


def test_a_small_response_cap_does_not_shrink_the_loader_below_its_default(
    tmp_path: Path,
) -> None:
    path = tmp_path / "full.zip"
    path.write_bytes(SMALL)
    client = _client(_chunked(SMALL), max_response_bytes=100)

    assert client.admin.config.load_archive(path).byte_size == len(SMALL)


def test_a_client_loads_any_bundle_it_could_have_exported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sasvi.admin._configuration._BUNDLE_MAX_SOURCE_BYTES", 100)
    data = ConfigurationBundle(sand={"version": 1, "types": {}}).to_zip_bytes()
    path = tmp_path / "bundle.zip"
    path.write_bytes(data)
    client = _client(_chunked(SMALL), max_response_bytes=len(data))

    with pytest.raises(AdminOperationError, match="above the 100-byte limit"):
        ConfigurationBundle.from_zip(path)

    assert client.admin.config.load_bundle(path).components == ("sand",)


def test_the_expansion_budgets_still_apply_when_the_source_cap_is_raised(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A larger source cap does not loosen how far an entry may expand."""
    monkeypatch.setattr("sasvi.admin._configuration._BUNDLE_MAX_COMPONENT_BYTES", 64)
    data = ConfigurationBundle(
        sand={"version": 1, "types": {f"type_{n}": {} for n in range(50)}}
    ).to_zip_bytes()

    with pytest.raises(AdminOperationError, match="expands past the read budget"):
        ConfigurationBundle.from_zip(data, max_bytes=10 * MIB)


@pytest.mark.parametrize("mode", MODES)
def test_a_refused_export_creates_no_destination_directory(mode: str, tmp_path: Path) -> None:
    """The parent directory is created after the server answers 200, not before."""
    client = _client(lambda: httpx2.Response(403, json={"message": "no export for you"}))
    target = tmp_path / "nested" / "dir" / "full.zip"

    with pytest.raises(AdminOperationError):
        _export(mode, client, to_path=target)

    assert not target.parent.exists()
    assert _leftovers(tmp_path) == []


@pytest.mark.parametrize("mode", MODES)
def test_a_previewed_export_sends_nothing_and_creates_no_directory(
    mode: str, tmp_path: Path
) -> None:
    """Under ``preview_next`` the export is captured and the disk is untouched."""
    sent: list[str] = []

    def never() -> httpx2.Response:
        sent.append("export")
        return httpx2.Response(200, content=SMALL)

    client = _client(never)
    target = tmp_path / "nested" / "dir" / "full.zip"

    with client.preview_next() as preview:
        _export(mode, client, to_path=target)

    assert preview.captured is not None
    assert preview.captured.method == "POST"
    assert sent == []
    assert not target.parent.exists()
    assert _leftovers(tmp_path) == []


@pytest.mark.parametrize("mode", MODES)
def test_a_streamed_export_creates_the_destination_directory_it_needs(
    mode: str, tmp_path: Path
) -> None:
    target = tmp_path / "nested" / "dir" / "full.zip"

    written = _export(mode, _client(_chunked(SMALL)), to_path=target)

    assert written == target
    assert target.read_bytes() == SMALL

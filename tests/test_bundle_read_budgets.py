# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Read budgets on the configuration-bundle loader.

``ConfigurationBundle.from_zip`` read every entry with
``zipfile.ZipFile.read()``, which expands to completion with no bound. A
2 KiB archive holding a 2 MiB manifest was accepted, and nothing capped how far
that scales. The budgets are enforced while reading, not from entry metadata,
because the header is whatever the archive says it is.

No test here needs a dangerous archive: each one sets a small limit and gives
it a slightly larger input.
"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest

import sasvi.admin._configuration as configuration
from sasvi.admin._configuration import (
    ALERTS_COMPONENT,
    CONFIGURATION_BUNDLE_FORMAT,
    CONFIGURATION_BUNDLE_FORMAT_VERSION,
    SAND_COMPONENT,
    ConfigurationBundle,
)
from sasvi.errors import AdminOperationError


def _bundle(
    *,
    manifest_pad: int = 0,
    sand_pad: int = 0,
    alerts_pad: int = 0,
    extra_entries: int = 0,
) -> bytes:
    """Build a well-formed bundle whose entries can be padded to any size."""
    manifest = {
        "format": CONFIGURATION_BUNDLE_FORMAT,
        "format_version": CONFIGURATION_BUNDLE_FORMAT_VERSION,
        "components": {
            SAND_COMPONENT: {"path": "sand/config.json"},
            ALERTS_COMPONENT: {"path": "alerts/package.zip"},
        },
    }
    if manifest_pad:
        manifest["pad"] = "A" * manifest_pad
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("sand/config.json", json.dumps({"pad": "B" * sand_pad}))
        archive.writestr("alerts/package.zip", b"C" * max(alerts_pad, 1))
        for index in range(extra_entries):
            archive.writestr(f"filler/{index}.txt", b"")
    return buffer.getvalue()


def test_a_well_formed_bundle_still_loads() -> None:
    """The budgets must not narrow what a real bundle can carry."""
    bundle = ConfigurationBundle.from_zip(_bundle(sand_pad=1_000, alerts_pad=1_000))

    assert bundle.sand is not None
    assert bundle.alerts is not None


def test_the_compressed_source_is_bounded_before_anything_expands(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A huge archive is refused before a single entry is read."""
    monkeypatch.setattr(configuration, "_BUNDLE_MAX_SOURCE_BYTES", 64)

    with pytest.raises(AdminOperationError, match="above the 64-byte limit"):
        ConfigurationBundle.from_zip(_bundle())


def test_the_entry_count_is_bounded_before_anything_expands(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An archive with implausibly many entries is refused up front."""
    monkeypatch.setattr(configuration, "_BUNDLE_MAX_ENTRIES", 3)

    with pytest.raises(AdminOperationError, match="declares 5 entries"):
        ConfigurationBundle.from_zip(_bundle(extra_entries=2))


def test_the_manifest_expansion_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    """The SEC-06 probe: a small archive, a manifest that expands far past it."""
    monkeypatch.setattr(configuration, "_BUNDLE_MAX_MANIFEST_BYTES", 512)
    payload = _bundle(manifest_pad=4_096)

    # The point of the finding: on disk this is tiny.
    assert len(payload) < 2_048
    with pytest.raises(AdminOperationError, match="manifest.json"):
        ConfigurationBundle.from_zip(payload)


def test_a_component_expansion_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each component gets its own ceiling, not just the manifest."""
    monkeypatch.setattr(configuration, "_BUNDLE_MAX_COMPONENT_BYTES", 512)

    with pytest.raises(AdminOperationError, match="sand/config.json"):
        ConfigurationBundle.from_zip(_bundle(sand_pad=4_096))


def test_the_total_expansion_is_bounded_across_entries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Entries that each fit must not add up to an unbounded read."""
    # Each entry is comfortably inside its own ceiling; together they are not.
    monkeypatch.setattr(configuration, "_BUNDLE_MAX_COMPONENT_BYTES", 8_192)
    monkeypatch.setattr(configuration, "_BUNDLE_MAX_TOTAL_BYTES", 4_096)

    with pytest.raises(AdminOperationError, match="read budget"):
        ConfigurationBundle.from_zip(_bundle(sand_pad=3_000, alerts_pad=3_000))


def test_a_missing_manifest_still_reports_a_missing_manifest() -> None:
    """The budgets must not swallow the errors callers already match on."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("sand/config.json", "{}")

    with pytest.raises(AdminOperationError, match="missing manifest.json"):
        ConfigurationBundle.from_zip(buffer.getvalue())


def test_an_oversized_path_is_rejected_without_reading_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The source size was measured only *after* reading all of it.

    The entry budgets bounded how far a bundle expands, but the compressed
    source was slurped whole and its length checked afterwards, so a path
    pointing at an arbitrarily large file exhausted memory before the limit
    could reject it. The size is now checked before the read.
    """
    from sasvi.admin import _configuration

    monkeypatch.setattr(_configuration, "_BUNDLE_MAX_SOURCE_BYTES", 1024)
    oversized = tmp_path / "huge.zip"
    with open(oversized, "wb") as handle:
        handle.truncate(8 * 1024)

    read_calls: list[str] = []
    real_read_bytes = Path.read_bytes

    def record(self: Path) -> bytes:
        read_calls.append(str(self))
        return real_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", record)

    with pytest.raises(AdminOperationError, match="above the 1024-byte limit"):
        ConfigurationBundle.from_zip(oversized)

    assert read_calls == [], "the oversized file must be rejected before it is read"


def test_an_oversized_file_object_is_read_no_further_than_the_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A stream cannot be stat'ed, so the read itself carries the bound."""
    from sasvi.admin import _configuration

    monkeypatch.setattr(_configuration, "_BUNDLE_MAX_SOURCE_BYTES", 1024)

    class CountingStream(io.BytesIO):
        def __init__(self, payload: bytes) -> None:
            super().__init__(payload)
            self.requested: list[int | None] = []

        def read(self, size: int | None = -1, /) -> bytes:
            self.requested.append(size)
            return super().read(size if size is not None else -1)

    stream = CountingStream(b"P" * (64 * 1024))

    with pytest.raises(AdminOperationError, match="larger than the 1024-byte limit"):
        ConfigurationBundle.from_zip(stream)

    # One bounded read of limit + 1, never the whole 64 KiB.
    assert stream.requested == [1025]


def test_the_transport_loader_bounds_its_source_too(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The archive manifest was already bounded; its source was not."""
    from sasvi.admin import _transport
    from sasvi.admin._transport import TransportArchive

    monkeypatch.setattr(_transport, "_ARCHIVE_MAX_SOURCE_BYTES", 1024)
    oversized = tmp_path / "huge.zip"
    with open(oversized, "wb") as handle:
        handle.truncate(8 * 1024)

    with pytest.raises(AdminOperationError, match="Transport archive is 8192 bytes"):
        TransportArchive.from_zip(oversized)


def test_a_bundle_inside_the_budget_still_loads(tmp_path: Path) -> None:
    """The bound narrows nothing that was legitimate before."""
    payload = _bundle()
    on_disk = tmp_path / "bundle.zip"
    on_disk.write_bytes(payload)

    for source in (payload, on_disk, io.BytesIO(payload)):
        assert ConfigurationBundle.from_zip(source).sand is not None


@pytest.mark.skipif(not hasattr(__import__("os"), "mkfifo"), reason="needs a POSIX FIFO")
def test_a_growing_path_is_read_only_up_to_the_limit(tmp_path) -> None:
    """A FIFO reports size 0, so the stat passes; the read itself must stop at the cap."""
    import os
    import threading

    from sasvi.admin._base import _read_binary_source
    from sasvi.errors import AdminOperationError

    fifo = tmp_path / "archive.zip"
    os.mkfifo(fifo)
    written: list[int] = []

    def feed() -> None:
        # The reader closes early by design, so the writer sees a broken pipe.
        try:
            with open(fifo, "wb") as handle:
                for _ in range(64):
                    handle.write(b"x" * 65536)
                    written.append(65536)
        except OSError:
            pass

    writer = threading.Thread(target=feed)
    writer.start()
    try:
        with pytest.raises(AdminOperationError, match="limit"):
            _read_binary_source(fifo, max_bytes=32 * 1024)
    finally:
        writer.join(5)
    assert sum(written) < 64 * 65536


# --- A corrupt or hostile archive is a typed error, in both loaders ----------


def _transport_zip(entries: list[tuple[str, bytes]], *, compression: int = zipfile.ZIP_DEFLATED):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=compression) as archive:
        for name, data in entries:
            archive.writestr(name, data)
    return buffer


_MANIFEST = b".system.version.number=11.1\n"


def _encrypted(buffer: io.BytesIO) -> bytes:
    """Set the encryption flag bit on the first entry's local and central headers."""
    raw = bytearray(buffer.getvalue())
    raw[6] |= 1
    central = raw.rfind(b"PK\x01\x02")
    raw[central + 8] |= 1
    return bytes(raw)


def _corrupted_after(buffer: io.BytesIO, marker: bytes) -> bytes:
    raw = bytearray(buffer.getvalue())
    start = raw.find(marker) + len(marker)
    raw[start + 2 : start + 12] = b"\xff" * 10
    return bytes(raw)


def _bundle_manifest() -> bytes:
    return json.dumps({
        "format": CONFIGURATION_BUNDLE_FORMAT,
        "format_version": CONFIGURATION_BUNDLE_FORMAT_VERSION,
        "components": {SAND_COMPONENT: {"path": "sand/config.json"}},
    }).encode()


def _transport_cases() -> dict[str, bytes]:
    unsupported = io.BytesIO()
    with zipfile.ZipFile(unsupported, "w") as archive:
        archive.writestr("manifest.properties", _MANIFEST)
        archive.filelist[0].compress_type = 98  # PPMd: the stdlib cannot inflate it
    bad_crc = _transport_zip([("manifest.properties", _MANIFEST)], compression=zipfile.ZIP_STORED)
    crc_raw = bytearray(bad_crc.getvalue())
    crc_raw[crc_raw.find(b"manifest.properties") + len("manifest.properties")] ^= 0xFF
    return {
        "encrypted-manifest": _encrypted(_transport_zip([("manifest.properties", _MANIFEST)])),
        "unsupported-compression": unsupported.getvalue(),
        "corrupt-deflate": _corrupted_after(
            _transport_zip([("manifest.properties", _MANIFEST * 50)]), b"manifest.properties"
        ),
        "bad-crc": bytes(crc_raw),
        "truncated": _transport_zip([("manifest.properties", _MANIFEST)]).getvalue()[:-7],
    }


@pytest.mark.parametrize(
    ("label", "payload"), sorted(_transport_cases().items()), ids=lambda item: str(item)[:24]
)
def test_a_hostile_transport_archive_is_a_typed_error(label: str, payload: bytes) -> None:
    from sasvi.admin._transport import TransportArchive

    with pytest.raises(AdminOperationError):
        TransportArchive(payload)


def _bundle_cases() -> dict[str, bytes]:
    cases = {
        "encrypted-manifest": _encrypted(_transport_zip([("manifest.json", _bundle_manifest())])),
        "manifest-is-a-list": _transport_zip([("manifest.json", b"[]")]).getvalue(),
        "manifest-is-a-string": _transport_zip([("manifest.json", b'"x"')]).getvalue(),
        "manifest-is-null": _transport_zip([("manifest.json", b"null")]).getvalue(),
        "manifest-not-utf8": _transport_zip([("manifest.json", b"\xff\xfe{}")]).getvalue(),
        "manifest-nested-deep": _transport_zip([("manifest.json", b"[" * 200_000)]).getvalue(),
        "sand-not-utf8": _transport_zip([
            ("manifest.json", _bundle_manifest()),
            ("sand/config.json", b"\xff\xfe{}"),
        ]).getvalue(),
        "sand-nested-deep": _transport_zip([
            ("manifest.json", _bundle_manifest()),
            ("sand/config.json", b"[" * 200_000),
        ]).getvalue(),
    }
    return cases


@pytest.mark.parametrize(
    ("label", "payload"), sorted(_bundle_cases().items()), ids=lambda item: str(item)[:24]
)
def test_a_hostile_bundle_is_a_typed_error(label: str, payload: bytes) -> None:
    with pytest.raises(AdminOperationError):
        ConfigurationBundle.from_zip(payload)


def test_a_missing_path_is_a_typed_error(tmp_path: Path) -> None:
    from sasvi.admin._transport import TransportArchive

    with pytest.raises(AdminOperationError, match="not a readable archive"):
        ConfigurationBundle.from_zip(tmp_path / "nope.zip")
    with pytest.raises(AdminOperationError, match="not a readable archive"):
        TransportArchive.from_zip(tmp_path / "nope.zip")


def test_the_transport_entry_count_is_bounded_before_the_directory_is_parsed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sasvi.admin import _transport
    from sasvi.admin._transport import TransportArchive

    monkeypatch.setattr(_transport, "_ARCHIVE_MAX_ENTRIES", 3)
    payload = _transport_zip(
        [("manifest.properties", _MANIFEST)] + [(f"svi-datahub/{n}.json", b"{}") for n in range(4)]
    ).getvalue()
    built: list[int] = []
    original = zipfile.ZipFile.__init__

    def counting(self: zipfile.ZipFile, *args: object, **kwargs: object) -> None:
        original(self, *args, **kwargs)  # type: ignore[arg-type]
        built.append(len(self.infolist()))

    monkeypatch.setattr(zipfile.ZipFile, "__init__", counting)

    with pytest.raises(AdminOperationError, match="declares 5 entries, above the 3 limit"):
        TransportArchive(payload)
    assert built == [], "the central directory was parsed before the count was checked"

    monkeypatch.setattr(_transport, "_ARCHIVE_MAX_ENTRIES", 5)
    assert TransportArchive(payload).entry_count == 5


def test_the_bundle_entry_count_is_read_from_the_end_record(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(configuration, "_BUNDLE_MAX_ENTRIES", 2)
    payload = _bundle(extra_entries=3)
    built: list[int] = []
    original = zipfile.ZipFile.__init__

    def counting(self: zipfile.ZipFile, *args: object, **kwargs: object) -> None:
        original(self, *args, **kwargs)  # type: ignore[arg-type]
        built.append(len(self.infolist()))

    monkeypatch.setattr(zipfile.ZipFile, "__init__", counting)

    with pytest.raises(AdminOperationError, match="above the 2 limit"):
        ConfigurationBundle.from_zip(payload)
    assert built == []


def test_a_refused_entry_costs_no_more_than_its_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One read(allowed + 1) peaked at about twice the budget."""
    import tracemalloc

    monkeypatch.setattr(configuration, "_BUNDLE_MAX_COMPONENT_BYTES", 2 * 1024 * 1024)
    monkeypatch.setattr(configuration, "_BUNDLE_READ_CHUNK", 64 * 1024, raising=False)
    payload = _bundle(sand_pad=32 * 1024 * 1024)

    tracemalloc.start()
    try:
        with pytest.raises(AdminOperationError, match="read budget"):
            ConfigurationBundle.from_zip(payload)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert peak < 3 * 1024 * 1024, peak


def test_the_default_budgets_stay_well_below_a_small_runner() -> None:
    assert configuration._BUNDLE_MAX_COMPONENT_BYTES == 64 * 1024 * 1024
    assert configuration._BUNDLE_MAX_TOTAL_BYTES == 128 * 1024 * 1024

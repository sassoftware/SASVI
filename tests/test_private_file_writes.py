# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One private-file writer, proven through the paths that write tenant data.

SDK exports used ``Path.write_bytes()``. That inherits the process
umask, so a configuration export landed ``0644`` under the common ``022``; it
follows a symlink planted at the destination; it leaves an existing file's
permissive mode alone; and the ``exists()`` check that refused an overwrite was
a separate syscall from the write. The CLI text writer had the last three
problems too.

``O_NOFOLLOW`` refuses a symlink, but a planted **hard link** is a plain
regular file, so truncating in place wrote the export into the shared inode and
the attacker's other name for it held the content. Writing a fresh file and
moving it into place closes that and stops a failed write from truncating a
good export.

These tests hold all of it closed, through the writer and through the public
paths that use it. The mode assertions are POSIX-only; see ``sasvi._fsutil``.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from sasvi._fsutil import POSIX_MODES, write_private_bytes, write_private_text

# Fchmod does not exist on Windows and permissions come from the
# directory ACL there, so `_fsutil` makes no mode promise on that platform. The
# tests must not assert one either -- pytest only runs on ubuntu in CI, so a
# Windows failure here would have gone unnoticed indefinitely.
posix_modes_only = pytest.mark.skipif(
    not POSIX_MODES, reason="file modes are a POSIX guarantee; see sasvi._fsutil"
)

_WRITERS = (
    pytest.param(write_private_bytes, b"secret", id="bytes"),
    pytest.param(write_private_text, "secret", id="text"),
)


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


@posix_modes_only
@pytest.mark.parametrize(("write", "payload"), _WRITERS)
def test_a_new_file_is_private_under_a_permissive_umask(
    write: object, payload: object, tmp_path: Path
) -> None:
    """A permissive umask must not widen a file the SDK creates."""
    target = tmp_path / "export.out"
    previous = os.umask(0o000)
    try:
        write(target, payload)  # type: ignore[operator]
    finally:
        os.umask(previous)

    assert _mode(target) == 0o600


@posix_modes_only
@pytest.mark.parametrize(("write", "payload"), _WRITERS)
def test_overwriting_a_loose_file_narrows_it(
    write: object, payload: object, tmp_path: Path
) -> None:
    """Replacing a world-readable export must not leave it world-readable."""
    target = tmp_path / "export.out"
    target.write_text("previous")
    os.chmod(target, 0o644)

    write(target, payload)  # type: ignore[operator]

    assert _mode(target) == 0o600


@pytest.mark.parametrize(("write", "payload"), _WRITERS)
def test_a_symlink_destination_is_refused(write: object, payload: object, tmp_path: Path) -> None:
    """A planted symlink must not redirect an export somewhere else."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.write_text("original")
    link = tmp_path / "export.out"
    link.symlink_to(elsewhere)

    with pytest.raises(OSError):
        write(link, payload)  # type: ignore[operator]

    assert elsewhere.read_text() == "original"


@pytest.mark.parametrize(("write", "payload"), _WRITERS)
def test_no_overwrite_is_decided_by_the_open_not_by_a_prior_check(
    write: object, payload: object, tmp_path: Path
) -> None:
    """``overwrite=False`` must be atomic, not an exists() call and a hope."""
    target = tmp_path / "export.out"
    target.write_text("previous")

    with pytest.raises(FileExistsError):
        write(target, payload, overwrite=False)  # type: ignore[operator]

    assert target.read_text() == "previous"


@posix_modes_only
def test_sdk_configuration_export_writes_a_private_file(tmp_path: Path) -> None:
    """The SDK export path uses the writer, not Path.write_bytes."""
    from sasvi.admin._base import _write_path

    target = tmp_path / "bundle.zip"
    previous = os.umask(0o000)
    try:
        _write_path(target, b"PK\x03\x04", overwrite=True)
    finally:
        os.umask(previous)

    assert _mode(target) == 0o600
    assert target.read_bytes() == b"PK\x03\x04"


def test_sdk_export_refuses_a_symlink_destination(tmp_path: Path) -> None:
    """The SDK export path inherits the symlink refusal too."""
    from sasvi.admin._base import _write_path

    elsewhere = tmp_path / "elsewhere"
    elsewhere.write_bytes(b"original")
    link = tmp_path / "bundle.zip"
    link.symlink_to(elsewhere)

    with pytest.raises(OSError):
        _write_path(link, b"PK\x03\x04", overwrite=True)

    assert elsewhere.read_bytes() == b"original"


def test_sdk_export_keeps_its_no_overwrite_message(tmp_path: Path) -> None:
    """The typed refusal callers already match on is unchanged."""
    from sasvi.admin._base import _write_path

    target = tmp_path / "bundle.zip"
    target.write_bytes(b"previous")

    with pytest.raises(FileExistsError, match="pass overwrite=True"):
        _write_path(target, b"PK\x03\x04", overwrite=False)

    assert target.read_bytes() == b"previous"


@pytest.mark.parametrize(("write", "payload"), _WRITERS)
def test_a_hard_linked_destination_is_not_clobbered(
    write: object, payload: object, tmp_path: Path
) -> None:
    """O_NOFOLLOW refuses a symlink; a hard link is a plain regular file.

    Truncating the destination in place wrote the export into the shared inode,
    so whoever planted the second name could read it. Replacing the *name*
    detaches the old inode instead.
    """
    planted = tmp_path / "attacker-readable"
    planted.write_text("original")
    target = tmp_path / "export.out"
    os.link(planted, target)
    assert planted.stat().st_nlink == 2

    write(target, payload)  # type: ignore[operator]

    assert planted.read_text() == "original"
    assert planted.stat().st_nlink == 1
    assert target.stat().st_ino != planted.stat().st_ino


@pytest.mark.parametrize(("write", "payload"), _WRITERS)
def test_a_failed_write_leaves_the_previous_export_intact(
    write: object, payload: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Truncating in place turned a full disk into a destroyed export."""
    import sasvi._fsutil as fsutil

    target = tmp_path / "export.out"
    target.write_text("previous-and-complete")

    def out_of_space(fileno: int) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(fsutil.os, "fsync", out_of_space)

    with pytest.raises(OSError):
        write(target, payload)  # type: ignore[operator]

    assert target.read_text() == "previous-and-complete"
    # The scratch file is cleaned up rather than left beside the export.
    assert sorted(p.name for p in tmp_path.iterdir()) == ["export.out"]


@posix_modes_only
def test_the_token_store_is_private_before_the_token_is_written(tmp_path: Path) -> None:
    """Privacy must come from the create, not from a chmod afterwards.

    The review asked for this explicitly. It already held, but no
    test said so, and the trailing ``os.chmod`` in ``token_store.save`` reads
    like the thing that makes it safe.
    """
    from sasvi.cli import token_store

    target = tmp_path / "nested" / "token.json"
    target.parent.mkdir(parents=True)
    target.write_text("{}")
    os.chmod(target, 0o644)

    observed: list[int] = []
    real_fchmod = os.fchmod

    def record(fileno: int, mode: int) -> None:
        observed.append(mode)
        real_fchmod(fileno, mode)

    token = token_store.CachedToken(
        access_token="s3cr3t-value",
        expires_at=0.0,
        base_url="https://trusted.example",
        client_id="probe",
        obtained_at=0.0,
        verify_ssl=True,
    )

    previous = os.umask(0o000)
    try:
        os.fchmod = record  # type: ignore[assignment]
        token_store.save(token, path=target)
    finally:
        os.fchmod = real_fchmod  # type: ignore[assignment]
        os.umask(previous)

    # 0600 was applied to the descriptor before any byte of the token landed.
    assert observed and observed[0] == 0o600
    assert _mode(target) == 0o600
    assert _mode(target.parent) == 0o700
    assert "s3cr3t-value" in target.read_text()


def test_public_configuration_export_is_private(tmp_path: Path) -> None:
    """Prove it through the public entry point, not only _write_path."""
    from sasvi.admin import ConfigurationBundle

    target = tmp_path / "bundle.zip"
    previous = os.umask(0o022)
    try:
        ConfigurationBundle(sand={}).save_zip(target)
    finally:
        os.umask(previous)

    if POSIX_MODES:
        assert _mode(target) == 0o600
    assert target.read_bytes().startswith(b"PK")

    planted = tmp_path / "attacker-readable"
    planted.write_bytes(b"original")
    linked = tmp_path / "linked.zip"
    os.link(planted, linked)
    ConfigurationBundle(sand={}).save_zip(linked, overwrite=True)
    assert planted.read_bytes() == b"original"


@posix_modes_only
@pytest.mark.skipif(
    hasattr(os, "geteuid") and os.geteuid() == 0, reason="root ignores directory permissions"
)
def test_a_read_only_directory_says_why_it_cannot_write(tmp_path: Path) -> None:
    """The atomic write needs the *directory*, not only the file.

    Truncating in place needed write permission on the file alone. Writing
    through a temporary file needs it on the directory, so overwriting a
    pre-created export in someone else's directory fails where it used to
    work. That is the price of the guarantee; the message has to say so rather
    than leave a bare EACCES on a path that plainly exists.
    """
    locked = tmp_path / "locked"
    locked.mkdir()
    target = locked / "export.out"
    target.write_text("previous")
    os.chmod(locked, 0o500)
    try:
        with pytest.raises(PermissionError, match="write permission on the directory"):
            write_private_bytes(target, b"secret")
    finally:
        os.chmod(locked, 0o700)

    assert target.read_text() == "previous"

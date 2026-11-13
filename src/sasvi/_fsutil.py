# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Private-file writers shared by the SDK, the CLI, and token persistence.

**Platform contract.** The ``0600`` mode, the symlink refusal, and the hard-link
protection are POSIX guarantees. On Windows there is no ``fchmod`` and file
permissions come from the directory's inherited ACLs, so this module does not
promise a mode there; the atomic replacement and the "refuse to clobber"
behaviour still hold.

**Permission note.** Writing through a temporary file needs write permission on
the destination *directory*, where truncating in place needed it only on the
file. Overwriting a pre-created export in a directory owned by someone else
therefore fails now, with a message that says why.

One writer, used by every path that writes tenant data on a user's behalf.
"""
# These lived under ``sasvi/cli``, so only the CLI used them. SDK exports wrote through
# ``Path.write_bytes()``, which inherits the process umask (an export landed ``0644`` under the
# common ``022``), follows a symlink at the destination, and leaves an existing file's permissive
# mode in place. A tenant configuration export is a full copy of the solution, and a
# reference-list export is tenant data; neither should be readable by everyone with a path into
# the directory.
#
# The writer opened the destination directly with ``O_NOFOLLOW`` and truncated it. That
# refuses a *symlink* at the final component, but a planted **hard link** is an ordinary regular
# file, so the write went into the shared inode and the attacker's other name for it held the
# export. Truncating in place also meant a crash or a full disk left a half-written export where a
# complete one used to be. Both go away by writing a fresh file and moving it into place:
# ``os.replace`` swaps the *name*, so an existing inode -- however many other names it has -- is
# detached rather than overwritten.

from __future__ import annotations

import logging
import os
import stat
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

_PRIVATE_MODE = 0o600
"""Owner read/write, applied to the temporary file before any content is written."""

POSIX_MODES = hasattr(os, "fchmod")
"""Whether this platform enforces the ``0600`` guarantee (see the module docstring)."""

logger = logging.getLogger(__name__)


class SymlinkRefused(OSError):
    """The destination of a private write is a symbolic link, and was refused.

    Raised by every writer in this module when ``overwrite=True`` finds a
    symbolic link at the destination. It is an ``OSError`` so existing handlers
    still catch it, and its own type so a caller can report the refusal as a
    usage error without inspecting ``errno``.
    """


def _reject_symlink(target: Path) -> None:
    """Refuse a destination that is a symbolic link.

    ``os.replace`` would swap the symlink itself for the new file rather than
    write through it, so this check is about giving a clear error instead of
    silently deleting a link the user meant to keep. It is deliberately not the
    thing that makes the write safe: the atomic replacement is.

    Args:
        target: Destination path.

    Raises:
        SymlinkRefused: If ``target`` is a symbolic link.
    """
    try:
        mode = os.lstat(target).st_mode
    except FileNotFoundError:
        return
    if stat.S_ISLNK(mode):
        # This raised a plain OSError with no errno, so the CLI's
        # `errno.ELOOP` branch never matched and a symlink planted after the
        # pre-check reached the generic boundary as an internal error.
        raise SymlinkRefused(
            f"{target} is a symbolic link; refusing to write an export through it. "
            "Pass the real path."
        )


def _place(source: Path, target: Path, *, overwrite: bool) -> None:
    """Move a finished temporary file onto ``target``.

    Args:
        source: Temporary file holding the complete content.
        target: Destination path.
        overwrite: Replace an existing ``target`` when ``True``.

    Raises:
        FileExistsError: If ``target`` exists and ``overwrite`` is ``False``.
        OSError: If ``target`` is a symlink, or the move fails.
    """
    if not overwrite:
        # os.link fails with EEXIST when the name is taken, which makes
        # "create, or refuse" one atomic step. The exists() check it replaces
        # was a race another process could win, and it could not tell a plain
        # file from a symlink or a hard link.
        os.link(source, target)
        os.unlink(source)
        return
    _reject_symlink(target)
    # Replaces the directory entry, not the inode. A hard-linked
    # destination keeps its old content under its other names, and a reader
    # sees either the old file or the complete new one, never a partial write.
    os.replace(source, target)


class PrivateFileWriter:
    """Write a private file in pieces, then move it into place.

    The content goes to a ``0600`` temporary file next to the destination,
    chunk by chunk, so a download never sits in memory as a whole. The
    temporary file is fsynced and placed atomically, and the destination does
    not change until :meth:`commit`.

    Args:
        path: Destination file path.
        overwrite: Replace an existing regular file when ``True``; otherwise an
            existing path makes :meth:`commit` raise ``FileExistsError``.

    Raises:
        FileNotFoundError: If the destination directory does not exist. It is
            not created, and ``~`` is not expanded.
        PermissionError: If the destination directory is not writable.
    """

    # The only writer took the whole content as one ``bytes``, so a download had to sit
    # in memory before the first byte reached the disk. This is the same temporary file,
    # ``0600`` mode, fsync and atomic placement, with the content handed over
    # chunk by chunk. The destination does not change until :meth:`commit`.

    def __init__(self, path: Path, *, overwrite: bool = True) -> None:
        """Create the temporary file next to ``path`` and narrow its mode.

        Args:
            path: Destination file path.
            overwrite: Replace an existing regular file when ``True``.

        Raises:
            FileNotFoundError: If the destination directory does not exist. It
                is not created, and ``~`` is not expanded.
            PermissionError: If the destination directory is not writable.
        """
        self._target = Path(path)
        self._overwrite = overwrite
        # Same directory, so os.replace stays within one filesystem and is atomic.
        # mkstemp creates with O_EXCL and mode 0600; _narrow makes that explicit
        # rather than leaning on the documented default.
        try:
            fd, raw_temp = tempfile.mkstemp(
                dir=self._target.parent, prefix=f".{self._target.name}.", suffix=".tmp"
            )
        except PermissionError as exc:
            # Writing through a temporary file needs write permission on the
            # *directory*, where truncating in place only needed it on the file.
            # Say so, rather than leaving a bare EACCES on a path that plainly
            # exists. Falling back to an in-place write would silently give up the
            # guarantee this writer exists for.
            raise PermissionError(
                f"Cannot create a temporary file in {self._target.parent} to write "
                f"{self._target.name} atomically. Exports are written to a temporary file "
                "and moved into place, which needs write permission on the directory, not "
                "only on the file."
            ) from exc
        self._temp = Path(raw_temp)
        # Read-write, so a caller can check what it wrote before it is placed.
        self._handle = os.fdopen(fd, "w+b")
        try:
            _narrow(self._handle.fileno())
        except BaseException:
            self.abort()
            raise

    @property
    def handle(self) -> BinaryIO:
        """The open temporary file, readable and writable until :meth:`commit`."""
        return self._handle

    def write(self, chunk: bytes) -> None:
        """Append ``chunk`` to the temporary file.

        Args:
            chunk: Bytes to append.
        """
        self._handle.write(chunk)

    def commit(self) -> None:
        """Flush, fsync and move the finished file onto the destination.

        Raises:
            FileExistsError: If the destination exists and ``overwrite`` is ``False``.
            OSError: If the destination is a symlink, or the move fails.
        """
        try:
            self._handle.flush()
            # Durability: a crash between the write and the replace must not
            # leave an empty file standing in for a complete export.
            os.fsync(self._handle.fileno())
            self._handle.close()
            _place(self._temp, self._target, overwrite=self._overwrite)
        except BaseException:
            self.abort()
            raise

    def abort(self) -> None:
        """Drop the temporary file and leave the destination as it was."""
        # Cleanup failure must not mask the original error, and must not pass
        # silently either -- a missing file is the only case that is not a problem.
        # An OSError from close or unlink escaped and replaced the error
        # the caller was raising (a too-large download, a failed read). abort()
        # only runs on an error path, so it logs and never raises.
        try:
            self._handle.close()
        except OSError as exc:
            logger.warning("Closing temporary file %s failed: %s", self._temp, exc)
        try:
            self._temp.unlink()
        except FileNotFoundError:
            pass
        except OSError as exc:
            logger.warning(
                "Could not remove temporary file %s; delete it by hand: %s", self._temp, exc
            )


@contextmanager
def open_private_file(path: Path, *, overwrite: bool = True) -> Generator[BinaryIO, None, None]:
    """Open a private temporary file that becomes ``path`` when the block ends cleanly.

    This is :class:`PrivateFileWriter` as a context manager, so a streamed
    export can be validated before it replaces a good file. The handle is
    readable as well as writable, a clean exit commits, and an exception in
    the block discards the temporary file and leaves ``path`` as it was.

    Args:
        path: Destination file path.
        overwrite: Replace an existing regular file when ``True``; otherwise an
            existing path raises ``FileExistsError``.

    Yields:
        A binary handle on the ``0600`` temporary file.

    Raises:
        FileExistsError: If ``path`` exists and ``overwrite`` is ``False``.
        OSError: If ``path`` is a symlink, or the file cannot be written.
    """
    # A streamed export has to be validated before it replaces a good file. This is
    # :class:`PrivateFileWriter` as a context manager: the handle is readable as well
    # as writable, a clean exit commits, and an exception in the block discards the temporary
    # file and leaves ``path`` as it was. One writer, so the 0600 mode, the fsync and the
    # symlink and hard-link protections cannot drift between two copies.
    writer = PrivateFileWriter(Path(path), overwrite=overwrite)
    try:
        yield writer.handle
    except BaseException:
        writer.abort()
        raise
    writer.commit()


def _write_private(path: Path, content: bytes | str, *, overwrite: bool) -> None:
    """Write ``content`` to ``path`` through a temporary file in the same directory.

    Args:
        path: Destination file path.
        content: Bytes, or text to encode as UTF-8.
        overwrite: Replace an existing regular file when ``True``; otherwise an
            existing path raises ``FileExistsError``.

    Raises:
        FileExistsError: If ``path`` exists and ``overwrite`` is ``False``.
        OSError: If ``path`` is a symlink, or the file cannot be written.
    """
    payload = content.encode("utf-8") if isinstance(content, str) else content
    writer = PrivateFileWriter(Path(path), overwrite=overwrite)
    try:
        writer.write(payload)
    except BaseException:
        writer.abort()
        raise
    writer.commit()


def write_private_bytes(path: Path, content: bytes, *, overwrite: bool = True) -> None:
    """Write ``content`` to ``path`` as a private file, replacing it atomically.

    The destination is written as a fresh file and moved into place, so a
    symlink or hard link at the destination cannot redirect the content and a
    failed write cannot truncate what was already there. See the module
    docstring for the platform contract.

    Args:
        path: Destination file path.
        content: Bytes to write.
        overwrite: Replace an existing regular file when ``True``; otherwise an
            existing path raises ``FileExistsError``.

    Raises:
        FileExistsError: If ``path`` exists and ``overwrite`` is ``False``.
        OSError: If ``path`` is a symlink or cannot be written.
    """
    _write_private(path, content, overwrite=overwrite)


def write_private_text(path: Path, content: str, *, overwrite: bool = True) -> None:
    """Write ``content`` to ``path`` as a private UTF-8 file, replacing it atomically.

    The destination is written as a fresh file and moved into place, so a
    symlink or hard link at the destination cannot redirect the content and a
    failed write cannot truncate what was already there. See the module
    docstring for the platform contract.

    Args:
        path: Destination file path.
        content: Text to write, encoded UTF-8.
        overwrite: Replace an existing regular file when ``True``; otherwise an
            existing path raises ``FileExistsError``.

    Raises:
        FileExistsError: If ``path`` exists and ``overwrite`` is ``False``.
        OSError: If ``path`` is a symlink or cannot be written.
    """
    _write_private(path, content, overwrite=overwrite)


def _narrow(fileno: int) -> None:
    """Apply ``0600`` to an already-open file, where the platform has modes.

    ``fchmod`` acts on the descriptor, so it cannot be redirected between the
    open and the change. On Windows there is no ``fchmod``; see the module
    docstring.

    Args:
        fileno: Descriptor of the open destination file.
    """
    if POSIX_MODES:
        os.fchmod(fileno, _PRIVATE_MODE)

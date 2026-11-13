# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Full-solution configuration transport over the SAS ``svi-transport`` service.

``TransportService`` wraps the two public Transport operations, ``exportAll``
and ``importAllFromZip``, which move a complete Visual Investigator
configuration (entities, relationships, workflows, reference lists, pages,
SAND and alert configuration, groups, and more) between tenants as one ZIP.

This is a different format from :class:`~sasvi.admin.ConfigurationBundle`: the
transport archive is SAS's own, carries every configuration provider, and has
no validation-only import. The SDK bundle remains the tool for targeted SAND or
alerts changes with a dry run.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import math
import os
import time
import zipfile
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING, Any, BinaryIO, cast, overload

import httpx2

from .._errors_build import http_status_error as _http_status_error
from .._fsutil import open_private_file
from .._generated.transport import errors as _transport_errors
from .._generated.transport.types import File as _TransportFile
from .._generated_reply import generated_reply, generated_reply_async
from .._logging import safe_url
from .._runtime import _call_timeout, _jittered, _request_budget
from .._streaming import checked_stream, checked_stream_async, response_cap
from .._typing import JsonObject
from ..api._namespace import _LazyOp
from ..custom import _origin
from ..errors import (
    AdminOperationError,
    AuthConfigurationError,
    ConfigurationImportError,
    SVIError,
    TransientError,
)
from ._base import _AdminServiceBase, _read_binary_source, _write_path
from ._configuration import _open_archive, _readable_archive

if TYPE_CHECKING:
    from .._generated.transport.api.export import export_all as _export_all_op
    from .._generated.transport.api.import_ import import_all_from_zip as _import_all_op
else:
    # Imported on first use, so building a client loads none of them.
    _export_all_op = _LazyOp("sasvi._generated.transport.api.export.export_all")
    _import_all_op = _LazyOp("sasvi._generated.transport.api.import_.import_all_from_zip")

logger = logging.getLogger(__name__)


def _zip_body(payload: bytes) -> _TransportFile:
    """Wrap archive bytes as the generated import body.

    ``File.payload`` is typed as a binary file, but the generated request sends
    it as ``content=`` unchanged. Bytes keep the body replayable on a redirect or
    401 hop, and the async client refuses a synchronous file object.
    """
    return _TransportFile(payload=cast(BinaryIO, payload))


TRANSPORT_ARCHIVE_FORMAT = "sas-transport"

DEFAULT_EXPORT_TIMEOUT_SECONDS = 300.0
DEFAULT_IMPORT_TIMEOUT_SECONDS = 600.0
DEFAULT_POLL_INTERVAL_SECONDS = 2.0

_EXPORT_PATH = "/v1/solution/exportAll"
_JOB_ACCEPT = "application/vnd.sas.investigation.job.monitor.job+json, application/json"
_MANIFEST_ENTRY = "manifest.properties"
_BUNDLE_MANIFEST_ENTRY = "manifest.json"
_SYSTEM_VERSION_KEY = ".system.version.number"
# manifest.properties is a handful of lines. Reading it from an
# untrusted archive is capped so a crafted entry cannot decompress into memory
# without bound (zip bomb) just to answer ``system_version``.
_ARCHIVE_MAX_SOURCE_BYTES = 256 * 1024 * 1024
"""Largest compressed transport archive ``from_zip`` reads when no cap is passed."""

_MANIFEST_MAX_BYTES = 64 * 1024
_ARCHIVE_MAX_ENTRIES = 100_000
"""Most entries a transport archive may declare; a real export has about 1,300."""
_ERROR_TEXT_MAX_CHARS = 500
_TASK_DEPTH_CAP = 10
_MAX_CONSECUTIVE_POLL_FAILURES = 5
"""Status polls that may fail in a row before the wait gives up."""

JOB_SUCCESS_STATES = frozenset({"completed"})
JOB_FAILURE_STATES = frozenset({"failed", "cancelled", "reverted", "invalid"})
JOB_PENDING_STATES = frozenset({"pending", "running"})


def _read_manifest(archive: zipfile.ZipFile) -> str:
    with archive.open(_MANIFEST_ENTRY) as handle:
        data = handle.read(_MANIFEST_MAX_BYTES + 1)
    if len(data) > _MANIFEST_MAX_BYTES:
        raise AdminOperationError(
            f"Transport archive {_MANIFEST_ENTRY} exceeds {_MANIFEST_MAX_BYTES} bytes; "
            "refusing to read it"
        )
    return data.decode("utf-8", errors="replace")


def _parse_properties(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "!")) or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def _inspect_archive(payload: bytes | BinaryIO) -> tuple[tuple[str, ...], dict[str, str]]:
    # Only BadZipFile was caught, and only around the constructor; an
    # encrypted, truncated or oddly compressed manifest escaped as a stdlib
    # error, and nothing bounded the entry count.
    with _readable_archive("Transport archive"):
        archive = _open_archive(
            payload, label="Transport archive", max_entries=_ARCHIVE_MAX_ENTRIES
        )
        with archive:
            names = tuple(archive.namelist())
            if _MANIFEST_ENTRY not in names:
                if _BUNDLE_MANIFEST_ENTRY in names:
                    raise AdminOperationError(
                        "This ZIP is an SDK configuration bundle, not a transport archive; "
                        "import it with admin.config.import_bundle()"
                    )
                raise AdminOperationError(f"Transport archive is missing {_MANIFEST_ENTRY}")
            manifest = _parse_properties(_read_manifest(archive))
    return names, manifest


class TransportArchive:
    """A SAS Visual Investigator transport ZIP (``exportAll`` output).

    The payload is validated on construction: it must be a readable ZIP with a
    ``manifest.properties`` entry. Nothing is extracted to disk.

    Args:
        payload: Raw transport ZIP bytes.

    Raises:
        AdminOperationError: If the payload is not a ZIP, is an SDK
            configuration bundle, or lacks ``manifest.properties``.
    """

    __slots__ = ("_entries", "_manifest", "_payload")

    def __init__(self, payload: bytes) -> None:
        """Validate and wrap raw transport ZIP bytes.

        Args:
            payload: Raw transport ZIP bytes.

        Raises:
            AdminOperationError: If the payload is not a valid transport archive.
        """
        data = bytes(payload)
        entries, manifest = _inspect_archive(data)
        self._payload = data
        self._entries = entries
        self._manifest = manifest

    def __repr__(self) -> str:
        """Return a debug representation."""
        return (
            f"TransportArchive(entries={self.entry_count}, bytes={self.byte_size}, "
            f"system_version={self.system_version!r})"
        )

    def __eq__(self, other: object) -> bool:
        """Compare two archives by payload bytes."""
        if not isinstance(other, TransportArchive):
            return NotImplemented
        return self._payload == other._payload

    def __hash__(self) -> int:
        """Hash the archive by its payload digest."""
        return hash(self.sha256)

    @classmethod
    def from_zip(
        cls,
        source: str | PathLike[str] | bytes | BinaryIO,
        *,
        max_bytes: int | None = None,
    ) -> TransportArchive:
        """Load a transport archive from a path, raw bytes, or binary file.

        Args:
            source: Transport ZIP as a path, raw bytes, or binary file object.
            max_bytes: Largest source to read, in bytes. Defaults to 256 MiB.
                ``client.admin.config.load_archive`` passes the client's
                ``max_response_bytes`` when that is larger, so a client loads
                whatever it could have exported.

        Returns:
            The validated ``TransportArchive``.

        Raises:
            AdminOperationError: If the source is not a valid transport archive,
                is larger than ``max_bytes``, cannot be read from its path, or
                is corrupt, encrypted or otherwise unreadable.
        """
        # The archive's manifest was already bounded, but the
        # compressed source it is read from was not; a path pointing at an
        # arbitrarily large file was read whole first.
        # The bound was a constant below what export_all accepts, so the
        # SDK refused archives it had just exported. The read stays bounded;
        # the caller can now say by how much.
        with _readable_archive("Transport archive"):
            data = _read_binary_source(
                source,
                max_bytes=_ARCHIVE_MAX_SOURCE_BYTES if max_bytes is None else max_bytes,
                label="Transport archive",
            )
        return cls(data)

    @property
    def byte_size(self) -> int:
        """The size of the transport ZIP in bytes."""
        return len(self._payload)

    @property
    def sha256(self) -> str:
        """The hex-encoded SHA-256 digest of the transport ZIP."""
        return hashlib.sha256(self._payload).hexdigest()

    @property
    def entries(self) -> tuple[str, ...]:
        """Every entry name in the ZIP, in archive order."""
        return self._entries

    @property
    def entry_count(self) -> int:
        """The number of file entries in the ZIP (directories excluded)."""
        return sum(1 for name in self._entries if not name.endswith("/"))

    @property
    def system_version(self) -> str | None:
        """The exporting tenant's Visual Investigator version, if recorded."""
        return self._manifest.get(_SYSTEM_VERSION_KEY) or None

    @property
    def manifest(self) -> dict[str, str]:
        """A copy of the parsed ``manifest.properties`` key/value pairs."""
        return dict(self._manifest)

    @property
    def services(self) -> dict[str, int]:
        """File-entry counts per configuration provider (top-level folder)."""
        counts: Counter[str] = Counter()
        for name in self._entries:
            if name.endswith("/") or "/" not in name:
                continue
            counts[name.split("/", 1)[0]] += 1
        return dict(sorted(counts.items()))

    def summary(self) -> dict[str, int]:
        """Return file-entry counts per folder, e.g. ``{"svi-datahub/documents": 136}``.

        Returns:
            Mapping of folder path to the number of files directly inside it.
            Top-level files are counted under ``"."``.
        """
        counts: Counter[str] = Counter()
        for name in self._entries:
            if name.endswith("/"):
                continue
            folder = name.rsplit("/", 1)[0] if "/" in name else "."
            counts[folder] += 1
        return dict(sorted(counts.items()))

    def raw_bytes(self) -> bytes:
        """Return a copy of the raw transport ZIP bytes."""
        return bytes(self._payload)

    def save_zip(self, path: str | PathLike[str], *, overwrite: bool = False) -> None:
        """Write the transport ZIP to ``path``.

        Args:
            path: Destination file path.
            overwrite: Replace an existing file when ``True``; otherwise a
                pre-existing file raises ``FileExistsError``.

        Raises:
            FileExistsError: If ``path`` exists and ``overwrite`` is ``False``.
        """
        _write_path(path, self._payload, overwrite=overwrite)

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable summary of the archive."""
        return {
            "format": TRANSPORT_ARCHIVE_FORMAT,
            "byte_size": self.byte_size,
            "sha256": self.sha256,
            "system_version": self.system_version,
            "entry_count": self.entry_count,
            "services": cast(JsonObject, self.services),
        }


@dataclass(frozen=True)
class TransportImportResult:
    """Outcome of a transport ``importAll`` call.

    A 200 response carries the provider counts and messages directly. A 202
    response means the server queued a job: ``job_url`` points at it, and when
    the SDK waited for it, ``job_status`` and ``job`` hold the final state.
    """

    status_code: int
    accepted: bool = False
    job_url: str | None = None
    job_status: str | None = None
    job: Any = None
    components_invoked: int | None = None
    components_successful: int | None = None
    component_responses: Mapping[str, Any] = field(default_factory=dict)
    translated_messages: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    raw: Any = None

    def __repr__(self) -> str:
        """Return a compact debug representation."""
        state = "pending" if self.pending else ("ok" if self.success else "failed")
        return f"TransportImportResult(status_code={self.status_code}, {state})"

    @property
    def pending(self) -> bool:
        """Whether the server accepted the import as a job that has not finished."""
        if not self.accepted:
            return False
        return self.job_status not in JOB_SUCCESS_STATES | JOB_FAILURE_STATES

    @property
    def failed_components(self) -> int | None:
        """How many providers failed, when the server reported both counts."""
        if self.components_invoked is None or self.components_successful is None:
            return None
        return max(self.components_invoked - self.components_successful, 0)

    @property
    def success(self) -> bool:
        """Whether the import finished and every configuration provider succeeded."""
        if self.accepted:
            return self.job_status in JOB_SUCCESS_STATES
        # A synchronous result only proves success when the server
        # reported both provider counts. A 200 from a proxy or an error page
        # carries neither, and treating "no counts" as "no failures" would
        # report an import that never ran as a clean one.
        if self.failed_components is None:
            return False
        return not self.translated_messages and not self.failed_components

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable summary of the import."""
        return {
            "success": self.success,
            "pending": self.pending,
            "status_code": self.status_code,
            "job_url": self.job_url,
            "job_status": self.job_status,
            "components_invoked": self.components_invoked,
            "components_successful": self.components_successful,
            "translated_messages": list(self.translated_messages),
            "warnings": list(self.warnings),
        }

    def raw_dict(self) -> dict[str, object]:
        """Return the summary plus the full provider responses and job payload."""
        return {
            **self.to_dict(),
            "component_responses": dict(self.component_responses),
            "job": self.job,
            "response": self.raw,
        }


def _positive_seconds(name: str, value: float) -> float:
    # Reliability invariant: timeouts are never None, zero, negative or NaN.
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{name} must be a positive number of seconds; got {value!r}")
    seconds = float(value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError(f"{name} must be a positive number of seconds; got {value!r}")
    return seconds


def _response_json(response: httpx2.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return None


def _string_tuple(value: Any) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value,)
    if isinstance(value, Sequence):
        return tuple(str(item) for item in value if item is not None)
    return ()


def _optional_int(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return int(value)


def _http_error(response: httpx2.Response, action: str) -> AdminOperationError:
    """Map a failed transport response onto the admin error family.

    The message, details, error code and remediation all come from the
    one shared parser in :mod:`sasvi.errors` now, so every raw-HTTP site in the
    SDK reads an error body the same way.
    """
    return cast(
        AdminOperationError,
        _http_status_error(
            "admin",
            f"transport {action}",
            status_code=response.status_code,
            content=response.content,
        ),
    )


def _check_counts(result: TransportImportResult) -> None:
    """Refuse provider counts that cannot describe a real import.

    Args:
        result: The synchronous import result.

    Raises:
        ConfigurationImportError: When a count is negative or more providers
            succeeded than were invoked. The outcome is unknown.
    """
    # failed_components clamps at zero, so counts of (-1, -1) or 1
    # invoked and 2 successful certified a successful import.
    invoked, successful = result.components_invoked, result.components_successful
    if invoked is None or successful is None:
        return
    if invoked < 0 or successful < 0 or successful > invoked:
        raise ConfigurationImportError(
            f"Transport import reported {successful} of {invoked} providers successful, "
            "which cannot describe a real import; the outcome is unknown",
            result=result,
            status_code=result.status_code,
            outcome_unknown=True,
            remediation="Inspect the tenant configuration before re-running the import.",
        )


def _snapshot_result(status_code: int, payload: Any) -> TransportImportResult:
    body = payload if isinstance(payload, Mapping) else {}
    responses = body.get("componentServiceResponses")
    return TransportImportResult(
        status_code=status_code,
        components_invoked=_optional_int(body.get("numberComponentServicesInvoked")),
        components_successful=_optional_int(body.get("numberComponentServicesSuccessful")),
        component_responses=dict(responses) if isinstance(responses, Mapping) else {},
        translated_messages=_string_tuple(body.get("translatedMessages")),
        warnings=_string_tuple(body.get("warnings")),
        raw=payload,
    )


def _snapshot_failure(result: TransportImportResult) -> ConfigurationImportError:
    failed = result.failed_components
    if failed:
        summary = (
            f"{failed} of {result.components_invoked} configuration providers failed to import"
        )
    elif failed is None and not result.translated_messages:
        summary = (
            "the transport service response did not report the "
            "numberComponentServicesInvoked/numberComponentServicesSuccessful counts"
        )
    else:
        summary = "the transport service reported import errors"
    # Complete failure detail: every translated message, not just the first.
    return ConfigurationImportError(
        f"Transport import failed: {summary}",
        result=result,
        status_code=result.status_code,
        details=result.translated_messages,
        raw=result.raw,
    )


def _task_messages(tasks: Any, depth: int = 0) -> list[str]:
    if depth >= _TASK_DEPTH_CAP or not isinstance(tasks, Sequence) or isinstance(tasks, str):
        return []
    messages: list[str] = []
    for task in tasks:
        if not isinstance(task, Mapping):
            continue
        status = str(task.get("status") or "").lower()
        message = task.get("message")
        if message and status not in JOB_SUCCESS_STATES:
            name = task.get("name") or task.get("id") or "task"
            messages.append(f"{name} ({status or 'unknown'}): {message}")
        messages.extend(_task_messages(task.get("tasks"), depth + 1))
    return messages


class _JobWait:
    """Deadline, poll cap and failure count for one wait on an import job.

    The sync and async waits share this so they cannot drift apart.

    Args:
        submitted: The accepted import, with ``job_url`` set.
        timeout: Overall budget for the wait, in seconds.
        poll_interval: Base seconds between status checks.
    """

    def __init__(
        self, submitted: TransportImportResult, *, timeout: float, poll_interval: float
    ) -> None:
        """Start the clock for one wait.

        Args:
            submitted: The accepted import, with ``job_url`` set.
            timeout: Overall budget for the wait, in seconds.
            poll_interval: Base seconds between status checks.
        """
        self.submitted = submitted
        self.job_url = cast(str, submitted.job_url)
        self._timeout = timeout
        self._interval = poll_interval
        self._deadline = time.monotonic() + timeout
        # The job poll is bounded twice over, by a monotonic deadline and
        # by a hard cap on the number of status requests, so a job that never
        # reaches a terminal state cannot hold the caller forever.
        self.max_polls = math.ceil(timeout / poll_interval) + 1
        self._failures = 0
        self._last_failure: SVIError | None = None

    def remaining(self) -> float:
        """Return the seconds left in the overall budget."""
        return self._deadline - time.monotonic()

    def pause(self) -> float:
        """Return how long to sleep before the next poll, clipped to the budget."""
        return max(min(_jittered(self._interval), self.remaining()), 0.0)

    def succeeded(self) -> None:
        """Record a status poll that got an answer."""
        self._failures = 0
        self._last_failure = None

    def failed(self, failure: SVIError) -> None:
        """Record a status poll that got no usable answer.

        Args:
            failure: The network error, or the error built from a 5xx response.

        Raises:
            ConfigurationImportError: After five failures in a row. It carries
                the submitted result, so the job URL survives.
        """
        self._failures += 1
        self._last_failure = failure
        # One timed-out poll used to end the wait with a bare
        # NetworkError and no result, while the import ran on for minutes.
        logger.warning(
            "Transport import job status check failed (%d in a row, giving up at %d): %s. "
            "The import keeps running on the server; job %s",
            self._failures,
            _MAX_CONSECUTIVE_POLL_FAILURES,
            failure,
            safe_url(self.job_url),
        )
        if self._failures >= _MAX_CONSECUTIVE_POLL_FAILURES:
            raise ConfigurationImportError(
                f"Transport import job status check failed {self._failures} times in a row "
                f"({failure}); the import may still be running on the server. Check "
                f"{self.job_url}, or pass it to admin.transport.wait_for_import(), before "
                "re-running the import.",
                result=self.submitted,
                status_code=failure.status_code,
                error_code=failure.error_code,
                details=failure.details,
                raw=failure.raw,
                outcome_unknown=True,
            ) from failure

    def timed_out(self) -> ConfigurationImportError:
        """Build the error for a job that outlived the budget."""
        last = f" The last status check failed: {self._last_failure}." if self._last_failure else ""
        error = ConfigurationImportError(
            f"Transport import job did not finish within {self._timeout:g}s; it may still be "
            f"running on the server. Check {self.job_url} later, or pass it to "
            f"admin.transport.wait_for_import().{last}",
            result=self.submitted,
            status_code=self.submitted.status_code,
            outcome_unknown=True,
        )
        error.__cause__ = self._last_failure
        return error


class TransportService(_AdminServiceBase):
    """Export and import complete Visual Investigator configurations.

    Available as ``client.admin.transport``. Both operations move the whole
    solution: there is no per-object selection and no validation-only import.
    Import is an upsert by natural key, as SAS documents for the Transport
    service's merge import: objects whose natural key matches are replaced,
    new ones are added, and existing objects missing from the archive are
    left alone.

    Args:
        transport_api: Generated Transport API namespace, or ``None`` when the
            client was built without it.
    """

    def __init__(self, *, transport_api: Any | None) -> None:
        """Bind the service to a generated Transport API namespace.

        Args:
            transport_api: Generated Transport API namespace, or ``None``.
        """
        super().__init__(api=transport_api)

    # --- plumbing ---------------------------------------------------------

    def _generated_client(self) -> Any:
        if self._api is None:
            raise AdminOperationError(
                "The transport API is not configured on this client",
                remediation="Build the client with SVIClient so client.api.transport exists.",
            )
        return cast(Any, self._api)._client

    def _service_url(self) -> str:
        generated = self._generated_client()
        return str(getattr(generated, "_base_url", "") or "")

    def _resolve_job_url(self, location: str) -> str:
        service_url = self._service_url()
        target = httpx2.URL(service_url).join(location) if service_url else httpx2.URL(location)
        # The Location header comes from the server and the job GET
        # carries our bearer token. A compromised or misconfigured upstream
        # could point it at another host to harvest credentials, so only the
        # origin the token was already sent to is accepted.
        if _origin(target) != _origin(service_url):
            raise AuthConfigurationError(
                "Transport import job Location points at a different origin than the "
                "transport service; refusing to send credentials there.",
                details=(str(target.copy_with(query=None, fragment=None)),),
            )
        return str(target)

    def _response_cap(self) -> int | None:
        """Return this client's ``max_response_bytes``, when it has one."""
        if self._api is None:
            return None
        return response_cap(self._generated_client())

    def _max_source_bytes_or(self, default: int) -> int:
        """Return the largest source a loader should read, never below ``default``.

        As large as the response cap, so what this client exported is
        something it can load again.

        Args:
            default: The loader's own cap.
        """
        cap = self._response_cap()
        return default if cap is None else max(cap, default)

    def _max_source_bytes(self) -> int:
        """Return the largest transport archive this client loads."""
        return self._max_source_bytes_or(_ARCHIVE_MAX_SOURCE_BYTES)

    def _archive_bytes(
        self, source: TransportArchive | str | PathLike[str] | bytes | BinaryIO
    ) -> bytes:
        archive = (
            source
            if isinstance(source, TransportArchive)
            else TransportArchive.from_zip(source, max_bytes=self._max_source_bytes())
        )
        return archive.raw_bytes()

    @staticmethod
    def _export_target(to_path: str | PathLike[str], *, overwrite: bool) -> Path:
        target = Path(to_path)
        if not overwrite and os.path.lexists(target):
            # A courtesy check, so a multi-minute export is not downloaded only
            # to be refused. The writer's atomic "create or refuse" still
            # decides; this one can lose a race and that is fine.
            raise FileExistsError(f"{target} already exists; pass overwrite=True to replace it")
        # The parent directory was created here, before any request, so
        # a preview or a refused export left an empty directory tree behind.
        # It is created once the server has answered 200, in `_stream_export`.
        return target

    @staticmethod
    def _export_failure(status_code: int, body: bytes) -> Exception:
        """Build the error for a refused streamed export, before any of it is written."""
        return _http_status_error(
            "admin", "transport export", status_code=status_code, content=body
        )

    @staticmethod
    def _finish_streamed_file(handle: BinaryIO) -> None:
        """Check that what was streamed is a transport archive, before it is placed."""
        handle.flush()
        handle.seek(0)
        _inspect_archive(handle)

    def _stream_export(self, target: Path, *, seconds: float, overwrite: bool) -> Path:
        # A `hasattr(client, "stream")` branch buffered the response for
        # "the preview client". Every real client streams (RetryingClient is an
        # httpx2.Client, and `send` hands the preview its stub), so the branch
        # ran only for test fakes and the helper it called was dead code.
        # The export streamed through the hardened client by hand, beside
        # the generated operation, which buffered the archive. The generator now
        # emits a stream variant; _streaming applies the response cap and maps
        # transport failures, which a stream skips.
        client = self._generated_client()
        try:
            with _call_timeout(seconds):
                with checked_stream(
                    lambda: _export_all_op.stream(client=client),
                    method="POST",
                    url=_EXPORT_PATH,
                    max_bytes=response_cap(client),
                    failure=self._export_failure,
                ) as body:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with open_private_file(target, overwrite=overwrite) as handle:
                        for chunk in body.iter_bytes():
                            handle.write(chunk)
                        self._finish_streamed_file(handle)
        except FileExistsError as exc:
            raise FileExistsError(
                f"{target} already exists; pass overwrite=True to replace it"
            ) from exc
        return target

    async def _stream_export_async(self, target: Path, *, seconds: float, overwrite: bool) -> Path:
        client = self._generated_client()
        try:
            with _call_timeout(seconds):
                async with checked_stream_async(
                    lambda: _export_all_op.stream_async(client=client),
                    method="POST",
                    url=_EXPORT_PATH,
                    max_bytes=response_cap(client),
                    failure=self._export_failure,
                ) as body:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with open_private_file(target, overwrite=overwrite) as handle:
                        async for chunk in body.iter_bytes_async():
                            handle.write(chunk)
                        self._finish_streamed_file(handle)
        except FileExistsError as exc:
            raise FileExistsError(
                f"{target} already exists; pass overwrite=True to replace it"
            ) from exc
        return target

    @staticmethod
    def _export_result(response: httpx2.Response) -> TransportArchive:
        if response.status_code != 200:
            raise _http_error(response, "export")
        return TransportArchive(response.content)

    def _submit_result(self, response: httpx2.Response) -> TransportImportResult:
        if response.status_code == 202:
            location = response.headers.get("Location")
            if not location:
                raise ConfigurationImportError(
                    "Transport import was accepted (202) but the server returned no job "
                    "Location to track it",
                    result=TransportImportResult(status_code=202, accepted=True),
                    status_code=202,
                    # The server accepted the import; it may be running.
                    outcome_unknown=True,
                )
            job_url = self._resolve_job_url(location)
            logger.info("Transport import queued as job %s", safe_url(job_url))
            return TransportImportResult(
                status_code=202,
                accepted=True,
                job_url=job_url,
                raw=_response_json(response),
            )
        if response.status_code != 200:
            raise _http_error(response, "import")
        body = _response_json(response)
        if not isinstance(body, Mapping):
            # An HTML sign-in or proxy page can answer 200. It is not an
            # import result, so it must never be reported as a successful import.
            content_type = response.headers.get("Content-Type", "")
            raise ConfigurationImportError(
                "Transport import returned HTTP 200 but the body is not a JSON import "
                f"result (Content-Type {content_type or '(none)'!r}); the import outcome "
                "is unknown",
                result=TransportImportResult(status_code=200),
                status_code=200,
                outcome_unknown=True,
                remediation=(
                    "Check for a proxy or sign-in page in front of svi-transport, then "
                    "inspect the tenant configuration before re-running the import."
                ),
            )
        result = _snapshot_result(200, body)
        _check_counts(result)
        if not result.success:
            raise _snapshot_failure(result)
        return result

    @staticmethod
    def _job_result(
        response: httpx2.Response, submitted: TransportImportResult
    ) -> TransportImportResult | None:
        """Return the final result, ``None`` to keep polling, or raise on failure."""
        if response.status_code != 200:
            http_error = _http_error(response, "import job status")
            # The import is already running server-side. A bare HTTP error
            # without the job URL invites the caller to submit the whole import
            # again while the first one is still writing configuration.
            raise ConfigurationImportError(
                f"Transport import job status check failed ({http_error}); the import "
                f"may still be running on the server. Check {submitted.job_url} before "
                "re-running it.",
                result=submitted,
                status_code=http_error.status_code,
                error_code=http_error.error_code,
                details=http_error.details,
                raw=http_error.raw,
                outcome_unknown=True,
            ) from http_error
        job = _response_json(response)
        status = str(job.get("status") or "").lower() if isinstance(job, Mapping) else ""
        current = replace(submitted, job=job, job_status=status or None)
        if status in JOB_SUCCESS_STATES:
            return current
        if status in JOB_PENDING_STATES:
            return None
        job_map = job if isinstance(job, Mapping) else {}
        details = tuple(_task_messages(job_map.get("tasks")))
        message = job_map.get("message")
        if status in JOB_FAILURE_STATES:
            reason = f": {message}" if message else ""
            raise ConfigurationImportError(
                f"Transport import job {status}{reason}",
                result=current,
                status_code=response.status_code,
                details=details,
                raw=job,
            )
        # No silent spinning on a state this client does not understand.
        # These four failures said the import was a known failure,
        # although the message itself says it may still be running. The flag a
        # program reads now agrees with the message.
        raise ConfigurationImportError(
            f"Transport import job reported an unrecognised status {status or '(none)'!r}; "
            f"the import may still be running. Check {submitted.job_url}.",
            result=current,
            status_code=response.status_code,
            details=details,
            raw=job,
            outcome_unknown=True,
        )

    def _job_wait(
        self,
        result_or_job_url: TransportImportResult | str,
        *,
        timeout: float,
        poll_interval: float,
    ) -> _JobWait | None:
        """Validate a wait request. ``None`` means there is nothing to wait for."""
        seconds = _positive_seconds("timeout", timeout)
        interval = _positive_seconds("poll_interval", poll_interval)
        if isinstance(result_or_job_url, TransportImportResult):
            submitted = result_or_job_url
            if not submitted.pending:
                return None
            if not submitted.job_url:
                raise ConfigurationImportError(
                    "This transport import result has no job_url to wait on",
                    result=submitted,
                    status_code=submitted.status_code,
                )
            job_url = submitted.job_url
        else:
            job_url = str(result_or_job_url)
            submitted = TransportImportResult(status_code=202, accepted=True)
        # A URL the caller saved, or one on a result they built, gets the
        # same origin lock as a Location header. The poll carries the bearer token.
        submitted = replace(submitted, job_url=self._resolve_job_url(job_url))
        return _JobWait(submitted, timeout=seconds, poll_interval=interval)

    def _poll_outcome(
        self, wait: _JobWait, response: httpx2.Response
    ) -> TransportImportResult | None:
        """Return the final result, or ``None`` to poll again."""
        if response.status_code >= 500:
            # A 5xx on the status route says nothing about the job.
            wait.failed(_http_error(response, "import job status"))
            return None
        final = self._job_result(response, wait.submitted)
        wait.succeeded()
        return final

    # --- export -----------------------------------------------------------

    @overload
    def export_all(
        self,
        *,
        timeout: float = ...,
        to_path: None = None,
        overwrite: bool = ...,
    ) -> TransportArchive: ...

    @overload
    def export_all(
        self,
        *,
        timeout: float = ...,
        to_path: str | PathLike[str],
        overwrite: bool = ...,
    ) -> Path: ...

    def export_all(
        self,
        *,
        timeout: float = DEFAULT_EXPORT_TIMEOUT_SECONDS,
        to_path: str | PathLike[str] | None = None,
        overwrite: bool = False,
    ) -> TransportArchive | Path:
        """Export the tenant's complete configuration as a transport archive.

        Args:
            timeout: Per-request timeout in seconds. Large solutions produce
                archives of tens of megabytes, so the default is generous.
            to_path: Stream the archive to this file instead of returning it.
                Memory use stays at one chunk whatever the archive size. The
                file is written ``0600`` through a temporary file and moved
                into place once it has been checked, so a failed export leaves
                nothing behind and an existing file intact.
            overwrite: With ``to_path``, replace an existing file. Otherwise an
                existing file raises ``FileExistsError``.

        Returns:
            The validated transport archive, or the path written when
            ``to_path`` is given.

        Raises:
            ValueError: If ``timeout`` is not a positive number.
            AdminOperationError: If the server rejects the export or returns
                something that is not a transport archive.
            AdminNotFoundError: If the tenant has no ``svi-transport`` service.
            ResponseTooLargeError: If the archive exceeds ``max_response_bytes``.
                The cap applies to a streamed export too.
            FileExistsError: If ``to_path`` exists and ``overwrite`` is ``False``.
            OSError: If ``to_path`` is a symbolic link or cannot be written.
            NetworkError: If the request failed before a complete response
                arrived. This endpoint is a POST, so it is never retried.
                Inspect ``outcome_unknown`` before resending.
        """
        # A transport failure reached the caller as a bare httpx2 exception.
        seconds = _positive_seconds("timeout", timeout)
        if to_path is not None:
            # The buffered path holds the archive twice while the chunks
            # are joined. A large solution's export does not need to be in
            # memory at all when the caller only wants it on disk.
            return self._stream_export(
                self._export_target(to_path, overwrite=overwrite),
                seconds=seconds,
                overwrite=overwrite,
            )
        # The buffered export and the import went around the generated
        # operations by hand, for their long timeouts and Accept headers. Both
        # are generated now (_call_timeout, patches P-60 and P-61), and the
        # reply's status, body and headers are read whatever the binding parsed.
        client = self._generated_client()
        with _call_timeout(seconds):
            reply = generated_reply(
                lambda: _export_all_op.sync_detailed(client=client), _transport_errors
            )
        return self._export_result(reply.as_response())

    @overload
    async def export_all_async(
        self,
        *,
        timeout: float = ...,
        to_path: None = None,
        overwrite: bool = ...,
    ) -> TransportArchive: ...

    @overload
    async def export_all_async(
        self,
        *,
        timeout: float = ...,
        to_path: str | PathLike[str],
        overwrite: bool = ...,
    ) -> Path: ...

    async def export_all_async(
        self,
        *,
        timeout: float = DEFAULT_EXPORT_TIMEOUT_SECONDS,
        to_path: str | PathLike[str] | None = None,
        overwrite: bool = False,
    ) -> TransportArchive | Path:
        """Async variant of :meth:`export_all`.

        Args:
            timeout: Per-request timeout in seconds.
            to_path: Stream the archive to this file instead of returning it.
                File writes block the event loop for one chunk at a time.
            overwrite: With ``to_path``, replace an existing file.

        Returns:
            The validated transport archive, or the path written when
            ``to_path`` is given.

        Raises:
            ValueError: If ``timeout`` is not a positive number.
            AdminOperationError: If the server rejects the export or returns
                something that is not a transport archive.
            AdminNotFoundError: If the tenant has no ``svi-transport`` service.
            ResponseTooLargeError: If the archive exceeds ``max_response_bytes``.
            FileExistsError: If ``to_path`` exists and ``overwrite`` is ``False``.
            OSError: If ``to_path`` is a symbolic link or cannot be written.
            NetworkError: If the request failed before a complete response
                arrived. This endpoint is a POST, so it is never retried.
                Inspect ``outcome_unknown`` before resending.
        """
        # See export_all.
        seconds = _positive_seconds("timeout", timeout)
        if to_path is not None:
            return await self._stream_export_async(
                self._export_target(to_path, overwrite=overwrite),
                seconds=seconds,
                overwrite=overwrite,
            )
        client = self._generated_client()
        with _call_timeout(seconds):
            reply = await generated_reply_async(
                lambda: _export_all_op.asyncio_detailed(client=client), _transport_errors
            )
        return self._export_result(reply.as_response())

    # --- import -----------------------------------------------------------

    def import_all(
        self,
        source: TransportArchive | str | PathLike[str] | bytes | BinaryIO,
        *,
        wait: bool = True,
        timeout: float = DEFAULT_IMPORT_TIMEOUT_SECONDS,
        poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
    ) -> TransportImportResult:
        """Import a complete transport archive into the tenant.

        This writes configuration in one step with no dry run. Export the
        target tenant first if you may need to roll back.

        Args:
            source: Transport archive, ZIP path, ZIP bytes, or binary file. It
                is validated locally before anything is sent.
            wait: When the server queues the import as a job (HTTP 202), poll
                it until it finishes. With ``False`` the result is returned at
                once with ``pending=True`` and ``job_url`` set; pass it to
                :meth:`wait_for_import` later.
            timeout: Upload timeout, and the overall budget for job polling,
                in seconds.
            poll_interval: Base seconds between job status checks (jittered).

        Returns:
            The import result. ``success`` is ``True`` only when every
            configuration provider imported without errors.

        Raises:
            ValueError: If ``timeout`` or ``poll_interval`` is not positive.
            AdminOperationError: If the archive is invalid locally or the server
                rejects the request.
            ConfigurationImportError: If providers report errors, a
                synchronous response is not a complete import result, the job
                fails, a job status request is rejected, or the job does not
                finish within ``timeout``. The exception's ``result`` carries
                every provider message, or the submitted job and its URL. Five
                status requests in a row without an answer end the wait the
                same way.
            AuthConfigurationError: If the job ``Location`` points at another
                origin.
            NetworkError: If the upload failed before a complete response
                arrived. It is a POST, so it is never retried.
        """
        # One failed status poll lost a running import job. See export_all.
        seconds = _positive_seconds("timeout", timeout)
        interval = _positive_seconds("poll_interval", poll_interval)
        payload = self._archive_bytes(source)
        client = self._generated_client()
        with _call_timeout(seconds):
            reply = generated_reply(
                lambda: _import_all_op.sync_detailed(client=client, body=_zip_body(payload)),
                _transport_errors,
            )
        submitted = self._submit_result(reply.as_response())
        if not submitted.accepted or not wait:
            return submitted
        return self.wait_for_import(submitted, timeout=seconds, poll_interval=interval)

    async def import_all_async(
        self,
        source: TransportArchive | str | PathLike[str] | bytes | BinaryIO,
        *,
        wait: bool = True,
        timeout: float = DEFAULT_IMPORT_TIMEOUT_SECONDS,
        poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
    ) -> TransportImportResult:
        """Async variant of :meth:`import_all`.

        Args:
            source: Transport archive, ZIP path, ZIP bytes, or binary file.
            wait: Poll a queued (HTTP 202) import job until it finishes.
            timeout: Upload timeout, and the overall job-polling budget, in seconds.
            poll_interval: Base seconds between job status checks (jittered).

        Returns:
            The import result.

        Raises:
            ValueError: If ``timeout`` or ``poll_interval`` is not positive.
            AdminOperationError: If the archive is invalid locally or the server
                rejects the request.
            ConfigurationImportError: If providers report errors, a
                synchronous response is not a complete import result, the job
                fails, a job status request is rejected, or the job does not
                finish within ``timeout``. Five status requests in a row
                without an answer end the wait the same way.
            AuthConfigurationError: If the job ``Location`` points at another
                origin.
            NetworkError: If the upload failed before a complete response
                arrived. It is a POST, so it is never retried.
        """
        # See import_all.
        seconds = _positive_seconds("timeout", timeout)
        interval = _positive_seconds("poll_interval", poll_interval)
        payload = self._archive_bytes(source)
        client = self._generated_client()
        with _call_timeout(seconds):
            reply = await generated_reply_async(
                lambda: _import_all_op.asyncio_detailed(client=client, body=_zip_body(payload)),
                _transport_errors,
            )
        submitted = self._submit_result(reply.as_response())
        if not submitted.accepted or not wait:
            return submitted
        return await self.wait_for_import_async(submitted, timeout=seconds, poll_interval=interval)

    def wait_for_import(
        self,
        result_or_job_url: TransportImportResult | str,
        *,
        timeout: float = DEFAULT_IMPORT_TIMEOUT_SECONDS,
        poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
    ) -> TransportImportResult:
        """Wait for a queued transport import job to finish.

        Use it to pick up an import started with ``wait=False``, or one whose
        wait ended early: every ``ConfigurationImportError`` from a wait carries
        the submitted result, and its ``job_url``, on ``.result``.

        A status check that fails with a network error, a timeout or a 5xx is
        logged at WARNING and tried again at the next interval. Five failures
        in a row end the wait. A 4xx ends it at once.

        Args:
            result_or_job_url: The pending result from :meth:`import_all`, or a
                saved ``job_url``. A URL must be on the transport service's
                origin. A result that is not pending is returned unchanged.
            timeout: Overall budget for the wait, in seconds. Each status
                request is capped at what is left of it.
            poll_interval: Base seconds between status checks (jittered).

        Returns:
            The finished import result, with ``job_status`` and ``job`` set.

        Raises:
            ValueError: If ``timeout`` or ``poll_interval`` is not positive.
            ConfigurationImportError: If the job fails, reports a status this
                client does not know, a status request is rejected, five status
                requests in a row get no answer, or the job does not finish
                within ``timeout``. ``result`` always carries ``job_url``.
            AuthConfigurationError: If the job URL points at another origin.
        """
        wait = self._job_wait(result_or_job_url, timeout=timeout, poll_interval=poll_interval)
        if wait is None:
            return cast(TransportImportResult, result_or_job_url)
        client = self._generated_client().get_httpx_client()
        for _ in range(wait.max_polls):
            if wait.remaining() <= 0:
                break
            try:
                with _request_budget(wait.remaining()):
                    response = client.request("GET", wait.job_url, headers={"Accept": _JOB_ACCEPT})
            except TransientError as exc:
                wait.failed(exc)
            else:
                final = self._poll_outcome(wait, response)
                if final is not None:
                    return final
            time.sleep(wait.pause())
        raise wait.timed_out()

    async def wait_for_import_async(
        self,
        result_or_job_url: TransportImportResult | str,
        *,
        timeout: float = DEFAULT_IMPORT_TIMEOUT_SECONDS,
        poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
    ) -> TransportImportResult:
        """Async variant of :meth:`wait_for_import`.

        Args:
            result_or_job_url: The pending result from :meth:`import_all_async`,
                or a saved ``job_url`` on the transport service's origin.
            timeout: Overall budget for the wait, in seconds.
            poll_interval: Base seconds between status checks (jittered).

        Returns:
            The finished import result.

        Raises:
            ValueError: If ``timeout`` or ``poll_interval`` is not positive.
            ConfigurationImportError: If the job fails, a status request is
                rejected, five status requests in a row get no answer, or the
                job does not finish within ``timeout``. ``result`` always
                carries ``job_url``.
            AuthConfigurationError: If the job URL points at another origin.
        """
        wait = self._job_wait(result_or_job_url, timeout=timeout, poll_interval=poll_interval)
        if wait is None:
            return cast(TransportImportResult, result_or_job_url)
        client = self._generated_client().get_async_httpx_client()
        for _ in range(wait.max_polls):
            if wait.remaining() <= 0:
                break
            try:
                with _request_budget(wait.remaining()):
                    response = await client.request(
                        "GET", wait.job_url, headers={"Accept": _JOB_ACCEPT}
                    )
            except TransientError as exc:
                wait.failed(exc)
            else:
                final = self._poll_outcome(wait, response)
                if final is not None:
                    return final
            await asyncio.sleep(wait.pause())
        raise wait.timed_out()


__all__ = [
    "DEFAULT_EXPORT_TIMEOUT_SECONDS",
    "DEFAULT_IMPORT_TIMEOUT_SECONDS",
    "DEFAULT_POLL_INTERVAL_SECONDS",
    "TRANSPORT_ARCHIVE_FORMAT",
    "TransportArchive",
    "TransportImportResult",
    "TransportService",
]

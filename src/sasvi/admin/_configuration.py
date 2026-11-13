# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""SAND/alerts configuration packages, bundles, and the alerts package service."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import logging
import zipfile
import zlib
from collections.abc import Generator, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from os import PathLike
from typing import TYPE_CHECKING, Any, BinaryIO, cast

from .._generated.sand.models.configuration import Configuration as SandConfiguration
from .._service_utils import pythonize
from .._typing import JsonObject
from ..errors import AdminOperationError, ensure_admin_success
from ..handles import raw_to_python
from ._base import (
    ALERTS_COMPONENT,
    ALERTS_CONFIG_MEDIA_TYPE,
    CONFIGURATION_BUNDLE_FORMAT,
    CONFIGURATION_BUNDLE_FORMAT_VERSION,
    SAND_COMPONENT,
    SAND_CONFIG_MEDIA_TYPE,
    _AdminServiceBase,
    _json_bytes,
    _plain_mapping,
    _read_binary_source,
    _write_path,
)

if TYPE_CHECKING:
    from ..api import AlertsAPI

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SandConfigurationPackage:
    """SAND search/entity visualization configuration payload."""

    payload: Mapping[str, Any]

    def __init__(self, payload: Mapping[str, Any] | SandConfiguration) -> None:
        """Wrap a SAND configuration payload.

        Args:
            payload: SAND configuration as a mapping or generated
                ``SandConfiguration`` model.
        """
        object.__setattr__(self, "payload", _plain_mapping(payload))

    @property
    def version(self) -> int | None:
        """The SAND configuration schema version, if present."""
        value = self.payload.get("version")
        return value if isinstance(value, int) else None

    @property
    def type_names(self) -> tuple[str, ...]:
        """The names of the object types defined in this SAND configuration."""
        types = self.payload.get("types")
        if not isinstance(types, Mapping):
            return ()
        return tuple(str(name) for name in types.keys())

    @property
    def type_count(self) -> int:
        """The number of object types defined in this SAND configuration."""
        return len(self.type_names)

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable summary of the package."""
        return {
            "component": SAND_COMPONENT,
            "version": self.version,
            "type_count": self.type_count,
            "type_names": list(self.type_names),
        }

    def raw_dict(self) -> JsonObject:
        """Return a deep copy of the full SAND configuration payload."""
        return cast(JsonObject, json.loads(json.dumps(self.payload)))

    def to_model(self) -> SandConfiguration:
        """Return the payload as a generated ``SandConfiguration`` model."""
        return SandConfiguration.from_dict(self.raw_dict())

    def save_json(self, path: str | PathLike[str], *, overwrite: bool = False) -> None:
        """Write the SAND configuration to ``path`` as JSON.

        Args:
            path: Destination file path.
            overwrite: Replace an existing file when ``True``; otherwise a
                pre-existing file raises ``FileExistsError``.
        """
        _write_path(path, _json_bytes(self.raw_dict()), overwrite=overwrite)


@dataclass(frozen=True)
class AlertsConfigurationPackage:
    """Alerts native configuration ZIP package."""

    payload: bytes

    @property
    def byte_size(self) -> int:
        """The size of the alerts configuration ZIP in bytes."""
        return len(self.payload)

    @property
    def sha256(self) -> str:
        """The hex-encoded SHA-256 digest of the alerts configuration ZIP."""
        return hashlib.sha256(self.payload).hexdigest()

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable summary of the package."""
        return {
            "component": ALERTS_COMPONENT,
            "byte_size": self.byte_size,
            "sha256": self.sha256,
        }

    def raw_bytes(self) -> bytes:
        """Return a copy of the raw alerts configuration ZIP bytes."""
        return bytes(self.payload)

    def save_zip(self, path: str | PathLike[str], *, overwrite: bool = False) -> None:
        """Write the alerts configuration ZIP to ``path``.

        Args:
            path: Destination file path.
            overwrite: Replace an existing file when ``True``; otherwise a
                pre-existing file raises ``FileExistsError``.
        """
        _write_path(path, self.raw_bytes(), overwrite=overwrite)


@dataclass(frozen=True)
class ConfigurationComponentImportResult:
    """Import outcome for a single configuration component (sand or alerts)."""

    component: str
    success: bool
    skipped: bool = False
    message: str | None = None
    status_code: int | None = None
    raw: Any = None
    # A 202 from the alerts import means "queued", and the result had no
    # way to say so, so a queued import read as a finished one. ``pending``
    # components are neither successful nor failed; the ids name the server job.
    pending: bool = False
    job_id: str | None = None
    task_id: str | None = None
    # A validated SAND component was identical to an applied one
    # (`success=True, status_code=200`), so a dry run's result could be read as
    # an import. The flag says the server only checked the configuration.
    validated_only: bool = False

    @property
    def state(self) -> str:
        """One word for the outcome: skipped, pending, validated, ok or failed."""
        if self.skipped:
            return "skipped"
        if self.pending:
            return "pending"
        if self.success and self.validated_only:
            return "validated"
        return "ok" if self.success else "failed"

    def __repr__(self) -> str:
        """Return a debug representation."""
        job = f", job_id={self.job_id!r}, task_id={self.task_id!r}" if self.pending else ""
        return f"ComponentImport({self.component}={self.state}{job})"

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable summary of the component result."""
        return {
            "component": self.component,
            "success": self.success,
            "skipped": self.skipped,
            "pending": self.pending,
            "job_id": self.job_id,
            "task_id": self.task_id,
            "validated_only": self.validated_only,
            "message": self.message,
            "status_code": self.status_code,
        }

    def raw_dict(self) -> JsonObject:
        """Return the component result including the raw server response."""
        return {
            "component": self.component,
            "success": self.success,
            "skipped": self.skipped,
            "pending": self.pending,
            "jobId": self.job_id,
            "taskId": self.task_id,
            "validatedOnly": self.validated_only,
            "message": self.message,
            "statusCode": self.status_code,
            "response": raw_to_python(self.raw),
        }


@dataclass(frozen=True)
class ConfigurationImportResult:
    """Aggregate outcome of importing a configuration bundle's components."""

    components: tuple[ConfigurationComponentImportResult, ...]

    def __repr__(self) -> str:
        """Return a debug representation."""
        parts = ", ".join(f"{c.component}={c.state}" for c in self.components)
        if self.pending:
            overall = "pending"
        elif self.success:
            overall = "validated" if self.validated_only else "ok"
        else:
            overall = "failed"
        return f"ConfigurationImportResult({overall}; {parts})"

    @property
    def success(self) -> bool:
        """Whether every component imported or was skipped, none is queued, and one at least ran."""
        # A queued component has not been applied yet, so the import as a
        # whole is not a success until the server job finishes.
        # A result whose every component was skipped checked nothing,
        # so a CI gate keyed on `success` passed a validate-only run that
        # validated nothing.
        return any(not component.skipped for component in self.components) and all(
            (component.success or component.skipped) and not component.pending
            for component in self.components
        )

    @property
    def validated_only(self) -> bool:
        """Whether every component that ran was only validated, not applied."""
        ran = [component for component in self.components if not component.skipped]
        return bool(ran) and all(component.validated_only for component in ran)

    @property
    def pending(self) -> bool:
        """Whether the server queued a component and has not reported it finished."""
        return any(component.pending for component in self.components)

    @property
    def sand(self) -> ConfigurationComponentImportResult | None:
        """The SAND component's import result, or ``None`` if not included."""
        return next((item for item in self.components if item.component == SAND_COMPONENT), None)

    @property
    def alerts(self) -> ConfigurationComponentImportResult | None:
        """The alerts component's import result, or ``None`` if not included."""
        return next((item for item in self.components if item.component == ALERTS_COMPONENT), None)

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable summary of the import result."""
        return {
            "success": self.success,
            "pending": self.pending,
            "validated_only": self.validated_only,
            "components": [component.to_dict() for component in self.components],
        }

    def raw_dict(self) -> JsonObject:
        """Return the import result including each component's raw response."""
        return {
            "success": self.success,
            "pending": self.pending,
            "validatedOnly": self.validated_only,
            "components": {
                component.component: component.raw_dict() for component in self.components
            },
        }


# A configuration bundle can come from anywhere -- a colleague, a
# ticket attachment, a CI artifact. `zipfile` reads an entry to completion with
# no bound, so a 2 KiB archive holding a 2 MiB manifest was accepted, and
# nothing capped how far that scales. These are read budgets, enforced while
# reading rather than from the entry metadata, because the header is whatever
# the archive says it is. The transport archive already works this way
# (`_MANIFEST_MAX_BYTES`); these are the same idea for every component.
_BUNDLE_MAX_SOURCE_BYTES = 256 * 1024 * 1024
"""Largest bundle ZIP ``from_zip`` reads when no cap is passed."""

_BUNDLE_MAX_ENTRIES = 1_000
"""Most entries a bundle may declare, before any of them is read."""

_BUNDLE_MAX_MANIFEST_BYTES = 4 * 1024 * 1024
"""Largest manifest.json the loader will expand."""

# These were 512 MiB and 1 GiB, and an entry was read in one call, so a
# 0.4 MiB bundle made load_bundle, import_bundle or `sasvi config inspect`
# allocate 1 to 2 GiB before refusing or parsing: an out-of-memory kill on a
# small CI runner rather than a typed refusal. A SAND or alerts configuration
# export is a few MiB; the caps keep a wide margin above that.
_BUNDLE_MAX_COMPONENT_BYTES = 64 * 1024 * 1024
"""Largest single component payload the loader will expand."""

_BUNDLE_MAX_TOTAL_BYTES = 128 * 1024 * 1024
"""Largest total expansion across every entry the loader reads."""

_BUNDLE_READ_CHUNK = 1024 * 1024
"""Bytes read from an entry at a time, so a refusal costs at most the budget."""

# What the stdlib raises for an archive that is corrupt, encrypted,
# compressed with a method it lacks, truncated, or not UTF-8 where text is
# expected, plus the RecursionError a 200k-deep JSON manifest produces. Each
# of these escaped the loaders as itself although they document
# AdminOperationError only, so `except AdminOperationError` in a caller missed
# them and the CLI reported them as internal errors.
_HOSTILE_ARCHIVE_ERRORS: tuple[type[BaseException], ...] = (
    zipfile.BadZipFile,
    zlib.error,
    RuntimeError,
    NotImplementedError,
    ValueError,
    OSError,
    UnicodeDecodeError,
    RecursionError,
)


@contextlib.contextmanager
def _readable_archive(label: str) -> Generator[None, None, None]:
    """Report a stdlib failure while reading an archive as ``AdminOperationError``.

    Args:
        label: Names the archive in the message, e.g. ``"Configuration bundle"``.

    Yields:
        Nothing; the archive is read inside the block.

    Raises:
        AdminOperationError: When the block raises one of the stdlib errors a
            corrupt or hostile archive produces. SDK errors pass through.
    """
    try:
        yield
    except AdminOperationError:
        raise
    except _HOSTILE_ARCHIVE_ERRORS as exc:
        raise AdminOperationError(
            f"{label} is not a readable archive: {type(exc).__name__}: {str(exc)[:200]}",
            remediation="Export the archive again; a damaged or hand-edited ZIP cannot be loaded.",
        ) from exc


def _declared_entry_count(stream: BinaryIO) -> int | None:
    """Read the entry count the end-of-central-directory record declares, if the stdlib exposes it.

    Args:
        stream: Seekable binary stream positioned anywhere.

    Returns:
        The declared count, or ``None`` when it cannot be read this way.
    """
    reader = getattr(zipfile, "_EndRecData", None)
    index = getattr(zipfile, "_ECD_ENTRIES_TOTAL", None)
    if reader is None or not isinstance(index, int):
        return None
    try:
        record = reader(stream)
    except (OSError, ValueError, zipfile.BadZipFile):
        return None
    finally:
        stream.seek(0)
    if not record or len(record) <= index:
        return None
    count = record[index]
    return count if isinstance(count, int) else None


def _open_archive(payload: bytes | BinaryIO, *, label: str, max_entries: int) -> zipfile.ZipFile:
    """Open a ZIP whose entry count is bounded before its central directory is parsed.

    Args:
        payload: The ZIP as bytes or an open, seekable binary file.
        label: Names the archive in messages.
        max_entries: Most entries the archive may declare.

    Returns:
        The open archive.

    Raises:
        AdminOperationError: When the payload is not a ZIP, or declares more
            entries than ``max_entries``.
    """
    # `ZipFile()` builds one `ZipInfo` per entry (about 500 bytes each)
    # before any loader check ran, so a 16 MiB archive of 200,000 empty entries
    # cost 111 MiB to list and a 256 MiB one would cost ~1.5 GiB. The count is
    # read from the end record first, and checked again on what was parsed.
    stream = io.BytesIO(payload) if isinstance(payload, bytes) else payload
    declared = _declared_entry_count(stream)
    if declared is not None and declared > max_entries:
        raise AdminOperationError(
            f"{label} declares {declared} entries, above the {max_entries} limit; "
            "refusing to load it"
        )
    try:
        archive = zipfile.ZipFile(stream)
    except zipfile.BadZipFile as exc:
        raise AdminOperationError(f"{label} is not a valid ZIP file") from exc
    entries = len(archive.infolist())
    if entries > max_entries:
        archive.close()
        raise AdminOperationError(
            f"{label} declares {entries} entries, above the {max_entries} limit; "
            "refusing to load it"
        )
    return archive


class _ExpansionBudget:
    """Track how much a bundle has expanded, across every entry read.

    Args:
        total_limit: Ceiling on the sum of every entry expanded.
    """

    def __init__(self, *, total_limit: int) -> None:
        """Start a budget with nothing spent.

        Args:
            total_limit: Ceiling on the sum of every entry expanded.
        """
        self._total_limit = total_limit
        self._spent = 0

    def read(self, archive: zipfile.ZipFile, name: str, *, limit: int) -> bytes:
        """Read one entry, refusing to expand past its own or the total budget.

        Args:
            archive: Open bundle archive.
            name: Entry name to read.
            limit: Ceiling for this entry on its own.

        Returns:
            The entry's bytes.

        Raises:
            KeyError: When the entry is not in the archive.
            AdminOperationError: When the entry, or the bundle as a whole,
                expands past its budget.
        """
        allowed = min(limit, self._total_limit - self._spent)
        buffer = bytearray()
        with archive.open(name) as handle:
            # One read(allowed + 1) let ZipExtFile build its result from
            # joined chunks, about twice the budget, before the size check ran.
            while chunk := handle.read(min(_BUNDLE_READ_CHUNK, allowed + 1 - len(buffer))):
                buffer += chunk
                if len(buffer) > allowed:
                    raise AdminOperationError(
                        f"Configuration bundle entry {name!r} expands past the read budget "
                        f"({allowed} bytes remaining); refusing to load it"
                    )
        self._spent += len(buffer)
        return bytes(buffer)


class ConfigurationBundle:
    """Portable SDK-owned bundle for SAND JSON and alerts ZIP configuration."""

    def __repr__(self) -> str:
        """Return a debug representation."""
        return f"ConfigurationBundle(components={list(self.components)!r})"

    def __init__(
        self,
        *,
        sand: SandConfigurationPackage | Mapping[str, Any] | SandConfiguration | None = None,
        alerts: AlertsConfigurationPackage | bytes | None = None,
        manifest: Mapping[str, Any] | None = None,
    ) -> None:
        """Assemble a configuration bundle from its components.

        Args:
            sand: SAND configuration as a package, mapping, or generated model.
            alerts: Alerts configuration as a package or raw ZIP bytes.
            manifest: Optional pre-built bundle manifest; one is generated when
                omitted.

        Raises:
            AdminOperationError: If neither a SAND nor an alerts component is
                provided.
        """
        self.sand = (
            sand
            if isinstance(sand, SandConfigurationPackage) or sand is None
            else SandConfigurationPackage(sand)
        )
        self.alerts = (
            alerts
            if isinstance(alerts, AlertsConfigurationPackage) or alerts is None
            else AlertsConfigurationPackage(alerts)
        )
        if self.sand is None and self.alerts is None:
            raise AdminOperationError("Configuration bundle must contain at least one component")
        self.manifest = (
            dict(cast(Mapping[str, Any], raw_to_python(manifest)))
            if manifest is not None
            else self._build_manifest()
        )

    @property
    def components(self) -> tuple[str, ...]:
        """The component names present in this bundle (``sand`` and/or ``alerts``)."""
        names: list[str] = []
        if self.sand is not None:
            names.append(SAND_COMPONENT)
        if self.alerts is not None:
            names.append(ALERTS_COMPONENT)
        return tuple(names)

    def _build_manifest(self) -> dict[str, Any]:
        components: dict[str, dict[str, str]] = {}
        if self.sand is not None:
            components[SAND_COMPONENT] = {
                "path": "sand/config.json",
                "media_type": SAND_CONFIG_MEDIA_TYPE,
            }
        if self.alerts is not None:
            components[ALERTS_COMPONENT] = {
                "path": "alerts/config.zip",
                "media_type": ALERTS_CONFIG_MEDIA_TYPE,
            }
        return {
            "format": CONFIGURATION_BUNDLE_FORMAT,
            "format_version": CONFIGURATION_BUNDLE_FORMAT_VERSION,
            "created_by": "sasvi",
            "created_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "components": components,
        }

    def to_dict(self) -> JsonObject:
        """Return a compact JSON-serializable summary of the bundle."""
        return {
            "format": CONFIGURATION_BUNDLE_FORMAT,
            "format_version": CONFIGURATION_BUNDLE_FORMAT_VERSION,
            "components": list(self.components),
            "sand": self.sand.to_dict() if self.sand is not None else None,
            "alerts": self.alerts.to_dict() if self.alerts is not None else None,
        }

    def to_zip_bytes(self) -> bytes:
        """Serialize the bundle (manifest plus components) to ZIP bytes."""
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifest.json", _json_bytes(self.manifest))
            if self.sand is not None:
                archive.writestr("sand/config.json", _json_bytes(self.sand.raw_dict()))
            if self.alerts is not None:
                archive.writestr("alerts/config.zip", self.alerts.raw_bytes())
        return buffer.getvalue()

    def save_zip(self, path: str | PathLike[str], *, overwrite: bool = False) -> None:
        """Write the bundle ZIP to ``path``.

        Args:
            path: Destination file path.
            overwrite: Replace an existing file when ``True``; otherwise a
                pre-existing file raises ``FileExistsError``.
        """
        _write_path(path, self.to_zip_bytes(), overwrite=overwrite)

    @classmethod
    def from_zip(
        cls,
        source: str | PathLike[str] | bytes | BinaryIO,
        *,
        max_bytes: int | None = None,
    ) -> ConfigurationBundle:
        """Load a configuration bundle previously written by ``to_zip_bytes``.

        Args:
            source: Bundle ZIP as a path, raw bytes, or binary file object.
            max_bytes: Largest source ZIP to read, in bytes. Defaults to
                256 MiB. ``client.admin.config.load_bundle`` passes the client's
                ``max_response_bytes`` when that is larger. The limits on how
                far each entry may expand are separate and do not move.

        Returns:
            The reconstructed ``ConfigurationBundle``.

        Raises:
            AdminOperationError: If the source is not a valid bundle ZIP, is
                larger than ``max_bytes``, is missing its manifest, has an
                unexpected manifest format, cannot be read from its path, or
                is corrupt, encrypted or otherwise unreadable.
        """
        # Bound the compressed input before anything is expanded.
        # The bound is applied *while* reading. Measuring afterwards
        # meant a 20 GiB path or file object exhausted memory before the limit
        # could reject it.
        # The bound was a constant below the response cap, so a bundle
        # the client could export was one it refused to load.
        with _readable_archive("Configuration bundle"):
            data = _read_binary_source(
                source,
                max_bytes=_BUNDLE_MAX_SOURCE_BYTES if max_bytes is None else max_bytes,
                label="Configuration bundle",
            )
            archive = _open_archive(
                data, label="Configuration bundle", max_entries=_BUNDLE_MAX_ENTRIES
            )
            return cls._from_archive(archive)

    @classmethod
    def _from_archive(cls, archive: zipfile.ZipFile) -> ConfigurationBundle:
        budget = _ExpansionBudget(total_limit=_BUNDLE_MAX_TOTAL_BYTES)
        with archive:
            try:
                manifest = json.loads(
                    budget.read(archive, "manifest.json", limit=_BUNDLE_MAX_MANIFEST_BYTES).decode(
                        "utf-8"
                    )
                )
            except KeyError as exc:
                raise AdminOperationError("Configuration bundle is missing manifest.json") from exc
            except json.JSONDecodeError as exc:
                raise AdminOperationError(
                    "Configuration bundle manifest is not valid JSON"
                ) from exc

            if not isinstance(manifest, Mapping):
                raise AdminOperationError("Configuration bundle manifest is not a JSON object")
            if manifest.get("format") != CONFIGURATION_BUNDLE_FORMAT:
                raise AdminOperationError("Configuration bundle has an unsupported format")
            if manifest.get("format_version") != CONFIGURATION_BUNDLE_FORMAT_VERSION:
                raise AdminOperationError("Configuration bundle has an unsupported format version")

            components = manifest.get("components")
            if not isinstance(components, Mapping) or not components:
                raise AdminOperationError("Configuration bundle manifest has no components")
            unknown = sorted(
                str(name) for name in components if name not in {SAND_COMPONENT, ALERTS_COMPONENT}
            )
            if unknown:
                # A bundle from a newer SDK, or one edited by hand, loaded
                # with its extra components silently dropped, while
                # `include=[that name]` was refused as unknown.
                logger.warning(
                    "Configuration bundle manifest names component(s) this SDK does not "
                    "import and will ignore: %s",
                    ", ".join(unknown),
                )

            sand: SandConfigurationPackage | None = None
            alerts: AlertsConfigurationPackage | None = None
            if SAND_COMPONENT in components:
                sand_info = components[SAND_COMPONENT]
                if not isinstance(sand_info, Mapping):
                    raise AdminOperationError("Configuration bundle has invalid SAND metadata")
                sand_path = sand_info.get("path")
                if not isinstance(sand_path, str):
                    raise AdminOperationError("Configuration bundle SAND path is invalid")
                try:
                    sand_payload = json.loads(
                        budget.read(archive, sand_path, limit=_BUNDLE_MAX_COMPONENT_BYTES).decode(
                            "utf-8"
                        )
                    )
                except KeyError as exc:
                    raise AdminOperationError(
                        "Configuration bundle is missing SAND config"
                    ) from exc
                except json.JSONDecodeError as exc:
                    raise AdminOperationError(
                        "Configuration bundle SAND config is not valid JSON"
                    ) from exc
                sand = SandConfigurationPackage(sand_payload)

            if ALERTS_COMPONENT in components:
                alerts_info = components[ALERTS_COMPONENT]
                if not isinstance(alerts_info, Mapping):
                    raise AdminOperationError("Configuration bundle has invalid alerts metadata")
                alerts_path = alerts_info.get("path")
                if not isinstance(alerts_path, str):
                    raise AdminOperationError("Configuration bundle alerts path is invalid")
                try:
                    alerts = AlertsConfigurationPackage(
                        budget.read(archive, alerts_path, limit=_BUNDLE_MAX_COMPONENT_BYTES)
                    )
                except KeyError as exc:
                    raise AdminOperationError(
                        "Configuration bundle is missing alerts config"
                    ) from exc

        return cls(sand=sand, alerts=alerts, manifest=manifest)


def _require_alerts_job_ids(job_id: str | None, task_id: str | None) -> tuple[str, str]:
    """Return the two ids an asynchronous alerts import needs, or refuse.

    Args:
        job_id: Job id the caller supplied.
        task_id: Task id the caller supplied.

    Returns:
        ``(job_id, task_id)``, both non-empty.

    Raises:
        AdminOperationError: If either id is missing or empty.
    """
    if not job_id or not task_id:
        raise AdminOperationError(
            "An asynchronous alerts configuration import needs both job_id and task_id; "
            "the endpoint requires them and nothing was sent",
            remediation="Pass job_id= and task_id=, or import synchronously.",
        )
    return job_id, task_id


class AlertsPackageService(_AdminServiceBase):
    """Service for importing and exporting alerts configuration packages.

    Args:
        alerts_api: Generated Alerts API namespace used for package operations.
    """

    # Names the facade so mypy checks every `self._api.<operation>` call.
    _api: AlertsAPI

    def __init__(self, *, alerts_api: Any) -> None:
        """Bind the service to a generated Alerts API namespace.

        Args:
            alerts_api: Generated Alerts API namespace.
        """
        super().__init__(api=alerts_api)

    def export_package(self) -> AlertsConfigurationPackage:
        """Export the alerts configuration package.

        Returns:
            The package, whose ``raw_bytes()`` is the ZIP the service sent.
            Pass it back to :meth:`import_package` to import it elsewhere.

        Raises:
            AdminOperationError: When the server rejects the call or answers
                with no ZIP payload.
        """
        # This returned the generated `File` wrapper (a BytesIO with no
        # name), while ConfigService built an AlertsConfigurationPackage from the
        # same bytes. One type for one payload.
        payload = self._invoke(self._api.get_config)
        stream = getattr(payload, "payload", None)
        if stream is None:
            raise AdminOperationError("Alerts configuration export returned no ZIP payload")
        return AlertsConfigurationPackage(_read_binary_source(stream))

    async def export_package_async(self) -> AlertsConfigurationPackage:
        """Asynchronously export the alerts configuration package.

        Returns:
            The package, whose ``raw_bytes()`` is the ZIP the service sent.
            Pass it back to :meth:`import_package_async` to import it elsewhere.

        Raises:
            AdminOperationError: When the server rejects the call or answers
                with no ZIP payload.
        """
        payload = await self._invoke_async(self._api.get_config_async)
        stream = getattr(payload, "payload", None)
        if stream is None:
            raise AdminOperationError("Alerts configuration export returned no ZIP payload")
        return AlertsConfigurationPackage(_read_binary_source(stream))

    def import_package(
        self, *, body: AlertsConfigurationPackage | bytes | BinaryIO | Any
    ) -> object | None:
        """Import an alerts configuration package synchronously.

        Args:
            body: The package ZIP: an :class:`AlertsConfigurationPackage`
                (what :meth:`export_package` returns), its bytes, an open
                binary file, or the generated ``File``. A mapping is refused.

        Returns:
            The generated service response payload.

        Raises:
            AdminOperationError: When ``body`` is a mapping or another type
                the service cannot send (nothing is sent), or the server
                rejects the package.
        """
        # `_invoke` turns a package, bytes or stream into the generated `File`
        # (`_wire_file_body`); the facade's signature names only the `File`.
        return pythonize(self._invoke(self._api.create_handle_import, body=cast(Any, body)))

    async def import_package_async(
        self, *, body: AlertsConfigurationPackage | bytes | BinaryIO | Any
    ) -> object | None:
        """Asynchronously import an alerts configuration package.

        The import itself is synchronous on the server, as for
        :meth:`import_package`; only the client side is a coroutine.

        Args:
            body: The package ZIP: an :class:`AlertsConfigurationPackage`
                (what :meth:`export_package_async` returns), its bytes, an
                open binary file, or the generated ``File``. A mapping is
                refused.

        Returns:
            The generated service response payload.

        Raises:
            AdminOperationError: When ``body`` is a mapping or another type
                the service cannot send (nothing is sent), or the server
                rejects the package.
        """
        # The facade has no plain coroutine for this operation: the name
        # `create_handle_import_async` belongs to the server's own async-import
        # operation (the one `import_package_job` calls). The detailed coroutine
        # sends the same request, and its `.parsed` is what the plain one returns.
        response = cast(
            Any,
            await self._invoke_async(
                self._api.create_handle_import_detailed_async, body=cast(Any, body)
            ),
        )
        return pythonize(ensure_admin_success(response.parsed))

    def import_package_job(
        self,
        *,
        body: Any,
        job_id: str,
        task_id: str,
    ) -> object | None:
        """Import an alerts configuration package as a server-side async job.

        This is a synchronous call that submits an async import *job* on the
        server; it is not a coroutine. Renamed from ``import_package_async`` so
        the ``_async`` suffix stays reserved for Python coroutines.

        Args:
            body: The package ZIP, as for :meth:`import_package`.
            job_id: Job id the server tracks the import under. Required by the
                endpoint.
            task_id: Task id within that job. Required by the endpoint.

        Returns:
            The generated async-import response payload. The server answers
            202: the import is queued, not finished.

        Raises:
            AdminOperationError: If ``job_id`` or ``task_id`` is empty, or
                ``body`` is a mapping or another type the service cannot send.
        """
        # Both ids are required query parameters. They were optional
        # here and passed on as UNSET, so a call without them died with a bare
        # TypeError from the generated layer instead of an SDK error.
        _require_alerts_job_ids(job_id, task_id)
        return pythonize(
            self._invoke(
                self._api.create_handle_import_async, body=body, job_id=job_id, task_id=task_id
            )
        )

    async def import_package_job_async(
        self,
        *,
        body: Any,
        job_id: str,
        task_id: str,
    ) -> object | None:
        """Asynchronously submit an alerts configuration import as a server-side job.

        The coroutine twin of :meth:`import_package_job`: it awaits the
        submission, and the server still answers 202 with the import queued.

        Args:
            body: The package ZIP, as for :meth:`import_package`.
            job_id: Job id the server tracks the import under. Required by the
                endpoint.
            task_id: Task id within that job. Required by the endpoint.

        Returns:
            The generated async-import response payload. The server answers
            202: the import is queued, not finished.

        Raises:
            AdminOperationError: If ``job_id`` or ``task_id`` is empty, or
                ``body`` is a mapping or another type the service cannot send.
        """
        # See import_package_job.
        _require_alerts_job_ids(job_id, task_id)
        return pythonize(
            await self._invoke_async(
                self._api.create_handle_import_async_async,
                body=body,
                job_id=job_id,
                task_id=task_id,
            )
        )

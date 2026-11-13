# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Task-named configuration export and import: ``client.admin.config``.

One entry point for both export formats, so a caller looking for "export the
configuration" does not need to know which SAS service produces it:

* the **archive**: the complete SAS transport archive, delegated to
  :class:`~sasvi.admin.TransportService` (``client.admin.transport``);
* the **bundle**: the SDK's SAND/alerts bundle, built from the SAND and alerts
  configuration endpoints.
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from os import PathLike
from pathlib import Path
from typing import Any, BinaryIO, overload

from .._errors_build import http_status_error as _http_status_error
from .._generated.alerts.types import File as AlertFile
from .._runtime import _call_timeout
from ..errors import (
    AdminOperationError,
    ConfigurationImportError,
    MalformedResponseError,
    NetworkError,
    SVIError,
    ensure_admin_success,
)
from . import _configuration
from ._base import (
    ALERTS_COMPONENT,
    SAND_COMPONENT,
    _async_file_body,
    _normalize_configuration_include,
    _read_binary_source,
    admin_scoped,
)
from ._configuration import (
    AlertsConfigurationPackage,
    ConfigurationBundle,
    ConfigurationComponentImportResult,
    ConfigurationImportResult,
    SandConfigurationPackage,
    _require_alerts_job_ids,
)
from ._transport import (
    DEFAULT_EXPORT_TIMEOUT_SECONDS,
    DEFAULT_IMPORT_TIMEOUT_SECONDS,
    DEFAULT_POLL_INTERVAL_SECONDS,
    TransportArchive,
    TransportImportResult,
    TransportService,
    _positive_seconds,
)


class ConfigService:
    """Export and import tenant configuration as an archive or a bundle.

    Args:
        sand_api: Generated SAND namespace.
        alerts_api: Generated alerts namespace.
        transport: The transport service that produces and applies archives.
    """

    def __init__(self, *, sand_api: Any, alerts_api: Any, transport: TransportService) -> None:
        """Bind the service to the SAND and alerts APIs and the transport service."""
        # These calls reach sand and alerts, but they are admin
        # operations and must raise Admin* errors. The scoping moved here with
        # the APIs when configuration export/import left ConfigDomain.
        self._sand_api = admin_scoped(sand_api)
        self._alerts_api = admin_scoped(alerts_api)
        self._transport = transport

    def __repr__(self) -> str:
        """Return a debug representation."""
        return "ConfigService()"

    # --- archive: the complete SAS transport archive ----------------------

    @overload
    def export_archive(
        self, *, timeout: float = ..., to_path: None = None, overwrite: bool = ...
    ) -> TransportArchive: ...

    @overload
    def export_archive(
        self, *, timeout: float = ..., to_path: str | PathLike[str], overwrite: bool = ...
    ) -> Path: ...

    def export_archive(
        self,
        *,
        timeout: float = DEFAULT_EXPORT_TIMEOUT_SECONDS,
        to_path: str | PathLike[str] | None = None,
        overwrite: bool = False,
    ) -> TransportArchive | Path:
        """Export the tenant's complete configuration as a transport archive.

        Args:
            timeout: Per-request timeout in seconds.
            to_path: Stream the archive to this file instead of returning it,
                so it is never held in memory. See
                :meth:`TransportService.export_all`.
            overwrite: With ``to_path``, replace an existing file.

        Returns:
            The validated transport archive (save it with ``save_zip``), or the
            path written when ``to_path`` is given.

        Raises:
            ValueError: If ``timeout`` is not a positive number.
            AdminOperationError: If the server rejects the export or returns
                something that is not a transport archive.
            AdminNotFoundError: If the tenant has no ``svi-transport`` service.
            ResponseTooLargeError: If the archive exceeds ``max_response_bytes``.
            FileExistsError: If ``to_path`` exists and ``overwrite`` is ``False``.
            NetworkError: If the request failed before a complete response
                arrived. The export is a POST and is never retried.
        """
        return self._transport.export_all(timeout=timeout, to_path=to_path, overwrite=overwrite)

    @overload
    async def export_archive_async(
        self, *, timeout: float = ..., to_path: None = None, overwrite: bool = ...
    ) -> TransportArchive: ...

    @overload
    async def export_archive_async(
        self, *, timeout: float = ..., to_path: str | PathLike[str], overwrite: bool = ...
    ) -> Path: ...

    async def export_archive_async(
        self,
        *,
        timeout: float = DEFAULT_EXPORT_TIMEOUT_SECONDS,
        to_path: str | PathLike[str] | None = None,
        overwrite: bool = False,
    ) -> TransportArchive | Path:
        """Async variant of :meth:`export_archive`.

        Args:
            timeout: Seconds to allow for the export. Tenant-wide exports are
                slow; the default is generous for that reason.
            to_path: Stream the archive to this file instead of returning it.
            overwrite: With ``to_path``, replace an existing file.

        Returns:
            The exported transport archive, or the path written when
            ``to_path`` is given.
        """
        return await self._transport.export_all_async(
            timeout=timeout, to_path=to_path, overwrite=overwrite
        )

    def import_archive(
        self,
        source: TransportArchive | str | PathLike[str] | bytes | BinaryIO,
        *,
        wait: bool = True,
        timeout: float = DEFAULT_IMPORT_TIMEOUT_SECONDS,
        poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
    ) -> TransportImportResult:
        """Import a transport archive into the tenant.

        The import is an upsert: objects whose natural key matches are
        replaced, new ones are added, and existing objects missing from the
        archive are left alone. See :meth:`TransportService.import_all` for
        the full contract.

        Args:
            source: Transport archive, ZIP path, ZIP bytes, or binary file.
            wait: Poll a queued (HTTP 202) import job until it finishes.
            timeout: Upload timeout, and the overall job-polling budget, in seconds.
            poll_interval: Base seconds between job status checks (jittered).

        Returns:
            The import result.
        """
        return self._transport.import_all(
            source, wait=wait, timeout=timeout, poll_interval=poll_interval
        )

    async def import_archive_async(
        self,
        source: TransportArchive | str | PathLike[str] | bytes | BinaryIO,
        *,
        wait: bool = True,
        timeout: float = DEFAULT_IMPORT_TIMEOUT_SECONDS,
        poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
    ) -> TransportImportResult:
        """Async variant of :meth:`import_archive`.

        Args:
            source: The archive to import, as a :class:`TransportArchive`, a
                path, raw bytes, or an open binary file.
            wait: Whether to poll until the import job finishes.
            timeout: Seconds to allow for the import, including any wait.
            poll_interval: Seconds between job-status polls when ``wait``.

        Returns:
            The import result.
        """
        return await self._transport.import_all_async(
            source, wait=wait, timeout=timeout, poll_interval=poll_interval
        )

    def load_archive(self, source: str | PathLike[str] | bytes | BinaryIO) -> TransportArchive:
        """Load a transport archive ZIP from a path, bytes, or binary file.

        Args:
            source: Path to the ZIP, its bytes, or an open binary file.

        Returns:
            The loaded transport archive.
        """
        # Read up to what this client could have exported.
        return TransportArchive.from_zip(source, max_bytes=self._transport._max_source_bytes())

    # --- bundle: the SDK SAND/alerts bundle -------------------------------

    def export_bundle(
        self,
        *,
        include: Sequence[str] = (SAND_COMPONENT, ALERTS_COMPONENT),
    ) -> ConfigurationBundle:
        """Export SAND and/or alerts configuration into an SDK bundle.

        Args:
            include: Components to export: ``"sand"``, ``"alerts"``, or both.

        Returns:
            A portable configuration bundle that can be saved as a ZIP.

        Raises:
            AdminOperationError: If ``include`` names an unknown component or
                none, or the server rejects an export or answers with no payload.
        """
        selected = _normalize_configuration_include(include)
        sand = self._export_sand() if SAND_COMPONENT in selected else None
        alerts = self._export_alerts() if ALERTS_COMPONENT in selected else None
        return ConfigurationBundle(sand=sand, alerts=alerts)

    async def export_bundle_async(
        self,
        *,
        include: Sequence[str] = (SAND_COMPONENT, ALERTS_COMPONENT),
    ) -> ConfigurationBundle:
        """Asynchronously export SAND and/or alerts configuration into an SDK bundle.

        Args:
            include: Components to export: ``"sand"``, ``"alerts"``, or both.

        Returns:
            A portable configuration bundle that can be saved as a ZIP.

        Raises:
            AdminOperationError: If ``include`` names an unknown component or
                none, or the server rejects an export or answers with no payload.
        """
        selected = _normalize_configuration_include(include)
        sand = await self._export_sand_async() if SAND_COMPONENT in selected else None
        alerts = await self._export_alerts_async() if ALERTS_COMPONENT in selected else None
        return ConfigurationBundle(sand=sand, alerts=alerts)

    def export_bundle_zip(
        self,
        path: str | PathLike[str],
        *,
        include: Sequence[str] = (SAND_COMPONENT, ALERTS_COMPONENT),
        overwrite: bool = False,
    ) -> ConfigurationBundle:
        """Export an SDK bundle and save it as a ZIP.

        Args:
            path: Destination file to write the ZIP to.
            include: Components to export; defaults to SAND and alerts.
            overwrite: Whether to replace ``path`` when it already exists.

        Returns:
            The exported bundle; the ZIP is at ``path``.

        Raises:
            AdminOperationError: As for :meth:`export_bundle`.
            FileExistsError: If ``path`` exists and ``overwrite`` is ``False``.
        """
        bundle = self.export_bundle(include=include)
        bundle.save_zip(path, overwrite=overwrite)
        return bundle

    async def export_bundle_zip_async(
        self,
        path: str | PathLike[str],
        *,
        include: Sequence[str] = (SAND_COMPONENT, ALERTS_COMPONENT),
        overwrite: bool = False,
    ) -> ConfigurationBundle:
        """Asynchronously export an SDK bundle and save it as a ZIP.

        The exports are awaited; writing the ZIP is a local file write.

        Args:
            path: Destination file to write the ZIP to.
            include: Components to export; defaults to SAND and alerts.
            overwrite: Whether to replace ``path`` when it already exists.

        Returns:
            The exported bundle; the ZIP is at ``path``.

        Raises:
            AdminOperationError: As for :meth:`export_bundle_async`.
            FileExistsError: If ``path`` exists and ``overwrite`` is ``False``.
        """
        bundle = await self.export_bundle_async(include=include)
        bundle.save_zip(path, overwrite=overwrite)
        return bundle

    def load_bundle(self, source: str | PathLike[str] | bytes | BinaryIO) -> ConfigurationBundle:
        """Load an SDK configuration bundle ZIP from a path, bytes, or binary file.

        Args:
            source: Path to the ZIP, its bytes, or an open binary file.

        Returns:
            The loaded configuration bundle.
        """
        return ConfigurationBundle.from_zip(source, max_bytes=self._max_bundle_bytes())

    def _max_bundle_bytes(self) -> int:
        """Return the largest bundle ZIP this client loads.

        Never below the loader's default, and as large as the response cap, so
        a bundle this client exported is one it can load.
        """
        default = _configuration._BUNDLE_MAX_SOURCE_BYTES
        return max(self._transport._max_source_bytes_or(default), default)

    def import_bundle(
        self,
        source: ConfigurationBundle | str | PathLike[str] | bytes | BinaryIO,
        *,
        include: Sequence[str] | None = None,
        validate_only: bool = False,
        wait_for_refresh: bool = False,
        alerts_async: bool = False,
        job_id: str | None = None,
        task_id: str | None = None,
        timeout: float = DEFAULT_IMPORT_TIMEOUT_SECONDS,
    ) -> ConfigurationImportResult:
        """Import one or more configuration components from an SDK bundle.

        Args:
            source: Bundle object, ZIP path, ZIP bytes, or binary file.
            include: Optional subset of bundle components to import.
            validate_only: Validate SAND configuration without persisting it. Alerts are skipped.
            wait_for_refresh: Whether SAND import should wait for index refresh.
            alerts_async: Queue the alerts import as a server job instead of
                waiting for it. Needs ``job_id`` and ``task_id``.
            job_id: Job id the server tracks the queued alerts import under.
            task_id: Task id within that job.
            timeout: Timeout in seconds for each component's import request.
                A SAND import rewrites every entity type and can run for
                minutes, well past the client-wide ``SVIConfig.timeout``.

        Returns:
            Typed import result for all attempted components. When the server
            queued a component (HTTP 202), that component and the result are
            ``pending`` and ``success`` is ``False``: nothing confirms the
            import was applied yet. A validated SAND component carries
            ``validated_only=True``. When every selected component was
            skipped (``validate_only=True`` on an alerts-only selection),
            nothing was checked and ``success`` is ``False``.

        Raises:
            AdminOperationError: If ``alerts_async`` is set without both
                ``job_id`` and ``task_id``. Nothing is sent in that case.
            ValueError: If ``timeout`` is not a positive number. Nothing is sent.
            ConfigurationImportError: If the server rejects a component. It
                carries the rejection's ``status_code``, ``error_code`` and
                ``details``, and ``result`` holds every component attempted.
            NetworkError: If a component's request failed without a complete
                response. ``result`` holds the partial import; when
                ``outcome_unknown`` is true the failed component is ``pending``,
                because the server may have applied it.
            MalformedResponseError: If a component's success response could not
                be read. ``result`` is attached the same way.
        """
        seconds, bundle, selected = self._import_plan(
            source,
            include=include,
            alerts_async=alerts_async,
            job_id=job_id,
            task_id=task_id,
            timeout=timeout,
        )
        results: list[ConfigurationComponentImportResult] = []
        with _call_timeout(seconds):
            for component in selected:
                try:
                    results.append(
                        self._import_component(
                            bundle,
                            component,
                            validate_only=validate_only,
                            wait_for_refresh=wait_for_refresh,
                            alerts_async=alerts_async,
                            job_id=job_id,
                            task_id=task_id,
                        )
                    )
                except SVIError as exc:
                    failure = _component_failure(exc, component, results)
                    if failure is exc:
                        raise
                    raise failure from exc
        return ConfigurationImportResult(tuple(results))

    async def import_bundle_async(
        self,
        source: ConfigurationBundle | str | PathLike[str] | bytes | BinaryIO,
        *,
        include: Sequence[str] | None = None,
        validate_only: bool = False,
        wait_for_refresh: bool = False,
        alerts_async: bool = False,
        job_id: str | None = None,
        task_id: str | None = None,
        timeout: float = DEFAULT_IMPORT_TIMEOUT_SECONDS,
    ) -> ConfigurationImportResult:
        """Asynchronously import one or more configuration components from an SDK bundle.

        The coroutine twin of :meth:`import_bundle`, with the same arguments,
        result and errors. Reading a bundle from a path is a local file read.

        Args:
            source: Bundle object, ZIP path, ZIP bytes, or binary file.
            include: Optional subset of bundle components to import.
            validate_only: Validate SAND configuration without persisting it. Alerts are skipped.
            wait_for_refresh: Whether SAND import should wait for index refresh.
            alerts_async: Queue the alerts import as a server job instead of
                waiting for it. Needs ``job_id`` and ``task_id``.
            job_id: Job id the server tracks the queued alerts import under.
            task_id: Task id within that job.
            timeout: Timeout in seconds for each component's import request.

        Returns:
            Typed import result for all attempted components; see
            :meth:`import_bundle` for ``pending``, ``validated_only`` and
            ``success``.

        Raises:
            AdminOperationError: If ``alerts_async`` is set without both
                ``job_id`` and ``task_id``. Nothing is sent in that case.
            ValueError: If ``timeout`` is not a positive number. Nothing is sent.
            ConfigurationImportError: If the server rejects a component.
                ``result`` holds every component attempted.
            NetworkError: If a component's request failed without a complete
                response. ``result`` holds the partial import.
            MalformedResponseError: If a component's success response could not
                be read. ``result`` is attached the same way.
        """
        seconds, bundle, selected = self._import_plan(
            source,
            include=include,
            alerts_async=alerts_async,
            job_id=job_id,
            task_id=task_id,
            timeout=timeout,
        )
        results: list[ConfigurationComponentImportResult] = []
        with _call_timeout(seconds):
            for component in selected:
                try:
                    results.append(
                        await self._import_component_async(
                            bundle,
                            component,
                            validate_only=validate_only,
                            wait_for_refresh=wait_for_refresh,
                            alerts_async=alerts_async,
                            job_id=job_id,
                            task_id=task_id,
                        )
                    )
                except SVIError as exc:
                    failure = _component_failure(exc, component, results)
                    if failure is exc:
                        raise
                    raise failure from exc
        return ConfigurationImportResult(tuple(results))

    def import_bundle_zip(
        self,
        path: str | PathLike[str],
        **import_options: Any,
    ) -> ConfigurationImportResult:
        """Load and import an SDK configuration bundle ZIP.

        Args:
            path: Path to the bundle ZIP to load and import.
            **import_options: Options forwarded to :meth:`import_bundle`.

        Returns:
            The import result.

        Raises:
            AdminOperationError: As for :meth:`import_bundle`, or when the ZIP
                is not a configuration bundle.
            ConfigurationImportError: If the server rejects a component.
        """
        return self.import_bundle(self.load_bundle(path), **import_options)

    async def import_bundle_zip_async(
        self,
        path: str | PathLike[str],
        **import_options: Any,
    ) -> ConfigurationImportResult:
        """Asynchronously load and import an SDK configuration bundle ZIP.

        Loading the ZIP is a local file read; the import is awaited.

        Args:
            path: Path to the bundle ZIP to load and import.
            **import_options: Options forwarded to :meth:`import_bundle_async`.

        Returns:
            The import result.

        Raises:
            AdminOperationError: As for :meth:`import_bundle_async`, or when the
                ZIP is not a configuration bundle.
            ConfigurationImportError: If the server rejects a component.
        """
        return await self.import_bundle_async(self.load_bundle(path), **import_options)

    # --- bundle plumbing --------------------------------------------------

    def _import_plan(
        self,
        source: ConfigurationBundle | str | PathLike[str] | bytes | BinaryIO,
        *,
        include: Sequence[str] | None,
        alerts_async: bool,
        job_id: str | None,
        task_id: str | None,
        timeout: float,
    ) -> tuple[float, ConfigurationBundle, tuple[str, ...]]:
        """Check an import's arguments and load its bundle, sending nothing.

        Returns:
            The per-request timeout, the bundle, and the components to import.
        """
        # The SAND import took ~100 s on a small tenant and ran under the
        # 30 s client default, so a successful import surfaced as a NetworkError
        # with an unknown outcome. Checked first so a bad value sends nothing.
        seconds = _positive_seconds("timeout", timeout)
        if alerts_async:
            # The async endpoint requires both ids. The check runs before
            # the loop so a bundle is not half imported (SAND applied, alerts
            # refused) because of an argument the SDK could have checked first.
            _require_alerts_job_ids(job_id, task_id)
        bundle = (
            source
            if isinstance(source, ConfigurationBundle)
            else ConfigurationBundle.from_zip(source, max_bytes=self._max_bundle_bytes())
        )
        selected = (
            _normalize_configuration_include(include) if include is not None else bundle.components
        )
        missing = [component for component in selected if component not in bundle.components]
        if missing:
            raise AdminOperationError(
                "Configuration bundle does not contain selected component(s): "
                + ", ".join(repr(component) for component in missing)
            )
        return seconds, bundle, selected

    def _import_component(
        self,
        bundle: ConfigurationBundle,
        component: str,
        *,
        validate_only: bool,
        wait_for_refresh: bool,
        alerts_async: bool,
        job_id: str | None,
        task_id: str | None,
    ) -> ConfigurationComponentImportResult:
        # `_import_plan` holds that `bundle.sand` is set when "sand" is
        # selected, and the same for alerts: `components` lists only what the
        # bundle holds, and a selection names only those two components.
        if component == SAND_COMPONENT:
            assert bundle.sand is not None
            return self._import_sand(
                bundle.sand,
                validate_only=validate_only,
                wait_for_refresh=wait_for_refresh,
            )
        assert bundle.alerts is not None
        if validate_only:
            return _skipped_alerts_result()
        return self._import_alerts(
            bundle.alerts,
            alerts_async=alerts_async,
            job_id=job_id,
            task_id=task_id,
        )

    async def _import_component_async(
        self,
        bundle: ConfigurationBundle,
        component: str,
        *,
        validate_only: bool,
        wait_for_refresh: bool,
        alerts_async: bool,
        job_id: str | None,
        task_id: str | None,
    ) -> ConfigurationComponentImportResult:
        # See _import_component.
        if component == SAND_COMPONENT:
            assert bundle.sand is not None
            return await self._import_sand_async(
                bundle.sand,
                validate_only=validate_only,
                wait_for_refresh=wait_for_refresh,
            )
        assert bundle.alerts is not None
        if validate_only:
            return _skipped_alerts_result()
        return await self._import_alerts_async(
            bundle.alerts,
            alerts_async=alerts_async,
            job_id=job_id,
            task_id=task_id,
        )

    def _export_sand(self) -> SandConfigurationPackage:
        payload = ensure_admin_success(self._sand_api.export_configuration())
        if payload is None:
            raise AdminOperationError("SAND configuration export returned no payload")
        return SandConfigurationPackage(payload)

    async def _export_sand_async(self) -> SandConfigurationPackage:
        payload = ensure_admin_success(await self._sand_api.export_configuration_async())
        if payload is None:
            raise AdminOperationError("SAND configuration export returned no payload")
        return SandConfigurationPackage(payload)

    def _export_alerts(self) -> AlertsConfigurationPackage:
        if hasattr(self._alerts_api, "get_config_detailed"):
            response = self._alerts_api.get_config_detailed()
            if int(response.status_code) != 200:
                ensure_admin_success(response.parsed)
                raise _status_failure("Alerts configuration export", response)
            return AlertsConfigurationPackage(bytes(response.content))

        payload = ensure_admin_success(self._alerts_api.get_config())
        file_payload = getattr(payload, "payload", None)
        if file_payload is None:
            raise AdminOperationError("Alerts configuration export returned no ZIP payload")
        return AlertsConfigurationPackage(_read_binary_source(file_payload))

    async def _export_alerts_async(self) -> AlertsConfigurationPackage:
        if hasattr(self._alerts_api, "get_config_detailed_async"):
            response = await self._alerts_api.get_config_detailed_async()
            if int(response.status_code) != 200:
                ensure_admin_success(response.parsed)
                raise _status_failure("Alerts configuration export", response)
            return AlertsConfigurationPackage(bytes(response.content))

        payload = ensure_admin_success(await self._alerts_api.get_config_async())
        file_payload = getattr(payload, "payload", None)
        if file_payload is None:
            raise AdminOperationError("Alerts configuration export returned no ZIP payload")
        return AlertsConfigurationPackage(_read_binary_source(file_payload))

    def _import_sand(
        self,
        package: SandConfigurationPackage,
        *,
        validate_only: bool,
        wait_for_refresh: bool,
    ) -> ConfigurationComponentImportResult:
        response = self._sand_api.import_configuration_detailed(
            body=package.to_model(),
            validate_only=validate_only,
            wait_for_refresh=wait_for_refresh,
        )
        return _sand_import_result(response, validate_only=validate_only)

    async def _import_sand_async(
        self,
        package: SandConfigurationPackage,
        *,
        validate_only: bool,
        wait_for_refresh: bool,
    ) -> ConfigurationComponentImportResult:
        response = await self._sand_api.import_configuration_detailed_async(
            body=package.to_model(),
            validate_only=validate_only,
            wait_for_refresh=wait_for_refresh,
        )
        return _sand_import_result(response, validate_only=validate_only)

    def _import_alerts(
        self,
        package: AlertsConfigurationPackage,
        *,
        alerts_async: bool,
        job_id: str | None,
        task_id: str | None,
    ) -> ConfigurationComponentImportResult:
        body = AlertFile(payload=io.BytesIO(package.raw_bytes()))
        if alerts_async:
            job_id, task_id = _require_alerts_job_ids(job_id, task_id)
            response = self._alerts_api.create_handle_import_async_detailed(
                body=body,
                job_id=job_id,
                task_id=task_id,
            )
        else:
            job_id = task_id = None
            response = self._alerts_api.create_handle_import_detailed(body=body)
        return _alerts_import_result(response, job_id=job_id, task_id=task_id)

    async def _import_alerts_async(
        self,
        package: AlertsConfigurationPackage,
        *,
        alerts_async: bool,
        job_id: str | None,
        task_id: str | None,
    ) -> ConfigurationComponentImportResult:
        # An AsyncClient cannot send the sync stream the sync twin uploads.
        body = _async_file_body(AlertFile(payload=io.BytesIO(package.raw_bytes())))
        if alerts_async:
            job_id, task_id = _require_alerts_job_ids(job_id, task_id)
            # The server's async-import operation; `_async_detailed_async` is the
            # facade's coroutine for it (see AlertsPackageService.import_package_async).
            response = await self._alerts_api.create_handle_import_async_detailed_async(
                body=body,
                job_id=job_id,
                task_id=task_id,
            )
        else:
            job_id = task_id = None
            response = await self._alerts_api.create_handle_import_detailed_async(body=body)
        return _alerts_import_result(response, job_id=job_id, task_id=task_id)


def _skipped_alerts_result() -> ConfigurationComponentImportResult:
    """Return the alerts component of a ``validate_only`` import, which sends nothing."""
    return ConfigurationComponentImportResult(
        component=ALERTS_COMPONENT,
        success=False,
        skipped=True,
        message=(
            "Skipped alerts configuration import because "
            "validate_only=True; the alerts package API does not "
            "support validation-only imports."
        ),
    )


def _component_failure(
    exc: SVIError,
    component: str,
    results: list[ConfigurationComponentImportResult],
) -> SVIError:
    """Return the error an import raises when one component fails.

    Args:
        exc: The SDK error the component raised.
        component: The failed component.
        results: The components imported before it.

    Returns:
        ``exc`` itself, with ``result`` attached, for a ``NetworkError`` or a
        ``MalformedResponseError``; otherwise a ``ConfigurationImportError``
        carrying ``exc``'s fields and the partial result.
    """
    # This caught Exception and raised a new error from
    # str(exc). The status, error code and details were dropped,
    # `except NetworkError` stopped firing, and a timeout on this
    # non-idempotent POST lost `outcome_unknown`, so a caller could
    # not tell "resend" from "check the tenant first". Anything that
    # is not an SDK error is a bug and propagates as itself.
    uncertain = isinstance(exc, MalformedResponseError) or bool(
        getattr(exc, "outcome_unknown", False)
    )
    message = str(exc) or f"{component} configuration import failed"
    if uncertain:
        message += (
            " The outcome is unknown: the import may have been applied. "
            "Check the tenant before importing again."
        )
    failed = ConfigurationComponentImportResult(
        component=component,
        success=False,
        pending=uncertain,
        message=message,
        status_code=exc.status_code,
    )
    result = ConfigurationImportResult(tuple([*results, failed]))
    if isinstance(exc, NetworkError | MalformedResponseError):
        exc.result = result
        return exc
    return ConfigurationImportError(
        str(exc),
        result=result,
        status_code=exc.status_code,
        error_code=exc.error_code,
        details=exc.details,
        remediation=exc.remediation,
        raw=exc.raw,
        outcome_unknown=uncertain,
    )


def _sand_import_result(
    response: Any, *, validate_only: bool
) -> ConfigurationComponentImportResult:
    """Read the SAND import's ``*_detailed`` response into its component result."""
    ensure_admin_success(response.parsed)
    if int(response.status_code) != 200:
        raise _status_failure("SAND configuration import", response)
    return ConfigurationComponentImportResult(
        component=SAND_COMPONENT,
        success=True,
        validated_only=validate_only,
        status_code=int(response.status_code),
        raw=response.parsed,
    )


def _alerts_import_result(
    response: Any, *, job_id: str | None, task_id: str | None
) -> ConfigurationComponentImportResult:
    """Read the alerts import's ``*_detailed`` response into its component result."""
    ensure_admin_success(response.parsed)
    status_code = int(response.status_code)
    if status_code < 200 or status_code >= 300:
        raise _status_failure("Alerts configuration import", response)
    if status_code == 202:
        # 202 is "accepted, not completed". Reporting it as success
        # told the caller the alerts configuration was in place while the
        # server had only queued it. This holds on the synchronous path too.
        tracked = f" as job {job_id!r}, task {task_id!r}" if job_id else ""
        return ConfigurationComponentImportResult(
            component=ALERTS_COMPONENT,
            success=False,
            pending=True,
            job_id=job_id,
            task_id=task_id,
            message=(
                f"The server queued the alerts configuration import{tracked} (HTTP 202); "
                "it has not confirmed that the import was applied."
            ),
            status_code=status_code,
            raw=response.parsed,
        )
    return ConfigurationComponentImportResult(
        component=ALERTS_COMPONENT,
        success=True,
        status_code=status_code,
        raw=response.parsed,
    )


def _status_failure(operation: str, response: Any) -> SVIError:
    """Build the typed error for a status the generated parser did not model.

    Args:
        operation: Human-readable operation name, e.g. ``"SAND configuration import"``.
        response: The ``*_detailed`` response whose status was not a success.

    Returns:
        The typed admin error, carrying the status and whatever the body says.
    """
    # With `raise_on_unexpected_status=False` an undocumented status
    # (401, 403, 409, 412, 429, 503) parsed to None, `ensure_admin_success`
    # passed it, and the fallback raised a bare "... failed" with no status,
    # error code or details. The caller could not tell "sand is down" from
    # "forbidden", and the guide promises those fields on the rejection.
    return _http_status_error(
        "admin",
        operation,
        status_code=int(response.status_code),
        content=bytes(getattr(response, "content", b"") or b""),
    )


__all__ = ["ConfigService"]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import io
import json
import os
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from sasvi.admin import (
    ConfigurationBundle,
    SandConfigurationPackage,
    TransportArchive,
    TransportImportResult,
)
from sasvi.errors import ConfigurationImportError

# --- Bundle fixtures ---------------------------------------------------------

_MIN_SAND_CONFIG = {
    "metadata": {"version": 1},
    "groups": [],
}


def _make_sand_bundle_zip(tmp_path: Path, name: str = "bundle.zip") -> Path:
    """Create a minimal valid SAND-only configuration bundle ZIP on disk.

    Uses the SDK's own ConfigurationBundle so the manifest format/version match
    whatever the production code expects — the bundle round-trips through
    ``ConfigurationBundle.from_zip()`` without further setup.
    """

    target = tmp_path / name
    bundle = ConfigurationBundle(sand=SandConfigurationPackage(_MIN_SAND_CONFIG))
    target.write_bytes(bundle.to_zip_bytes())
    return target


def _transport_zip_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("manifest.properties", "#\n.system.version.number=11.1\n")
        archive.writestr("svi-datahub/documents/person.json", "{}")
        archive.writestr("svi-datahub/documents/case.json", "{}")
        archive.writestr("svi-sand/person.json", "{}")
    return buffer.getvalue()


def _make_transport_zip(tmp_path: Path, name: str = "full.zip") -> Path:
    target = tmp_path / name
    target.write_bytes(_transport_zip_bytes())
    return target


# --- Stub services -----------------------------------------------------------


class _StubTransport:
    def __init__(
        self,
        *,
        import_result: TransportImportResult | None = None,
        raise_on_import: Exception | None = None,
    ) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._import_result = import_result or TransportImportResult(
            status_code=200, components_invoked=2, components_successful=2
        )
        self._raise_on_import = raise_on_import

    def export_all(self, **kwargs: Any) -> TransportArchive | Path:
        self.calls.append(("export_all", kwargs))
        archive = TransportArchive(_transport_zip_bytes())
        to_path = kwargs.get("to_path")
        if to_path is None:
            return archive
        # The CLI streams to disk through the SDK writer; the stub does
        # the same so symlink and overwrite refusals come from the real writer.
        from sasvi._fsutil import write_private_bytes

        write_private_bytes(Path(to_path), archive.raw_bytes(), overwrite=kwargs["overwrite"])
        return Path(to_path)

    def import_all(self, source: Any, **kwargs: Any) -> TransportImportResult:
        assert isinstance(source, TransportArchive)
        self.calls.append(("import_all", kwargs))
        if self._raise_on_import is not None:
            raise self._raise_on_import
        return self._import_result


@dataclass
class _StubComponentResult:
    component: str
    success: bool = True
    skipped: bool = False
    message: str | None = None
    pending: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "component": self.component,
            "success": self.success,
            "skipped": self.skipped,
            "message": self.message,
        }


@dataclass
class _StubImportResult:
    components: tuple[_StubComponentResult, ...]

    @property
    def success(self) -> bool:
        return all(c.success or c.skipped for c in self.components)

    @property
    def pending(self) -> bool:
        return any(c.pending for c in self.components)

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "components": [c.to_dict() for c in self.components],
        }


class _StubConfigDomain:
    def __init__(
        self,
        *,
        import_result: _StubImportResult | None = None,
        raise_on_import: Exception | None = None,
        transport: _StubTransport | None = None,
    ) -> None:
        self.calls: list[dict[str, Any]] = []
        self._import_result = import_result or _StubImportResult((
            _StubComponentResult(component="sand"),
        ))
        self._raise_on_import = raise_on_import
        self.transport = transport or _StubTransport()
        # The CLI reaches everything through client.admin.config.
        self.config = self

    def export_archive(self, **kwargs: Any) -> TransportArchive:
        return self.transport.export_all(**kwargs)

    def import_archive(self, source: Any, **kwargs: Any) -> TransportImportResult:
        return self.transport.import_all(source, **kwargs)

    def export_bundle(self, *, include=None):
        self.calls.append({"export_include": include})
        return ConfigurationBundle(sand=SandConfigurationPackage(_MIN_SAND_CONFIG))

    def import_bundle(
        self,
        source,
        *,
        validate_only: bool = False,
        wait_for_refresh: bool = False,
        **options,
    ):
        self.calls.append({
            "validate_only": validate_only,
            "wait_for_refresh": wait_for_refresh,
            **options,
        })
        if self._raise_on_import is not None:
            raise self._raise_on_import
        return self._import_result


class _StubClient:
    def __init__(self, *, config: _StubConfigDomain) -> None:
        self.admin = config

    def close(self) -> None:
        return None

    def __enter__(self) -> _StubClient:
        return self

    def __exit__(self, *_args: Any) -> None:
        return None


def _install_client(monkeypatch, client) -> None:
    from sasvi.cli import client as cli_client

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: client)


# --- Tests -------------------------------------------------------------------


def test_config_export_defaults_to_full_transport_archive(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))

    out = tmp_path / "full.zip"
    result = cli_runner.invoke(sasvi_app, ["config", "export", str(out)])
    assert result.exit_code == 0, result.output
    assert TransportArchive.from_zip(out).entry_count == 4
    assert "Exported full configuration (4 entries, VI 11.1)" in result.output
    assert config_domain.transport.calls == [("export_all", {"to_path": out, "overwrite": False})]
    assert config_domain.calls == []  # the SDK bundle path was not used


def test_config_export_full_json_and_timeout(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))

    out = tmp_path / "full.zip"
    result = cli_runner.invoke(
        sasvi_app, ["--json", "config", "export", str(out), "--timeout", "45"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["status"] == "ok"
    assert payload["format"] == "sas-transport"
    assert payload["system_version"] == "11.1"
    assert payload["services"] == {"svi-datahub": 2, "svi-sand": 1}
    assert config_domain.transport.calls == [
        ("export_all", {"to_path": out, "overwrite": False, "timeout": 45.0})
    ]


def test_config_export_refuses_existing_file_before_network(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    out = tmp_path / "full.zip"
    out.write_bytes(b"keep me")

    result = cli_runner.invoke(sasvi_app, ["config", "export", str(out)])
    assert result.exit_code == 2, result.output
    assert out.read_bytes() == b"keep me"
    assert config_domain.transport.calls == []


def test_config_export_bundle_format(cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))

    out = tmp_path / "bundle.zip"
    result = cli_runner.invoke(sasvi_app, ["config", "export", str(out), "--format", "bundle"])
    assert result.exit_code == 0, result.output
    assert ConfigurationBundle.from_zip(out).components == ("sand",)
    assert "Exported 1 component(s)" in result.output
    assert config_domain.calls == [{"export_include": None}]
    assert config_domain.transport.calls == []


def test_config_export_bundle_json_with_include(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))

    out = tmp_path / "bundle.zip"
    result = cli_runner.invoke(
        sasvi_app,
        ["--json", "config", "export", str(out), "--format", "bundle", "--include", "sand"],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["status"] == "ok"
    assert payload["format"] == "bundle"
    assert payload["components"] == ["sand"]
    assert payload["size_bytes"] > 0
    assert config_domain.calls == [{"export_include": ["sand"]}]


def test_config_export_rejects_mismatched_options(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    out = tmp_path / "x.zip"

    for args in (
        ["--include", "sand"],
        ["--format", "bundle", "--timeout", "10"],
        ["--format", "yaml"],
    ):
        result = cli_runner.invoke(sasvi_app, ["config", "export", str(out), *args])
        assert result.exit_code == 2, (args, result.output)
    assert config_domain.calls == []
    assert config_domain.transport.calls == []


def test_config_inspect_local_zip(cli_runner, sasvi_app, tmp_path):
    bundle = _make_sand_bundle_zip(tmp_path)
    # Note: no client installed — inspect must not make any API calls.
    result = cli_runner.invoke(sasvi_app, ["--json", "config", "inspect", str(bundle)])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["components"] == ["sand"]
    assert payload["path"] == str(bundle)
    assert payload["manifest"]["format"] == "sasvi.config-bundle"


def test_config_inspect_transport_archive(cli_runner, sasvi_app, tmp_path):
    archive = _make_transport_zip(tmp_path)
    # No client installed — inspect is local only.
    result = cli_runner.invoke(sasvi_app, ["--json", "config", "inspect", str(archive)])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["format"] == "sas-transport"
    assert payload["entry_count"] == 4
    assert payload["folders"] == {".": 1, "svi-datahub/documents": 2, "svi-sand": 1}


def test_config_inspect_missing_file_exit_2(cli_runner, sasvi_app, tmp_path):
    result = cli_runner.invoke(sasvi_app, ["config", "inspect", str(tmp_path / "nope.zip")])
    assert result.exit_code == 2, result.output


def test_config_inspect_unrecognized_zip_exit_2(cli_runner, sasvi_app, tmp_path):
    other = tmp_path / "other.zip"
    with zipfile.ZipFile(other, "w") as archive:
        archive.writestr("readme.txt", "hi")
    not_zip = tmp_path / "not.zip"
    not_zip.write_bytes(b"plain text")

    for path in (other, not_zip):
        result = cli_runner.invoke(sasvi_app, ["config", "inspect", str(path)])
        assert result.exit_code == 2, result.output


def test_config_import_validate_only_skips_confirmation(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    bundle = _make_sand_bundle_zip(tmp_path)

    result = cli_runner.invoke(
        sasvi_app, ["--json", "config", "import", str(bundle), "--validate-only"]
    )
    assert result.exit_code == 0, result.output
    assert config_domain.calls == [{"validate_only": True, "wait_for_refresh": False}]


def test_config_import_requires_yes_in_json_mode(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """In --json mode without --yes the command must abort with exit 2."""

    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    bundle = _make_sand_bundle_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["--json", "config", "import", str(bundle)])
    assert result.exit_code == 2, result.output
    assert config_domain.calls == []  # never reached the API


def test_config_import_yes_runs_import(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    bundle = _make_sand_bundle_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["--json", "config", "import", str(bundle), "--yes"])
    assert result.exit_code == 0, result.output
    assert config_domain.calls == [{"validate_only": False, "wait_for_refresh": False}]


def test_config_import_propagates_failure_exit_one(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    failure = _StubImportResult((
        _StubComponentResult(component="sand", success=False, message="bad data"),
    ))
    config_domain = _StubConfigDomain(import_result=failure)
    _install_client(monkeypatch, _StubClient(config=config_domain))
    bundle = _make_sand_bundle_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["--json", "config", "import", str(bundle), "--yes"])
    assert result.exit_code == 1, result.output


# --- Transport (full) import -------------------------------------------------


def test_config_import_transport_requires_yes_in_json_mode(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    archive = _make_transport_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["--json", "config", "import", str(archive)])
    assert result.exit_code == 2, result.output
    assert config_domain.transport.calls == []


def test_config_import_transport_yes_runs_import(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    archive = _make_transport_zip(tmp_path)

    result = cli_runner.invoke(
        sasvi_app, ["--json", "config", "import", str(archive), "--yes", "--timeout", "90"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"]["success"] is True
    assert config_domain.transport.calls == [("import_all", {"wait": True, "timeout": 90.0})]
    assert config_domain.calls == []  # the bundle importer was not used


def test_config_import_transport_rejects_bundle_only_flags(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    archive = _make_transport_zip(tmp_path)

    for flag in ("--validate-only", "--wait-for-refresh"):
        result = cli_runner.invoke(sasvi_app, ["config", "import", str(archive), "--yes", flag])
        assert result.exit_code == 2, (flag, result.output)
    assert config_domain.transport.calls == []


def test_config_import_bundle_rejects_transport_only_flags(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    bundle = _make_sand_bundle_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["config", "import", str(bundle), "--yes", "--no-wait"])
    assert result.exit_code == 2, result.output
    assert config_domain.calls == []


def test_config_import_bundle_passes_timeout(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """--timeout reaches a bundle import, which outlives the client default."""
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    bundle = _make_sand_bundle_zip(tmp_path)

    result = cli_runner.invoke(
        sasvi_app, ["config", "import", str(bundle), "--yes", "--timeout", "900"]
    )

    assert result.exit_code == 0, result.output
    assert config_domain.calls[-1]["timeout"] == 900.0


def test_config_import_transport_no_wait_reports_job(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    queued = TransportImportResult(
        status_code=202, accepted=True, job_url="https://viya.example.test/jobs/1"
    )
    config_domain = _StubConfigDomain(transport=_StubTransport(import_result=queued))
    _install_client(monkeypatch, _StubClient(config=config_domain))
    archive = _make_transport_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["config", "import", str(archive), "--yes", "--no-wait"])
    assert result.exit_code == 0, result.output
    assert "https://viya.example.test/jobs/1" in result.output
    assert config_domain.transport.calls == [("import_all", {"wait": False})]


def test_config_import_transport_failure_lists_every_message(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    failed = TransportImportResult(
        status_code=200,
        components_invoked=3,
        components_successful=1,
        translated_messages=("svi-datahub: bad entity", "svi-sand: bad type"),
    )
    error = ConfigurationImportError(
        "Transport import failed: 2 of 3 configuration providers failed to import",
        result=failed,
        details=failed.translated_messages,
    )
    config_domain = _StubConfigDomain(transport=_StubTransport(raise_on_import=error))
    _install_client(monkeypatch, _StubClient(config=config_domain))
    archive = _make_transport_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["config", "import", str(archive), "--yes"])
    assert result.exit_code == 1, result.output
    assert "2 of 3 configuration providers failed" in result.output
    assert "svi-datahub: bad entity" in result.output
    assert "svi-sand: bad type" in result.output


def test_config_import_bundle_component_error_prints_partial_result(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    from sasvi.admin import ConfigurationComponentImportResult, ConfigurationImportResult

    partial = ConfigurationImportResult((
        ConfigurationComponentImportResult(component="sand", success=True),
        ConfigurationComponentImportResult(component="alerts", success=False, message="bad zip"),
    ))
    error = ConfigurationImportError("bad zip", result=partial)
    config_domain = _StubConfigDomain(raise_on_import=error)
    _install_client(monkeypatch, _StubClient(config=config_domain))
    bundle = _make_sand_bundle_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["--json", "config", "import", str(bundle), "--yes"])
    assert result.exit_code == 1, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["success"] is False
    assert [c["component"] for c in payload["components"]] == ["sand", "alerts"]


def test_config_import_bundle_reports_a_queued_component_as_queued(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """A pending alerts import prints "queued", not "Imported" or "failed"."""
    from sasvi.admin import ConfigurationComponentImportResult, ConfigurationImportResult

    queued = ConfigurationImportResult((
        ConfigurationComponentImportResult(component="sand", success=True),
        ConfigurationComponentImportResult(
            component="alerts", success=False, pending=True, status_code=202
        ),
    ))
    _install_client(monkeypatch, _StubClient(config=_StubConfigDomain(import_result=queued)))
    bundle = _make_sand_bundle_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["config", "import", str(bundle), "--yes"])

    assert result.exit_code == 0, result.output
    assert "queued" in result.output
    assert "alerts" in result.output
    assert "Imported 2" not in result.output


def test_config_import_bundle_network_error_prints_what_was_imported(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """A timeout reaches the error boundary and the partial result is still shown."""
    from sasvi.admin import ConfigurationComponentImportResult, ConfigurationImportResult
    from sasvi.errors import NetworkError

    error = NetworkError("POST /svi-alert/config failed without a complete response")
    error.result = ConfigurationImportResult((
        ConfigurationComponentImportResult(component="sand", success=True),
        ConfigurationComponentImportResult(component="alerts", success=False, pending=True),
    ))
    _install_client(monkeypatch, _StubClient(config=_StubConfigDomain(raise_on_import=error)))
    bundle = _make_sand_bundle_zip(tmp_path)

    result = cli_runner.invoke(sasvi_app, ["config", "import", str(bundle), "--yes"])

    assert result.exit_code != 0, result.output
    assert "sand" in result.output
    assert "without a complete response" in result.output


# --- Private, symlink-safe export writes -------------------------------


@pytest.mark.skipif(os.name != "posix", reason="POSIX file modes")
@pytest.mark.parametrize("fmt", ["full", "bundle"])
def test_config_export_writes_owner_only_file_despite_umask(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path, fmt
):
    """The tenant export is created 0600 even under a permissive umask."""
    _install_client(monkeypatch, _StubClient(config=_StubConfigDomain()))
    out = tmp_path / f"{fmt}.zip"
    previous = os.umask(0)
    try:
        result = cli_runner.invoke(sasvi_app, ["config", "export", str(out), "--format", fmt])
    finally:
        os.umask(previous)
    assert result.exit_code == 0, result.output
    assert stat.S_IMODE(out.stat().st_mode) == 0o600


@pytest.mark.skipif(os.name != "posix", reason="POSIX file modes")
def test_config_export_overwrite_replaces_content_and_tightens_mode(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """--overwrite still replaces the file, and a 0644 file ends up 0600."""
    _install_client(monkeypatch, _StubClient(config=_StubConfigDomain()))
    out = tmp_path / "full.zip"
    out.write_bytes(b"old")
    out.chmod(0o644)

    result = cli_runner.invoke(sasvi_app, ["config", "export", str(out), "--overwrite"])
    assert result.exit_code == 0, result.output
    assert out.read_bytes() == _transport_zip_bytes()
    assert stat.S_IMODE(out.stat().st_mode) == 0o600


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="needs symlinks")
@pytest.mark.parametrize("overwrite", [False, True])
def test_config_export_refuses_symlink_destination(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path, overwrite
):
    """A planted symlink must not redirect the export to another file."""
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    victim = tmp_path / "victim.txt"
    victim.write_bytes(b"untouched")
    link = tmp_path / "link.zip"
    link.symlink_to(victim)

    args = ["config", "export", str(link)] + (["--overwrite"] if overwrite else [])
    result = cli_runner.invoke(sasvi_app, args)
    assert result.exit_code == 2, result.output
    assert victim.read_bytes() == b"untouched"
    assert config_domain.transport.calls == []


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="needs symlinks")
def test_write_private_bytes_refuses_symlink_raced_in(tmp_path):
    """The writer itself refuses a symlink that appears after the CLI pre-check."""
    from sasvi.cli._fsutil import write_private_bytes

    victim = tmp_path / "victim.txt"
    victim.write_bytes(b"untouched")
    link = tmp_path / "link.zip"
    link.symlink_to(victim)
    with pytest.raises(OSError):
        write_private_bytes(link, b"data", overwrite=True)
    with pytest.raises(FileExistsError):
        write_private_bytes(link, b"data", overwrite=False)
    assert victim.read_bytes() == b"untouched"


@pytest.mark.parametrize("value", ["0", "-5", "nan", "inf"])
def test_config_export_rejects_invalid_timeout_before_network(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path, value
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    result = cli_runner.invoke(
        sasvi_app, ["config", "export", str(tmp_path / "x.zip"), "--timeout", value]
    )
    assert result.exit_code == 2, result.output
    assert config_domain.transport.calls == []


@pytest.mark.parametrize("value", ["0", "-1"])
def test_config_import_rejects_non_positive_timeout_as_usage_error(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path, value
):
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))
    archive = _make_transport_zip(tmp_path)

    result = cli_runner.invoke(
        sasvi_app, ["config", "import", str(archive), "--yes", "--timeout", value]
    )
    assert result.exit_code == 2, result.output
    assert "--timeout must be a positive" in result.output
    assert config_domain.transport.calls == []


def test_config_export_rejects_an_unknown_include_before_network(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """`--include bogus` exited 1 with an HTTP-trace hint although nothing was sent."""
    config_domain = _StubConfigDomain()
    _install_client(monkeypatch, _StubClient(config=config_domain))

    result = cli_runner.invoke(
        sasvi_app,
        ["config", "export", str(tmp_path / "b.zip"), "--format", "bundle", "--include", "bogus"],
    )

    assert result.exit_code == 2, result.output
    assert "--verbose" not in result.output
    assert config_domain.calls == []


# --- Hostile inputs and the symlink raced in ---------------------------


class _RacingTransport(_StubTransport):
    """Plants a symlink at the destination after the CLI's pre-check, before the write."""

    def __init__(self, victim: Path) -> None:
        super().__init__()
        self._victim = victim

    def export_all(self, **kwargs: Any) -> TransportArchive | Path:
        Path(kwargs["to_path"]).symlink_to(self._victim)
        return super().export_all(**kwargs)


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="needs symlinks")
def test_config_export_reports_a_symlink_raced_in_as_a_usage_error(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """The writer refused the link, but the refusal exited 70 instead of 2."""
    victim = tmp_path / "victim.txt"
    victim.write_bytes(b"untouched")
    out = tmp_path / "full.zip"
    config_domain = _StubConfigDomain(transport=_RacingTransport(victim))
    _install_client(monkeypatch, _StubClient(config=config_domain))

    result = cli_runner.invoke(sasvi_app, ["config", "export", str(out), "--overwrite"])

    assert result.exit_code == 2, result.output
    assert "symbolic link" in result.output
    assert victim.read_bytes() == b"untouched"
    assert out.is_symlink()


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="needs symlinks")
def test_write_export_reports_the_writers_symlink_refusal_as_a_usage_error(tmp_path):
    """The ``errno.ELOOP`` branch this replaces was unreachable."""
    from sasvi.cli.commands.config import _write_export
    from sasvi.cli.errors import CLIAbort

    victim = tmp_path / "victim.txt"
    victim.write_bytes(b"untouched")
    link = tmp_path / "link.zip"
    link.symlink_to(victim)

    with pytest.raises(CLIAbort) as caught:
        _write_export(link, b"PK", overwrite=True)

    assert caught.value.exit_code == 2
    assert victim.read_bytes() == b"untouched"


def _corrupt_transport_zip(tmp_path: Path) -> Path:
    """A transport ZIP whose manifest entry is flagged as encrypted."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("manifest.properties", "#\n.system.version.number=11.1\n")
    raw = bytearray(buffer.getvalue())
    raw[6] |= 1
    central = raw.rfind(b"PK\x01\x02")
    raw[central + 8] |= 1
    target = tmp_path / "hostile.zip"
    target.write_bytes(bytes(raw))
    return target


def test_config_inspect_reports_a_corrupt_archive_as_a_usage_error(
    cli_runner, sasvi_app, configured_env, tmp_path
):
    """An encrypted or corrupt entry exited 70 as an internal error."""
    result = cli_runner.invoke(
        sasvi_app, ["config", "inspect", str(_corrupt_transport_zip(tmp_path))]
    )

    assert result.exit_code == 2, result.output
    assert "Cannot read" in result.output


def test_config_inspect_refuses_an_oversized_file_before_opening_it(
    cli_runner, sasvi_app, configured_env, tmp_path, monkeypatch
):
    """The sniff opened the ZIP, and its central directory, before any size check."""
    from sasvi.cli.commands import config as config_cmd

    monkeypatch.setattr(config_cmd, "_INSPECT_MAX_SOURCE_BYTES", 64)
    big = tmp_path / "big.zip"
    big.write_bytes(_transport_zip_bytes())
    opened: list[str] = []
    original = zipfile.ZipFile.__init__

    def observed(self, file, *args, **kwargs):
        opened.append(str(file))
        original(self, file, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, "__init__", observed)

    result = cli_runner.invoke(sasvi_app, ["config", "inspect", str(big)])

    assert result.exit_code == 2, result.output
    assert "above the 64-byte limit" in result.output
    assert opened == []


def test_the_cli_inspect_cap_matches_the_sdk_loader_default() -> None:
    from sasvi.admin._transport import _ARCHIVE_MAX_SOURCE_BYTES
    from sasvi.cli.commands.config import _INSPECT_MAX_SOURCE_BYTES

    assert _INSPECT_MAX_SOURCE_BYTES == _ARCHIVE_MAX_SOURCE_BYTES

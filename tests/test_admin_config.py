# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""client.admin.config: archive delegation, bundle entry points, deprecated aliases."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from sasvi.admin import ConfigDomain, ConfigService


class _RecordingTransport:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def _record(self, name: str, *args: Any, **kwargs: Any) -> str:
        self.calls.append((name, args, kwargs))
        return name

    def export_all(self, **kwargs: Any) -> str:
        return self._record("export_all", **kwargs)

    async def export_all_async(self, **kwargs: Any) -> str:
        return self._record("export_all_async", **kwargs)

    def import_all(self, source: Any, **kwargs: Any) -> str:
        return self._record("import_all", source, **kwargs)

    async def import_all_async(self, source: Any, **kwargs: Any) -> str:
        return self._record("import_all_async", source, **kwargs)


def _service(transport: Any) -> ConfigService:
    return ConfigService(
        sand_api=SimpleNamespace(), alerts_api=SimpleNamespace(), transport=transport
    )


def _domain() -> ConfigDomain:
    return ConfigDomain(
        datahub_api=SimpleNamespace(),
        sand_api=SimpleNamespace(),
        alerts_api=SimpleNamespace(),
        workflows_api=SimpleNamespace(),
    )


def test_archive_methods_delegate_to_transport() -> None:
    transport = _RecordingTransport()
    config = _service(transport)

    assert config.export_archive(timeout=42) == "export_all"
    assert asyncio.run(config.export_archive_async(timeout=7)) == "export_all_async"
    assert config.import_archive(b"zip", wait=False, timeout=9, poll_interval=1) == "import_all"
    assert asyncio.run(config.import_archive_async(b"zip")) == "import_all_async"

    # to_path and overwrite are forwarded too, off by default.
    assert transport.calls[0] == (
        "export_all",
        (),
        {"timeout": 42, "to_path": None, "overwrite": False},
    )
    assert transport.calls[1] == (
        "export_all_async",
        (),
        {"timeout": 7, "to_path": None, "overwrite": False},
    )
    assert transport.calls[2] == (
        "import_all",
        (b"zip",),
        {"wait": False, "timeout": 9, "poll_interval": 1},
    )
    name, args, kwargs = transport.calls[3]
    assert (name, args, kwargs["wait"]) == ("import_all_async", (b"zip",), True)


def test_domain_exposes_config_bound_to_its_transport() -> None:
    domain = _domain()
    assert isinstance(domain.config, ConfigService)
    assert domain.config._transport is domain.transport
    assert "config" in domain.managers()
    assert repr(domain.config) == "ConfigService()"


@pytest.mark.parametrize(
    "alias",
    [
        "export_configuration",
        "export_configuration_zip",
        "load_configuration_zip",
        "import_configuration",
        "import_configuration_zip",
    ],
)
def test_bundle_aliases_are_gone_from_the_domain(alias: str) -> None:
    """1.0 removed the 0.x aliases; the bundle calls live on ``admin.config`` only."""
    assert not hasattr(_domain(), alias)

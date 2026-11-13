# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for the spec-version manifest and the spec lock it renders."""

from __future__ import annotations

import hashlib
import re

import pytest

from tools.generate_sdk import SERVICE_SPECS
from tools.generate_sdk._manifest import MANIFEST_PATH, compare_manifest, render_manifest


def test_render_manifest_is_deterministic() -> None:
    assert render_manifest() == render_manifest()


def test_manifest_covers_every_service_with_correct_hashes() -> None:
    namespace: dict[str, object] = {}
    exec(render_manifest(), namespace)  # noqa: S102 - rendering our own module
    spec_manifest = namespace["SPEC_MANIFEST"]
    assert isinstance(spec_manifest, dict)

    assert sorted(spec_manifest) == sorted(SERVICE_SPECS)
    for service_key, entry in spec_manifest.items():
        service = SERVICE_SPECS[service_key]
        assert entry["spec_file"] == service.source.name
        assert entry["spec_version"] == service.spec_version
        assert entry["spec_sha256"] == service.sha256, (
            f"{service_key}: the lock changed without regenerating the manifest"
        )


def test_every_service_pins_an_https_url_and_a_sha256() -> None:
    # An empty or malformed pin would let any bytes through.
    for key, service in SERVICE_SPECS.items():
        assert service.url.startswith("https://developer.sas.com/"), key
        assert re.fullmatch(r"[0-9a-f]{64}", service.sha256), key


def test_sources_md_matches_the_lock() -> None:
    """openapi_definitions/SOURCES.md is the human-readable copy of the lock."""

    from tools.generate_sdk._specs import ROOT

    text = (ROOT / "openapi_definitions" / "SOURCES.md").read_text(encoding="utf-8")
    rows = {
        cells[0]: cells
        for line in text.splitlines()
        if line.startswith("| ") and not line.startswith("| Service")
        for cells in [[c.strip().strip("`<>") for c in line.strip("|").split("|")]]
    }
    assert sorted(rows) == sorted(SERVICE_SPECS)
    for key, service in SERVICE_SPECS.items():
        assert rows[key] == [
            key,
            service.source.name,
            service.spec_version,
            service.url,
            service.sha256,
        ], key


@pytest.mark.specs
def test_local_spec_files_match_the_lock() -> None:
    for key, service in SERVICE_SPECS.items():
        actual = hashlib.sha256(service.source.read_bytes()).hexdigest()
        assert actual == service.sha256, f"{key}: {service.source.name} differs from the lock"


def test_committed_manifest_matches_rendered() -> None:
    """Fast drift guard: catches a spec edit without regeneration even when
    the full ``--check`` run is skipped."""

    assert MANIFEST_PATH.is_file(), "src/sasvi/_generated/_manifest.py is missing — regenerate"
    assert compare_manifest() == []


def test_manifest_is_importable_from_the_package() -> None:
    from sasvi._generated import _manifest

    assert _manifest.GENERATOR_NAME == "openapi-python-client"
    assert _manifest.GENERATOR_VERSION
    assert set(_manifest.SPEC_MANIFEST) == set(SERVICE_SPECS)

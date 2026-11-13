# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""sasvi.compatibility() reports what this release was built and verified against."""

from __future__ import annotations

import dataclasses
import datetime
import json

import pytest

import sasvi
from sasvi import CompatibilityInfo, ServiceApi, ViyaCadence, compatibility
from sasvi._generated import _manifest

# live-waiver: compatibility / CompatibilityInfo / ServiceApi / ViyaCadence -- offline; reads
# packaged data only, no tenant call to verify.


def test_services_mirror_the_generator_manifest():
    info = compatibility()
    assert [s.service for s in info.services] == sorted(_manifest.SPEC_MANIFEST)
    for service in info.services:
        entry = _manifest.SPEC_MANIFEST[service.service]
        assert service.major == entry["spec_version"]
        assert service.spec_file == entry["spec_file"]


def test_services_are_read_from_the_manifest_not_hardcoded(monkeypatch):
    fake = {"widgets": {"spec_file": "widgets-v3-openapi.yml", "spec_version": "3"}}
    monkeypatch.setattr(_manifest, "SPEC_MANIFEST", fake)
    assert compatibility().services == (ServiceApi("widgets", "3", "widgets-v3-openapi.yml"),)


def test_reports_the_installed_sdk_version_and_at_least_one_cadence():
    info = compatibility()
    assert info.sdk_version == sasvi.__version__
    assert info.running_python
    assert info.viya_cadences
    assert all(c.track in ("Stable", "LTS") for c in info.viya_cadences)


def test_to_dict_is_json_serializable_with_iso_dates():
    info = CompatibilityInfo(
        sdk_version="9.9.9",
        running_python="3.12.0",
        services=(ServiceApi("alerts", "6", "svi-alert-v6-openapi.yml"),),
        viya_cadences=(
            ViyaCadence("Stable", "2026.03", None),
            ViyaCadence("LTS", "2026.03", datetime.date(2026, 9, 13)),
        ),
    )
    payload = json.loads(json.dumps(info.to_dict()))
    assert payload == {
        "sdk_version": "9.9.9",
        "running_python": "3.12.0",
        "services": [{"service": "alerts", "major": "6", "spec_file": "svi-alert-v6-openapi.yml"}],
        "viya_cadences": [
            {"track": "Stable", "version": "2026.03", "live_verified_on": None},
            {"track": "LTS", "version": "2026.03", "live_verified_on": "2026-09-13"},
        ],
    }


def test_values_are_frozen():
    info = compatibility()
    with pytest.raises(dataclasses.FrozenInstanceError):
        info.sdk_version = "0"  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        info.services[0].major = "0"  # type: ignore[misc]

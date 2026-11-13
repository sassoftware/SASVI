# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Service registry: which OpenAPI specs exist and where output goes."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import yaml

# This file lives at tools/generate_sdk/_specs.py — three parents up to the repo root.
ROOT = Path(__file__).resolve().parent.parent.parent
# The spec files are not committed. They are downloaded from the public
# developer.sas.com portal and checked against the SHA-256 pinned below, so a
# changed or tampered download never reaches the generator.
OPENAPI_DIR = Path(os.environ.get("SASVI_OPENAPI_DIR") or ROOT / "openapi_definitions")
PORTAL_SPEC_URL = "https://developer.sas.com/api/apis/{slug}/specifications/openapi.yml"
PACKAGE_DIR = ROOT / "src" / "sasvi" / "_generated"
API_PACKAGE_DIR = ROOT / "src" / "sasvi" / "api"
BUILD_DIR = ROOT / "build" / "sdk_codegen"


@dataclass(frozen=True)
class ServiceSpec:
    key: str
    source: Path
    package_dir: Path
    default_path: str
    spec_title: str
    spec_version: str
    #: Public download URL of the pinned spec.
    url: str = ""
    #: SHA-256 of the pinned spec bytes. The lock: generation refuses any other bytes.
    sha256: str = ""
    inject_bearer_auth: bool = True


@dataclass(frozen=True)
class GeneratedService:
    service: ServiceSpec
    normalized_spec_path: Path
    generator_config_path: Path
    generated_output_path: Path
    facade_output_path: Path | None
    removed_internal_operations: int
    media_type_overrides: dict[str, str]
    # Internal surface that is not an operation. Defaults keep older
    # constructors working.
    removed_internal_parameters: int = 0
    removed_internal_properties: int = 0
    removed_internal_schemas: int = 0


SERVICE_SPECS: dict[str, ServiceSpec] = {
    "alerts": ServiceSpec(
        key="alerts",
        source=OPENAPI_DIR / "svi-alert-v9-openapi.yml",
        package_dir=PACKAGE_DIR / "alerts",
        default_path="/svi-alert",
        spec_title="Visual Investigator Alerts",
        spec_version="9",
        url=PORTAL_SPEC_URL.format(slug="svi-alert-v9"),
        sha256="6f621772d890e29fc116dde4ac822aee88a9799b9f1afa8d9ec7804fe237ad3b",
    ),
    "datahub": ServiceSpec(
        key="datahub",
        source=OPENAPI_DIR / "svi-datahub-v11-openapi.yml",
        package_dir=PACKAGE_DIR / "datahub",
        default_path="/svi-datahub",
        spec_title="Data Hub",
        spec_version="11",
        url=PORTAL_SPEC_URL.format(slug="svi-datahub-v11"),
        sha256="e52c88e05c5bdcdbdf81dd14771aff212c8c5e02dab490fa375d2b24afe49fad",
    ),
    "sand": ServiceSpec(
        key="sand",
        source=OPENAPI_DIR / "svi-sand-v11-openapi.yml",
        package_dir=PACKAGE_DIR / "sand",
        default_path="/svi-sand",
        spec_title="Search And Discovery",
        spec_version="11",
        url=PORTAL_SPEC_URL.format(slug="svi-sand-v11"),
        sha256="c834045df3ec5b6d5362d4632bc10845d1397706ffc17fdf6799948c02949d38",
    ),
    "workflows": ServiceSpec(
        key="workflows",
        source=OPENAPI_DIR / "workflows-v4-openapi.yml",
        package_dir=PACKAGE_DIR / "workflows",
        default_path="/svi-datahub/workflows",
        spec_title="Visual Investigator Workflow",
        spec_version="4",
        url=PORTAL_SPEC_URL.format(slug="workflows-v4"),
        sha256="b36bbdab1b1e00eaca028891fe49a31e7b15d45db9087f18292d002800c7355e",
    ),
    "files": ServiceSpec(
        key="files",
        source=OPENAPI_DIR / "files-v9-openapi.yml",
        package_dir=PACKAGE_DIR / "files",
        default_path="/files",
        spec_title="Files",
        spec_version="9",
        url=PORTAL_SPEC_URL.format(slug="files-v9"),
        sha256="b75d3283a161af3b11ca0ded3d4fc9ef2009b43319f7312d854b8d0d4a67ffc9",
    ),
    "folders": ServiceSpec(
        key="folders",
        source=OPENAPI_DIR / "folders-v7-openapi.yml",
        package_dir=PACKAGE_DIR / "folders",
        default_path="/folders",
        spec_title="Folders",
        spec_version="7",
        url=PORTAL_SPEC_URL.format(slug="folders-v7"),
        sha256="a60915e2ad7d85532ccdd31a0d53f8518cc884d10926e52306e87d99a828c688",
    ),
    "transport": ServiceSpec(
        key="transport",
        source=OPENAPI_DIR / "svi-transport-v1-openapi.yml",
        package_dir=PACKAGE_DIR / "transport",
        default_path="/svi-transport",
        spec_title="Visual Investigator Transport",
        spec_version="1",
        url=PORTAL_SPEC_URL.format(slug="svi-transport-v1"),
        sha256="b6594fe970e5304643f19c3ba64db510507b8e1214cb299bcd03cafd223140ac",
    ),
    "saslogon": ServiceSpec(
        key="saslogon",
        source=OPENAPI_DIR / "SASLogon-v1-openapi.yml",
        package_dir=PACKAGE_DIR / "saslogon",
        default_path="/SASLogon",
        spec_title="SAS Logon",
        spec_version="1",
        url=PORTAL_SPEC_URL.format(slug="SASLogon-v1"),
        sha256="27551f8e48fd72c24fb543834677537c18f33cc2d6b750eb10c4c40c79f069b2",
        inject_bearer_auth=False,
    ),
}

#: Services with a raw facade in ``sasvi.api``. SAS Logon has none on purpose:
#: the token client is reached through ``sasvi.auth``, not a raw binding. Every
#: service listed here must produce its facade, or ``--check`` fails.
FACADE_CLASS_NAMES: dict[str, str] = {
    "alerts": "AlertsAPI",
    "datahub": "DatahubAPI",
    "files": "FilesAPI",
    "folders": "FoldersAPI",
    "sand": "SandAPI",
    "transport": "TransportAPI",
    "workflows": "WorkflowsAPI",
}

FACADE_TARGETS: dict[str, Path] = {
    service_name: API_PACKAGE_DIR / f"{service_name}.py" for service_name in FACADE_CLASS_NAMES
}


def load_yaml(path: Path) -> dict[str, Any]:
    loaded = yaml.safe_load(path.read_text())
    if not isinstance(loaded, dict):
        raise ValueError(f"Expected {path} to contain a top-level mapping")
    return cast(dict[str, Any], loaded)

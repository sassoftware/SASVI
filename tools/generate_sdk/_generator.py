# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Generator invocation and output syncing for one service."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

from tools.check_source_headers import stamp_file, stamp_tree

from ._facade import write_operation_index, write_service_facade
from ._fetch import require_verified
from ._lazy import write_lazy_models_init
from ._normalize import collect_media_type_overrides, normalize_spec_with_removals
from ._patches import run_patches
from ._specs import (
    FACADE_CLASS_NAMES,
    ROOT,
    SERVICE_SPECS,
    GeneratedService,
    ServiceSpec,
    load_yaml,
)

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
"""Templates that replace the generator's own of the same name."""


def write_yaml(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document, sort_keys=False))


def write_json(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")


def run_generator(normalized_spec_path: Path, config_path: Path, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-m",
        "openapi_python_client",
        "generate",
        "--path",
        str(normalized_spec_path),
        "--meta",
        "none",
        "--config",
        str(config_path),
        "--output-path",
        str(output_path),
        "--overwrite",
        "--fail-on-warning",
        # The endpoint template adds stream() and stream_async() to
        # operations with a binary response; every other template is the
        # package's own.
        "--custom-template-path",
        str(TEMPLATE_DIR),
    ]
    env = dict(os.environ)
    env["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{env.get('PATH', '')}"
    subprocess.run(command, check=True, cwd=ROOT, env=env)


def build_service(service: ServiceSpec, artifact_root: Path) -> GeneratedService:
    source_spec = load_yaml(service.source)
    normalized_spec, removals = normalize_spec_with_removals(source_spec, service)
    media_type_overrides = collect_media_type_overrides(normalized_spec)

    service_root = artifact_root / service.key
    normalized_spec_path = service_root / "normalized.yml"
    generator_config_path = service_root / "openapi-python-client.json"
    generated_output_path = service_root / "output"
    facade_output_path = service_root / f"{service.key}_api.py"

    write_yaml(normalized_spec_path, normalized_spec)
    write_json(
        generator_config_path,
        {
            "content_type_overrides": media_type_overrides,
            "literal_enums": True,
            "post_hooks": [
                # Generated code is exempt from docstring rules (D); ignore them
                # here so the project's ruff `D` selection does not rewrite the
                # generated output and cause codegen-drift check failures.
                "ruff check . --fix-only --extend-select=I --extend-ignore=D",
                "ruff format .",
            ],
        },
    )

    run_generator(normalized_spec_path, generator_config_path, generated_output_path)
    run_patches(generated_output_path, service)
    write_lazy_models_init(generated_output_path)
    write_operation_index(generated_output_path)
    write_service_facade(service, generated_output_path, facade_output_path)
    # Stamp last: the steps above parse and rewrite the generator's own output.
    stamp_tree(generated_output_path)
    if facade_output_path.exists():
        stamp_file(facade_output_path)

    return GeneratedService(
        service=service,
        normalized_spec_path=normalized_spec_path,
        generator_config_path=generator_config_path,
        generated_output_path=generated_output_path,
        facade_output_path=facade_output_path if service.key in FACADE_CLASS_NAMES else None,
        removed_internal_operations=removals.operations,
        media_type_overrides=media_type_overrides,
        removed_internal_parameters=removals.parameters,
        removed_internal_properties=removals.properties,
        removed_internal_schemas=removals.schemas,
    )


def sync_generated_tree(source: Path, target: Path) -> None:
    # The committed tree was removed before the copy, so a generator
    # run that produced nothing deleted the committed client.
    if not source.is_dir() or not any(source.iterdir()):
        raise FileNotFoundError(f"Generated tree {source} is missing or empty; nothing synced")
    # The committed tree was removed before the copy, so a disk-full or
    # permission error mid-copy left no tree at all. The copy now lands in a
    # sibling staging directory and is renamed into place once complete.
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = target.parent / f".{target.name}.sync-staging"
    retired = target.parent / f".{target.name}.sync-retired"
    for leftover in (staging, retired):
        if leftover.exists():
            shutil.rmtree(leftover)
    try:
        shutil.copytree(source, staging)
        ruff_cache = staging / ".ruff_cache"
        if ruff_cache.exists():
            shutil.rmtree(ruff_cache)
        for pycache_dir in staging.rglob("__pycache__"):
            if pycache_dir.is_dir():
                shutil.rmtree(pycache_dir)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    if target.exists():
        os.replace(target, retired)
    os.replace(staging, target)
    shutil.rmtree(retired, ignore_errors=True)


def sync_generated_file(source: Path, target: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"Generated file {source} is missing; nothing synced")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source.read_text())


def generate_selected_services(
    service_names: list[str], artifact_root: Path
) -> list[GeneratedService]:
    # Check every selected spec against the lock before generating
    # anything, so unpinned bytes never reach the generated tree.
    for service_name in service_names:
        require_verified(SERVICE_SPECS[service_name])
    generated: list[GeneratedService] = []
    for service_name in service_names:
        generated.append(build_service(SERVICE_SPECS[service_name], artifact_root))
    return generated

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""SDK code generation pipeline.

The pipeline turns the pinned OpenAPI specs (downloaded into ``openapi_definitions/``)
into the generated clients under ``src/sasvi/_generated/`` and the raw facades
under ``src/sasvi/api/``. See ``README.md`` in this package for the module map
and a stage-by-stage diagram, and ``website/docs/Contributing/Api-Version-Updates.md``
for the API version-update runbook.

This ``__init__`` re-exports the public surface so existing imports
(``from tools.generate_sdk import SERVICE_SPECS``) keep working unchanged.
"""

from __future__ import annotations

from ._cli import main, parse_args
from ._compare import compare_files, compare_trees, tree_digest
from ._facade import load_operation_index, render_facade_module, write_operation_index
from ._generator import (
    build_service,
    generate_selected_services,
    run_generator,
    sync_generated_file,
    sync_generated_tree,
)
from ._normalize import (
    collapse_duplicate_binary_request_variants,
    collect_media_type_overrides,
    iter_operations,
    normalize_operation_ids,
    normalize_spec_document,
    remove_internal_operations,
    resolve_ref,
)
from ._patches import (
    REGISTRY,
    Patch,
    PatchError,
    _prefer_request_content_type_in_source,
    render_patch_table,
    request_content_type_winners,
    run_patches,
)
from ._specs import (
    FACADE_CLASS_NAMES,
    FACADE_TARGETS,
    OPENAPI_DIR,
    PACKAGE_DIR,
    SERVICE_SPECS,
    GeneratedService,
    ServiceSpec,
    load_yaml,
)

__all__ = [
    "FACADE_CLASS_NAMES",
    "FACADE_TARGETS",
    "OPENAPI_DIR",
    "PACKAGE_DIR",
    "REGISTRY",
    "SERVICE_SPECS",
    "GeneratedService",
    "Patch",
    "PatchError",
    "ServiceSpec",
    "_prefer_request_content_type_in_source",
    "build_service",
    "collapse_duplicate_binary_request_variants",
    "collect_media_type_overrides",
    "compare_files",
    "compare_trees",
    "generate_selected_services",
    "iter_operations",
    "load_operation_index",
    "load_yaml",
    "main",
    "normalize_operation_ids",
    "normalize_spec_document",
    "parse_args",
    "remove_internal_operations",
    "render_facade_module",
    "render_patch_table",
    "request_content_type_winners",
    "resolve_ref",
    "run_generator",
    "run_patches",
    "sync_generated_file",
    "sync_generated_tree",
    "tree_digest",
    "write_operation_index",
]

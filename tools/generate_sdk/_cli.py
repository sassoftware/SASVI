# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Command-line entry point: generate, --service selection, --check, --fetch, --list-specs."""

from __future__ import annotations

import argparse
import shutil

from ._compare import compare_files, compare_trees
from ._fetch import fetch, render_spec_table
from ._generator import generate_selected_services, sync_generated_file, sync_generated_tree
from ._manifest import compare_manifest, write_manifest
from ._patches import render_patch_table
from ._specs import BUILD_DIR, FACADE_TARGETS, SERVICE_SPECS


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate sasvi service clients.")
    parser.add_argument(
        "--service",
        action="append",
        choices=sorted(SERVICE_SPECS),
        dest="services",
        help="Regenerate only the selected service. May be passed multiple times.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=(
            "Compare freshly generated output against committed generated code "
            "without writing changes."
        ),
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help=(
            "Download the pinned OpenAPI specs that are missing locally and check "
            "each against its locked SHA-256. Generates nothing."
        ),
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "With --fetch: download even specs whose local copy matches the lock, "
            "to check whether developer.sas.com has changed them."
        ),
    )
    parser.add_argument(
        "--list-specs",
        action="store_true",
        help="Print the spec lock and each local file's state as a markdown table and exit.",
    )
    parser.add_argument(
        "--list-patches",
        action="store_true",
        help="Print the post-generation patch registry as a markdown table and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.list_patches:
        print(render_patch_table(), end="")
        return 0
    if args.list_specs:
        print(render_spec_table(), end="")
        return 0
    selected_services = args.services or list(SERVICE_SPECS)
    if args.fetch:
        problems = fetch(selected_services, force=args.force)
        if problems:
            print("Spec fetch failed:")
            for problem in problems:
                print(f"  - {problem}")
            return 1
        print("All selected specs match the lock.")
        return 0
    artifact_root = BUILD_DIR / ("check" if args.check else "generate")

    if artifact_root.exists():
        shutil.rmtree(artifact_root)

    generated_services = generate_selected_services(selected_services, artifact_root)

    if args.check:
        # The manifest derives from the spec files alone, so it is
        # checked in full even when only some services were selected.
        differences: list[str] = list(compare_manifest())
        for generated_service in generated_services:
            differences.extend([
                f"{generated_service.service.key}: {difference}"
                for difference in compare_trees(
                    generated_service.generated_output_path,
                    generated_service.service.package_dir,
                )
            ])
            if generated_service.facade_output_path is not None:
                differences.extend([
                    f"{generated_service.service.key}: {difference}"
                    for difference in compare_files(
                        generated_service.facade_output_path,
                        FACADE_TARGETS[generated_service.service.key],
                    )
                ])
        if differences:
            print("Generated SDK is out of date:")
            for difference in differences:
                print(f"  - {difference}")
            return 1

        print("Generated SDK is up to date.")
        return 0

    for generated_service in generated_services:
        sync_generated_tree(
            generated_service.generated_output_path,
            generated_service.service.package_dir,
        )
        if generated_service.facade_output_path is not None:
            sync_generated_file(
                generated_service.facade_output_path,
                FACADE_TARGETS[generated_service.service.key],
            )
        print(
            f"generated {generated_service.service.key}: "
            f"removed {generated_service.removed_internal_operations} internal operations, "
            f"{generated_service.removed_internal_parameters} internal parameters, "
            f"{generated_service.removed_internal_properties} internal properties, "
            f"{generated_service.removed_internal_schemas} internal schemas, "
            f"{len(generated_service.media_type_overrides)} media type overrides"
        )

    write_manifest()
    print("wrote spec-version manifest to src/sasvi/_generated/_manifest.py")
    return 0

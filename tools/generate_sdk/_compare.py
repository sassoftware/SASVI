# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Byte-level drift detection between freshly generated and committed trees."""

from __future__ import annotations

import hashlib
from pathlib import Path

IGNORED_GENERATED_PREFIXES = (".ruff_cache/", "__pycache__/")
IGNORED_GENERATED_SUFFIXES = (".pyc", ".pyo")


def tree_digest(root: Path) -> dict[str, str]:
    if not root.exists():
        return {}

    digest: dict[str, str] = {}
    for file_path in sorted(path for path in root.rglob("*") if path.is_file()):
        relative_path = file_path.relative_to(root).as_posix()
        path_parts = file_path.relative_to(root).parts
        if relative_path.startswith(IGNORED_GENERATED_PREFIXES):
            continue
        if any(part == "__pycache__" for part in path_parts):
            continue
        if relative_path.endswith(IGNORED_GENERATED_SUFFIXES):
            continue
        digest[relative_path] = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return digest


def compare_trees(expected: Path, actual: Path) -> list[str]:
    expected_digest = tree_digest(expected)
    actual_digest = tree_digest(actual)
    # An absent or empty generated tree is a generator failure, not an
    # SDK that is up to date, even when the committed tree is empty too.
    if not expected_digest:
        return [f"not generated: {expected.name} is missing or empty"]
    differences: list[str] = []

    for missing in sorted(expected_digest.keys() - actual_digest.keys()):
        differences.append(f"missing file: {missing}")
    for extra in sorted(actual_digest.keys() - expected_digest.keys()):
        differences.append(f"unexpected file: {extra}")
    for shared in sorted(expected_digest.keys() & actual_digest.keys()):
        if expected_digest[shared] != actual_digest[shared]:
            differences.append(f"changed file: {shared}")

    return differences


def compare_files(expected: Path, actual: Path) -> list[str]:
    # A freshly generated file that was never written returned no
    # difference, so --check reported the SDK up to date while the facade
    # generator had produced nothing.
    if not expected.exists() and not actual.exists():
        return [f"missing file: {expected.name} (neither generated nor committed)"]
    if not expected.exists():
        return [f"not generated: {expected.name}"]
    if not actual.exists():
        return [f"missing file: {actual.name}"]

    expected_digest = hashlib.sha256(expected.read_bytes()).hexdigest()
    actual_digest = hashlib.sha256(actual.read_bytes()).hexdigest()
    if expected_digest != actual_digest:
        return [f"changed file: {actual.name}"]
    return []

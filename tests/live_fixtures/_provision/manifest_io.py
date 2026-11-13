# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""YAML <-> TenantManifest serialization."""

from __future__ import annotations

from typing import Any

import yaml

from tests.live_fixtures._provision.specs.manifest import TenantManifest


def to_yaml(manifest: TenantManifest) -> str:
    """Render a TenantManifest as canonical YAML."""
    payload: dict[str, Any] = manifest.model_dump(mode="json", exclude_defaults=False)
    return yaml.safe_dump(payload, sort_keys=False, default_flow_style=False, indent=2)


def from_yaml(text: str) -> TenantManifest:
    """Parse YAML into a TenantManifest, raising ValidationError on schema mismatches.

    An empty document is an empty manifest. Any other root that is not a
    mapping is refused.
    """
    data = yaml.safe_load(text)
    if data is None:
        data = {}
    # Every falsy root (false, 0, []) became {}, an empty desired
    # tenant, and a plan against it proposed deleting every sdt_ object.
    if not isinstance(data, dict):
        raise ValueError(
            f"A tenant manifest must be a YAML mapping, not {type(data).__name__}: {data!r}"
        )
    return TenantManifest.model_validate(data)


__all__ = ["from_yaml", "to_yaml"]

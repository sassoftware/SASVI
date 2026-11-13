# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tier gating for live tests.

Pure, offline-testable logic: no pytest, no network, no client imports.
Tiers control how much a live test session may touch the tenant:

* Tier 1 (``read``): read-only checks.
* Tier 2 (``data``): data-plane writes against provisioned fixtures.
* Tier 3 (``config``): config-plane provisioning (create/alter entities etc.).
"""

from __future__ import annotations

import os
from collections.abc import Iterable

TIER_READ = 1
TIER_DATA = 2
TIER_CONFIG = 3
DEFAULT_TIER = 2

TIER_ALIASES = {"read": 1, "data": 2, "config": 3}
TIER_NAMES = {1: "read", 2: "data", 3: "config"}
TIER_MARKERS = {"live_read": 1, "live_data": 2, "live_config": 3}

SKIP_PREFIX = "tier-gated:"

_TRUE_VALUES = frozenset({"1", "true", "yes"})
_FALSE_VALUES = frozenset({"0", "false", "no"})


def parse_tier(raw: str | None) -> int:
    """Parse a tier declaration such as ``SASVI_TEST_TIER``.

    Args:
        raw: Raw value, e.g. ``"3"`` or ``"config"``. ``None`` or empty
            (after stripping) yields :data:`DEFAULT_TIER`. Matching is
            case-insensitive.

    Returns:
        The tier number (1, 2, or 3).

    Raises:
        ValueError: If the value is not a recognized tier number or alias.
    """
    if raw is None:
        return DEFAULT_TIER
    value = raw.strip().lower()
    if not value:
        return DEFAULT_TIER
    if value in TIER_ALIASES:
        return TIER_ALIASES[value]
    if value in {"1", "2", "3"}:
        return int(value)
    accepted = ", ".join([*sorted(str(n) for n in TIER_NAMES), *sorted(TIER_ALIASES)])
    raise ValueError(f"invalid tier {raw!r}: accepted values are {accepted}")


def required_tier(marker_names: Iterable[str]) -> int | None:
    """Return the highest tier required by the given marker names.

    Args:
        marker_names: Marker names applied to a test item.

    Returns:
        The maximum tier among recognized tier markers, or ``None`` if no
        tier marker is present.
    """
    tiers = [TIER_MARKERS[name] for name in marker_names if name in TIER_MARKERS]
    return max(tiers) if tiers else None


def skip_reason(required: int, declared: int) -> str:
    """Build the skip reason for a tier-gated test.

    Args:
        required: Tier the test requires.
        declared: Tier declared for the session.

    Returns:
        A reason string starting with :data:`SKIP_PREFIX`, naming both tiers
        and hinting at the ``SASVI_TEST_TIER`` setting needed to run the test.
    """
    return (
        f"{SKIP_PREFIX} requires {TIER_NAMES[required]} (tier {required}); "
        f"session tier {TIER_NAMES[declared]} ({declared}); "
        f"set SASVI_TEST_TIER={required}"
    )


def tenant_import_allowed() -> bool:
    """Whether the session may overwrite the tenant configuration with an import.

    Controlled by ``SASVI_TEST_ALLOW_TENANT_IMPORT``: only ``"1"``, ``"true"`` or
    ``"yes"`` (case-insensitive) allow it; unset forbids it. Unlike
    provisioning, the default is *off*: a transport import rewrites every
    configuration provider in one step with no dry run, so it belongs on a
    disposable tenant only.

    Returns:
        ``True`` if a full-tenant import may run.
    """
    raw = os.environ.get("SASVI_TEST_ALLOW_TENANT_IMPORT")
    return raw is not None and raw.strip().lower() in {"1", "true", "yes"}


def provision_allowed() -> bool:
    """Whether the session may apply provisioning changes to the tenant.

    Controlled by the ``SASVI_TEST_ALLOW_PROVISION`` environment variable:
    unset, ``"1"``, ``"true"``, or ``"yes"`` (case-insensitive) allow
    provisioning; ``"0"``, ``"false"``, or ``"no"`` forbid it.

    Returns:
        ``True`` if provisioning is allowed.

    Raises:
        ValueError: If the environment variable holds an unrecognized value.
    """
    raw = os.environ.get("SASVI_TEST_ALLOW_PROVISION")
    if raw is None:
        return True
    value = raw.strip().lower()
    if not value or value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    raise ValueError(
        f"invalid SASVI_TEST_ALLOW_PROVISION {raw!r}: accepted values are 1/true/yes or 0/false/no"
    )

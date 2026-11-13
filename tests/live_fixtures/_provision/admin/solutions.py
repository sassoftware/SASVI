# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Solution catalog helpers.

VI has no solutions listing or create endpoint — the catalog is the set of
distinct `solutionName`/`solutionLabel` pairs observed across configured
objects. Solutions are provisioned out-of-band (installing a SAS solution
package); object creation does NOT create one. Naming an unknown solution on
an entity/relationship/reference-list create is rejected by the API with
errorCode `solutionWithNameNotFound`, so callers must use an existing
solution (or the tenant default). `resolve_label` reuses the tenant's label
for a known solution, falling back to a humanized name otherwise.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx2

from sasvi import SVIClient
from sasvi.errors import SVIError
from tests.live_fixtures._provision.admin.constants import SOLUTION_LABEL, SOLUTION_NAME

logger = logging.getLogger(__name__)


def humanize(name: str) -> str:
    return name.replace("_", " ").replace("-", " ").title()


def known_solutions(client: SVIClient) -> dict[str, str]:
    """name -> label for every solution referenced by an entity or
    relationship. One listAll + one relationships GET; cheap enough to call
    per mutation."""
    from tests.live_fixtures._provision.admin import entities as admin_entities
    from tests.live_fixtures._provision.admin import relationships as admin_rel

    catalog: dict[str, str] = {SOLUTION_NAME: SOLUTION_LABEL}

    def absorb(items: list[dict[str, Any]]) -> None:
        for item in items:
            name = item.get("solutionName")
            if name and name not in catalog:
                catalog[name] = str(item.get("solutionLabel") or humanize(name))

    absorb(admin_entities.list_summaries(client))
    try:
        absorb(admin_rel.list_summaries(client))
    except (SVIError, httpx2.HTTPError) as exc:
        # The entity sweep covers the common case; a relationship-only solution
        # falls back to a humanized label. Say so instead of passing.
        logger.warning("Could not list relationship solutions (%s); labels may be generic", exc)
    return catalog


def resolve_label(client: SVIClient, solution: str | None) -> tuple[str, str]:
    """(solutionName, solutionLabel) for a spec's `solution` field. None means
    the tenant default. Existing solutions keep their tenant label so object
    payloads never drift labels apart within one solution."""
    if not solution or solution == SOLUTION_NAME:
        return SOLUTION_NAME, SOLUTION_LABEL
    return solution, known_solutions(client).get(solution, humanize(solution))


__all__ = ["humanize", "known_solutions", "resolve_label"]

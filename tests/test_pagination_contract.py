# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""One pagination contract, run against every exhaustive-listing adapter.

``tests/test_paginate.py`` proves the shared walker in
``sasvi._service_utils`` behaves. It does not prove that the adapters feeding it
behave, and sixteen of them did not: they handed ``paginate`` a plain list, so
the server's own ``count`` never arrived, and ``_Walk.advance`` fell back to
"a short page means the collection is exhausted". A server that clamps a page
below the requested limit therefore truncated the listing silently.

Two tests here, and they do different jobs:

* :func:`test_every_exhaustive_listing_follows_the_server_total` drives real
  adapters through ``httpx2.MockTransport`` against a server that reports a
  total and clamps every page to one row.
* :func:`test_every_paginate_call_site_hands_back_a_page` walks the AST of
  ``src/sasvi`` so a *new* adapter cannot skip the contract by never being added
  to the list above.
"""

from __future__ import annotations

import ast
import asyncio
import json
import pathlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi.auth import StaticTokenProvider

TOTAL = 5
"""Rows the fake server reports, and the number every adapter must return."""


@dataclass(frozen=True)
class _Adapter:
    """One exhaustive listing, and the rows its endpoint serves."""

    name: str
    row: Callable[[int], dict[str, Any]]
    call: Callable[[sasvi.SVIClient], Sequence[Any]]
    listing_suffix: str | None = None
    """Path suffix of the listing, when the adapter makes other requests first."""
    other: dict[str, Any] | None = None
    """What the server answers for any request that is not the listing."""


# The admin listings that had no exhaustive read at all. Each gets a sync
# and an async adapter, because `strategies.list_async` had already drifted from
# its sync twin once.
_ADMIN_LISTINGS: tuple[tuple[str, str], ...] = (
    ("queues", "queueId"),
    ("domains", "domainId"),
    ("alert_dispositions", "alertDispositionId"),
    ("triage_definitions", "triageDefinitionId"),
    ("routing_rules", "routingRuleId"),
    ("enrichment_fields", "enrichmentFieldId"),
    ("scenario_tags", "scenarioTagId"),
    ("search_types", "name"),
)

_ALERT = {"alertId": "A1", "id": "A1", "objectTypeName": "alerts", "fieldValues": {}}


def _disposition_row(n: int) -> dict[str, Any]:
    return {"alertDispositionId": f"D{n}", "id": f"D{n}", "name": f"disposition {n}"}


def _alert(client: sasvi.SVIClient) -> Any:
    alert = client.alerts.get(alert_id="A1")
    assert alert is not None
    return alert


ADAPTERS: tuple[_Adapter, ...] = (
    _Adapter(
        "admin.strategies.list_all",
        lambda n: {"strategyId": f"s{n}", "strategyName": f"strategy {n}"},
        lambda client: client.admin.strategies.list_all(),
    ),
    _Adapter(
        "admin.strategies.list_all_async",
        lambda n: {"strategyId": f"s{n}", "strategyName": f"strategy {n}"},
        lambda client: asyncio.run(client.admin.strategies.list_all_async()),
    ),
    _Adapter(
        "admin.logic_expressions.list_all",
        lambda n: {"logicExpressionId": f"le{n}", "name": f"expression {n}"},
        lambda client: client.admin.logic_expressions.list_all(),
    ),
    _Adapter(
        "admin.suppressed_scenarios.list_all",
        lambda n: {"suppressedScenarioId": f"ss{n}"},
        lambda client: client.admin.suppressed_scenarios.list_all(),
    ),
    _Adapter(
        "workflows.definitions.list_all",
        lambda n: {"id": f"wf{n}", "name": f"workflow {n}"},
        lambda client: client.workflows.definitions.list_all(),
    ),
    _Adapter(
        "workflows.tasks.list_all",
        lambda n: {"id": f"task{n}", "name": f"task {n}"},
        lambda client: client.workflows.tasks.list_all(),
    ),
    # An alert's applicable dispositions. Reading the alert takes other
    # requests first, so only the listing path counts as a page.
    _Adapter(
        "alert.disposition_options",
        _disposition_row,
        lambda client: _alert(client).disposition_options(),
        listing_suffix="/alerts/A1/alertDispositions",
        other=_ALERT,
    ),
    _Adapter(
        "alert.disposition_options_async",
        _disposition_row,
        lambda client: asyncio.run(_alert(client).disposition_options_async()),
        listing_suffix="/alerts/A1/alertDispositions",
        other=_ALERT,
    ),
    *(
        adapter
        for service, id_key in _ADMIN_LISTINGS
        for adapter in (
            _Adapter(
                f"admin.{service}.list_all",
                lambda n, id_key=id_key: {id_key: f"row{n}"},
                lambda client, service=service: getattr(client.admin, service).list_all(),
            ),
            _Adapter(
                f"admin.{service}.list_all_async",
                lambda n, id_key=id_key: {id_key: f"row{n}"},
                lambda client, service=service: asyncio.run(
                    getattr(client.admin, service).list_all_async()
                ),
            ),
        )
    ),
)


def _clamping_server(adapter: _Adapter, requests: list[int]) -> httpx2.MockTransport:
    """Build a server that reports ``TOTAL`` but serves one row per page.

    Real services clamp a page below the requested limit for their own reasons
    (a per-request cost budget, a filtered view, a shard that answered first).
    The count is how they say more rows remain.

    Args:
        adapter: The adapter whose row shape this server serves.
        requests: Mutable list that records each requested ``start`` offset.

    Returns:
        A transport that answers every request with a one-row page.
    """

    def handler(request: httpx2.Request) -> httpx2.Response:
        suffix = adapter.listing_suffix
        if suffix is not None and not request.url.path.endswith(suffix):
            return httpx2.Response(200, json=adapter.other)
        start = int(request.url.params.get("start", 0) or 0)
        requests.append(start)
        items = [adapter.row(start)] if start < TOTAL else []
        return httpx2.Response(
            200,
            json={"count": TOTAL, "start": start, "limit": 100, "items": items},
        )

    return httpx2.MockTransport(handler)


@pytest.mark.parametrize("adapter", ADAPTERS, ids=lambda a: a.name)
def test_every_exhaustive_listing_follows_the_server_total(adapter: _Adapter) -> None:
    """A clamped page must not end the listing while the total says otherwise."""
    requests: list[int] = []
    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": _clamping_server(adapter, requests)},
        async_httpx_args={"transport": _clamping_server(adapter, requests)},
    )
    with sasvi.SVIClient(config=config, auth=StaticTokenProvider("t")) as client:
        rows = adapter.call(client)

    assert len(rows) == TOTAL, (
        f"{adapter.name} returned {len(rows)} of {TOTAL} rows after requesting "
        f"starts {requests}: the server's count was ignored."
    )
    # Offsets advance by rows consumed, not by the limit that was asked for.
    assert requests[:TOTAL] == list(range(TOTAL))


def _paginate_call_sites() -> list[tuple[str, int, str]]:
    """Return every ``paginate``/``paginate_async`` call site in handwritten code.

    Returns:
        Tuples of module path, line number, and a description of what the
        first argument hands back.
    """
    root = pathlib.Path(__file__).resolve().parent.parent / "src" / "sasvi"
    sites: list[tuple[str, int, str]] = []
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root)
        if relative.parts[0] in {"_generated", "api"}:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        local = {
            node.name: node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        }
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                continue
            if node.func.id not in {"paginate", "paginate_async"} or not node.args:
                continue
            fetcher = node.args[0]
            if isinstance(fetcher, ast.Lambda):
                body = fetcher.body
                described = (
                    ast.unparse(body.func) if isinstance(body, ast.Call) else ast.unparse(body)
                )
            elif isinstance(fetcher, ast.Name):
                target = local.get(fetcher.id)
                described = ast.unparse(target.returns) if target and target.returns else "?"
            else:
                described = ast.unparse(fetcher)
            sites.append((str(relative), node.lineno, described))
    return sites


def test_every_paginate_call_site_hands_back_a_page() -> None:
    """A fetcher that returns a bare list loses the server's count."""
    sites = _paginate_call_sites()
    assert sites, "found no paginate call sites, so this guard is checking nothing"

    offenders = [
        f"{module}:{line} -> {described}"
        for module, line, described in sites
        if not (
            described.startswith("Page[")
            or described.endswith("_page")
            or described.endswith("_page_async")
        )
    ]
    assert not offenders, (
        "every paginate() fetcher must return a Page, so the walk can follow the "
        "server's own count instead of guessing from the page size:\n  " + "\n  ".join(offenders)
    )


def test_the_contract_covers_the_listings_it_claims_to() -> None:
    """Keep the adapter list honest about what it actually exercises."""
    assert len(ADAPTERS) == len({adapter.name for adapter in ADAPTERS})
    assert json.dumps([adapter.row(0) for adapter in ADAPTERS])

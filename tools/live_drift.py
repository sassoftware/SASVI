# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Read-only tenant catalogue + ``sdt_`` namespace drift vs the fixture manifest.

Two views, both read-only (this tool never mutates the tenant):

1. **Whole-tenant catalogue** — entity type names plus relationship /
   workflow / queue / reference-list counts (the read-only half of the old
   dynamic-discovery explorer).
2. **``sdt_`` namespace drift** — the observed ``sdt_`` fixture namespace
   (``tests.live_fixtures.provision.snapshot_scoped``) diffed against
   ``tests/live_fixtures/manifest.yaml`` via ``plan_provision``.

Exit codes: 0 in-sync, 3 drift, 1 error, 2 refused (reserved flag).

Connection settings come from the standard flags, the environment, or
the repo-root ``.env`` (autoloaded from any directory; ``SASVI_DOTENV``
names another file). Credentials are never printed; the tenant is identified
by host only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from ._live_env import _apply_env_overrides, _env, _load_dotenv

if TYPE_CHECKING:
    from sasvi import SVIClient
    from tests.live_fixtures._provision.specs.manifest import TenantManifest


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    _load_dotenv()
    parser = argparse.ArgumentParser(
        prog="python -m tools.live_drift",
        description=(
            "Read-only tenant catalogue and sdt_ fixture-namespace drift vs the manifest."
        ),
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="Manifest path (default: tests/live_fixtures/manifest.yaml).",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    parser.add_argument(
        "--probe-writes",
        action="store_true",
        help="Reserved: opt-in write-capability probes. NOT implemented yet.",
    )
    parser.add_argument("--base-url", default=_env("SASVI_BASE_URL", None, aliases=("VIYA_URL",)))
    parser.add_argument("--username", default=_env("SASVI_USERNAME", None))
    parser.add_argument("--password", default=_env("SASVI_PASSWORD", None))
    parser.add_argument("--verify-ssl", default=_env("SASVI_VERIFY_SSL", None))
    parser.add_argument("--timeout", default=_env("SASVI_TIMEOUT", None))
    return parser.parse_args(argv)


def _host_only(base_url: str) -> str:
    return urlsplit(base_url).hostname or "<unknown>"


def catalogue(client: SVIClient) -> dict[str, Any]:
    """Best-effort read-only whole-tenant summary.

    Every section failure is recorded under ``errors`` instead of crashing —
    a partially readable tenant still yields a useful catalogue.
    """
    counts: dict[str, int] = {}
    errors: dict[str, str] = {}
    result: dict[str, Any] = {"entity_types": None, "counts": counts, "errors": errors}
    try:
        result["entity_types"] = sorted(
            str(record.name)
            for record in client.admin.entity_types.list()
            if getattr(record, "name", None)
        )
        counts["entity_types"] = len(result["entity_types"])
    except Exception as exc:  # noqa: BLE001 - catalogue is best-effort, read-only
        errors["entity_types"] = f"{type(exc).__name__}: {exc}"
    sections = {
        "relationships": lambda: client.admin.relationship_types.list(),
        "workflows": lambda: client.admin.workflows.list(),
        "queues": lambda: client.admin.queues.list(),
        "reference_lists": lambda: client.admin.reference_lists.list(),
    }
    for label, list_records in sections.items():
        try:
            counts[label] = len(list(list_records()))
        except Exception as exc:  # noqa: BLE001 - catalogue is best-effort, read-only
            errors[label] = f"{type(exc).__name__}: {exc}"
    return result


def sdt_view(snapshot: TenantManifest) -> dict[str, Any]:
    """Flatten a scoped snapshot into the observed ``sdt_`` object inventory."""
    return {
        "entities": [e.name for e in snapshot.entities],
        "children": [f"{e.name}/{c.name}" for e in snapshot.entities for c in e.children],
        "relationships": [r.key for r in snapshot.relationships],
        "reference_lists": [r.name for r in snapshot.reference_lists],
        "permissions": len(snapshot.permissions),
    }


def _print_text(cat: dict[str, Any], view: dict[str, Any], plan: Any) -> None:
    print("tenant catalogue:")
    entity_types = cat["entity_types"]
    if entity_types is not None:
        print(f"  entity types ({len(entity_types)}): {', '.join(entity_types) or '<none>'}")
    for label in ("relationships", "workflows", "queues", "reference_lists"):
        if label in cat["counts"]:
            print(f"  {label.replace('_', ' ')}: {cat['counts'][label]}")
    for label, detail in sorted(cat["errors"].items()):
        print(f"  {label}: unreadable ({detail})", file=sys.stderr)
    print("observed sdt_ namespace:")
    for label in ("entities", "children", "relationships", "reference_lists"):
        print(f"  {label.replace('_', ' ')}: {', '.join(view[label]) or '<none>'}")
    print(f"  permissions: {view['permissions']}")
    print("drift vs manifest:")
    print(plan.pretty())
    if not plan.is_empty:
        print(f"summary: {plan.summary()}")


def _run(client: SVIClient, manifest: TenantManifest, args: argparse.Namespace) -> int:
    from tests.live_fixtures import provision

    cat = catalogue(client)
    view = sdt_view(provision.snapshot_scoped(client))
    plan = provision.plan_provision(client, manifest)
    if args.json:
        print(
            json.dumps(
                {
                    "catalogue": cat,
                    "sdt_namespace": view,
                    "plan": plan.model_dump(mode="json"),
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        _print_text(cat, view, plan)
    return 0 if plan.is_empty else 3


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.probe_writes:
        # Reserved before touching env or network — no client is ever built.
        print("--probe-writes is reserved but not implemented yet", file=sys.stderr)
        return 2
    if not args.base_url:
        print("error: provide --base-url or set SASVI_BASE_URL", file=sys.stderr)
        return 1
    _apply_env_overrides(args)

    from tests.live.support import build_live_client, live_settings_from_env
    from tests.live_fixtures import provision

    manifest_path = args.manifest if args.manifest is not None else provision.MANIFEST_PATH
    try:
        manifest = provision.load_manifest(manifest_path)
    except (OSError, ValueError) as exc:
        print(f"error loading manifest {manifest_path}: {exc}", file=sys.stderr)
        return 1

    print(f"tenant: {_host_only(args.base_url)}", file=sys.stderr)
    try:
        client = build_live_client(live_settings_from_env())
    except Exception as exc:  # noqa: BLE001 - CLI boundary: report, don't traceback
        print(f"error connecting: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    try:
        return _run(client, manifest, args)
    except Exception as exc:  # noqa: BLE001 - CLI boundary: report, don't traceback
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())

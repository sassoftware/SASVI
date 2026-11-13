# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Janitor: sweep expired live-test leftovers from the tenant.

Live and perf tests name their disposable records with managed, timestamped
tokens (``{prefix}-{%Y%m%d%H%M%S}-{hex}``; see ``tests.live.support.unique_token``
and ``tests.live_fixtures.session.run_token``, whose prefixes are
``tests.live_fixtures.session.MANAGED_TOKEN_PREFIXES``). This tool parses the
embedded UTC timestamp out of each name and deletes what is older than
``--ttl-hours``:

* documents of the manifest entities (plus ``investigation`` and any
  ``--entity`` extras), matched on the display label;
* alerts, matched on ``alert_trigger_text`` (``--no-alerts`` skips them);
* alert domains whose id starts with ``sdt_`` and embeds an expired token
  (``--no-domains`` skips them).

Dry-run by default: pass ``--yes`` to delete. It never touches entity types,
relationships, permissions or reference lists; archived ``sdt_rl_*`` and
``sdk_perf_reference_list_*`` lists accumulate because the server has no hard
delete for reference lists.
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from tests.live_fixtures.session import MANAGED_TOKEN_PREFIXES, alert_trigger

from ._live_env import _apply_env_overrides, _env, _load_dotenv

if TYPE_CHECKING:
    from sasvi import SVIClient
    from sasvi.documents import Document

DEFAULT_TTL_HOURS = 24.0
# The defaults were ("sdk-live", "svi-dyn", "probe"); nothing in tests/
# mints "svi-dyn" or "probe", and every perf token starts with "perf-", so a
# crashed perf run's documents were reported as "0 candidates" forever.
DEFAULT_PREFIXES = MANAGED_TOKEN_PREFIXES
DEFAULT_EXTRA_ENTITIES = ("investigation",)
#: Alert domains the live suite creates carry this id prefix (test_config_live).
DOMAIN_PREFIX = "sdt_"

_PAGE_LIMIT = 100
# Safety net, not a correctness bound: pagination must provably terminate
# even if the server keeps returning full pages (10k docs per entity is far
# beyond any test-suite leak).
_MAX_PAGES = 100

_TIMESTAMP_RE = re.compile(r"(?<!\d)(\d{14})(?!\d)")


# ──────────────────────────────────────────────────────────────────────────
# Pure helpers (offline-testable)
# ──────────────────────────────────────────────────────────────────────────


def parse_token_timestamp(name: str) -> dt.datetime | None:
    """Extract the embedded UTC ``%Y%m%d%H%M%S`` timestamp from a token.

    Returns the first 14-digit run that parses as a valid timestamp, as an
    aware UTC datetime, or ``None`` when the name carries no parseable stamp.
    """
    for match in _TIMESTAMP_RE.finditer(name):
        try:
            parsed = dt.datetime.strptime(match.group(1), "%Y%m%d%H%M%S")
        except ValueError:
            continue
        return parsed.replace(tzinfo=dt.timezone.utc)
    return None


def find_expired(
    names: Iterable[str],
    *,
    now: dt.datetime,
    ttl: dt.timedelta,
    prefixes: Iterable[str] = DEFAULT_PREFIXES,
    separator: str = "-",
) -> list[str]:
    """Return the names that carry a managed prefix and an expired timestamp.

    A name qualifies when it starts with ``{prefix}{separator}`` for one of
    `prefixes`, embeds a parseable UTC timestamp, and that timestamp is at
    least `ttl` before `now`. Unparseable or unprefixed names are never
    returned: the janitor must not guess about records it does not own.
    """
    markers = tuple(f"{prefix}{separator}" for prefix in prefixes)
    expired: list[str] = []
    for name in names:
        if not name.startswith(markers):
            continue
        stamp = parse_token_timestamp(name)
        if stamp is None:
            continue
        if now - stamp >= ttl:
            expired.append(name)
    return expired


def dedupe_by_id(documents: Iterable[Any]) -> list[Any]:
    """Return `documents` with every repeated ``document_id`` dropped, first one kept.

    A server that ignores ``start`` returns the same page over and over; the
    page cap bounds the listing, and this keeps each leftover from being
    deleted (and failing) once per repeated page.
    """
    seen: set[Any] = set()
    unique: list[Any] = []
    for document in documents:
        key = getattr(document, "document_id", None)
        if key is not None and key in seen:
            continue
        if key is not None:
            seen.add(key)
        unique.append(document)
    return unique


# ──────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    _load_dotenv()
    parser = argparse.ArgumentParser(
        prog="python -m tools.live_janitor",
        description="Delete expired live-test leftovers (dry-run unless --yes).",
    )
    parser.add_argument(
        "--ttl-hours",
        type=float,
        default=DEFAULT_TTL_HOURS,
        help=f"Age threshold in hours (default {DEFAULT_TTL_HOURS:g}).",
    )
    parser.add_argument(
        "--prefix",
        action="append",
        dest="prefixes",
        default=None,
        help=f"Managed token prefix; repeatable (default: {', '.join(DEFAULT_PREFIXES)}).",
    )
    parser.add_argument(
        "--entity",
        action="append",
        dest="entities",
        default=None,
        help="Extra entity type to sweep; repeatable (added to the manifest "
        "entities plus 'investigation').",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="Manifest path (default: tests/live_fixtures/manifest.yaml).",
    )
    parser.add_argument(
        "--no-alerts",
        action="store_true",
        help="Do not sweep alerts whose trigger text carries a managed token.",
    )
    parser.add_argument(
        "--no-domains",
        action="store_true",
        help=f"Do not sweep alert domains whose id starts with {DOMAIN_PREFIX!r}.",
    )
    parser.add_argument("--yes", action="store_true", help="Delete (default is dry-run).")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    parser.add_argument("--base-url", default=_env("SASVI_BASE_URL", None, aliases=("VIYA_URL",)))
    parser.add_argument("--username", default=_env("SASVI_USERNAME", None))
    parser.add_argument("--password", default=_env("SASVI_PASSWORD", None))
    parser.add_argument("--verify-ssl", default=_env("SASVI_VERIFY_SSL", None))
    parser.add_argument("--timeout", default=_env("SASVI_TIMEOUT", None))
    return parser.parse_args(argv)


def _list_documents(client: SVIClient, entity_type_name: str) -> list[Document]:
    """Page through every document of one entity type, with a hard page cap."""
    documents: list[Document] = []
    start = 0
    for _ in range(_MAX_PAGES):
        page = client.documents.list(
            entity_type_name=entity_type_name, start=start, limit=_PAGE_LIMIT
        )
        documents.extend(page)
        if len(page) < _PAGE_LIMIT:
            return documents
        start += len(page)
    print(
        f"warning: page cap reached listing {entity_type_name}; "
        f"scanned only the first {len(documents)} documents",
        file=sys.stderr,
    )
    return documents


def _list_alerts(client: SVIClient) -> list[Any]:
    """Page through the tenant's alerts, newest first, with the same page cap."""
    alerts: list[Any] = []
    start = 0
    for _ in range(_MAX_PAGES):
        page = client.alerts.list(start=start, limit=_PAGE_LIMIT)
        alerts.extend(page)
        if len(page) < _PAGE_LIMIT:
            return alerts
        start += len(page)
    print(
        f"warning: page cap reached listing alerts; scanned only the first {len(alerts)}",
        file=sys.stderr,
    )
    return alerts


def _sweep_entities(manifest_entities: list[str], extras: list[str] | None) -> list[str]:
    ordered: list[str] = []
    for name in [*manifest_entities, *DEFAULT_EXTRA_ENTITIES, *(extras or [])]:
        if name not in ordered:
            ordered.append(name)
    return ordered


class _Sweep:
    """One janitor pass: collects candidates, deletes on ``--yes``, keeps every failure."""

    def __init__(
        self, *, now: dt.datetime, ttl: dt.timedelta, prefixes: tuple[str, ...], yes: bool
    ):
        self.now = now
        self.ttl = ttl
        self.prefixes = prefixes
        self.yes = yes
        self.candidates: list[dict[str, Any]] = []
        self.deleted: list[dict[str, Any]] = []
        self.failures: list[dict[str, Any]] = []
        self.skipped: list[dict[str, Any]] = []

    def _age_hours(self, name: str) -> float | None:
        stamp = parse_token_timestamp(name)
        return round((self.now - stamp).total_seconds() / 3600, 1) if stamp else None

    def _consider(self, record: dict[str, Any], delete: Any) -> None:
        self.candidates.append(record)
        if not self.yes:
            return
        try:
            delete()
            self.deleted.append(record)
        except Exception as exc:  # noqa: BLE001 - collect, keep sweeping
            self.failures.append({
                **record,
                "op": "delete",
                "error": f"{type(exc).__name__}: {exc}",
            })

    def documents(self, client: SVIClient, entity: str) -> None:
        try:
            documents = dedupe_by_id(_list_documents(client, entity))
        except Exception as exc:  # noqa: BLE001 - collect, keep sweeping
            # An entity type that simply doesn't exist on this tenant (or
            # is hidden from this user) is an expected condition for the
            # default extras (e.g. `investigation`), not a sweep failure.
            message = str(exc)
            if "was not found" in message or "not have the necessary permissions" in message:
                self.skipped.append({"entity": entity, "reason": "entity type not visible"})
            else:
                self.failures.append({
                    "entity": entity,
                    "op": "list",
                    "error": f"{type(exc).__name__}: {exc}",
                })
            return
        by_label: dict[str, list[Document]] = {}
        for document in documents:
            if document.label:
                by_label.setdefault(document.label, []).append(document)
        for label in find_expired(by_label, now=self.now, ttl=self.ttl, prefixes=self.prefixes):
            for document in by_label[label]:
                self._consider(
                    {
                        "entity": entity,
                        "id": document.document_id,
                        "label": label,
                        "age_hours": self._age_hours(label),
                    },
                    document.delete,
                )

    def alerts(self, client: SVIClient) -> None:
        # Every alert the live and perf suites create names its run in
        # ``alert_trigger_text``; nothing swept them, so each run left open
        # alerts whose actionable document was deleted minutes later.
        try:
            alerts = dedupe_by_id(_list_alerts(client))
        except Exception as exc:  # noqa: BLE001 - collect, keep sweeping
            self.failures.append({
                "entity": "alerts",
                "op": "list",
                "error": f"{type(exc).__name__}: {exc}",
            })
            return
        by_trigger: dict[str, list[Any]] = {}
        for alert in alerts:
            trigger = alert_trigger(alert)
            if trigger:
                by_trigger.setdefault(trigger, []).append(alert)
        expired = find_expired(by_trigger, now=self.now, ttl=self.ttl, prefixes=self.prefixes)
        # On a standard tenant ``alerts`` is a SOURCE entity type, which
        # the SDK refuses to delete; every expired alert became a sweep failure.
        # The suites close their alerts by disposition, so there is nothing to do.
        if expired and by_trigger[expired[0]][0].fetch_entity_type_mode() == "SOURCE":
            self.skipped.append({
                "entity": "alerts",
                "reason": "SOURCE entity type: alerts cannot be deleted",
                "expired": len(expired),
            })
            return
        for trigger in expired:
            for alert in by_trigger[trigger]:
                self._consider(
                    {
                        "entity": "alerts",
                        "id": alert.document_id,
                        "label": trigger,
                        "age_hours": self._age_hours(trigger),
                    },
                    alert.delete,
                )

    def domains(self, client: SVIClient) -> None:
        # The suite's typed-domain test creates a domain per run; the
        # config-plane gc only knows the planner's kinds, so an orphan left by
        # a killed run stayed until someone noticed it in the UI.
        try:
            records = client.admin.domains.list()
        except Exception as exc:  # noqa: BLE001 - collect, keep sweeping
            self.failures.append({
                "entity": "domains",
                "op": "list",
                "error": f"{type(exc).__name__}: {exc}",
            })
            return
        by_id = {
            str(record.domain_id): record
            for record in records
            if getattr(record, "domain_id", None)
        }
        domains = client.admin.domains
        for domain_id in find_expired(
            by_id, now=self.now, ttl=self.ttl, prefixes=(DOMAIN_PREFIX.rstrip("_"),), separator="_"
        ):
            self._consider(
                {
                    "entity": "domains",
                    "id": domain_id,
                    "label": domain_id,
                    "age_hours": self._age_hours(domain_id),
                },
                functools.partial(domains.delete, domain_id=domain_id),
            )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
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

    prefixes = tuple(args.prefixes) if args.prefixes else DEFAULT_PREFIXES
    entities = _sweep_entities(provision.entity_ids(manifest), args.entities)
    sweep = _Sweep(
        now=dt.datetime.now(dt.timezone.utc),
        ttl=dt.timedelta(hours=args.ttl_hours),
        prefixes=prefixes,
        yes=args.yes,
    )

    print(f"tenant: {urlsplit(args.base_url).hostname or '<unknown>'}", file=sys.stderr)
    try:
        client = build_live_client(live_settings_from_env())
    except Exception as exc:  # noqa: BLE001 - CLI boundary: report, don't traceback
        print(f"error connecting: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    try:
        for entity in entities:
            sweep.documents(client, entity)
        if not args.no_alerts:
            sweep.alerts(client)
        if not args.no_domains:
            sweep.domains(client)
    finally:
        client.close()

    candidates, deleted, failures, skipped = (
        sweep.candidates,
        sweep.deleted,
        sweep.failures,
        sweep.skipped,
    )
    if args.json:
        print(
            json.dumps(
                {
                    "dry_run": not args.yes,
                    "ttl_hours": args.ttl_hours,
                    "prefixes": list(prefixes),
                    "entities": entities,
                    "alerts": not args.no_alerts,
                    "domains": not args.no_domains,
                    "candidates": candidates,
                    "deleted": deleted,
                    "failures": failures,
                    "skipped": skipped,
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        verb = "deleted" if args.yes else "would delete"
        for record in candidates:
            age = f"{record['age_hours']}h" if record["age_hours"] is not None else "?"
            print(f"  {verb} {record['entity']}:{record['id']} {record['label']} (age {age})")
        for skip in skipped:
            print(f"  skipped {skip['entity']}: {skip['reason']}")
        for failure in failures:
            print(f"  FAILED {failure}", file=sys.stderr)
        print(
            f"{'dry-run: ' if not args.yes else ''}{len(candidates)} candidate(s), "
            f"{len(deleted)} deleted, {len(failures)} failure(s), {len(skipped)} skipped"
        )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

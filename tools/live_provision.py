# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""CLI for manifest-driven provisioning of the ``sdt_`` live-fixture namespace.

Subcommands::

    plan     Diff the manifest against the tenant.        exit 0 in-sync / 3 drift / 1 error
    apply    Apply the plan (--dry-run / --fresh --yes).  exit 0 ok / 2 refused / 1 failure
    verify   Read-only verification.                      exit 0 ok / 3 drift / 1 error
    destroy  Tear down the sdt_ namespace (needs --yes).  exit 0 ok / 2 refused / 1 failure
    gc       Delete config-plane sdt_ orphans not in the  exit 0 clean / 3 orphans (dry-run)
             manifest (dry-run unless --yes).                  / 1 failure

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
    from tests.live_fixtures._provision.planner import Plan
    from tests.live_fixtures._provision.specs.manifest import TenantManifest


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    _load_dotenv()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="Manifest path (default: tests/live_fixtures/manifest.yaml).",
    )
    common.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    common.add_argument("--base-url", default=_env("SASVI_BASE_URL", None, aliases=("VIYA_URL",)))
    common.add_argument("--username", default=_env("SASVI_USERNAME", None))
    common.add_argument("--password", default=_env("SASVI_PASSWORD", None))
    common.add_argument("--verify-ssl", default=_env("SASVI_VERIFY_SSL", None))
    common.add_argument("--timeout", default=_env("SASVI_TIMEOUT", None))

    parser = argparse.ArgumentParser(
        prog="python -m tools.live_provision",
        description="Provision the sdt_ live-fixture namespace from the manifest.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("plan", parents=[common], help="Diff manifest against tenant.")

    apply_parser = sub.add_parser("apply", parents=[common], help="Apply the provisioning plan.")
    apply_parser.add_argument(
        "--dry-run", action="store_true", help="Record actions without touching the tenant."
    )
    apply_parser.add_argument(
        "--fresh",
        action="store_true",
        help="Destroy the sdt_ namespace before applying (needs --yes unless --dry-run).",
    )
    apply_parser.add_argument(
        "--yes", action="store_true", help="Confirm the teardown that --fresh performs."
    )
    apply_parser.add_argument(
        "--keep-orphans",
        action="store_true",
        help="With --fresh: only remove manifest-declared objects; keep undeclared sdt_ orphans.",
    )

    sub.add_parser("verify", parents=[common], help="Read-only verification (no mutation).")

    destroy_parser = sub.add_parser("destroy", parents=[common], help="Tear down sdt_ namespace.")
    destroy_parser.add_argument(
        "--yes", action="store_true", help="Confirm destruction (required)."
    )
    destroy_parser.add_argument(
        "--keep-orphans",
        action="store_true",
        help="Only remove manifest-declared objects; keep undeclared sdt_ orphans.",
    )

    gc_parser = sub.add_parser(
        "gc", parents=[common], help="Delete config-plane sdt_ orphans not in the manifest."
    )
    gc_parser.add_argument(
        "--yes", action="store_true", help="Actually delete (default is dry-run)."
    )

    return parser.parse_args(argv)


def _host_only(base_url: str) -> str:
    return urlsplit(base_url).hostname or "<unknown>"


def _emit(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def _cmd_plan(client: SVIClient, manifest: TenantManifest, args: argparse.Namespace) -> int:
    from tests.live_fixtures import provision

    plan = provision.plan_provision(client, manifest)
    if args.json:
        _emit(plan.model_dump(mode="json"))
    else:
        print(plan.pretty())
        if not plan.is_empty:
            print(f"summary: {plan.summary()}")
    return 0 if plan.is_empty else 3


def _report_apply(result: Any, args: argparse.Namespace, *, label: str) -> int:
    if args.json:
        _emit(result.model_dump(mode="json"))
    else:
        print(f"{label}: {result.summary()}")
        for item in result.results:
            if item.status not in {"ok", "dry_run"}:
                print(f"  {item.status}: {item.action.kind}:{item.action.target} — {item.detail}")
    if result.ok:
        return 0
    failure = result.first_failure
    if failure is not None:
        print(
            f"{label} failed at {failure.action.op} {failure.action.kind}:"
            f"{failure.action.target}: {failure.detail}",
            file=sys.stderr,
        )
    else:
        print(f"{label} failed: actions were refused or skipped", file=sys.stderr)
    return 1


def _cmd_apply(client: SVIClient, manifest: TenantManifest, args: argparse.Namespace) -> int:
    from tests.live_fixtures import provision

    if args.fresh and not args.dry_run:
        destroy_result = provision.destroy_provision(
            client, manifest, include_orphans=not args.keep_orphans
        )
        if not destroy_result.ok:
            return _report_apply(destroy_result, args, label="fresh-destroy")
        print(f"fresh-destroy: {destroy_result.summary()}", file=sys.stderr)
    result = provision.apply_provision(client, manifest, dry_run=args.dry_run)
    return _report_apply(result, args, label="apply")


def _cmd_verify(client: SVIClient, manifest: TenantManifest, args: argparse.Namespace) -> int:
    from tests.live_fixtures import provision

    verify = provision.verify_provision(client, manifest)
    if args.json:
        _emit({
            "ok": verify.ok,
            "objects": verify.objects,
            "residual": verify.residual.model_dump(mode="json"),
        })
    else:
        for key in sorted(verify.objects):
            print(f"  {verify.objects[key]:8s} {key}")
        if not verify.ok:
            print("residual plan:")
            print(verify.residual.pretty())
    return 0 if verify.ok else 3


def _cmd_destroy(client: SVIClient, manifest: TenantManifest, args: argparse.Namespace) -> int:
    from tests.live_fixtures import provision

    result = provision.destroy_provision(client, manifest, include_orphans=not args.keep_orphans)
    return _report_apply(result, args, label="destroy")


def _gc_plan(client: SVIClient, manifest: TenantManifest) -> Plan:
    """Delete-only plan for observed sdt_ objects the manifest does not declare.

    Desired = the manifest-declared subset of the *observed* snapshot, so
    declared objects compare equal (no updates, no creates) and everything
    undeclared diffs to a delete.
    """
    from tests.live_fixtures import provision
    from tests.live_fixtures._provision.planner import diff
    from tests.live_fixtures.scoping import assert_namespace_safe

    observed = provision.snapshot_scoped(client)
    declared = provision._restrict_to_manifest(observed, manifest)
    plan = diff(declared, observed)
    assert_namespace_safe(plan)
    return plan


def _cmd_gc(client: SVIClient, manifest: TenantManifest, args: argparse.Namespace) -> int:
    from tests.live_fixtures._provision.executor import apply_plan

    plan = _gc_plan(client, manifest)
    if not args.yes:
        if args.json:
            _emit({"dry_run": True, "plan": plan.model_dump(mode="json")})
        else:
            print("gc dry-run (pass --yes to delete):")
            print(plan.pretty())
        return 0 if plan.is_empty else 3
    result = apply_plan(client, plan, allow_destructive=True)
    return _report_apply(result, args, label="gc")


_COMMANDS = {
    "plan": _cmd_plan,
    "apply": _cmd_apply,
    "verify": _cmd_verify,
    "destroy": _cmd_destroy,
    "gc": _cmd_gc,
}


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.command == "destroy" and not args.yes:
        # Refuse before touching env or network — no client is ever built.
        print("destroy refused: pass --yes to confirm teardown", file=sys.stderr)
        return 2
    if args.command == "apply" and args.fresh and not args.dry_run and not args.yes:
        # ``apply --fresh`` ran the same teardown as ``destroy`` (orphans
        # included) with no confirmation, while ``destroy`` refused without --yes.
        print("apply --fresh refused: pass --yes to confirm teardown", file=sys.stderr)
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
        return _COMMANDS[args.command](client, manifest, args)
    except Exception as exc:  # noqa: BLE001 - CLI boundary: report, don't traceback
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())

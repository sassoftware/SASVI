# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Read-only probe of the configured live tenant.

Connects with credentials from .env / environment and prints a structured
JSON summary of what the tenant exposes. Used as design input for the
dynamic-discovery live test framework — DO NOT use for assertions.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Repo root on sys.path so we can import sasvi without installation.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

# Reuse the live test env loader.
sys.path.insert(0, str(ROOT))
from tests.live.support import build_live_client, live_settings_from_env  # noqa: E402


def _safe(name: str, fn):
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001
        return {"_error": f"{type(exc).__name__}: {exc}"}


def main() -> int:
    settings = live_settings_from_env()
    client = build_live_client(settings)
    summary: dict[str, Any] = {"base_url": settings.base_url}

    try:
        # 1. Entity types — the core of the data model
        entity_types_raw = _safe("entity_types", lambda: client.admin.entity_types.list())
        entity_types: list[dict[str, Any]] = []
        if isinstance(entity_types_raw, list):
            for et in entity_types_raw:
                name = getattr(et, "name", None)
                if not name:
                    continue
                # Categorize: investigative / alert / reference / other
                kind = str(getattr(et, "kind", "")) or str(getattr(et, "category", "")) or "unknown"
                writable = getattr(et, "writable", None)
                image_cats = getattr(et, "image_categories", {})
                entity_types.append({
                    "name": name,
                    "kind": kind,
                    "writable": writable,
                    "image_categories": (list(image_cats) if isinstance(image_cats, dict) else []),
                })
        summary["entity_types"] = {
            "count": len(entity_types),
            "items": entity_types[:40],
        }

        # 2. Per-entity-type field counts (writable / total) — to find good targets
        per_type_fields: list[dict[str, Any]] = []
        sample_names = [et["name"] for et in entity_types[:30]]
        for name in sample_names:
            fields_obj = _safe(
                f"fields:{name}", lambda n=name: client.admin.entity_types.fields(name=n)
            )
            if isinstance(fields_obj, dict) and "_error" in fields_obj:
                per_type_fields.append({"name": name, "error": fields_obj["_error"]})
                continue
            try:
                values = list(fields_obj.values())  # EntityFieldCatalog has .values()
            except Exception as exc:  # noqa: BLE001
                per_type_fields.append({"name": name, "error": f"values:{exc}"})
                continue
            writable_required = [
                v for v in values if getattr(v, "writable", False) and getattr(v, "required", False)
            ]
            writable = [v for v in values if getattr(v, "writable", False)]
            per_type_fields.append({
                "name": name,
                "field_count": len(values),
                "writable_count": len(writable),
                "writable_required_count": len(writable_required),
                "required_field_names": [getattr(v, "name", "?") for v in writable_required],
            })
        summary["entity_type_fields"] = per_type_fields

        # 3. Relationships
        rels_raw = _safe("relationships", lambda: client.admin.relationship_types.list())
        rels: list[dict[str, Any]] = []
        if isinstance(rels_raw, list):
            for r in rels_raw:
                rels.append({
                    "name": getattr(r, "name", None),
                    "type": getattr(r, "relationship_type", None),
                    "from": getattr(r, "from_object_name", None),
                    "to": getattr(r, "to_object_name", None),
                })
        summary["relationships"] = {"count": len(rels), "items": rels[:60]}

        # 4. Workflows
        _safe(
            "workflows",
            lambda: client.admin.workflows.list() if hasattr(client.admin, "workflows") else [],
        )
        # workflows live under client.admin.workflows in this SDK (per support.py)
        wfs: list[dict[str, Any]] = []
        try:
            wf_iter = client.admin.workflows.list()
        except Exception as exc:  # noqa: BLE001
            wfs = [{"_error": str(exc)}]
        else:
            for w in wf_iter:
                wfs.append({
                    "name": getattr(w, "name", None),
                    "entity_name": getattr(w, "entity_name", None),
                    "enabled": getattr(w, "enabled", None),
                })
        summary["workflows"] = {"count": len(wfs), "items": wfs[:40]}

        # 5. Reference lists
        try:
            ref_lists = client.admin.reference_lists.list()
            summary["reference_lists"] = {
                "count": len(ref_lists),
                "names": [getattr(r, "name", None) for r in ref_lists[:30]],
            }
        except Exception as exc:  # noqa: BLE001
            summary["reference_lists"] = {"_error": str(exc)}

        # 6. Alerts — a single page
        try:
            alerts = client.alerts.list(limit=10)
            summary["alerts_sample"] = {
                "count": len(alerts),
                "sample_ids": [getattr(a, "document_id", None) for a in alerts[:5]],
            }
        except Exception as exc:  # noqa: BLE001
            summary["alerts_sample"] = {"_error": str(exc)}

        # 7. Per-entity doc counts (cheap: list with limit=1, get length of one page)
        doc_counts: list[dict[str, Any]] = []
        for et in entity_types[:25]:
            name = et["name"]
            try:
                lst = client.documents.list(entity_type_name=name, limit=5)
                doc_counts.append({"entity": name, "sample_count": len(lst)})
            except Exception as exc:  # noqa: BLE001
                doc_counts.append({"entity": name, "_error": f"{type(exc).__name__}: {exc}"})
        summary["document_samples"] = doc_counts

        # 8. Domains + queues
        try:
            domains = client.admin.domains.list()
            summary["domains"] = {
                "count": len(domains),
                "items": [
                    {"id": getattr(d, "domain_id", None), "name": getattr(d, "domain_name", None)}
                    for d in domains[:10]
                ],
            }
        except Exception as exc:  # noqa: BLE001
            summary["domains"] = {"_error": str(exc)}
        try:
            queues = client.admin.queues.list()
            summary["queues"] = {
                "count": len(queues),
                "items": [
                    {
                        "id": getattr(q, "queue_id", None),
                        "name": getattr(q, "queue_name", None),
                        "domain_id": getattr(q, "domain_id", None),
                        "status": getattr(q, "queue_status", None),
                    }
                    for q in queues[:15]
                ],
            }
        except Exception as exc:  # noqa: BLE001
            summary["queues"] = {"_error": str(exc)}

    finally:
        client.close()

    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Reference-list CRUD — thin wrapper over svi-sdk's public API.

The SDK already exposes full CRUD via `client.admin.reference_lists`. We only
add Spec-shaped read/write and a tuple-friendly batch creator.

Solution membership is invisible to the SDK's record objects but present on
the raw `/svi-datahub/admin/lists` wire — reads join against that endpoint,
and creates that target a non-default solution POST the raw payload directly.
"""

from __future__ import annotations

from typing import Any, cast

from sasvi import SVIClient
from tests.live_fixtures._provision.admin.constants import APP_NAME_HEADER
from tests.live_fixtures._provision.specs.reference_list import ReferenceListItem, ReferenceListSpec


def _to_sdk_items(items: tuple[ReferenceListItem, ...]) -> list[dict[str, str | None]]:
    payload: list[dict[str, str | None]] = []
    for item in items:
        entry: dict[str, str | None] = {"code": item.code, "label": item.label}
        if item.description is not None:
            entry["description"] = item.description
        payload.append(entry)
    return payload


def _solution_index(client: SVIClient) -> dict[str, str | None]:
    """name -> solution for every reference list, from the raw admin listing
    (the SDK record objects don't expose `solutionName`). Default solution is
    normalized to None, matching the specs' convention.

    An error used to return {}, which reads as "every list is in the
    default solution", so a failed read planned solution changes. It now raises.
    """
    from tests.live_fixtures._provision.admin._wire import solution_from_wire

    resp = client.custom.get(
        "/svi-datahub/admin/lists",
        params={"limit": 1000},
        headers=APP_NAME_HEADER,
    )
    resp.raise_for_status()
    data = resp.json()
    items = data.get("items", data) if isinstance(data, dict) else data
    return {
        cast(str, item["name"]): solution_from_wire(item)
        for item in items
        if isinstance(item, dict) and item.get("name")
    }


def _record_to_spec(record: object) -> ReferenceListSpec:
    # ReferenceListRecord exposes attribute properties; items via .items.list().
    items_records = record.items.list()  # type: ignore[attr-defined]
    items = tuple(
        ReferenceListItem(
            code=cast(str, getattr(r, "code", None)),
            label=cast(str, getattr(r, "label", None) or ""),
            description=getattr(r, "description", None),
        )
        for r in items_records
    )
    return ReferenceListSpec(
        name=cast(str, record.name),
        label=cast(str, getattr(record, "label", None) or ""),
        description=cast(str, getattr(record, "description", None) or ""),
        items=items,
        alphabetical_sort=bool(getattr(record, "alphabetical_sort", False)),
        max_code_length=int(getattr(record, "max_code_length", 64) or 64),
        archived=bool(getattr(record, "archived", False)),
    )


def list_reference_lists(client: SVIClient) -> list[ReferenceListSpec]:
    records = client.admin.reference_lists.list()
    solutions = _solution_index(client)
    return [
        spec.model_copy(update={"solution": solutions.get(spec.name)})
        for spec in (_record_to_spec(r) for r in records)
    ]


def list_names(client: SVIClient) -> list[str]:
    """Lightweight: just the names. Use for dropdowns / discovery."""
    return [cast(str, r.name) for r in client.admin.reference_lists.list()]


def get_reference_list(client: SVIClient, *, name: str) -> ReferenceListSpec | None:
    record = client.admin.reference_lists.get(name=name)
    if record is None:
        return None
    spec = _record_to_spec(record)
    return spec.model_copy(update={"solution": _solution_index(client).get(spec.name)})


def create_reference_list(client: SVIClient, spec: ReferenceListSpec) -> ReferenceListSpec:
    if spec.solution:
        # The SDK's create has no solution parameter — POST the raw wire shape
        # (mirroring what GET /svi-datahub/admin/lists returns) so the list
        # lands in the requested solution.
        from tests.live_fixtures._provision.admin.solutions import resolve_label

        solution_name, solution_label = resolve_label(client, spec.solution)
        body: dict[str, Any] = {
            "name": spec.name,
            "label": spec.label or spec.name,
            "description": spec.description or None,
            "archived": spec.archived,
            "maxCodeLength": spec.max_code_length,
            "alphabeticalSort": spec.alphabetical_sort,
            "solutionName": solution_name,
            "solutionLabel": solution_label,
            "items": [
                {
                    "code": item.code,
                    "label": item.label,
                    "description": item.description,
                    "archived": False,
                    "displayIndex": index,
                }
                for index, item in enumerate(spec.items)
            ],
        }
        resp = client.custom.post(
            "/svi-datahub/admin/lists",
            headers=APP_NAME_HEADER,
            json=body,
        )
        resp.raise_for_status()
        return spec

    client.admin.reference_lists.create(
        name=spec.name,
        label=spec.label or None,
        description=spec.description or None,
        archived=spec.archived,
        max_code_length=spec.max_code_length,
        alphabetical_sort=spec.alphabetical_sort,
        items=_to_sdk_items(spec.items),
    )
    return spec


def replace_items(
    client: SVIClient,
    *,
    name: str,
    items: tuple[ReferenceListItem, ...],
) -> tuple[ReferenceListItem, ...]:
    record = client.admin.reference_lists.get(name=name)
    if record is None:
        raise RuntimeError(f"Reference list {name!r} not found.")
    record.items.replace(_to_sdk_items(items))
    return items


def add_item(
    client: SVIClient,
    *,
    name: str,
    item: ReferenceListItem,
) -> ReferenceListItem:
    record = client.admin.reference_lists.get(name=name)
    if record is None:
        raise RuntimeError(f"Reference list {name!r} not found.")
    entry: dict[str, str | None] = {"code": item.code, "label": item.label}
    if item.description is not None:
        entry["description"] = item.description
    record.items.append(entry)
    return item


def update_metadata(
    client: SVIClient,
    *,
    name: str,
    label: str | None = None,
    description: str | None = None,
    archived: bool | None = None,
) -> ReferenceListSpec:
    record = client.admin.reference_lists.get(name=name)
    if record is None:
        raise RuntimeError(f"Reference list {name!r} not found.")
    changes: dict[str, object] = {}
    if label is not None:
        changes["label"] = label
    if description is not None:
        changes["description"] = description
    if archived is not None:
        changes["archived"] = archived
    if changes:
        record.update_metadata(**changes)
    return _record_to_spec(record)


def archive(client: SVIClient, *, name: str) -> bool:
    """Soft-delete (SVI doesn't expose hard delete for reference lists)."""
    record = client.admin.reference_lists.get(name=name)
    if record is None:
        return False
    if record.archived:
        return True
    record.update_metadata(archived=True)
    return True


__all__ = [
    "add_item",
    "archive",
    "create_reference_list",
    "get_reference_list",
    "list_names",
    "list_reference_lists",
    "replace_items",
    "update_metadata",
]

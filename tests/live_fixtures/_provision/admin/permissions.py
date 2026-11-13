# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Entity-level permission CRUD against `/svi-datahub/access/*`.

Live-probed in Phase 4. The SVI access model is groups-only — each rule binds
one group to a CRUD permission set on one entity type, optionally narrowed by
field-level conditions. User-level grants would live elsewhere (svi-iam) and
are not modeled here.

Endpoints in use:
    GET    /svi-datahub/access                       — every entity's rules
    GET    /svi-datahub/access/{entity_name}         — one entity's rules
    POST   /svi-datahub/access/{entity_name}         — full replace
    DELETE /svi-datahub/access/{entity_name}         — drop all rules
    DELETE /svi-datahub/access/groups/{group_id}     — drop a group everywhere
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from sasvi import SVIClient
from tests.live_fixtures._provision.admin._wire import permissions_from_wire
from tests.live_fixtures._provision.admin.constants import APP_NAME_HEADER, DEFAULT_ACCESS_GROUP
from tests.live_fixtures._provision.admin.payloads import permission_rules_payload
from tests.live_fixtures._provision.specs.permission import PermissionSpec


def _raise(resp: Any, context: str) -> None:
    try:
        resp.raise_for_status()
    except Exception as exc:  # pragma: no cover - re-raise with body
        body = getattr(resp, "text", "").strip()
        if body:
            raise RuntimeError(f"{context}: {body}") from exc
        raise


#: The enrichment permission that lets a group download attachments.
DOWNLOAD_ATTACHMENT = "DOWNLOAD_ATTACHMENT"


def _enrichment_path(entity_name: str) -> str:
    return f"/svi-datahub/access/{quote(entity_name, safe='')}/enrichment"


def enrichment_rules(client: SVIClient, *, entity_name: str) -> list[dict[str, Any]] | None:
    """Return an entity type's enrichment access rules, or ``None`` when it has none.

    Data Hub keeps these apart from the record rules at ``/svi-datahub/access/{name}``.
    On Viya Stable 2026.10 an entity type without a rule granting
    ``DOWNLOAD_ATTACHMENT`` answers every attachment download with 403 ``DH9040``,
    while uploads, listings and metadata reads still work. Entity types a solution
    import creates carry the rule; types created over REST, like the ``sdt_``
    fixtures, do not.
    """
    resp = client.custom.get(_enrichment_path(entity_name), headers=APP_NAME_HEADER)
    if resp.status_code == 404:
        return None
    _raise(resp, f"Failed to read enrichment access rules for {entity_name}")
    payload = resp.json() if resp.content else {}
    rules = payload.get("rules") if isinstance(payload, dict) else None
    return [rule for rule in rules or [] if isinstance(rule, dict)]


def grants_download(rules: list[dict[str, Any]] | None, *, group: str) -> bool:
    """Return whether ``rules`` let ``group`` download attachments."""
    return any(
        rule.get("group") == group
        and (rule.get("permissions") or {}).get(DOWNLOAD_ATTACHMENT) is True
        for rule in rules or []
    )


def ensure_enrichment_download(
    client: SVIClient,
    *,
    entity_name: str,
    group: str = DEFAULT_ACCESS_GROUP,
) -> bool:
    """Grant ``group`` attachment downloads on one entity type. Returns whether it wrote.

    Other groups' enrichment rules are kept. As with the record rules, the POST
    creates the rule set, so an existing set is deleted first and put back when
    the new one is refused.
    """
    previous = enrichment_rules(client, entity_name=entity_name)
    if grants_download(previous, group=group):
        return False
    rules = [rule for rule in previous or [] if rule.get("group") != group]
    rules.append({"group": group, "permissions": {DOWNLOAD_ATTACHMENT: True}})
    path = _enrichment_path(entity_name)
    if previous is not None:
        _raise(
            client.custom.delete(path, headers=APP_NAME_HEADER),
            f"Failed to clear enrichment access rules for {entity_name}",
        )
    resp = client.custom.post(
        path, headers=APP_NAME_HEADER, json={"name": entity_name, "rules": rules}
    )
    if resp.status_code < 400:
        return True
    failure = (
        f"Failed to set enrichment access rules for {entity_name}: "
        f"HTTP {resp.status_code} {resp.text}"
    )
    if previous:
        restore = client.custom.post(
            path, headers=APP_NAME_HEADER, json={"name": entity_name, "rules": previous}
        )
        if restore.status_code >= 400:
            failure += f"; restoring the previous rules also failed (HTTP {restore.status_code})"
    raise RuntimeError(failure)


def ensure_caller_in_access_group(client: SVIClient, *, group: str = DEFAULT_ACCESS_GROUP) -> None:
    """Refuse to provision when the calling user cannot use what gets provisioned.

    Every ``sdt_`` entity type is created with one access rule for ``group``
    (``sviusrs``). A caller outside that group sees the types in the config
    plane while every data-plane call answers "entity type not found or no
    permission" (live, blank tenant 2026-09-13: 53 red tests with one cause).
    Tenants that do not expose ``/identities`` (401/404) are let through; the
    check is a guard, not a gate.
    """
    me = client.custom.get("/identities/users/@currentUser", headers={"Accept": "application/json"})
    if me.status_code in {401, 403, 404}:
        return
    _raise(me, "Failed to resolve the current user")
    payload = me.json() if me.content else {}
    user_id = payload.get("id") if isinstance(payload, dict) else None
    if not isinstance(user_id, str) or not user_id:
        return
    memberships = client.custom.get(
        f"/identities/users/{quote(user_id, safe='')}/memberships",
        params={"limit": 500},
        headers={"Accept": "application/json"},
    )
    if memberships.status_code in {401, 403, 404}:
        return
    _raise(memberships, f"Failed to list group memberships of {user_id}")
    body = memberships.json() if memberships.content else {}
    items = body.get("items", []) if isinstance(body, dict) else []
    groups = {item.get("id") for item in items if isinstance(item, dict)}
    if group in groups:
        return
    raise RuntimeError(
        f"User {user_id!r} is not a member of the {group!r} group, so the sdt_ fixtures would "
        f"be unreadable on the data plane (their access rules grant {group!r} only). Add the "
        f"membership first: PUT /identities/groups/{group}/userMembers/{user_id}"
    )


def list_all(client: SVIClient) -> list[PermissionSpec]:
    """List entity-level rules across every entity visible to the caller."""
    resp = client.custom.get("/svi-datahub/access", headers=APP_NAME_HEADER)
    _raise(resp, "Failed to list entity-level permissions")
    payload = resp.json()
    out: list[PermissionSpec] = []
    if isinstance(payload, list):
        for entry in payload:
            if isinstance(entry, dict):
                out.extend(permissions_from_wire(entry))
    elif isinstance(payload, dict):
        out.extend(permissions_from_wire(payload))
    return out


def list_for_entity(client: SVIClient, *, entity_name: str) -> list[PermissionSpec]:
    """Rules for one entity. Returns [] if no rules are defined (HTTP 404 is normal)."""
    resp = client.custom.get(
        f"/svi-datahub/access/{quote(entity_name, safe='')}",
        headers=APP_NAME_HEADER,
    )
    if resp.status_code == 404:
        return []
    _raise(resp, f"Failed to fetch permissions for {entity_name}")
    payload = resp.json()
    return permissions_from_wire(payload) if isinstance(payload, dict) else []


def replace_for_entity(
    client: SVIClient,
    *,
    entity_name: str,
    permissions: list[PermissionSpec],
) -> list[PermissionSpec]:
    """Replace the full rule set for one entity. POST is destructive — the API
    has no partial-update mode; this overwrites whatever was there.
    """
    # VENDOR-PATCH(svi-sdk): newer VI builds treat the access POST as
    # create-only and 400 with `rules.already.exist` when rules are present, so
    # replacement must DELETE the existing rule set first (404 = nothing there,
    # fine). Listed in _provision/__init__.
    #
    # A POST that failed after the DELETE left the entity with no rules
    # at all, and nothing recorded what had been there. Read the rules first
    # and put them back when the new set is refused.
    previous = list_for_entity(client, entity_name=entity_name)
    path = f"/svi-datahub/access/{quote(entity_name, safe='')}"
    delete_resp = client.custom.delete(path, headers=APP_NAME_HEADER)
    if delete_resp.status_code not in (200, 204, 404):
        _raise(delete_resp, f"Failed to clear permissions for {entity_name}")
    if not permissions:
        return permissions
    body = permission_rules_payload(entity_name=entity_name, permissions=permissions)
    resp = client.custom.post(path, headers=APP_NAME_HEADER, json=body)
    if resp.status_code < 400:
        return permissions
    failure = f"Failed to set permissions for {entity_name}: HTTP {resp.status_code} {resp.text}"
    if not previous:
        raise RuntimeError(f"{failure}. It had no rules before, so none were lost.")
    restore = client.custom.post(
        path,
        headers=APP_NAME_HEADER,
        json=permission_rules_payload(entity_name=entity_name, permissions=previous),
    )
    if restore.status_code < 400:
        raise RuntimeError(f"{failure}. The previous {len(previous)} rule(s) were restored.")
    lost = ", ".join(sorted(f"{rule.principal}" for rule in previous))
    raise RuntimeError(
        f"{failure}. Restoring the previous rules also failed (HTTP {restore.status_code}); "
        f"{entity_name} now has no access rules. Re-grant: {lost}"
    )


def grant(
    client: SVIClient,
    *,
    entity_name: str,
    permission: PermissionSpec,
) -> list[PermissionSpec]:
    """Add or update one rule on one entity. Fetches current rules, replaces the
    matching principal entry (or appends a new one), then POSTs the merged set.
    """
    if permission.target_entity_name != entity_name:
        permission = permission.model_copy(update={"target_entity_name": entity_name})
    current = list_for_entity(client, entity_name=entity_name)
    merged = [p for p in current if p.principal != permission.principal]
    merged.append(permission)
    return replace_for_entity(client, entity_name=entity_name, permissions=merged)


def revoke(
    client: SVIClient,
    *,
    entity_name: str,
    principal: str,
) -> bool:
    """Remove one principal's rule from one entity. Returns False if the
    principal had no rule there (no POST issued).
    """
    current = list_for_entity(client, entity_name=entity_name)
    remaining = [p for p in current if p.principal != principal]
    if len(remaining) == len(current):
        return False
    replace_for_entity(client, entity_name=entity_name, permissions=remaining)
    return True


def delete_all_for_entity(client: SVIClient, *, entity_name: str) -> bool:
    """Drop every rule on one entity. Returns False on 404 (no rules)."""
    resp = client.custom.delete(
        f"/svi-datahub/access/{quote(entity_name, safe='')}",
        headers=APP_NAME_HEADER,
    )
    if resp.status_code == 404:
        return False
    _raise(resp, f"Failed to delete permissions for {entity_name}")
    return True


def remove_principal_everywhere(client: SVIClient, *, principal: str) -> bool:
    """Remove one group from every entity's rules. Returns False on 404."""
    resp = client.custom.delete(
        f"/svi-datahub/access/groups/{quote(principal, safe='')}",
        headers=APP_NAME_HEADER,
    )
    if resp.status_code == 404:
        return False
    _raise(resp, f"Failed to remove principal {principal} from all entities")
    return True


__all__ = [
    "DOWNLOAD_ATTACHMENT",
    "delete_all_for_entity",
    "enrichment_rules",
    "ensure_enrichment_download",
    "grants_download",
    "grant",
    "list_all",
    "list_for_entity",
    "remove_principal_everywhere",
    "replace_for_entity",
    "revoke",
]

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Executor/apply harness tests for the live-fixture provisioning core.

Everything here runs offline: the admin wire modules are monkeypatched with
recorders for the ``apply_plan`` / ``ensure_events`` contracts, and the one
end-to-end ``apply_provision`` test drives a real ``SVIClient`` through an
``httpx2.MockTransport`` (pattern: ``tests/test_runtime.py``) — no network, no
env vars.
"""

from __future__ import annotations

import json

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from tests.live_fixtures import provision
from tests.live_fixtures._provision.admin import entities as admin_entities
from tests.live_fixtures._provision.admin import events as admin_events
from tests.live_fixtures._provision.admin import permissions as admin_perms
from tests.live_fixtures._provision.admin import reference_lists as admin_ref
from tests.live_fixtures._provision.admin import relationships as admin_rel
from tests.live_fixtures._provision.executor import apply_plan
from tests.live_fixtures._provision.planner import Action, Plan
from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, EntitySpec
from tests.live_fixtures._provision.specs.event import EventItemSpec
from tests.live_fixtures._provision.specs.field import FieldSpec
from tests.live_fixtures._provision.specs.manifest import TenantManifest
from tests.live_fixtures._provision.specs.permission import PermissionSet, PermissionSpec
from tests.live_fixtures._provision.specs.reference_list import ReferenceListSpec
from tests.live_fixtures._provision.specs.relationship import RelationshipSpec

_CLIENT = object()  # apply_plan never touches the client when admin fns are patched


# ──────────────────────────────────────────────────────────────────────────
# Spec / action builders
# ──────────────────────────────────────────────────────────────────────────


def _entity_spec(name: str = "sdt_thing", **overrides: object) -> EntitySpec:
    kwargs: dict = {
        "name": name,
        "table_name": name,
        "primary_key_name": f"{name}_id",
        "display_field_name": "label",
        "fields": (FieldSpec(name="label", kind="string", required=True),),
    }
    kwargs.update(overrides)
    return EntitySpec(**kwargs)


def _child_spec(name: str = "sdt_note") -> ChildEntitySpec:
    return ChildEntitySpec(
        name=name,
        table_name=name,
        primary_key_name=f"{name}_id",
        display_field_name="text",
        fields=(FieldSpec(name="text", kind="string", required=True),),
    )


def _relationship_spec(name: str = "sdt_owns") -> RelationshipSpec:
    return RelationshipSpec(
        key=name,
        relationship_name=name,
        label="Owns",
        reverse_label="Owned by",
        table_name=name,
        from_entity="sdt_thing",
        to_entity="sdt_thing",
    )


def _reference_list_spec(name: str = "sdt_regions") -> ReferenceListSpec:
    return ReferenceListSpec(name=name, label="Regions")


def _permission_spec(entity: str = "sdt_thing") -> PermissionSpec:
    return PermissionSpec(
        target_entity_name=entity,
        principal="sviusrs",
        perms=PermissionSet(create=True, read=True, update=True, delete=True),
    )


def _create_plan() -> Plan:
    """One create per action kind, in planner dependency order."""
    return Plan(
        actions=(
            Action(
                op="create",
                kind="reference_list",
                target="sdt_regions",
                desired=_reference_list_spec().model_dump(mode="json"),
            ),
            Action(
                op="create",
                kind="entity",
                target="sdt_thing",
                desired=_entity_spec().model_dump(mode="json"),
            ),
            Action(
                op="create",
                kind="child_entity",
                target="sdt_note",
                parent="sdt_thing",
                desired=_child_spec().model_dump(mode="json"),
            ),
            Action(
                op="create",
                kind="relationship",
                target="sdt_owns",
                desired=_relationship_spec().model_dump(mode="json"),
            ),
            Action(
                op="create",
                kind="permission",
                target="sdt_thing:group:sviusrs",
                desired=_permission_spec().model_dump(mode="json"),
            ),
        )
    )


def _delete_entity_action(name: str = "sdt_old") -> Action:
    return Action(
        op="delete",
        kind="entity",
        target=name,
        observed=_entity_spec(name).model_dump(mode="json"),
    )


# ──────────────────────────────────────────────────────────────────────────
# apply_plan against recorder-patched admin modules
# ──────────────────────────────────────────────────────────────────────────

_PATCHED_ADMIN_FNS = (
    (admin_entities, ("create_entity", "replace_entity", "delete_entity", "create_child_entity")),
    (admin_rel, ("create_relationship", "delete_relationship")),
    (admin_ref, ("create_reference_list", "update_metadata", "replace_items", "archive")),
    (admin_perms, ("grant", "revoke")),
)


@pytest.fixture
def admin_calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, tuple, dict]]:
    """Replace every executor-dispatched admin function with a recorder."""
    calls: list[tuple[str, tuple, dict]] = []

    def _recorder(fn_name: str):
        def _record(client: object, *args: object, **kwargs: object) -> None:
            calls.append((fn_name, args, kwargs))

        return _record

    for module, names in _PATCHED_ADMIN_FNS:
        for fn_name in names:
            monkeypatch.setattr(module, fn_name, _recorder(fn_name))
    return calls


def test_apply_plan_dry_run_marks_everything_dry_run_and_calls_nothing(admin_calls) -> None:
    plan = Plan(actions=(*_create_plan().actions, _delete_entity_action()))

    result = apply_plan(_CLIENT, plan, dry_run=True, allow_destructive=True)

    assert result.dry_run is True
    assert result.ok is True
    assert [r.status for r in result.results] == ["dry_run"] * len(plan.actions)
    assert admin_calls == []


def test_apply_plan_refuses_destructive_without_allow_destructive(admin_calls) -> None:
    plan = Plan(
        actions=(
            _delete_entity_action(),
            Action(
                op="create",
                kind="entity",
                target="sdt_thing",
                desired=_entity_spec().model_dump(mode="json"),
            ),
        )
    )

    result = apply_plan(_CLIENT, plan)

    assert [r.status for r in result.results] == ["refused", "ok"]
    assert "allow_destructive" in result.results[0].detail
    assert result.ok is False  # a refusal is not a clean apply
    assert result.first_failure is None  # ... but it is not a failure either
    # The delete was never dispatched; the following create still ran.
    assert [name for name, _, _ in admin_calls] == ["create_entity"]

    # The destructive guard outranks dry-run: still refused, never dry_run.
    dry = apply_plan(_CLIENT, Plan(actions=(_delete_entity_action(),)), dry_run=True)
    assert [r.status for r in dry.results] == ["refused"]


def test_apply_plan_stops_after_first_failure_and_skips_the_rest(
    admin_calls, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _boom(client: object, spec: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(admin_entities, "create_entity", _boom)
    plan = _create_plan()

    result = apply_plan(_CLIENT, plan)

    statuses = [r.status for r in result.results]
    assert statuses == ["ok", "failed", "skipped", "skipped", "skipped"]
    assert result.ok is False
    assert result.first_failure is not None
    assert result.first_failure.action.target == "sdt_thing"
    assert "RuntimeError: boom" in result.first_failure.detail
    assert all(r.detail == "aborted earlier" for r in result.results[2:])
    # Only the reference list (before the failure) was dispatched.
    assert [name for name, _, _ in admin_calls] == ["create_reference_list"]


def test_apply_plan_continue_on_error_keeps_dispatching(
    admin_calls, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _boom(client: object, spec: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(admin_entities, "create_entity", _boom)

    result = apply_plan(_CLIENT, _create_plan(), continue_on_error=True)

    statuses = [r.status for r in result.results]
    assert statuses == ["ok", "failed", "ok", "ok", "ok"]
    assert [name for name, _, _ in admin_calls] == [
        "create_reference_list",
        "create_child_entity",
        "create_relationship",
        "grant",
    ]


def test_apply_plan_dispatches_each_kind_in_plan_order(admin_calls) -> None:
    plan = Plan(actions=(*_create_plan().actions, _delete_entity_action()))

    result = apply_plan(_CLIENT, plan, allow_destructive=True)

    assert result.ok is True
    assert [r.status for r in result.results] == ["ok"] * len(plan.actions)
    assert [name for name, _, _ in admin_calls] == [
        "create_reference_list",
        "create_entity",
        "create_child_entity",
        "create_relationship",
        "grant",
        "delete_entity",
    ]
    # Spot-check argument plumbing: child create carries the parent name, and
    # the delete resolves by target name.
    child_call = admin_calls[2]
    assert child_call[1][0] == "sdt_thing"  # parent positional
    delete_call = admin_calls[5]
    assert delete_call[2] == {"name": "sdt_old"}


# ──────────────────────────────────────────────────────────────────────────
# ensure_events — only mismatched read-backs get rewritten
# ──────────────────────────────────────────────────────────────────────────


def test_ensure_events_writes_only_entities_whose_readback_mismatches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    event = EventItemSpec(category="created", point_timestamp="{created_at}")
    entity_a = _entity_spec("sdt_a", table_name="sdt_a_tbl", events=(event,))
    entity_a = entity_a.model_copy(update={"children": (_child_spec("sdt_a_child"),)})
    entity_b = _entity_spec("sdt_b", table_name="sdt_b_tbl", events=(event,))
    manifest = TenantManifest(entities=(entity_a, entity_b))

    read_back: dict[str, list[EventItemSpec]] = {
        "sdt_a_tbl": [],  # mismatch -> rewrite
        "sdt_a_child": [],  # child, no events desired -> match
        "sdt_b_tbl": [event.model_copy(update={"id": "srv-1"})],  # matches once id-stripped
    }
    list_calls: list[str] = []
    set_calls: list[tuple[str, tuple[EventItemSpec, ...]]] = []

    def _list_events(client: object, name: str) -> list[EventItemSpec]:
        list_calls.append(name)
        return list(read_back[name])

    def _set_events(client: object, name: str, events: list[EventItemSpec]) -> None:
        set_calls.append((name, tuple(events)))

    monkeypatch.setattr(admin_events, "list_events", _list_events)
    monkeypatch.setattr(admin_events, "set_events", _set_events)

    touched = provision.ensure_events(_CLIENT, manifest)

    assert touched == ["sdt_a"]
    assert set_calls == [("sdt_a_tbl", (event,))]
    # Every entity and child was compared, in manifest order.
    assert list_calls == ["sdt_a_tbl", "sdt_a_child", "sdt_b_tbl"]


# ──────────────────────────────────────────────────────────────────────────
# apply_provision end-to-end over httpx2.MockTransport
# ──────────────────────────────────────────────────────────────────────────


def test_apply_provision_creates_entity_with_three_posts_in_order() -> None:
    """An empty tenant + a one-entity manifest issues exactly the entity-create
    wire sequence: storedObject POST, SAND search-type POST, access-rules POST,
    then the enrichment (attachment download) rules POST."""
    manifest = TenantManifest(entities=(_entity_spec("sdt_thing"),))
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        path = request.url.path
        if request.method == "GET":
            if path == "/svi-datahub/admin/storedObjects/listAll":
                return httpx2.Response(200, json=[])  # empty tenant
            if path == "/svi-datahub/admin/relationships":
                return httpx2.Response(200, json=[])
            if path == "/svi-datahub/admin/lists":
                return httpx2.Response(200, json={"count": 0, "items": []})
            if path == "/svi-datahub/access":
                return httpx2.Response(200, json=[])
            if path == "/svi-sand/admin/config/types/sdt_thing":
                # ensure_events read-back: no events configured (matches manifest).
                return httpx2.Response(200, json={"name": "sdt_thing", "config": {"events": []}})
        if request.method == "POST":
            return httpx2.Response(201, json={"id": 101, "name": "sdt_thing"})
        return httpx2.Response(404, json={"message": f"unexpected {request.method} {path}"})

    transport = httpx2.MockTransport(handler)
    client = SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )
    try:
        result = provision.apply_provision(client, manifest)
    finally:
        client.close()

    assert result.dry_run is False
    assert result.ok is True
    assert [r.status for r in result.results] == ["ok"]
    assert result.results[0].detail == "created entity sdt_thing"

    posts = [r for r in requests if r.method == "POST"]
    assert [r.url.path for r in posts] == [
        "/svi-datahub/admin/storedObjects",
        "/svi-sand/admin/config/types",
        "/svi-datahub/access/sdt_thing",
        "/svi-datahub/access/sdt_thing/enrichment",
    ]
    # storedObject create: datahub admin header + the manifest entity payload.
    stored = posts[0]
    assert stored.headers["SAS-Application-Name"] == "SAS Visual Investigator"
    stored_body = json.loads(stored.content)
    assert stored_body["name"] == "sdt_thing"
    # Search-type registration speaks the versioned SAND media type.
    sand = posts[1]
    assert sand.headers["Content-Type"] == "application/vnd.sas.sand.type+json;version=2"
    # Default access rules grant the standard group on the new entity.
    access_body = json.loads(posts[2].content)
    assert access_body["name"] == "sdt_thing"
    assert access_body["rules"][0]["group"] == "sviusrs"

    # The entity had no enrichment rules (404), so the default group gets the
    # attachment-download grant that Viya 2026.10 enforces.
    assert json.loads(posts[3].content) == {
        "name": "sdt_thing",
        "rules": [{"group": "sviusrs", "permissions": {"DOWNLOAD_ATTACHMENT": True}}],
    }

    # No events desired and none read back: nothing is mutated beyond the
    # creates (in particular no SAND config PUT and no deletes).
    assert [r.method for r in requests if r.method not in ("GET", "POST")] == []


def _empty_tenant(request: httpx2.Request) -> httpx2.Response | None:
    """Discovery answers for an empty tenant, or None when the path is not discovery."""
    if request.method != "GET":
        return None
    path = request.url.path
    if path == "/svi-datahub/admin/storedObjects/listAll":
        return httpx2.Response(200, json=[])
    if path == "/svi-datahub/admin/relationships":
        return httpx2.Response(200, json=[])
    if path == "/svi-datahub/admin/lists":
        return httpx2.Response(200, json={"count": 0, "items": []})
    if path == "/svi-datahub/access":
        return httpx2.Response(200, json=[])
    return None


def _client_over(handler) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    return SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )


def test_apply_provision_refuses_a_caller_outside_sviusrs_before_any_write() -> None:
    """The fixtures' access rules grant sviusrs only; a caller outside it gets a clear stop.

    Live, blank tenant 2026-09-13: the provisioned types existed but every
    data-plane call answered "not found or no permission" for a user in
    SASAdministrators but not sviusrs.
    """
    manifest = TenantManifest(entities=(_entity_spec("sdt_thing"),))
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        path = request.url.path
        if path == "/identities/users/@currentUser":
            return httpx2.Response(200, json={"id": "sas", "name": "SAS"})
        if path == "/identities/users/sas/memberships":
            return httpx2.Response(
                200, json={"items": [{"id": "SASAdministrators"}, {"id": "sasusers"}]}
            )
        discovery = _empty_tenant(request)
        if discovery is not None:
            return discovery
        return httpx2.Response(404, json={"message": f"unexpected {request.method} {path}"})

    client = _client_over(handler)
    try:
        with pytest.raises(RuntimeError, match="not a member of the 'sviusrs' group"):
            provision.apply_provision(client, manifest)
    finally:
        client.close()
    assert [r.method for r in requests] == ["GET", "GET"]
    assert requests[1].url.params["limit"] == "500"

    # dry-run never touches the identities service.
    requests.clear()
    client = _client_over(handler)
    try:
        provision.apply_provision(client, manifest, dry_run=True)
    finally:
        client.close()
    assert all(not r.url.path.startswith("/identities") for r in requests)


def test_apply_provision_proceeds_when_the_caller_is_in_sviusrs_or_identities_is_hidden() -> None:
    manifest = TenantManifest(entities=())

    def member(request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        if path == "/identities/users/@currentUser":
            return httpx2.Response(200, json={"id": "sas"})
        if path == "/identities/users/sas/memberships":
            return httpx2.Response(200, json={"items": [{"id": "sviusrs"}]})
        return _empty_tenant(request) or httpx2.Response(404)

    def hidden(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.startswith("/identities"):
            return httpx2.Response(404)
        return _empty_tenant(request) or httpx2.Response(404)

    for handler in (member, hidden):
        client = _client_over(handler)
        try:
            assert provision.apply_provision(client, manifest).ok is True
        finally:
            client.close()


# ──────────────────────────────────────────────────────────────────────────
# Deletes and replaces resolve their target by exact name only
# ──────────────────────────────────────────────────────────────────────────

_DECOY = {"id": 1, "name": "customer", "label": "SDT_PERSON", "tableName": "CUSTOMER"}
_REAL = {"id": 2, "name": "sdt_person", "label": "Person", "tableName": "sdt_person"}


def test_find_summary_strict_ignores_a_label_or_table_that_spells_the_name(monkeypatch) -> None:
    monkeypatch.setattr(admin_entities, "list_summaries", lambda client: [_DECOY, _REAL])

    assert admin_entities.find_summary(_CLIENT, "sdt_person", strict=True) == _REAL
    assert admin_entities.find_summary(_CLIENT, "SDT_PERSON", strict=True) is None
    # The lenient read lookup keeps resolving labels and table names.
    assert admin_entities.find_summary(_CLIENT, "sdt_person") == _DECOY


def test_delete_entity_never_deletes_a_foreign_entity_matched_by_label() -> None:
    deleted: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        if request.method == "GET" and path == "/svi-datahub/admin/storedObjects/listAll":
            return httpx2.Response(200, json=[_DECOY, _REAL])
        if request.method == "DELETE":
            deleted.append(path)
            return httpx2.Response(204)
        return httpx2.Response(404, json={"message": f"unexpected {request.method} {path}"})

    client = _client_over(handler)
    try:
        assert admin_entities.delete_entity(client, name="sdt_person") is True
    finally:
        client.close()

    assert "/svi-datahub/admin/storedObjects/2" in deleted
    assert "/svi-datahub/admin/storedObjects/1" not in deleted


def test_replace_entity_refuses_a_target_only_a_label_matches(monkeypatch) -> None:
    monkeypatch.setattr(admin_entities, "list_summaries", lambda client: [_DECOY])
    monkeypatch.setattr(
        admin_entities,
        "fetch_full",
        lambda client, *, name, strict=False: admin_entities.find_summary(
            client, name, strict=strict
        ),
    )

    with pytest.raises(RuntimeError, match="not found"):
        admin_entities.replace_entity(_CLIENT, _entity_spec("sdt_person"))


# ──────────────────────────────────────────────────────────────────────────
# Enrichment access: the attachment-download grant Viya 2026.10 enforces
# ──────────────────────────────────────────────────────────────────────────


def _enrichment_client(existing: list[dict] | None) -> tuple[SVIClient, list[httpx2.Request]]:
    """A client whose sdt_thing enrichment rules are ``existing`` (None = 404)."""
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        if request.url.path != "/svi-datahub/access/sdt_thing/enrichment":
            return httpx2.Response(404, json={"message": "unexpected"})
        if request.method == "GET":
            if existing is None:
                return httpx2.Response(404, json={"errorCode": "enrichment.rules.do.not.exist"})
            return httpx2.Response(200, json={"name": "sdt_thing", "rules": existing})
        if request.method == "DELETE":
            return httpx2.Response(204)
        return httpx2.Response(201, json=json.loads(request.content))

    transport = httpx2.MockTransport(handler)
    client = SVIClient(
        config=SVIConfig(
            base_url="https://viya.example.test",
            retry_backoff_seconds=0.0,
            sync_httpx_args={"transport": transport},
            async_httpx_args={"transport": transport},
        ),
        auth=StaticTokenProvider("token"),
    )
    return client, requests


def test_enrichment_download_is_granted_when_the_entity_has_no_rules() -> None:
    client, requests = _enrichment_client(None)
    try:
        assert admin_perms.ensure_enrichment_download(client, entity_name="sdt_thing") is True
    finally:
        client.close()
    assert [r.method for r in requests] == ["GET", "POST"]
    assert json.loads(requests[1].content) == {
        "name": "sdt_thing",
        "rules": [{"group": "sviusrs", "permissions": {"DOWNLOAD_ATTACHMENT": True}}],
    }


def test_an_existing_download_grant_is_left_alone() -> None:
    client, requests = _enrichment_client([
        {"group": "sviusrs", "permissions": {"DOWNLOAD_ATTACHMENT": True}}
    ])
    try:
        assert admin_perms.ensure_enrichment_download(client, entity_name="sdt_thing") is False
    finally:
        client.close()
    assert [r.method for r in requests] == ["GET"]


def test_other_groups_rules_are_kept_when_the_grant_is_added() -> None:
    other = {"group": "pip_investigator_grp", "permissions": {"DOWNLOAD_ATTACHMENT": True}}
    client, requests = _enrichment_client([other])
    try:
        assert admin_perms.ensure_enrichment_download(client, entity_name="sdt_thing") is True
    finally:
        client.close()
    assert [r.method for r in requests] == ["GET", "DELETE", "POST"]
    assert json.loads(requests[2].content)["rules"] == [
        other,
        {"group": "sviusrs", "permissions": {"DOWNLOAD_ATTACHMENT": True}},
    ]


def test_verify_reports_an_entity_without_the_download_grant_as_drifted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    entity = _entity_spec("sdt_a").model_copy(update={"children": (_child_spec("sdt_a_child"),)})
    manifest = TenantManifest(entities=(entity,))
    grant = [{"group": "sviusrs", "permissions": {"DOWNLOAD_ATTACHMENT": True}}]
    rules = {"sdt_a": grant, "sdt_a_child": None}

    monkeypatch.setattr(provision, "_plan", lambda client, m: (Plan(), _Seen()))
    monkeypatch.setattr(
        admin_perms, "enrichment_rules", lambda client, *, entity_name: rules[entity_name]
    )

    result = provision.verify_provision(_CLIENT, manifest)

    assert result.ok is False
    assert result.objects["entity:sdt_a"] == "verified"
    assert result.objects["child_entity:sdt_a/sdt_a_child"] == "drifted"


class _Seen:
    unreadable_events: frozenset[str] = frozenset()

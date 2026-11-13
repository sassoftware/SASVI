# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The live harness fails loudly instead of reporting a broken run as clean.

Offline: every tenant call goes to a fake. Each test names the launch-audit
finding it covers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx2
import pytest

from sasvi.errors import (
    DocumentNotFoundError,
    MalformedResponseError,
    NetworkError,
    SearchOperationError,
    SVIError,
)
from tests.live import residual
from tests.live.support import is_absence
from tests.live_fixtures import plugin, provision, scoping
from tests.live_fixtures._provision.admin import entities as admin_entities
from tests.live_fixtures._provision.admin import permissions as admin_perms
from tests.live_fixtures._provision.executor import ActionResult, ApplyResult
from tests.live_fixtures._provision.manifest_io import from_yaml
from tests.live_fixtures._provision.planner import Action, Plan
from tests.live_fixtures._provision.specs.manifest import TenantManifest
from tests.live_fixtures._provision.specs.permission import PermissionSpec
from tests.test_live_provision_planner import _make_manifest

# --- Only absence is a skip -------------------------------------------


@pytest.mark.parametrize(
    "exc",
    [
        DocumentNotFoundError("gone"),
        SearchOperationError("no index", status_code=404),
        SVIError("forbidden", status_code=403),
    ],
    ids=["not-found", "404", "403"],
)
def test_not_found_and_forbidden_are_absence(exc: Exception) -> None:
    assert is_absence(exc)


@pytest.mark.parametrize(
    "exc",
    [
        MalformedResponseError("bad json"),
        NetworkError("read timeout", outcome_unknown=False),
        SVIError("server error", status_code=500),
        SVIError("unauthorized", status_code=401),
        ValueError("parser bug"),
    ],
    ids=["malformed", "timeout", "500", "401", "non-sdk"],
)
def test_other_failures_are_not_absence(exc: Exception) -> None:
    assert not is_absence(exc)


class _Documents:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def list(self, **_: Any) -> list[Any]:
        raise self.error


class _Client:
    def __init__(self, error: Exception) -> None:
        self.documents = _Documents(error)


def test_an_unlistable_type_is_absent_from_the_corpus() -> None:
    client: Any = _Client(DocumentNotFoundError("no such type"))
    assert residual._corpus_for_type(client, "sdt_x", minimum=1) is None


def test_a_parse_error_during_discovery_fails_instead_of_skipping() -> None:
    client: Any = _Client(MalformedResponseError("garbled"))
    with pytest.raises(MalformedResponseError):
        residual._corpus_for_type(client, "sdt_x", minimum=1)


# --- --run-live-perf is a live session --------------------------------


@dataclass
class _Item:
    markers: set[str]
    added: list[Any] = field(default_factory=list)

    def iter_markers(self) -> list[Any]:
        return [getattr(pytest.mark, name).mark for name in self.markers]

    def add_marker(self, marker: Any) -> None:
        self.added.append(marker)


class _Config:
    def __init__(self, **options: Any) -> None:
        self.options = options
        self.stash = pytest.Stash()
        self.invocation_params = type("P", (), {"args": ()})()

    def getoption(self, name: str, default: Any = None) -> Any:
        return self.options.get(name, default)


def test_tier_gating_applies_to_a_live_perf_session(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SASVI_TEST_TIER", "read")
    write = _Item({"live", "perf_live", "live_data"})
    read = _Item({"live", "perf_live", "live_read"})
    config: Any = _Config(**{"--run-live-perf": True})
    plugin.pytest_collection_modifyitems(config, [write, read])  # type: ignore[arg-type]
    assert [m.kwargs.get("reason") or m.args for m in write.added]
    assert read.added == []

    # The same session records outcomes and writes
    # a report; both hooks gated on --run-live alone.
    collector = plugin._CapabilityCollector(config)
    collector.pytest_runtest_logreport(_report("perf::t", "call", "passed"))
    written: list[Any] = []
    monkeypatch.setattr(
        plugin, "write_report", lambda report, directory=None: written.append(report)
    )
    session: Any = type("S", (), {"config": config, "exitstatus": 0})()
    plugin.pytest_sessionfinish(session, 0)
    assert len(written) == 1
    assert [(r.name, r.status) for r in written[0].records] == [("perf::t", "passed")]
    assert written[0].exit_status == 0


# --- A failed teardown overrides an earlier pass ----------------------


def _report(nodeid: str, when: str, outcome: str, longrepr: Any = None) -> pytest.TestReport:
    return pytest.TestReport(
        nodeid=nodeid,
        location=("f.py", 0, nodeid),
        keywords={"live": 1, "live_data": 1},
        outcome=outcome,  # type: ignore[arg-type]
        longrepr=longrepr,
        when=when,  # type: ignore[arg-type]
    )


def test_a_teardown_failure_after_a_pass_marks_the_test_failed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SASVI_TEST_TIER", "data")
    config: Any = _Config(**{"--run-live": True})
    collector = plugin._CapabilityCollector(config)
    collector.pytest_runtest_logreport(_report("t::a", "call", "passed"))
    collector.pytest_runtest_logreport(
        _report("t::a", "teardown", "failed", longrepr="AssertionError: cleanup left sdt_x")
    )
    report = plugin._ensure_report(config)
    assert [(r.name, r.status) for r in report.records] == [("t::a", "failed")]
    assert report.records[0].reason.startswith("teardown failed:")
    assert report.failed == ["t::a"]


# --- The perf alert cleanup reports an alert it could not resolve -----


def test_perf_alert_cleanup_raises_when_no_disposition_resolves() -> None:
    # The perf helper became tests.live.alert_hygiene.resolve_alert,
    # which the live suite's created alerts register as their cleanup too.
    from tests.live.alert_hygiene import resolve_alert as _resolve_alert_if_possible

    class _Alert:
        alert_disposition_id = None

        def disposition(self, *, disposition_id: str) -> None:
            raise NetworkError(f"timeout on {disposition_id}", outcome_unknown=True)

    class _Alerts:
        def get(self, *, alert_id: str) -> _Alert:
            return _Alert()

    client: Any = type("C", (), {"alerts": _Alerts()})()
    with pytest.raises(AssertionError, match="still open") as excinfo:
        _resolve_alert_if_possible(client, alert_id="a1", disposition_ids=("d1", "d2"))
    assert "d1" in str(excinfo.value) and "d2" in str(excinfo.value)


# --- --fresh honours the opt-out and checks the destroy ---------------


class _Request:
    def __init__(self, config: Any) -> None:
        self.config = config

    def getfixturevalue(self, name: str) -> Any:
        if name == "live_settings":
            return type("S", (), {"base_url": "https://viya.example.test"})()
        return object()


def _provisioned_tenant() -> Any:
    return plugin.provisioned_tenant._get_wrapped_function()  # type: ignore[attr-defined]


def test_fresh_refuses_before_destroying_when_provisioning_is_forbidden(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    destroyed: list[Any] = []
    monkeypatch.setenv("SASVI_TEST_ALLOW_PROVISION", "0")
    monkeypatch.setattr(provision, "load_manifest", lambda: TenantManifest())
    monkeypatch.setattr(provision, "destroy_provision", lambda *a, **k: destroyed.append(a))
    request = _Request(_Config(**{"--fresh": True, "--run-live": True}))
    with pytest.raises(RuntimeError, match="forbids"):
        _provisioned_tenant()(request, 3, "run")
    assert destroyed == []


def test_fresh_stops_when_the_destroy_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SASVI_TEST_ALLOW_PROVISION", raising=False)
    monkeypatch.setattr(provision, "load_manifest", lambda: TenantManifest())
    failed = ApplyResult(
        dry_run=False,
        results=[
            ActionResult(
                action=Action(op="delete", kind="entity", target="sdt_x"),
                status="failed",
                detail="HTTP 500",
            )
        ],
    )
    monkeypatch.setattr(provision, "destroy_provision", lambda *a, **k: failed)
    planned: list[Any] = []
    monkeypatch.setattr(provision, "plan_provision", lambda *a: planned.append(a))
    request = _Request(_Config(**{"--fresh": True, "--run-live": True}))
    with pytest.raises(RuntimeError, match="could not destroy"):
        _provisioned_tenant()(request, 3, "run")
    assert planned == []


# --- Provisioning wrappers check what they dispatch ----------


@dataclass
class _Response:
    status_code: int
    payload: Any = None

    @property
    def text(self) -> str:
        return "" if self.payload is None else str(self.payload)

    @property
    def content(self) -> bytes:
        return self.text.encode()

    def json(self) -> Any:
        return self.payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            request = httpx2.Request("GET", "https://viya.example.test")
            raise httpx2.HTTPStatusError(
                "error",
                request=request,
                response=httpx2.Response(self.status_code, request=request),
            )


class _Custom:
    def __init__(self, responses: dict[str, list[Any]]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, str]] = []

    def _next(self, method: str, path: str) -> Any:
        self.calls.append((method, path))
        queue = self.responses[method]
        result = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(result, Exception):
            raise result
        return result

    def get(self, path: str, **_: Any) -> Any:
        return self._next("GET", path)

    def post(self, path: str, **_: Any) -> Any:
        return self._next("POST", path)

    def delete(self, path: str, **_: Any) -> Any:
        return self._next("DELETE", path)


def _rule(principal: str) -> PermissionSpec:
    return PermissionSpec.model_validate({
        "target_entity_name": "sdt_x",
        "principal": principal,
        "perms": {"read": True},
    })


def _client(custom: _Custom) -> Any:
    return type("C", (), {"custom": custom})()


@pytest.mark.parametrize(
    ("restore_status", "message"),
    [(200, "were restored"), (500, "now has no access rules")],
)
def test_a_refused_permission_replacement_restores_the_old_rules(
    monkeypatch: pytest.MonkeyPatch, restore_status: int, message: str
) -> None:
    monkeypatch.setattr(admin_perms, "list_for_entity", lambda client, **_: [_rule("old")])
    custom = _Custom({
        "DELETE": [_Response(204)],
        "POST": [_Response(500, "bad rule"), _Response(restore_status)],
    })
    with pytest.raises(RuntimeError, match=message):
        admin_perms.replace_for_entity(
            _client(custom), entity_name="sdt_x", permissions=[_rule("new")]
        )
    assert [method for method, _ in custom.calls] == ["DELETE", "POST", "POST"]


@pytest.mark.parametrize(
    "companion",
    [_Response(403), _Response(500), NetworkError("read timeout", outcome_unknown=True)],
    ids=["403", "500", "timeout"],
)
def test_entity_delete_reports_companions_it_could_not_remove(
    monkeypatch: pytest.MonkeyPatch, companion: Any
) -> None:
    monkeypatch.setattr(admin_entities, "find_summary", lambda client, name, strict=False: None)
    custom = _Custom({"DELETE": [companion]})
    with pytest.raises(admin_entities.CompanionCleanupError) as excinfo:
        admin_entities.delete_entity(_client(custom), name="sdt_x")
    assert excinfo.value.entity_deleted is False
    assert len(excinfo.value.failures) == 2  # both companions were still attempted


def test_entity_delete_accepts_already_absent_companions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(admin_entities, "find_summary", lambda client, name, strict=False: None)
    custom = _Custom({"DELETE": [_Response(404), _Response(204)]})
    assert admin_entities.delete_entity(_client(custom), name="sdt_x") is False


# --- A non-mapping manifest is refused --------------------------------


@pytest.mark.parametrize("text", ["false", "0", "[]", "- a\n", "just text"])
def test_a_manifest_that_is_not_a_mapping_is_refused(text: str) -> None:
    with pytest.raises(ValueError, match="must be a YAML mapping"):
        from_yaml(text)


@pytest.mark.parametrize("text", ["", "{}", "# only a comment\n"])
def test_an_empty_manifest_is_still_empty(text: str) -> None:
    assert from_yaml(text) == TenantManifest()


# --- Verify needs evidence, not intent --------------------------------


def test_an_unreadable_search_type_is_unknown_not_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    from tests.live_fixtures._provision.admin import events as admin_events

    def list_events(client: Any, name: str) -> list[Any]:
        request = httpx2.Request("GET", "https://viya.example.test")
        cause = httpx2.HTTPStatusError(
            "x", request=request, response=httpx2.Response(404, request=request)
        )
        raise RuntimeError("Failed to fetch search-type config") from cause

    monkeypatch.setattr(admin_events, "list_events", list_events)
    assert provision._read_events(object(), "sdt_x") is None  # type: ignore[arg-type]


def test_an_event_read_that_fails_otherwise_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    from tests.live_fixtures._provision.admin import events as admin_events

    def list_events(client: Any, name: str) -> list[Any]:
        raise NetworkError("read timeout", outcome_unknown=False)

    monkeypatch.setattr(admin_events, "list_events", list_events)
    with pytest.raises(NetworkError):
        provision._read_events(object(), "sdt_x")  # type: ignore[arg-type]


def _parent_and_child() -> tuple[TenantManifest, TenantManifest]:
    """The planner tests' manifest, and a read-back with its child at top level."""
    desired = _make_manifest()
    parent = desired.entities[0]
    child = parent.children[0]
    top_level_child = parent.model_copy(
        update={
            "name": child.name,
            "table_name": child.table_name,
            "primary_key_name": child.primary_key_name,
            "display_field_name": child.display_field_name,
            "fields": child.fields,
            "children": (),
            "events": (),
        }
    )
    observed = desired.model_copy(
        update={
            "entities": (
                parent.model_copy(update={"children": ()}),
                top_level_child,
                *desired.entities[1:],
            ),
        }
    )
    return desired, observed


def test_a_top_level_child_is_renested_only_with_linkage_evidence() -> None:
    desired, observed = _parent_and_child()
    without = scoping.align_observed_to_desired(desired, observed)
    assert {e.name for e in without.entities} == {"sdt_person", "sdt_address", "sdt_org"}
    linked = scoping.align_observed_to_desired(
        desired, observed, direct_children=frozenset({frozenset({"sdt_person", "sdt_address"})})
    )
    assert [e.name for e in linked.entities] == ["sdt_person", "sdt_org"]
    assert [c.name for c in linked.entities[0].children] == ["sdt_address"]


def test_verify_fails_an_entity_whose_search_type_is_unreadable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    desired, _ = _parent_and_child()
    seen = provision._Observed(
        manifest=desired,
        direct_children=frozenset(),
        unreadable_events=frozenset({desired.entities[0].table_name}),
    )
    monkeypatch.setattr(provision, "_plan", lambda client, manifest: (Plan(actions=()), seen))
    # Every type has the attachment-download grant, so only the search type drifts.
    granted = [{"group": "sviusrs", "permissions": {"DOWNLOAD_ATTACHMENT": True}}]
    monkeypatch.setattr(
        provision.admin_perms, "enrichment_rules", lambda client, *, entity_name: granted
    )
    result = provision.verify_provision(object(), desired)  # type: ignore[arg-type]
    assert result.ok is False
    assert result.objects["entity:sdt_person"] == "drifted"
    assert result.objects["child_entity:sdt_person/sdt_address"] == "verified"


# --- A known process id matches only that process ---------------------


def test_workflow_matching_prefers_the_exact_process_id() -> None:
    from tests.live.test_workflows_live import _matching_process, _matching_task

    other_task = type("T", (), {"workflow_instance_id": "p-old", "entity_instance_id": "doc"})()
    own_task = type("T", (), {"workflow_instance_id": "p-new", "entity_instance_id": "doc"})()
    assert _matching_task([other_task, own_task], process_id="p-new", entity_instance_id="doc") is (
        own_task
    )
    assert _matching_task([other_task], process_id="p-new", entity_instance_id="doc") is None
    assert _matching_task([other_task], process_id=None, entity_instance_id="doc") is other_task

    older = type("P", (), {"id": "p-old", "workflow_name": "wf", "entity_instance_id": "doc"})()
    own = type("P", (), {"id": "p-new", "workflow_name": "wf", "entity_instance_id": "doc"})()
    assert (
        _matching_process(
            [older, own], process_id="p-new", workflow_name="wf", entity_instance_id="doc"
        )
        is own
    )


# --- The display field is named in the wire namespace -----------------


def test_a_logical_display_field_name_is_refused_with_the_storage_name() -> None:
    from tests.live_fixtures._provision.admin.payloads import (
        search_type_payload,
        stored_object_payload,
    )
    from tests.live_fixtures._provision.specs.field import FieldSpec

    spec = (
        _make_manifest()
        .entities[1]
        .model_copy(
            update={
                "display_field_name": "display_label",
                "fields": (
                    FieldSpec(name="display_label", kind="string", required=True, vi_name="stored"),
                ),
            }
        )
    )
    with pytest.raises(ValueError, match="use its storage name 'stored'"):
        stored_object_payload(spec)
    with pytest.raises(ValueError, match="use its storage name 'stored'"):
        search_type_payload(spec)
    fixed = spec.model_copy(update={"display_field_name": "stored"})
    assert search_type_payload(fixed)["config"]["label"]["values"] == ["stored"]


def test_the_manifest_check_names_an_unknown_display_field() -> None:
    manifest = _make_manifest()
    broken = manifest.model_copy(
        update={
            "entities": (
                manifest.entities[0],
                manifest.entities[1].model_copy(update={"display_field_name": "nope"}),
            )
        }
    )
    with pytest.raises(ValueError, match="display_field_name 'nope' is not one of"):
        provision.validate_manifest(broken)


# --- entity update: the PUT carries what the server already stores ------------


def test_entity_replace_carries_nested_ids_versions_and_relationships(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without nested ids and versions the PUT was refused (428 DH1220),
    so no entity update had ever succeeded live; it also dropped the links."""
    spec = _make_manifest().entities[1]  # sdt_org: one business field
    existing = {
        "id": 7,
        "version": 3,
        "localizedLabels": [{"localeCd": "en-US", "label": "x", "id": 11, "version": 2}],
        "fields": [
            {
                "name": "org_name",
                "id": 21,
                "version": 4,
                "localizedLabels": [{"localeCd": "en-US", "id": 31, "version": 5}],
            }
        ],
        "relationshipsFrom": [{"name": "link_a", "id": 41}],
        "relationshipsTo": [{"name": "link_b", "id": 42}],
    }
    monkeypatch.setattr(admin_entities, "fetch_full", lambda client, name, strict=False: existing)
    monkeypatch.setattr(
        "tests.live_fixtures._provision.admin.solutions.resolve_label",
        lambda client, solution: ("sol", "Sol"),
    )
    sent: list[dict[str, Any]] = []

    class _Put:
        def put(self, path: str, *, headers: Any, json: dict[str, Any]) -> _Response:
            sent.append(json)
            return _Response(200)

    admin_entities.replace_entity(type("C", (), {"custom": _Put()})(), spec)
    body = sent[0]
    assert (body["id"], body["version"]) == (7, 3)
    assert (body["localizedLabels"][0]["id"], body["localizedLabels"][0]["version"]) == (11, 2)
    org = next(field for field in body["fields"] if field["name"] == "org_name")
    assert (org["id"], org["version"]) == (21, 4)
    assert (org["localizedLabels"][0]["id"], org["localizedLabels"][0]["version"]) == (31, 5)
    assert body["relationshipsFrom"] == existing["relationshipsFrom"]
    assert body["relationshipsTo"] == existing["relationshipsTo"]


def test_child_replace_carries_nested_ids_and_versions(monkeypatch: pytest.MonkeyPatch) -> None:
    """The child PUT rebuilt its fields without their ids and versions,
    so adding image categories to sdt_note was refused with 428 DH1220."""
    from tests.live_fixtures._provision.specs.entity import ChildEntitySpec, FileCategorySpec
    from tests.live_fixtures._provision.specs.field import FieldSpec

    spec = ChildEntitySpec(
        name="sdt_note",
        table_name="sdt_note",
        primary_key_name="sdt_note_id",
        display_field_name="title",
        fields=(FieldSpec(name="title", kind="string", required=True),),
        file_categories=(FileCategorySpec(name="scan", label="Scan"),),
    )
    existing = {
        "id": 8,
        "version": 6,
        "etag": '"e"',
        "localizedLabels": [{"localeCd": "en-US", "label": "x", "id": 12, "version": 2}],
        "fields": [
            {"name": "sdt_person_id", "id": 20, "version": 1},
            {
                "name": "title",
                "id": 22,
                "version": 4,
                "localizedLabels": [{"localeCd": "en-US", "id": 32, "version": 5}],
            },
        ],
        "relationshipsTo": [{"name": "sdt_person_sdt_note", "id": 43}],
    }
    monkeypatch.setattr(admin_entities, "fetch_full", lambda client, name, strict=False: existing)
    monkeypatch.setattr(
        admin_entities,
        "_parent_linkage_inputs",
        lambda client, parent, child: ("P", "sdt_person_id"),
    )
    monkeypatch.setattr(
        "tests.live_fixtures._provision.admin.solutions.resolve_label",
        lambda client, solution: ("sol", "Sol"),
    )
    sent: list[dict[str, Any]] = []

    class _Put:
        def put(self, path: str, *, headers: Any, json: dict[str, Any]) -> _Response:
            sent.append(json)
            return _Response(200)

    admin_entities.replace_child_entity(type("C", (), {"custom": _Put()})(), "sdt_person", spec)
    body = sent[0]
    assert (body["id"], body["version"]) == (8, 6)
    assert (body["localizedLabels"][0]["id"], body["localizedLabels"][0]["version"]) == (12, 2)
    title = next(field for field in body["fields"] if field["name"] == "title")
    assert (title["id"], title["version"]) == (22, 4)
    assert (title["localizedLabels"][0]["id"], title["localizedLabels"][0]["version"]) == (32, 5)
    assert body["fileCategories"][0]["displayName"] == "Scan"
    assert body["relationshipsTo"] == existing["relationshipsTo"]


# --- The harness never downgrades TLS, and retries what
# the SDK actually raises --------------------------------------------------------


def _install_fake_client(
    monkeypatch: pytest.MonkeyPatch, handler: Any, *, max_retries: int = 0
) -> list[Any]:
    """Route ``support.SVIClient`` to a MockTransport and record each ``verify_ssl``."""
    from sasvi import SVIClient, SVIConfig
    from sasvi.auth import StaticTokenProvider
    from tests.live import support

    built: list[Any] = []

    class _FakeSVIClient:
        def __new__(cls, *, base_url: str, verify_ssl: Any, timeout: float, auth: Any) -> Any:
            built.append(verify_ssl)
            transport = httpx2.MockTransport(handler)
            return SVIClient(
                config=SVIConfig(
                    base_url=base_url,
                    retry_backoff_seconds=0.0,
                    max_retries=max_retries,
                    sync_httpx_args={"transport": transport},
                    async_httpx_args={"transport": transport},
                ),
                auth=StaticTokenProvider("token"),
            )

    monkeypatch.setattr(support, "SVIClient", _FakeSVIClient)
    return built


def _live_settings() -> Any:
    from tests.live.support import LiveSettings

    return LiveSettings(
        base_url="https://viya.example.test",
        username="u",
        password="p",
        verify_ssl=True,
        timeout=5.0,
    )


def test_a_certificate_failure_never_builds_a_second_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A TLS failure raises TLSError with the opt-in hint; no verify_ssl=False retry."""
    import ssl

    from sasvi.errors import TLSError
    from tests.live import support

    def tls_failure(request: httpx2.Request) -> httpx2.Response:
        cause = ssl.SSLCertVerificationError(
            1, "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed"
        )
        error = httpx2.ConnectError(str(cause), request=request)
        error.__cause__ = cause
        raise error

    built = _install_fake_client(monkeypatch, tls_failure)
    slept: list[float] = []
    monkeypatch.setattr(support.time, "sleep", slept.append)
    with pytest.raises(TLSError) as excinfo:
        support.build_live_client(_live_settings())
    assert built == [True]
    assert slept == []
    assert any("SASVI_VERIFY_SSL=0" in note for note in excinfo.value.__notes__)


def test_a_transient_network_failure_is_retried_the_promised_number_of_times(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The warm-up retry matches the SDK's NetworkError, not the httpx2 type it wraps."""
    from sasvi.errors import NetworkError
    from tests.live import support

    attempts = 0

    def read_timeout(request: httpx2.Request) -> httpx2.Response:
        nonlocal attempts
        attempts += 1
        raise httpx2.ReadTimeout("read timed out", request=request)

    _install_fake_client(monkeypatch, read_timeout)
    slept: list[float] = []
    monkeypatch.setattr(support.time, "sleep", slept.append)
    with pytest.raises(NetworkError):
        support.build_live_client(_live_settings())
    assert attempts == 3
    assert slept == [2.0, 2.0]


def test_a_client_whose_first_call_recovers_is_returned(monkeypatch: pytest.MonkeyPatch) -> None:
    """One blip on the first request does not fail the whole live session."""
    from tests.live import support

    calls = 0

    def flaky(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx2.ConnectTimeout("connect timed out", request=request)
        return httpx2.Response(200, json=[])

    built = _install_fake_client(monkeypatch, flaky)
    slept: list[float] = []
    monkeypatch.setattr(support.time, "sleep", slept.append)
    client = support.build_live_client(_live_settings())
    client.close()
    assert built == [True]
    assert calls == 2
    assert slept == [2.0]


# --- A tier-2 session on an unprovisioned tenant is not green --


def _verify_failure() -> Any:
    from tests.live_fixtures.provision import VerifyResult

    return VerifyResult(
        ok=False,
        residual=Plan(actions=[Action(op="update", kind="entity", target="sdt_person")]),
        objects={"entity:sdt_person": "drifted", "entity:sdt_org": "verified"},
    )


def test_tier_2_raises_when_the_namespace_is_missing_or_drifted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SASVI_TEST_TIER", "data")
    monkeypatch.setattr(provision, "load_manifest", lambda: TenantManifest())
    monkeypatch.setattr(provision, "verify_provision", lambda *a, **k: _verify_failure())
    request = _Request(_Config(**{"--run-live": True}))
    with pytest.raises(RuntimeError, match="not provisioned or has drifted") as excinfo:
        _provisioned_tenant()(request, 2, "run")
    assert "SASVI_TEST_TIER=1" in str(excinfo.value)
    report = plugin._ensure_report(request.config)
    assert [(r.name, r.status) for r in report.records] == [
        ("sdt_person", "drifted"),
        ("sdt_org", "verified"),
    ]


def test_a_drifted_fixture_record_turns_a_green_exit_status_red(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config: Any = _Config(**{"--run-live": True})
    report = plugin._ensure_report(config)
    report.records.append(
        plugin.CapabilityRecord(name="sdt_person", kind="entity", status="drifted", tier=2)
    )
    report.records.append(
        plugin.CapabilityRecord(name="t::residual_only", kind="test", status="passed", tier=1)
    )
    written: list[Any] = []
    monkeypatch.setattr(plugin, "write_report", lambda r, directory=None: written.append(r))
    session: Any = type("S", (), {"config": config, "exitstatus": 0})()
    plugin.pytest_sessionfinish(session, 0)
    assert session.exitstatus == 1
    assert written[0].exit_status == 1
    assert written[0].failed == ["entity:sdt_person"]


def test_a_failed_test_record_does_not_change_a_red_exit_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only fixture records force the status; a test failure is already red."""
    config: Any = _Config(**{"--run-live": True})
    report = plugin._ensure_report(config)
    report.records.append(
        plugin.CapabilityRecord(name="t::x", kind="test", status="failed", tier=2)
    )
    written: list[Any] = []
    monkeypatch.setattr(plugin, "write_report", lambda r, directory=None: written.append(r))
    session: Any = type("S", (), {"config": config, "exitstatus": 1})()
    plugin.pytest_sessionfinish(session, 1)
    assert session.exitstatus == 1
    assert written[0].failed == []


def test_a_provisioned_record_says_whether_it_was_created_or_updated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ "provisioned" covered both a create and an update."""
    from tests.live_fixtures.provision import VerifyResult

    monkeypatch.delenv("SASVI_TEST_ALLOW_PROVISION", raising=False)
    monkeypatch.setattr(provision, "load_manifest", lambda: TenantManifest())
    plan = Plan(
        actions=[
            Action(op="create", kind="entity", target="sdt_new"),
            Action(op="update", kind="entity", target="sdt_person"),
        ]
    )
    monkeypatch.setattr(provision, "plan_provision", lambda *a: plan)
    monkeypatch.setattr(
        provision, "apply_provision", lambda *a, **k: ApplyResult(dry_run=False, results=[])
    )
    verified = VerifyResult(
        ok=True,
        residual=Plan(actions=[]),
        objects={
            "entity:sdt_new": "verified",
            "entity:sdt_person": "verified",
            "entity:sdt_org": "verified",
        },
    )
    monkeypatch.setattr(provision, "verify_provision", lambda *a, **k: verified)
    request = _Request(_Config(**{"--run-live": True}))
    _provisioned_tenant()(request, 3, "run")
    report = plugin._ensure_report(request.config)
    assert [(r.name, r.status, r.reason) for r in report.records] == [
        ("sdt_new", "provisioned", "created"),
        ("sdt_person", "provisioned", "updated"),
        ("sdt_org", "reused", ""),
    ]


# --- The session owns its search corpus at tier >= 2 -----------


def _fixture_map(tier: int, *, verified: bool) -> Any:
    from tests.live_fixtures.provision import VerifyResult, load_manifest
    from tests.live_fixtures.session import build_fixture_map

    verify = (
        VerifyResult(ok=True, residual=Plan(actions=[]), objects={"entity:sdt_person": "verified"})
        if verified
        else None
    )
    return build_fixture_map(load_manifest(), verify, tier=tier, run_id="run")


@pytest.mark.parametrize(
    ("tier", "fixture_map", "expected"),
    [
        (1, None, False),
        (1, "verified", False),
        (2, None, False),
        (2, "unverified", False),
        (2, "verified", True),
        (3, "verified", True),
    ],
)
def test_the_session_owns_the_corpus_only_when_it_can_write_sdt_person(
    tier: int, fixture_map: str | None, expected: bool
) -> None:
    built = None if fixture_map is None else _fixture_map(tier, verified=fixture_map == "verified")
    assert residual.owns_search_corpus(tier, built) is expected


def test_an_unindexed_owned_corpus_is_fatal_and_foreign_data_is_not() -> None:
    owned = residual.SearchCorpus("sdt_person", {}, ["1", "2"], owned=True)
    foreign = residual.SearchCorpus("account", {}, ["1", "2"], owned=False)
    assert residual.indexing_failure_is_fatal(owned) is True
    assert residual.indexing_failure_is_fatal(foreign) is False


def test_discovered_corpora_are_never_owned() -> None:
    @dataclass
    class _Doc:
        document_id: str

    class _Documents:
        def list(self, **_: Any) -> list[_Doc]:
            return [_Doc("1"), _Doc("2")]

        def get(self, **kwargs: Any) -> _Doc:
            return _Doc(kwargs["document_id"])

    class _EntityTypes:
        def list(self, **_: Any) -> list[Any]:
            return [type("T", (), {"name": "account", "parent_name": None})()]

        def fields(self, **_: Any) -> list[Any]:
            return []

    client: Any = type(
        "C",
        (),
        {"documents": _Documents(), "admin": type("A", (), {"entity_types": _EntityTypes()})()},
    )()
    corpus = residual.search_corpus(client, None)
    assert corpus == residual.SearchCorpus("account", {}, ["1", "2"], owned=False)


# --- A missing image category is a prerequisite failure at tier 3


def _client_with_categories(categories: Any) -> Any:
    entity_type = type("T", (), {"image_categories": categories})()
    entity_types = type("E", (), {"get": lambda self, *, name: entity_type})()
    return type("C", (), {"admin": type("A", (), {"entity_types": entity_types})()})()


def test_the_first_image_category_is_returned_when_one_exists() -> None:
    from tests.live.support import image_category_or_skip

    client = _client_with_categories({"photo": object(), "badge": object()})
    assert image_category_or_skip(client, "sdt_person", tier=2) == "badge"


@pytest.mark.parametrize("categories", [{}, None, "not-a-dict"])
def test_a_missing_image_category_fails_at_tier_3(categories: Any) -> None:
    from tests.live.support import IMAGE_CATEGORY_MISSING, image_category_or_skip

    with pytest.raises(pytest.fail.Exception, match=IMAGE_CATEGORY_MISSING):
        image_category_or_skip(_client_with_categories(categories), "sdt_note", tier=3)


def test_a_missing_image_category_skips_with_the_named_reason_below_tier_3() -> None:
    from tests.live.support import IMAGE_CATEGORY_MISSING, image_category_or_skip

    with pytest.raises(pytest.skip.Exception, match=IMAGE_CATEGORY_MISSING):
        image_category_or_skip(_client_with_categories({}), "sdt_note", tier=2)


# --- An escaped "*" is not a match-all ---------------------------------


def test_no_live_test_counts_documents_with_an_escaped_wildcard() -> None:
    """``Search.text`` escapes its argument, so ``.text("*")`` searches for a literal "*".

    The reindex recipe waited for ``.text("*").count() >= 1``, which is 0 on any
    tenant, so it failed after 120 s with an indexed document in place.
    """
    import re
    from pathlib import Path

    from sasvi.search import Q

    assert Q.safe_text("*").text == r"\*"
    pattern = re.compile(r"""\.text\(\s*["']\*["']\s*\)""")
    offenders = [
        f"{path.name}:{number}"
        for path in sorted(Path(__file__).parent.joinpath("live").glob("*.py"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if pattern.search(line) and "Q.text" not in line and not line.lstrip().startswith("#")
    ]
    assert offenders == []

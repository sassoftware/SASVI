# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import io
import json
import zipfile
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._service_utils import _DEFAULT_PAGE_CAP
from sasvi.admin import AlertsConfigurationPackage, ConfigurationBundle
from sasvi.auth import StaticTokenProvider
from sasvi.errors import (
    AdminOperationError,
    ConfigurationImportError,
    IncompleteListingError,
)
from tests.detailed_fakes import mirror_detailed


class _HTTPRecorder:
    def __init__(self, *responses: httpx2.Response) -> None:
        self._responses = list(responses)
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> httpx2.Response:
        self.calls.append((method, url, kwargs))
        return self._responses.pop(0)


class _GeneratedClient:
    raise_on_unexpected_status = False

    def __init__(self, httpx_client: _HTTPRecorder) -> None:
        self._httpx_client = httpx_client

    def get_httpx_client(self) -> _HTTPRecorder:
        return self._httpx_client


def _client(handler: Any = None) -> SVIClient:
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={
            "transport": httpx2.MockTransport(handler or (lambda request: httpx2.Response(500)))
        },
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )


def test_configuration_bundle_round_trips_zip_and_helper_outputs(tmp_path) -> None:
    bundle = ConfigurationBundle(
        sand={"version": 1, "types": {"investigation": {"label": "Investigation"}}},
        alerts=b"alerts-zip-bytes",
    )

    assert bundle.components == ("sand", "alerts")
    assert bundle.sand is not None
    assert bundle.sand.to_dict() == {
        "component": "sand",
        "version": 1,
        "type_count": 1,
        "type_names": ["investigation"],
    }
    assert bundle.alerts is not None
    assert bundle.alerts.raw_bytes() == b"alerts-zip-bytes"
    assert bundle.alerts.to_dict()["byte_size"] == len(b"alerts-zip-bytes")

    zip_path = tmp_path / "config-bundle.zip"
    bundle.save_zip(zip_path)

    with zipfile.ZipFile(zip_path) as archive:
        assert sorted(archive.namelist()) == [
            "alerts/config.zip",
            "manifest.json",
            "sand/config.json",
        ]
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["format"] == "sasvi.config-bundle"
        assert manifest["components"]["sand"]["path"] == "sand/config.json"
        assert archive.read("alerts/config.zip") == b"alerts-zip-bytes"

    loaded = ConfigurationBundle.from_zip(zip_path)
    assert loaded.to_dict()["components"] == ["sand", "alerts"]
    assert loaded.sand is not None
    assert loaded.sand.raw_dict()["types"]["investigation"]["label"] == "Investigation"
    assert loaded.alerts is not None
    assert loaded.alerts.raw_bytes() == b"alerts-zip-bytes"

    with pytest.raises(FileExistsError):
        bundle.save_zip(zip_path)
    bundle.save_zip(zip_path, overwrite=True)


def test_configuration_bundle_rejects_invalid_zip() -> None:
    with pytest.raises(AdminOperationError, match="not a valid ZIP"):
        ConfigurationBundle.from_zip(b"not a zip")


def test_config_domain_exports_and_imports_configuration_bundle(tmp_path) -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    alerts_api = cast(Any, client.api.alerts)
    calls: list[tuple[str, dict[str, Any]]] = []

    sand_api.export_configuration = lambda: {
        "version": 1,
        "types": {"investigation": {"label": "Investigation"}},
    }
    alerts_api.get_config_detailed = lambda: SimpleNamespace(
        status_code=200,
        content=b"alerts-zip-bytes",
        parsed=None,
    )

    def _import_sand(**kwargs: Any) -> SimpleNamespace:
        calls.append(("sand", kwargs))
        assert kwargs["body"].to_dict()["types"]["investigation"]["label"] == "Investigation"
        return SimpleNamespace(status_code=200, parsed=None)

    def _import_alerts(**kwargs: Any) -> SimpleNamespace:
        calls.append(("alerts", kwargs))
        assert kwargs["body"].payload.read() == b"alerts-zip-bytes"
        return SimpleNamespace(status_code=200, parsed={"status": "imported"})

    sand_api.import_configuration_detailed = _import_sand
    alerts_api.create_handle_import_detailed = _import_alerts

    bundle = client.admin.config.export_bundle()
    assert isinstance(bundle, ConfigurationBundle)
    assert bundle.to_dict()["components"] == ["sand", "alerts"]

    zip_path = tmp_path / "bundle.zip"
    saved_bundle = client.admin.config.export_bundle_zip(zip_path)
    assert saved_bundle.to_dict()["components"] == ["sand", "alerts"]
    loaded_bundle = client.admin.config.load_bundle(zip_path)
    assert loaded_bundle.alerts is not None

    result = client.admin.config.import_bundle(loaded_bundle)
    assert result.success is True
    assert [call[0] for call in calls] == ["sand", "alerts"]
    assert result.sand is not None
    assert result.sand.status_code == 200
    assert result.alerts is not None
    assert result.alerts.raw_dict()["response"] == {"status": "imported"}


def test_config_domain_component_subsets_and_validate_only_skip_alerts() -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    alerts_api = cast(Any, client.api.alerts)
    calls: list[str] = []

    sand_api.export_configuration = lambda: {"version": 1, "types": {"account": {}}}
    alerts_api.get_config_detailed = lambda: SimpleNamespace(
        status_code=200,
        content=b"alerts-zip-bytes",
        parsed=None,
    )

    def _validate_sand(**kwargs: Any) -> SimpleNamespace:
        calls.append("sand")
        return SimpleNamespace(status_code=200, parsed=None)

    sand_api.import_configuration_detailed = _validate_sand
    alerts_api.create_handle_import_detailed = lambda **kwargs: (
        calls.append("alerts") or SimpleNamespace(status_code=200, parsed=None)
    )

    sand_only = client.admin.config.export_bundle(include=("sand",))
    assert sand_only.components == ("sand",)
    alerts_only = client.admin.config.export_bundle(include=("alerts",))
    assert alerts_only.components == ("alerts",)

    result = client.admin.config.import_bundle(
        ConfigurationBundle(sand={"version": 1, "types": {}}, alerts=b"zip"),
        validate_only=True,
    )
    assert calls == ["sand"]
    assert result.success is True
    assert result.alerts is not None
    assert result.alerts.skipped is True

    with pytest.raises(AdminOperationError, match="does not contain"):
        client.admin.config.import_bundle(sand_only, include=("alerts",))


def test_config_domain_alerts_async_import_and_partial_failure() -> None:
    client = _client()
    sand_api = cast(Any, client.api.sand)
    alerts_api = cast(Any, client.api.alerts)
    calls: list[tuple[str, dict[str, Any]]] = []

    sand_api.import_configuration_detailed = lambda **kwargs: (
        calls.append((
            "sand",
            kwargs,
        ))
        or SimpleNamespace(status_code=200, parsed=None)
    )

    def _async_import(**kwargs: Any) -> SimpleNamespace:
        calls.append(("alerts_async", kwargs))
        assert kwargs["job_id"] == "job-1"
        assert kwargs["task_id"] == "task-1"
        assert kwargs["body"].payload.read() == b"zip"
        return SimpleNamespace(status_code=202, parsed=None)

    alerts_api.create_handle_import_async_detailed = _async_import
    result = client.admin.config.import_bundle(
        ConfigurationBundle(sand={"version": 1, "types": {}}, alerts=b"zip"),
        alerts_async=True,
        job_id="job-1",
        task_id="task-1",
    )
    # A 202 is a queued import, not a finished one.
    assert result.success is False
    assert result.pending is True
    assert [call[0] for call in calls] == ["sand", "alerts_async"]

    def _failing_alerts(**kwargs: Any) -> SimpleNamespace:
        raise AdminOperationError("alerts failed")

    alerts_api.create_handle_import_detailed = _failing_alerts
    with pytest.raises(ConfigurationImportError) as exc_info:
        client.admin.config.import_bundle(
            ConfigurationBundle(sand={"version": 1, "types": {}}, alerts=b"zip"),
        )
    assert exc_info.value.result is not None
    assert exc_info.value.result.sand is not None
    assert exc_info.value.result.alerts is not None
    assert exc_info.value.result.alerts.success is False


_SEARCH_TYPE_CONFIG: dict[str, Any] = {
    "events": [
        {
            "root": "/",
            "fields": {
                "label": "Occurred",
                "description": "Top-level time event",
                "pointTimestamp": "occurred_at",
            },
        },
        {
            "root": "/participant",
            "fields": {
                "label": "Participant location",
                "description": "Child map event",
                "longitude": "participant_longitude",
                "latitude": "participant_latitude",
            },
            "requiredFields": ["participant_longitude", "participant_latitude"],
        },
        {
            "root": "/participant",
            "fields": {
                "label": "Participant travel",
                "description": "Child timed map event",
                "pointTimestamp": "participant_seen_at",
                "geoJson": "participant_geo",
            },
        },
    ]
}


def test_admin_entity_relationship_and_search_type_services_cover_binding_and_missing_paths() -> (
    None
):
    # These reads used to be monkeypatched onto the SAND facade through a
    # seam that existed only for tests, so the raw request path that production
    # takes went unexercised here.
    search_type_requests: list[tuple[str, dict[str, str]]] = []

    def _sand(request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        search_type_requests.append((path, dict(request.url.params)))
        if path.endswith("/admin/config/types"):
            return httpx2.Response(
                200, json={"count": 1, "items": [{"name": "account", "label": "Account"}]}
            )
        if "/admin/config/types/" in path:
            name = path.rsplit("/", 1)[-1]
            return httpx2.Response(
                200, json={"name": name, "label": name.title(), "config": _SEARCH_TYPE_CONFIG}
            )
        return httpx2.Response(500)

    client = _client(_sand)
    datahub_api = cast(Any, client.api.datahub)
    sand_api = cast(Any, client.api.sand)
    calls: list[tuple[str, dict[str, Any]]] = []

    parent = EntityType.from_dict({
        "id": "stored-investigation",
        "name": "investigation",
        "type": "MANAGED",
        "fields": [{"name": "title", "label": "Title"}],
        "styles": [
            {"id": "style-1", "conditionId": "condition-1", "evaluationOrder": 2},
            {"id": "style-2"},
        ],
    })
    child = EntityType.from_dict({
        "id": "stored-participant",
        "name": "participant",
        "type": "MANAGED",
        "parentName": "investigation",
        "fields": [{"name": "role", "label": "Role"}],
    })

    def _record(name: str, result: Any):
        def _handler(**kwargs: Any) -> Any:
            calls.append((name, dict(kwargs)))
            return result

        return _handler

    async def _list_async(**kwargs: Any) -> list[EntityType]:
        calls.append(("get_all_stored_objects_async", dict(kwargs)))
        return [parent, child]

    async def _get_async(**kwargs: Any) -> EntityType | SasError:
        calls.append(("get_stored_object_by_name_async", dict(kwargs)))
        if kwargs["name"] == "missing":
            return SasError(message="Not found", http_status_code=404)
        return parent if kwargs["name"] == "investigation" else child

    async def _reconstruct_async(**kwargs: Any) -> EntityType:
        calls.append(("reconstruct_stored_object_async", dict(kwargs)))
        return parent

    datahub_api.get_all_stored_objects = _record("get_all_stored_objects", [parent, child])
    datahub_api.get_all_stored_objects_async = _list_async
    datahub_api.get_stored_object_by_name = lambda **kwargs: (
        calls.append(("get_stored_object_by_name", dict(kwargs)))
        or (
            parent
            if kwargs["name"] == "investigation"
            else child
            if kwargs["name"] == "participant"
            else SasError(message="Not found", http_status_code=404)
        )
    )
    datahub_api.get_stored_object_by_name_async = _get_async
    datahub_api.reconstruct_stored_object = _record("reconstruct_stored_object", parent)
    datahub_api.reconstruct_stored_object_async = _reconstruct_async

    relationship_http = _HTTPRecorder(
        httpx2.Response(
            200,
            json=[
                {
                    "id": "rel-1",
                    "name": "participant",
                    "qualifiedName": "investigation.participant",
                    "relationshipType": "DIRECT_CHILD",
                    "fromObjectName": "investigation",
                    "toObjectName": "participant",
                }
            ],
        ),
        httpx2.Response(
            200,
            json=[
                {
                    "id": "rel-1",
                    "name": "participant",
                    "qualifiedName": "investigation.participant",
                    "relationshipType": "DIRECT_CHILD",
                    "fromObjectName": "investigation",
                    "toObjectName": "participant",
                }
            ],
        ),
    )
    datahub_api._client = _GeneratedClient(relationship_http)
    datahub_api.get_relationship_types = _record(
        "get_relationship_types",
        {
            "id": "rel-1",
            "name": "participant",
            "qualifiedName": "investigation.participant",
            "relationshipType": "DIRECT_CHILD",
            "fromObjectName": "investigation",
            "toObjectName": "participant",
        },
    )
    datahub_api.reconstruct_relationship = _record(
        "reconstruct_relationship",
        {
            "id": "rel-2",
            "name": "associate",
            "qualifiedName": "investigation.associate",
            "relationshipType": "RELATED",
            "fromObjectName": "investigation",
            "toObjectName": "associate",
        },
    )

    sand_api.create_type = _record("create_type", {"name": "account", "label": "Account"})
    sand_api.update_type = _record("update_type", {"name": "account", "label": "Updated"})
    sand_api.delete_type = _record("delete_type", {"deleted": True})

    entity_types = client.admin.entity_types.list(exclude_unauthorized=True)
    assert [item.name for item in entity_types] == ["investigation", "participant"]
    assert client.admin.entity_types.get(name="missing") is None
    assert client.admin.entity_types.fields(name="investigation").names() == ["title"]
    investigation_type = client.admin.entity_types.get(name="investigation")
    assert investigation_type is not None
    assert [field.name for field in investigation_type.fields()] == ["title"]
    assert investigation_type.time_items()[0].fields.point_timestamp == "occurred_at"
    assert investigation_type.location_items()[0].is_child_based is True
    assert investigation_type.location_items()[0].child_entity_name == "participant"
    assert investigation_type.location_items()[0].required_fields == (
        "participant_longitude",
        "participant_latitude",
    )
    assert investigation_type.time_location_items()[0].fields.geo_json == "participant_geo"
    assert repr(investigation_type.location_items()[0]).startswith(
        "EntityEventItem(label='Participant location', kind='location', is_child_based=True"
    )
    assert investigation_type.conditions[0].to_dict() == {
        "condition_id": "condition-1",
        "style_id": "style-1",
        "evaluation_order": 2,
        "source": "entity_style",
    }
    assert client.admin.entity_types.child_fields(
        parent_name="investigation",
        child_name="participant",
    ).names() == ["role"]
    assert asyncio.run(client.admin.entity_types.list_async())[0].name == "investigation"
    assert asyncio.run(client.admin.entity_types.get_async(name="investigation")) is not None
    assert (
        asyncio.run(client.admin.entity_types.reconstruct_async(entity_type_id="stored-1")).name
        == "investigation"
    )
    assert client.admin.entity_types.reconstruct(entity_type_id="stored-1").name == "investigation"

    relationships = client.admin.relationship_types.list(type_="DIRECT_CHILD")
    assert relationships[0].name == "participant"
    assert (
        client.admin.relationship_types.get(qualified_name="investigation.participant") is not None
    )
    assert (
        client.admin.relationship_types.for_entity_type(
            entity_type_name="investigation",
            other_entity_type_name="participant",
            type_="DIRECT_CHILD",
        )[0].name
        == "participant"
    )
    assert client.admin.relationship_types.reconstruct(relationship_type_id="rel-2").name == (
        "associate"
    )
    assert relationship_http.calls == [
        ("get", "/admin/relationships", {"params": {"type": "DIRECT_CHILD"}}),
        ("get", "/admin/relationships", {"params": {"type": "DIRECT_CHILD"}}),
    ]

    listed_types = client.admin.search_types.list(start=1, limit=5, names_only=True)
    assert listed_types[0].id == "account"
    assert client.admin.search_types.get(name="account") is not None
    search_type = client.admin.search_types.get(name="investigation")
    assert search_type is not None
    assert search_type.events[0]["root"] == "/"
    assert (
        client.admin.search_types.create(
            body={"name": "account"},
            validate_only=True,
        )
        is not None
    )
    updated = client.admin.search_types.update(
        name="account",
        body={"name": "account"},
        validate_only=True,
        wait_for_refresh=True,
        if_match="etag-1",
    )
    assert updated is not None
    assert updated.label == "Updated"
    assert client.admin.search_types.delete(name="account") is None

    assert ("get_all_stored_objects", {"exclude_unauthorized": True}) in calls
    # Entity types read their events from the same endpoint, so only the order
    # of the two reads this test makes directly is pinned.
    requested = [path.split("/admin/config/", 1)[1] for path, _ in search_type_requests]
    assert requested.index("types") < requested.index("types/account")
    assert "types/investigation" in requested
    assert search_type_requests[requested.index("types")][1] == {
        "start": "1",
        "limit": "5",
        "namesOnly": "true",
    }
    assert (
        "update_type",
        {
            "type_": "account",
            "body": {"name": "account"},
            "validate_only": True,
            "wait_for_refresh": True,
            "if_match": "etag-1",
        },
    ) in calls


def test_search_types_service_reads_raw_event_field_specs_without_generated_datetime_parsing() -> (
    None
):
    client = _client()
    sand_api = cast(Any, client.api.sand)
    search_http = _HTTPRecorder(
        httpx2.Response(
            200,
            json={
                "items": [
                    {
                        "name": "account",
                        "label": "Account",
                    }
                ]
            },
        ),
        httpx2.Response(
            200,
            json={
                "name": "investigation",
                "label": "Investigation",
                "config": {
                    "events": [
                        {
                            "root": "/",
                            "fields": {
                                "label": "Created",
                                "pointTimestamp": "{created_at_dttm}",
                            },
                        },
                        {
                            "root": "/participant",
                            "fields": {
                                "label": "Participant travel",
                                "intervalStartTimestamp": "{start_dt}",
                                "intervalEndTimestamp": "{end_dt}",
                                "geoJson": "{route_geo}",
                            },
                        },
                    ]
                },
            },
        ),
    )
    sand_api._client = _GeneratedClient(search_http)

    listed_types = client.admin.search_types.list()
    assert listed_types[0].name == "account"

    search_type = client.admin.search_types.get(name="investigation")
    assert search_type is not None
    assert search_type.events[0]["fields"]["pointTimestamp"] == "{created_at_dttm}"
    assert search_type.events[1]["fields"]["intervalStartTimestamp"] == "{start_dt}"
    assert search_http.calls == [
        ("get", "/admin/config/types", {"params": {"start": 0, "limit": 20, "namesOnly": False}}),
        ("get", "/admin/config/types/investigation", {}),
    ]


def test_admin_configuration_services_cover_many_wrapper_families_and_pythonized_payloads() -> None:
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    alerts_api = cast(Any, client.api.alerts)
    calls: list[tuple[str, dict[str, Any]]] = []

    def _record(name: str, result: Any):
        def _handler(**kwargs: Any) -> Any:
            calls.append((name, dict(kwargs)))
            return result

        return _handler

    datahub_api.get_all_icons = _record("get_all_icons", [{"id": "icon-1", "name": "person"}])
    datahub_api.get_icon_metadata = _record("get_icon_metadata", {"id": "icon-1", "name": "person"})
    datahub_api.get_icon_bytes = _record("get_icon_bytes", b"icon-bytes")
    datahub_api.get_icon_bytes_by_name = _record("get_icon_bytes_by_name", b"type-icon")
    datahub_api.get_icon_decoration = _record(
        "get_icon_decoration",
        {"objectTypeName": "person", "label": "Person"},
    )
    datahub_api.solution_publish = _record("solution_publish", {"status": "published"})
    datahub_api.create_condition_evaluations = _record(
        "create_condition_evaluations",
        {"value": True},
    )
    datahub_api.get_all_transaction_types = _record(
        "get_all_transaction_types",
        [{"transactionTypeId": "txn-1", "transactionTypeName": "Wire"}],
    )
    datahub_api.get_transaction_type = _record(
        "get_transaction_type",
        {"transactionTypeId": "txn-1", "transactionTypeName": "Wire"},
    )
    datahub_api.get_transaction_type_by_name = _record(
        "get_transaction_type_by_name",
        {"transactionTypeId": "txn-1", "transactionTypeName": "Wire"},
    )
    datahub_api.reconstruct_transaction = _record(
        "reconstruct_transaction",
        {"transactionTypeId": "txn-2", "transactionTypeName": "Cash"},
    )

    alerts_api.get_config = _record("get_config", SimpleNamespace(payload=io.BytesIO(b"PK-zip")))
    alerts_api.create_handle_import = _record("create_handle_import", {"imported": True})
    alerts_api.create_handle_import_async = _record(
        "create_handle_import_async",
        {"jobId": "job-1"},
    )
    alerts_api.get_alert_fields = _record("get_alert_fields", [{"name": "queueId"}])
    alerts_api.get_stored_object_rep = _record(
        "get_stored_object_rep",
        SasError(message="Not found", http_status_code=404),
    )
    alerts_api.get_alerting_event_metadata_fields = _record(
        "get_alerting_event_metadata_fields",
        [{"name": "score"}],
    )
    alerts_api.create_summaries = _record("create_summaries", {"count": 1})
    alerts_api.get_all_scenario_dispositions = _record(
        "get_all_scenario_dispositions",
        [{"id": "disp-1"}],
    )
    alerts_api.get_scenario_disposition = _record(
        "get_scenario_disposition",
        {"id": "disp-1"},
    )
    alerts_api.create_perform_actions = _record("create_perform_actions", {"status": "ok"})

    alerts_api.get_queues = _record(
        "get_queues",
        [{"queueId": "queue-1", "queueName": "Ops", "domainId": "dom-1"}],
    )
    alerts_api.get_queue = _record("get_queue", {"queueId": "queue-1", "queueName": "Ops"})
    alerts_api.create_queue = _record("create_queue", {"queueId": "queue-1", "queueName": "Ops"})
    alerts_api.update_queue = _record(
        "update_queue",
        {"queueId": "queue-1", "queueName": "Ops Updated"},
    )
    alerts_api.delete_queue = _record("delete_queue", {"deleted": True})

    alerts_api.get_domains = _record(
        "get_domains",
        [{"domainId": "dom-1", "domainName": "Fraud"}],
    )
    alerts_api.get_domain = _record("get_domain", {"domainId": "dom-1", "domainName": "Fraud"})
    alerts_api.create_domains = _record(
        "create_domains",
        {"domainId": "dom-1", "domainName": "Fraud"},
    )
    alerts_api.update_domain = _record(
        "update_domain",
        {"domainId": "dom-1", "domainName": "Fraud Updated"},
    )
    alerts_api.delete_domain = _record("delete_domain", {"deleted": True})
    alerts_api.get_domain_queues = _record(
        "get_domain_queues",
        [{"queueId": "queue-1", "queueName": "Ops"}],
    )
    alerts_api.get_strategies_by_domain = _record(
        "get_strategies_by_domain",
        [{"strategyId": "strat-1", "strategyName": "Fraud Flow"}],
    )
    alerts_api.get_tags = _record(
        "get_tags",
        [{"scenarioTagId": "tag-1", "scenarioTagName": "VIP"}],
    )

    alerts_api.get_all_strategies = _record(
        "get_all_strategies",
        [{"strategyId": "strat-1", "strategyName": "Fraud Flow"}],
    )
    # `strategies.update` now reads the strategy's ETag before the PUT.
    alerts_api.get_strategies = _record(
        "get_strategies",
        {"strategyId": "strat-1", "strategyName": "Fraud Flow"},
    )
    alerts_api.create_strategy = _record(
        "create_strategy",
        {"strategyId": "strat-1", "strategyName": "Fraud Flow"},
    )
    alerts_api.update_strategy = _record(
        "update_strategy",
        {"strategyId": "strat-1", "strategyName": "Fraud Flow Updated"},
    )
    alerts_api.delete_strategy = _record("delete_strategy", {"deleted": True})
    alerts_api.get_alerts_by_strategy = _record(
        "get_alerts_by_strategy",
        {"items": [{"id": "a-1"}]},
    )
    alerts_api.get_extended_alerts_by_strategy = _record(
        "get_extended_alerts_by_strategy",
        {"items": [{"id": "a-1"}]},
    )
    alerts_api.get_active_scenario_fired_events_by_strategy = _record(
        "get_active_scenario_fired_events_by_strategy",
        {"items": [{"id": "sfe-1"}]},
    )
    alerts_api.get_scenarios_by_strategy = _record(
        "get_scenarios_by_strategy",
        {"items": [{"scenarioId": "scenario-1"}], "count": 1},
    )

    alerts_api.get_scenario_tags = _record(
        "get_scenario_tags",
        [{"scenarioTagId": "tag-1", "scenarioTagName": "VIP"}],
    )
    alerts_api.get_scenario_tag = _record(
        "get_scenario_tag",
        {"scenarioTagId": "tag-1", "scenarioTagName": "VIP"},
    )
    alerts_api.create_scenario_tags = _record(
        "create_scenario_tags",
        {"scenarioTagId": "tag-1", "scenarioTagName": "VIP"},
    )
    alerts_api.update_scenario_tags = _record(
        "update_scenario_tags",
        {"scenarioTagId": "tag-1", "scenarioTagName": "VIP Updated"},
    )
    alerts_api.delete_scenario_tag = _record("delete_scenario_tag", {"deleted": True})

    alerts_api.get_triage_definitions = _record(
        "get_triage_definitions",
        [{"triageDefinitionId": "td-1", "triageDefinitionName": "Ops"}],
    )
    alerts_api.get_triage_definition = _record(
        "get_triage_definition",
        {"triageDefinitionId": "td-1", "triageDefinitionName": "Ops"},
    )
    alerts_api.create_triage_definitions = _record(
        "create_triage_definitions",
        {"triageDefinitionId": "td-1", "triageDefinitionName": "Ops"},
    )
    alerts_api.update_triage_definitions = _record(
        "update_triage_definitions",
        {"triageDefinitionId": "td-1", "triageDefinitionName": "Ops Updated"},
    )
    alerts_api.get_collection_routing_rules = _record(
        "get_collection_routing_rules",
        [{"routingRuleId": "rr-1", "routingRuleName": "Standard"}],
    )
    alerts_api.get_routing_rule = _record(
        "get_routing_rule",
        {"routingRuleId": "rr-1", "routingRuleName": "Standard"},
    )
    alerts_api.create_routing_rules = _record(
        "create_routing_rules",
        {"routingRuleId": "rr-1", "routingRuleName": "Standard"},
    )
    alerts_api.update_routing_rules = _record(
        "update_routing_rules",
        {"routingRuleId": "rr-1", "routingRuleName": "Updated"},
    )
    alerts_api.get_enrichment_fields = _record(
        "get_enrichment_fields",
        [{"enrichmentFieldId": "ef-1", "enrichmentFieldName": "Country"}],
    )
    alerts_api.get_enrichment_field = _record(
        "get_enrichment_field",
        {"enrichmentFieldId": "ef-1", "enrichmentFieldName": "Country"},
    )
    alerts_api.create_enrichment_field = _record(
        "create_enrichment_field",
        {"enrichmentFieldId": "ef-1", "enrichmentFieldName": "Country"},
    )
    alerts_api.update_enrichment_fields = _record(
        "update_enrichment_fields",
        {"enrichmentFieldId": "ef-1", "enrichmentFieldName": "Country Updated"},
    )
    alerts_api.get_dispositions_all = _record(
        "get_dispositions_all",
        [
            {
                "alertDispositionId": "disp-1",
                "alertDispositionName": "Close",
                "alertDispositionResolutionCode": "NON_PRODUCTIVE",
            }
        ],
    )
    alerts_api.get_alert_disposition = _record(
        "get_alert_disposition",
        {
            "alertDispositionId": "disp-1",
            "alertDispositionName": "Close",
            "alertDispositionResolutionCode": "NON_PRODUCTIVE",
        },
    )
    alerts_api.create_disposition = _record(
        "create_disposition",
        {
            "alertDispositionId": "disp-1",
            "alertDispositionName": "Close",
            "alertDispositionResolutionCode": "NON_PRODUCTIVE",
        },
    )
    alerts_api.update_alert_dispositions = _record(
        "update_alert_dispositions",
        {
            "alertDispositionId": "disp-1",
            "alertDispositionName": "Close Updated",
            "alertDispositionResolutionCode": "NON_PRODUCTIVE",
        },
    )
    alerts_api.delete_alert_disposition = _record(
        "delete_alert_disposition",
        {"deleted": True},
    )
    alerts_api.get_dispositions_for_alert = _record(
        "get_dispositions_for_alert",
        [
            {
                "alertDispositionId": "disp-1",
                "alertDispositionName": "Close",
                "alertDispositionResolutionCode": "NON_PRODUCTIVE",
            }
        ],
    )

    mirror_detailed(alerts_api)
    # The package comes back as its own type, and goes in as ZIP bytes.
    exported = client.admin.alerts_package.export_package()
    assert isinstance(exported, AlertsConfigurationPackage)
    assert exported.raw_bytes() == b"PK-zip"
    assert client.admin.alerts_package.import_package(body=b"PK-zip") == {"imported": True}
    assert client.admin.alerts_package.import_package_job(
        body=exported,
        job_id="job-1",
        task_id="task-1",
    ) == {"jobId": "job-1"}
    assert client.admin.alert_metadata.fields() == [{"name": "queueId"}]
    assert client.admin.alert_metadata.stored_object() is None
    assert client.admin.alerting_event_metadata.fields() == [{"name": "score"}]
    assert client.admin.scenarios.summaries(body={"domain": "dom-1"}) == {"count": 1}
    assert client.admin.scenarios.list_dispositions(limit=5) == [{"id": "disp-1"}]
    assert client.admin.scenarios.get_disposition(scenario_id="scenario-1") == {"id": "disp-1"}
    assert client.admin.alert_actions.perform(
        action_type="CHECKIN", body={"items": [{"alertIds": ["a-1"]}]}
    ) == {"status": "ok"}

    assert client.admin.icons.list(object_type_name="person")[0].name == "person"
    assert client.admin.icons.get(name="person") is not None
    assert client.admin.icons.bytes(name="person") == b"icon-bytes"
    assert client.admin.icons.bytes_by_name(object_type_name="person") == b"type-icon"
    assert client.admin.icons.decoration(object_type_name="person") is not None
    # `publish` binds the result instead of returning the raw dict.
    published = client.admin.solutions.publish(solution_name="case", body={"payload": True})
    assert published is not None
    assert published.raw_dict() == {"status": "published"}
    assert client.admin.conditions.evaluate(body={"rules": []}) == {"value": True}

    assert client.admin.transaction_types.list()[0].name == "Wire"
    assert client.admin.transaction_types.get(transaction_type_id="txn-1") is not None
    assert client.admin.transaction_types.get_by_name(name="Wire") is not None
    assert client.admin.transaction_types.reconstruct(transaction_type_id="txn-2") is not None

    assert client.admin.queues.list(user_id="analyst", limit=5)[0].queue_name == "Ops"
    assert client.admin.queues.get(queue_id="queue-1") is not None
    assert client.admin.queues.create(body={"queueName": "Ops"}) is not None
    assert client.admin.queues.update(queue_id="queue-1", body={"queueName": "Ops"}) is not None
    assert client.admin.queues.delete(queue_id="queue-1") is None

    assert client.admin.domains.list(limit=5)[0].domain_name == "Fraud"
    assert client.admin.domains.get(domain_id="dom-1") is not None
    assert client.admin.domains.create(body={"domainName": "Fraud"}) is not None
    assert client.admin.domains.update(domain_id="dom-1", body={"domainName": "Fraud"}) is not None
    assert client.admin.domains.delete(domain_id="dom-1") is None
    assert client.admin.domains.queues(domain_id="dom-1")[0].queue_name == "Ops"
    assert client.admin.domains.strategies(domain_id="dom-1")[0].strategy_name == "Fraud Flow"
    assert client.admin.domains.tags(domain_id="dom-1")[0].name == "VIP"

    assert client.admin.strategies.list(limit=5)[0].strategy_name == "Fraud Flow"
    assert client.admin.strategies.list_all(limit=5)[0].strategy_name == "Fraud Flow"
    assert client.admin.strategies.create(body={"strategyName": "Fraud Flow"}) is not None
    assert (
        client.admin.strategies.update(
            strategy_id="strat-1",
            body={"strategyName": "Fraud Flow"},
            if_match="etag-1",
            if_unmodified_since="yesterday",
        )
        is not None
    )
    assert client.admin.strategies.delete(strategy_id="strat-1") is None
    assert client.admin.strategies.alerts(strategy_id="strat-1", limit=5) == {
        "items": [{"id": "a-1"}]
    }
    assert client.admin.strategies.extended_alerts(
        strategy_id="strat-1",
        body={"fields": []},
    ) == {"items": [{"id": "a-1"}]}
    assert client.admin.strategies.scenario_fired_events(
        strategy_id="strat-1",
        limit=5,
    ) == {"items": [{"id": "sfe-1"}]}
    scenarios = client.admin.strategies.scenarios(strategy_id="strat-1", limit=5)
    assert [scenario.scenario_id for scenario in scenarios.items] == ["scenario-1"]
    assert scenarios.total == 1

    assert client.admin.scenario_tags.list(limit=5)[0].name == "VIP"
    assert client.admin.scenario_tags.get(scenario_tag_id="tag-1") is not None
    assert client.admin.scenario_tags.create(body={"scenarioTagName": "VIP"}) is not None
    assert (
        client.admin.scenario_tags.update(
            scenario_tag_id="tag-1",
            body={"scenarioTagName": "VIP"},
        )
        is not None
    )
    assert client.admin.scenario_tags.delete(scenario_tag_id="tag-1") is None

    assert client.admin.triage_definitions.list(limit=5)[0].name == "Ops"
    assert client.admin.triage_definitions.get(triage_definition_id="td-1") is not None
    assert client.admin.triage_definitions.create(body={"triageDefinitionName": "Ops"}) is not None
    assert (
        client.admin.triage_definitions.update(
            triage_definition_id="td-1",
            body={"triageDefinitionName": "Ops"},
        )
        is not None
    )

    assert client.admin.routing_rules.list(limit=5)[0].name == "Standard"
    assert client.admin.routing_rules.get(routing_rule_id="rr-1") is not None
    assert client.admin.routing_rules.create(body={"routingRuleName": "Standard"}) is not None
    assert (
        client.admin.routing_rules.update(
            routing_rule_id="rr-1",
            body={"routingRuleName": "Standard"},
        )
        is not None
    )

    assert client.admin.enrichment_fields.list(limit=5)[0].name == "Country"
    assert client.admin.enrichment_fields.get(enrichment_field_id="ef-1") is not None
    assert (
        client.admin.enrichment_fields.create(body={"enrichmentFieldName": "Country"}) is not None
    )
    assert (
        client.admin.enrichment_fields.update(
            enrichment_field_id="ef-1",
            body={"enrichmentFieldName": "Country"},
        )
        is not None
    )

    assert client.admin.alert_dispositions.list(limit=5)[0].name == "Close"
    assert client.admin.alert_dispositions.get(disposition_id="disp-1") is not None
    assert (
        client.admin.alert_dispositions.create(body={"alertDispositionName": "Close"}) is not None
    )
    assert (
        client.admin.alert_dispositions.update(
            disposition_id="disp-1",
            body={"alertDispositionName": "Close"},
        )
        is not None
    )
    assert client.admin.alert_dispositions.delete(disposition_id="disp-1") is None
    assert client.admin.alert_dispositions.for_alert(alert_id="alert-1")[0].resolution_code == (
        "NON_PRODUCTIVE"
    )

    assert (
        "create_handle_import_async",
        {"body": exported, "job_id": "job-1", "task_id": "task-1"},
    ) in calls
    assert (
        "update_strategy",
        {
            "strategy_id": "strat-1",
            "body": {"strategyName": "Fraud Flow"},
            "if_match": "etag-1",
            "if_unmodified_since": "yesterday",
        },
    ) in calls


def test_admin_write_service_async_twins_dispatch_to_generated_async_ops() -> None:
    # API-3: every sync create/update/delete write method has an async twin
    # with the identical signature that awaits the REAL generated `<op>_async`
    # operation (never asyncio.to_thread). Verify, across several services, that
    # each twin resolves the `<op>_async` name, forwards the same kwargs the
    # sync method would use, and returns the same typed record.
    client = _client()
    sand_api = cast(Any, client.api.sand)
    alerts_api = cast(Any, client.api.alerts)
    calls: list[tuple[str, dict[str, Any]]] = []

    def _async_record(name: str, result: Any):
        async def _handler(**kwargs: Any) -> Any:
            calls.append((name, dict(kwargs)))
            return result

        return _handler

    # SearchTypesService (SAND): create via bind_one(_invoke_async), delete via
    # pythonize(_invoke_async).
    sand_api.create_type_async = _async_record(
        "create_type_async", {"name": "account", "label": "Account"}
    )
    sand_api.delete_type_async = _async_record("delete_type_async", {"deleted": True})

    # QueuesService (alerts): create via bind_one(_invoke_async), delete via
    # pythonize(_invoke_async).
    alerts_api.create_queue_async = _async_record(
        "create_queue_async", {"queueId": "queue-1", "queueName": "Ops"}
    )
    alerts_api.delete_queue_async = _async_record("delete_queue_async", {"deleted": True})

    # DomainsService (alerts): update via bind_one(_invoke_async).
    alerts_api.update_domain_async = _async_record(
        "update_domain_async", {"domainId": "dom-1", "domainName": "Fraud Updated"}
    )

    # StrategiesService (alerts): update via bind_one(_invoke_async) with the
    # optimistic-lock kwargs preserved byte-for-byte.
    alerts_api.update_strategy_async = _async_record(
        "update_strategy_async",
        {"strategyId": "strat-1", "strategyName": "Fraud Flow Updated"},
    )

    # AlertDispositionsService (alerts): delete via pythonize(_invoke_async).
    alerts_api.delete_alert_disposition_async = _async_record(
        "delete_alert_disposition_async", {"deleted": True}
    )

    mirror_detailed(alerts_api, absent=("get_domain", "get_strategies"))
    created_type = asyncio.run(client.admin.search_types.create_async(body={"name": "account"}))
    assert created_type is not None
    assert created_type.name == "account"
    assert asyncio.run(client.admin.search_types.delete_async(name="account")) is None

    created_queue = asyncio.run(client.admin.queues.create_async(body={"queueName": "Ops"}))
    assert created_queue is not None
    assert created_queue.queue_name == "Ops"
    assert asyncio.run(client.admin.queues.delete_async(queue_id="queue-1")) is None

    updated_domain = asyncio.run(
        client.admin.domains.update_async(domain_id="dom-1", body={"domainName": "Fraud"})
    )
    assert updated_domain is not None
    assert updated_domain.domain_name == "Fraud Updated"

    updated_strategy = asyncio.run(
        client.admin.strategies.update_async(
            strategy_id="strat-1",
            body={"strategyName": "Fraud Flow"},
            if_match="etag-1",
            if_unmodified_since="yesterday",
        )
    )
    assert updated_strategy is not None
    assert updated_strategy.strategy_name == "Fraud Flow Updated"

    assert (
        asyncio.run(client.admin.alert_dispositions.delete_async(disposition_id="disp-1")) is None
    )

    # Each twin dispatched to the native `<op>_async` op with exactly the kwargs
    # the sync twin builds (UNSET-valued optionals such as accept_item dropped).
    assert ("create_type_async", {"body": {"name": "account"}, "validate_only": False}) in calls
    assert ("delete_type_async", {"type_": "account"}) in calls
    assert ("create_queue_async", {"body": {"queueName": "Ops"}}) in calls
    assert ("delete_queue_async", {"queue_id": "queue-1"}) in calls
    assert ("update_domain_async", {"domain_id": "dom-1", "body": {"domainName": "Fraud"}}) in calls
    assert (
        "update_strategy_async",
        {
            "strategy_id": "strat-1",
            "body": {"strategyName": "Fraud Flow"},
            "if_match": "etag-1",
            "if_unmodified_since": "yesterday",
        },
    ) in calls
    assert ("delete_alert_disposition_async", {"disposition_id": "disp-1"}) in calls


def test_strategies_list_all_pages_until_collection_is_exhausted() -> None:
    client = _client()
    alerts_api = cast(Any, client.api.alerts)
    calls: list[dict[str, Any]] = []
    items = [
        {"strategyId": "strat-1", "strategyName": "Fraud Flow"},
        {"strategyId": "strat-2", "strategyName": "Review Flow"},
        {"strategyId": "strat-3", "strategyName": "Audit Flow"},
    ]

    def _paged_strategies(**kwargs: Any) -> Any:
        calls.append(dict(kwargs))
        start = kwargs.get("start", 0) or 0
        limit = kwargs.get("limit", 100) or 100
        return items[start : start + limit]

    alerts_api.get_all_strategies = _paged_strategies

    strategies = client.admin.strategies.list_all(limit=2)

    assert [strategy.id for strategy in strategies] == ["strat-1", "strat-2", "strat-3"]
    assert [call["start"] for call in calls] == [0, 2]
    assert [call["limit"] for call in calls] == [2, 2]


def test_strategies_list_all_raises_at_the_page_cap() -> None:
    # A page cap bounds this loop, and reaching the cap raises. A server that
    # always returns a full page must not spin forever, and the caller must not
    # be handed an arbitrary prefix as if it were the whole strategy list.
    client = _client()
    alerts_api = cast(Any, client.api.alerts)
    calls = {"n": 0}

    def _full_page(**kwargs: Any) -> Any:
        base = calls["n"]
        calls["n"] += 1
        # One distinct id per full page, so only the page cap (not the
        # repeated-page detector, and not a short page) can end the walk.
        return [{"strategyId": f"strat-{base}", "strategyName": "Flow"}]

    alerts_api.get_all_strategies = _full_page

    with pytest.raises(IncompleteListingError) as excinfo:
        client.admin.strategies.list_all(limit=1)

    assert excinfo.value.reason == "page_cap"
    assert "Strategy" in (excinfo.value.label or "")
    # The bound is the shared paginator's now, not this module's old
    # local 100.
    assert calls["n"] == _DEFAULT_PAGE_CAP
    assert excinfo.value.next_start == _DEFAULT_PAGE_CAP


def test_strategies_list_all_raises_when_the_server_re_serves_a_page() -> None:
    # A server that ignores `start` and re-serves the identical full page
    # used to end the listing with a WARNING and a list holding page one twice.
    # That is not a strategy list, and a log line is not something a caller can
    # branch on.
    client = _client()
    alerts_api = cast(Any, client.api.alerts)
    calls = {"n": 0}

    def _repeat_page(**kwargs: Any) -> Any:
        calls["n"] += 1
        return [{"strategyId": f"strat-{i}", "strategyName": "Flow"} for i in range(100)]

    alerts_api.get_all_strategies = _repeat_page

    with pytest.raises(IncompleteListingError) as excinfo:
        client.admin.strategies.list_all()

    assert excinfo.value.reason == "repeated_page"
    assert calls["n"] == 2  # first page, then one repeat detected
    assert excinfo.value.next_start == 100

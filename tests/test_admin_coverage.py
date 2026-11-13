# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any, cast

import httpx2
import pytest

from sasvi import SVIClient
from sasvi._generated.alerts.models.disposition_request import DispositionRequest
from sasvi._generated.datahub.models.entity_type import EntityType
from sasvi._generated.datahub.models.entity_type_field import EntityTypeField
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi.admin._implementation import (
    AlertDispositionDocumentFieldRequirement,
    AlertDispositionOption,
    AlertDispositionRequirements,
    ConfigDomain,
    DomainRecord,
    EntityTypeFieldRecord,
    QueueRecord,
    RelationshipTypeFieldRecord,
    RelationshipTypeRecord,
    StrategyRecord,
)
from sasvi.admin._records import DataStoreRecord, TransactionTypeRecord
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError
from tests.detailed_fakes import mirror_detailed


def _client() -> SVIClient:
    return SVIClient(
        base_url="https://viya.example.test",
        auth=StaticTokenProvider("token"),
        sync_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
        async_httpx_args={"transport": httpx2.MockTransport(lambda request: httpx2.Response(500))},
    )


def _record(calls: list[tuple[str, dict[str, Any]]], name: str, result: Any):
    def _handler(**kwargs: Any) -> Any:
        calls.append((name, dict(kwargs)))
        return result

    return _handler


def _async_record(calls: list[tuple[str, dict[str, Any]]], name: str, result: Any):
    async def _handler(**kwargs: Any) -> Any:
        calls.append((name, dict(kwargs)))
        return result

    return _handler


# --------------------------------------------------------------------------- #
# DataStoresService: the whole service (sync + async twins) is otherwise dark. #
# --------------------------------------------------------------------------- #
def test_data_stores_service_full_sync_and_async_surface() -> None:
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    calls: list[tuple[str, dict[str, Any]]] = []

    store = {"dataStoreId": "ds-1", "dataStoreName": "Fraud Store"}

    datahub_api.get_all_data_stores = _record(calls, "get_all_data_stores", [store])
    datahub_api.get_all_data_stores_async = _async_record(
        calls, "get_all_data_stores_async", [store]
    )
    datahub_api.get_data_store = _record(calls, "get_data_store", store)
    datahub_api.get_data_store_async = _async_record(calls, "get_data_store_async", store)
    datahub_api.get_data_store_by_name = _record(calls, "get_data_store_by_name", store)
    datahub_api.create_data_store = _record(calls, "create_data_store", store)
    datahub_api.create_data_store_async = _async_record(calls, "create_data_store_async", store)
    datahub_api.update_data_store = _record(calls, "update_data_store", store)
    datahub_api.update_data_store_async = _async_record(calls, "update_data_store_async", store)
    datahub_api.delete_data_store = _record(calls, "delete_data_store", {"deleted": True})
    datahub_api.delete_data_store_async = _async_record(
        calls, "delete_data_store_async", {"deleted": True}
    )
    datahub_api.create_connection_test = _record(calls, "create_connection_test", {"ok": True})
    datahub_api.create_connection_test_async = _async_record(
        calls, "create_connection_test_async", {"ok": True}
    )
    datahub_api.repair_data_store = _record(calls, "repair_data_store", {"repaired": True})
    datahub_api.repair_data_store_async = _async_record(
        calls, "repair_data_store_async", {"repaired": True}
    )
    datahub_api.get_default_data_store = _record(calls, "get_default_data_store", store)
    datahub_api.get_supported_database_types = _record(
        calls, "get_supported_database_types", ["postgres"]
    )
    datahub_api.get_data_store_credentials = _record(
        calls, "get_data_store_credentials", {"user": "svc"}
    )
    datahub_api.get_table_names = _record(calls, "get_table_names", ["t1", "t2"])
    datahub_api.get_table_details_default_schema = _record(
        calls, "get_table_details_default_schema", {"columns": []}
    )
    # `get` and `update` read `get_data_store_detailed` for the ETag.
    mirror_detailed(datahub_api)

    stores = client.admin.data_stores
    assert stores.list(include_internal=True)[0].name == "Fraud Store"
    assert stores.get(data_store_id="ds-1").name == "Fraud Store"
    assert stores.get_by_name(name="Fraud Store").id == "ds-1"
    assert stores.create(body={"dataStoreName": "New"}).name == "Fraud Store"
    assert stores.update(data_store_id="ds-1", body={"x": 1}) is not None
    assert stores.update(data_store_id="ds-1", body={"x": 1}, if_match="etag-9") is not None
    assert stores.delete(data_store_id="ds-1") is None
    assert stores.test_connection(body={"host": "h"}) == {"ok": True}
    assert stores.repair(data_store_name="Fraud Store", body={}) == {"repaired": True}
    assert stores.default().name == "Fraud Store"
    assert stores.supported_database_types(include_all=True) == ["postgres"]
    assert stores.credentials(data_store_id="ds-1") == {"user": "svc"}
    assert stores.table_names(data_store_id="ds-1") == ["t1", "t2"]
    assert stores.table_details(data_store_id="ds-1", table_name="accounts") == {"columns": []}

    # Async twins dispatch to the native <op>_async operation.
    assert asyncio.run(stores.list_async(include_internal=True))[0].name == "Fraud Store"
    assert asyncio.run(stores.get_async(data_store_id="ds-1")).id == "ds-1"
    assert asyncio.run(stores.create_async(body={"n": 1})) is not None
    assert asyncio.run(stores.update_async(data_store_id="ds-1", body={}, if_match="e")) is not None
    assert asyncio.run(stores.delete_async(data_store_id="ds-1")) is None
    assert asyncio.run(stores.test_connection_async(body={})) == {"ok": True}
    assert asyncio.run(stores.repair_async(data_store_name="Fraud Store", body={})) == {
        "repaired": True
    }

    dispatched = {name for name, _ in calls}
    assert "get_all_data_stores_async" in dispatched
    assert "update_data_store_async" in dispatched
    assert "delete_data_store_async" in dispatched

    # if_match is UNSET-dropped when omitted, forwarded verbatim when supplied.
    update_calls = [kwargs for name, kwargs in calls if name == "update_data_store"]
    assert "if_match" not in update_calls[0]
    assert update_calls[1]["if_match"] == "etag-9"


def test_data_store_get_returns_none_on_sas_error() -> None:
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    datahub_api.get_data_store = lambda **kwargs: SasError(
        message="Not found", http_status_code=404
    )
    mirror_detailed(datahub_api)
    assert client.admin.data_stores.get(data_store_id="missing") is None


# --------------------------------------------------------------------------- #
# Async write twins across the alert-config services (native <op>_async).      #
# --------------------------------------------------------------------------- #
def test_async_write_twins_dispatch_across_remaining_services() -> None:
    client = _client()
    datahub_api = cast(Any, client.api.datahub)
    sand_api = cast(Any, client.api.sand)
    alerts_api = cast(Any, client.api.alerts)
    calls: list[tuple[str, dict[str, Any]]] = []

    datahub_api.reconstruct_transaction_async = _async_record(
        calls, "reconstruct_transaction_async", {"transactionTypeId": "txn-2"}
    )
    sand_api.update_type_async = _async_record(
        calls, "update_type_async", {"name": "account", "label": "Account"}
    )
    alerts_api.get_queues_async = _async_record(
        calls, "get_queues_async", [{"queueId": "q-1", "queueName": "Ops"}]
    )
    alerts_api.update_queue_async = _async_record(
        calls, "update_queue_async", {"queueId": "q-1", "queueName": "Ops2"}
    )
    alerts_api.get_domains_async = _async_record(
        calls, "get_domains_async", [{"domainId": "d-1", "domainName": "Fraud"}]
    )
    alerts_api.create_domains_async = _async_record(
        calls, "create_domains_async", {"domainId": "d-1", "domainName": "Fraud"}
    )
    alerts_api.delete_domain_async = _async_record(calls, "delete_domain_async", {"deleted": True})
    alerts_api.get_all_strategies_async = _async_record(
        calls, "get_all_strategies_async", [{"strategyId": "s-1", "strategyName": "Flow"}]
    )
    alerts_api.create_strategy_async = _async_record(
        calls, "create_strategy_async", {"strategyId": "s-1", "strategyName": "Flow"}
    )
    alerts_api.delete_strategy_async = _async_record(
        calls, "delete_strategy_async", {"deleted": True}
    )
    alerts_api.create_scenario_tags_async = _async_record(
        calls, "create_scenario_tags_async", {"scenarioTagId": "t-1", "scenarioTagName": "VIP"}
    )
    alerts_api.update_scenario_tags_async = _async_record(
        calls, "update_scenario_tags_async", {"scenarioTagId": "t-1", "scenarioTagName": "VIP2"}
    )
    alerts_api.delete_scenario_tag_async = _async_record(
        calls, "delete_scenario_tag_async", {"deleted": True}
    )
    alerts_api.create_triage_definitions_async = _async_record(
        calls, "create_triage_definitions_async", {"triageDefinitionId": "td-1"}
    )
    alerts_api.update_triage_definitions_async = _async_record(
        calls, "update_triage_definitions_async", {"triageDefinitionId": "td-1"}
    )
    alerts_api.create_routing_rules_async = _async_record(
        calls, "create_routing_rules_async", {"routingRuleId": "rr-1"}
    )
    alerts_api.update_routing_rules_async = _async_record(
        calls, "update_routing_rules_async", {"routingRuleId": "rr-1"}
    )
    alerts_api.create_enrichment_field_async = _async_record(
        calls, "create_enrichment_field_async", {"enrichmentFieldId": "ef-1"}
    )
    alerts_api.update_enrichment_fields_async = _async_record(
        calls, "update_enrichment_fields_async", {"enrichmentFieldId": "ef-1"}
    )
    alerts_api.create_disposition_async = _async_record(
        calls, "create_disposition_async", {"alertDispositionId": "disp-1"}
    )
    alerts_api.update_alert_dispositions_async = _async_record(
        calls, "update_alert_dispositions_async", {"alertDispositionId": "disp-1"}
    )

    mirror_detailed(
        alerts_api,
        absent=(
            "get_queue",
            "get_domain",
            "get_scenario_tag",
            "get_triage_definition",
            "get_routing_rule",
            "get_enrichment_field",
            "get_alert_disposition",
            "get_logic_expression",
        ),
    )
    admin = client.admin
    assert (
        asyncio.run(admin.transaction_types.reconstruct_async(transaction_type_id="txn-2"))
        is not None
    )
    assert (
        asyncio.run(
            admin.search_types.update_async(name="account", body={"name": "account"}, if_match="e")
        ).name
        == "account"
    )
    assert asyncio.run(admin.queues.list_async(limit=5))[0].queue_name == "Ops"
    assert asyncio.run(admin.queues.update_async(queue_id="q-1", body={})) is not None
    assert asyncio.run(admin.domains.list_async(limit=5))[0].domain_name == "Fraud"
    assert asyncio.run(admin.domains.create_async(body={})) is not None
    assert asyncio.run(admin.domains.delete_async(domain_id="d-1")) is None
    assert asyncio.run(admin.strategies.list_async(limit=5))[0].strategy_name == "Flow"
    assert asyncio.run(admin.strategies.create_async(body={})) is not None
    assert asyncio.run(admin.strategies.delete_async(strategy_id="s-1")) is None
    assert asyncio.run(admin.scenario_tags.create_async(body={})) is not None
    assert asyncio.run(admin.scenario_tags.update_async(scenario_tag_id="t-1", body={})) is not None
    assert asyncio.run(admin.scenario_tags.delete_async(scenario_tag_id="t-1")) is None
    assert asyncio.run(admin.triage_definitions.create_async(body={})) is not None
    assert (
        asyncio.run(admin.triage_definitions.update_async(triage_definition_id="td-1", body={}))
        is not None
    )
    assert asyncio.run(admin.routing_rules.create_async(body={})) is not None
    assert (
        asyncio.run(admin.routing_rules.update_async(routing_rule_id="rr-1", body={})) is not None
    )
    assert asyncio.run(admin.enrichment_fields.create_async(body={})) is not None
    assert (
        asyncio.run(admin.enrichment_fields.update_async(enrichment_field_id="ef-1", body={}))
        is not None
    )
    assert asyncio.run(admin.alert_dispositions.create_async(body={})) is not None
    assert (
        asyncio.run(admin.alert_dispositions.update_async(disposition_id="disp-1", body={}))
        is not None
    )

    dispatched = {name for name, _ in calls}
    assert {
        "reconstruct_transaction_async",
        "update_type_async",
        "get_queues_async",
        "update_queue_async",
        "get_domains_async",
        "create_domains_async",
        "delete_domain_async",
        "get_all_strategies_async",
        "create_strategy_async",
        "delete_strategy_async",
        "create_scenario_tags_async",
        "update_scenario_tags_async",
        "delete_scenario_tag_async",
        "create_triage_definitions_async",
        "update_triage_definitions_async",
        "create_routing_rules_async",
        "update_routing_rules_async",
        "create_enrichment_field_async",
        "update_enrichment_fields_async",
        "create_disposition_async",
        "update_alert_dispositions_async",
    } <= dispatched
    # search_types.update_async forwards the optimistic-lock kwarg verbatim.
    update_type_kwargs = next(kwargs for name, kwargs in calls if name == "update_type_async")
    assert update_type_kwargs["if_match"] == "e"
    assert update_type_kwargs["type_"] == "account"


# --------------------------------------------------------------------------- #
# Wrapper-record reprs: cheap coverage, and must never leak raw secret values. #
# --------------------------------------------------------------------------- #
def test_wrapper_record_reprs_are_nonempty_and_redaction_safe() -> None:
    secret = "s3cr3t-token-value"
    poison = {"password": secret, "secretKey": secret}

    queue = QueueRecord({
        "queueId": "q-1",
        "queueName": "Ops",
        "domainId": "d-1",
        "queueStatus": "ACTIVE",
        **poison,
    })
    domain = DomainRecord({
        "domainId": "d-1",
        "domainName": "Fraud",
        "scoreAggregationPolicy": "MAX",
        **poison,
    })
    strategy = StrategyRecord({
        "strategyId": "s-1",
        "strategyName": "Flow",
        "domainId": "d-1",
        "strategyStatus": "ACTIVE",
        **poison,
    })
    disposition = AlertDispositionOption({
        "alertDispositionId": "disp-1",
        "alertDispositionName": "Close",
        "alertDispositionResolutionCode": "NON_PRODUCTIVE",
        "scenarioProductivityCode": "NP",
        **poison,
    })
    data_store = DataStoreRecord({"dataStoreId": "ds-1", "dataStoreName": "Store", **poison})
    txn = TransactionTypeRecord({
        "transactionTypeId": "txn-1",
        "transactionTypeName": "Wire",
        **poison,
    })
    field = EntityTypeFieldRecord({
        "name": "amount",
        "label": "Amount",
        "dataType": "NUMBER",
        "required": True,
        "readOnly": True,
        **poison,
    })
    rel_field = RelationshipTypeFieldRecord({
        "name": "since",
        "label": "Since",
        "dataType": "DATE",
        **poison,
    })
    doc_field = AlertDispositionDocumentFieldRequirement(
        name="country",
        data_type="STRING",
        required=True,
        constraining_list_name="countries",
    )
    requirements = AlertDispositionRequirements(
        DispositionRequest.from_dict({
            "dispositionId": "disp-1",
            "documentTypeName": "sar",
            "promptForReasonFlag": True,
            "promptForDocument": True,
            "promptForScenarioFired": True,
        })
    )

    records = [
        (queue, "Queue("),
        (domain, "Domain("),
        (strategy, "Strategy("),
        (disposition, "AlertDisposition("),
        (data_store, "DataStore("),
        (txn, "TransactionType("),
        (field, "EntityTypeField("),
        (rel_field, "RelationshipTypeField("),
        (doc_field, "AlertDispositionDocumentFieldRequirement("),
        (requirements, "AlertDispositionRequirements("),
    ]
    for record, prefix in records:
        rendered = repr(record)
        assert rendered.startswith(prefix)
        assert rendered.endswith(")")
        assert secret not in rendered, f"{prefix} leaked a raw secret in its repr"

    # A handful of curated getters exercised through to_dict/properties.
    assert disposition.resolution_code == "NON_PRODUCTIVE"
    assert disposition.scenario_productivity_code == "NP"
    assert disposition.to_dict()["id"] == "disp-1"
    assert domain.domain_description is None
    assert strategy.strategy_status == "ACTIVE"
    assert requirements.prompt_for_scenario_fired is True
    assert requirements.creates_document is True


def test_relationship_type_record_surface_and_endpoint_helpers() -> None:
    record = RelationshipTypeRecord({
        "id": 7,
        "name": "participant",
        "qualifiedName": "investigation.participant",
        "label": "Participants",
        "reverseName": "investigations",
        "reverseLabel": "Investigations",
        "type": "DIRECT_CHILD",
        "cardinality": "ONE_TO_MANY",
        "fromObjectName": "investigation",
        "fromObjectLabel": "Investigation",
        "toObjectName": "participant",
        "toObjectLabel": "Participant",
        "managed": True,
        "joinKeyFieldName": "investigation_id",
        "fields": [
            {"name": "role", "label": "Role", "dataType": "STRING", "columnName": "role_col"}
        ],
    })

    rendered = repr(record)
    assert rendered.startswith("RelationshipType(")
    assert "direction='investigation -> participant'" in rendered
    assert "managed=True" in rendered
    assert record.qualified_name == "investigation.participant"
    assert record.reverse_name == "investigations"
    assert record.reverse_label == "Investigations"
    assert record.cardinality == "ONE_TO_MANY"
    assert record.other_entity_type_name("investigation") == "participant"
    assert record.other_entity_type_name("participant") == "investigation"
    assert record.other_entity_type_name("stranger") is None
    assert record.other_entity_type_label("investigation") == "Participant"
    assert record.other_entity_type_label("participant") == "Investigation"
    assert record.other_entity_type_label("stranger") is None
    assert record.matches_endpoints("investigation", "participant") is True
    assert record.matches_endpoints("participant", "investigation") is False
    assert record.supports_endpoints("participant", "investigation") is True
    assert record.join_key_field_name == "investigation_id"

    fields = record.fields
    assert [f.name for f in fields] == ["role"]
    field = fields[0]
    assert field.column_name == "role_col"
    assert field.data_type == "STRING"
    assert repr(field).startswith("RelationshipTypeField(")
    assert field.to_dict()["name"] == "role"
    assert record.to_dict()["qualified_name"] == "investigation.participant"


def test_relationship_type_record_dynamic_endpoint_summary() -> None:
    record = RelationshipTypeRecord({
        "name": "linked",
        "fromObjectName": "account",
        "toObjectTypeFieldName": "target_type",
    })
    # to_object_name is None but a dynamic field name drives the summary + match.
    assert "dynamic(target_type)" in repr(record)
    assert record.matches_endpoints("account", "anything") is True
    assert record.fields == []


def test_entity_type_record_scalar_properties() -> None:
    record_raw = EntityType.from_dict({
        "id": "stored-1",
        "name": "investigation",
        "label": "Investigation",
        "description": "Top-level case",
        "type": "MANAGED",
        "dataStoreName": "primary",
        "tableName": "investigation",
        "version": 3,
        "historyEnabled": True,
        "indexedForSearch": True,
        "fields": [{"name": "title", "label": "Title"}],
    })
    from sasvi.admin._implementation import EntityTypeRecord

    record = EntityTypeRecord(record_raw)
    assert repr(record).startswith("EntityType(")
    assert record.name == "investigation"
    assert record.label == "Investigation"
    assert record.description == "Top-level case"
    assert record.data_store_name == "primary"
    assert record.table_name == "investigation"
    assert record.version == 3
    assert record.history_enabled is True
    assert record.indexed_for_search is True
    assert record.field("title") is not None
    assert record.field("missing") is None
    assert record.to_dict()["name"] == "investigation"


# --------------------------------------------------------------------------- #
# EntityTypeFieldRecord.resolve_reference_options: every branch.               #
# --------------------------------------------------------------------------- #
class _Code(str):
    """A reason code that reads like a reference-list item: a string with ``archived``."""

    archived = False


class _ArchivedCode(_Code):
    archived = True


class _FakeReferenceList:
    def __init__(self, items: list[str]) -> None:
        codes = [item if isinstance(item, _Code) else _Code(item) for item in items]
        self.items = SimpleNamespace(list=lambda: list(codes))


class _FakeReferenceLists:
    def __init__(self, result: Any) -> None:
        self._result = result
        self.requested: list[str] = []

    def get(self, *, name: str) -> Any:
        self.requested.append(name)
        return self._result


def test_resolve_reference_options_returns_empty_without_constraining_list() -> None:
    field = EntityTypeFieldRecord({"name": "note"})
    assert field.resolve_reference_options() == []


def test_resolve_reference_options_requires_bound_service() -> None:
    field = EntityTypeFieldRecord({"name": "city", "constrainingListName": "countries"})
    with pytest.raises(AdminOperationError, match="bound ReferenceListsService"):
        field.resolve_reference_options()


def test_resolve_reference_options_missing_list_returns_empty() -> None:
    service = _FakeReferenceLists(None)
    field = EntityTypeFieldRecord(
        {"name": "city", "constrainingListName": "countries"},
        reference_lists_service=cast(Any, service),
    )
    assert field.resolve_reference_options() == []
    assert service.requested == ["countries"]


def test_resolve_reference_options_returns_items_when_no_parent_code() -> None:
    service = _FakeReferenceLists(_FakeReferenceList(["US", "CA"]))
    field = EntityTypeFieldRecord(
        {"name": "city", "constrainingListName": "countries"},
        reference_lists_service=cast(Any, service),
    )
    assert field.resolve_reference_options() == ["US", "CA"]


def test_resolve_reference_options_short_circuits_on_explicit_parent_code() -> None:
    service = _FakeReferenceLists(_FakeReferenceList(["US", "CA"]))
    field = EntityTypeFieldRecord(
        {"name": "city", "constrainingListName": "countries"},
        reference_lists_service=cast(Any, service),
    )
    # A resolved parent code means cascading children are not first-class: [].
    assert field.resolve_reference_options(parent_code="EU") == []


def test_resolve_reference_options_infers_parent_from_cascading_field_values() -> None:
    service = _FakeReferenceLists(_FakeReferenceList(["US"]))
    field = EntityTypeFieldRecord(
        EntityTypeField.from_dict({
            "name": "city",
            "constrainingListName": "cities",
            "cascadingReferenceDataFilterByField": "region",
        }),
        reference_lists_service=cast(Any, service),
    )
    # region resolves a parent code -> cascading children -> [].
    assert field.resolve_reference_options(field_values={"region": "west"}) == []
    # A mapping-with-code value form is also honored.
    assert field.resolve_reference_options(field_values={"region": {"code": "west"}}) == []


# --------------------------------------------------------------------------- #
# Alert-bound disposition requirements (request/requirements/document fields).  #
# --------------------------------------------------------------------------- #
def test_alert_disposition_requirements_require_alert_context() -> None:
    option = AlertDispositionOption({"alertDispositionId": "disp-1"})
    with pytest.raises(AdminOperationError, match="only available for options"):
        option.requirements()


def test_alert_disposition_option_request_and_document_field_requirements() -> None:
    client = _client()
    alerts_api = cast(Any, client.api.alerts)
    calls: list[tuple[str, dict[str, Any]]] = []

    disposition_request = DispositionRequest.from_dict({
        "dispositionId": "disp-1",
        "promptForDocument": True,
        "documentTypeName": "sar",
        "dispositionReasonReferenceTableName": "reasons",
        "documentValidation": {
            "country_code": {
                "fieldDataType": "STRING",
                "required": True,
                "constrainingListName": "countries",
            }
        },
        "documentFields": {"country_code": "US"},
    })

    alerts_api.get_dispositions_for_alert = _record(
        calls,
        "get_dispositions_for_alert",
        [{"alertDispositionId": "disp-1", "alertDispositionName": "File SAR"}],
    )
    alerts_api.get_alert_disposition_request = _record(
        calls, "get_alert_disposition_request", disposition_request
    )

    reference_service = _FakeReferenceLists(_FakeReferenceList(["reason-a", "reason-b"]))
    client.admin.alert_dispositions._reference_lists_service = cast(Any, reference_service)

    options = client.admin.alert_dispositions.for_alert(alert_id="alert-1")
    assert options[0].name == "File SAR"

    option = options[0]
    request = option.request()
    assert request is disposition_request
    # Second call is served from cache (no extra generated call).
    assert option.request() is request
    assert len([c for c in calls if c[0] == "get_alert_disposition_request"]) == 1

    requirements = option.requirements()
    assert requirements.document_type_name == "sar"
    field_reqs = requirements.document_field_requirements()
    assert [req.name for req in field_reqs] == ["country_code"]
    assert field_reqs[0].required is True
    assert field_reqs[0].constraining_list_name == "countries"
    assert field_reqs[0].default_value == "US"

    assert requirements.document_field_requirement("country_code") is not None
    assert requirements.document_field_requirement("missing") is None

    # reason_options resolves through the bound reference-list service.
    assert option.reason_options() == ["reason-a", "reason-b"]
    # A document field's reference options resolve via its constraining list.
    assert option.reference_options("country_code") == ["reason-a", "reason-b"]
    # An archived code is not an option: the Alerts service refuses it.
    reference_service._result = _FakeReferenceList([_ArchivedCode("retired"), "reason-a"])
    assert option.reason_options() == ["reason-a"]


def test_alert_disposition_document_field_reference_options_without_constraining_list() -> None:
    requirement = AlertDispositionDocumentFieldRequirement(name="note", data_type="STRING")
    assert requirement.reference_options() == []


# --------------------------------------------------------------------------- #
# ConfigService bundle export helpers: get_config fallback + failure branches. #
# --------------------------------------------------------------------------- #
def _config_domain(*, alerts_api: Any, sand_api: Any | None = None) -> ConfigDomain:
    return ConfigDomain(
        datahub_api=SimpleNamespace(),
        sand_api=sand_api if sand_api is not None else SimpleNamespace(),
        alerts_api=alerts_api,
        workflows_api=SimpleNamespace(),
    )


def test_export_alerts_configuration_uses_get_config_fallback() -> None:
    alerts_api = SimpleNamespace(
        get_config=lambda: SimpleNamespace(payload=b"alerts-zip-bytes"),
    )
    domain = _config_domain(alerts_api=alerts_api)
    package = domain.config._export_alerts()
    assert package.raw_bytes() == b"alerts-zip-bytes"


def test_export_alerts_configuration_fallback_without_payload_raises() -> None:
    alerts_api = SimpleNamespace(get_config=lambda: SimpleNamespace(payload=None))
    domain = _config_domain(alerts_api=alerts_api)
    with pytest.raises(AdminOperationError, match="no ZIP payload"):
        domain.config._export_alerts()


def test_export_alerts_configuration_detailed_failure_raises() -> None:
    alerts_api = SimpleNamespace(
        get_config_detailed=lambda: SimpleNamespace(status_code=500, parsed=None, content=b""),
    )
    domain = _config_domain(alerts_api=alerts_api)
    with pytest.raises(AdminOperationError, match="export failed"):
        domain.config._export_alerts()


def test_export_sand_configuration_without_payload_raises() -> None:
    sand_api = SimpleNamespace(export_configuration=lambda: None)
    domain = _config_domain(alerts_api=SimpleNamespace(), sand_api=sand_api)
    with pytest.raises(AdminOperationError, match="no payload"):
        domain.config._export_sand()


def test_config_domain_managers_and_repr() -> None:
    domain = _config_domain(alerts_api=SimpleNamespace())
    managers = domain.managers()
    assert "data_stores" in managers
    assert "alert_dispositions" in managers
    assert repr(domain) == f"ConfigDomain(managers={len(managers)})"

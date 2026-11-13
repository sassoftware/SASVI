# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from itertools import count
from typing import Any

import pytest

from sasvi._generated.datahub.models.reference_list_item import ReferenceListItem
from sasvi.alerts import ScenarioFiredEventInput
from sasvi.insights import InsightCell, InsightUpdate
from tests.live.alert_hygiene import resolve_alert
from tests.live.support import create_field_values, create_update_values, object_ref, unique_token
from tests.perf.support import run_benchmark

pytestmark = [pytest.mark.live, pytest.mark.perf, pytest.mark.perf_live]
# Each benchmark carries the tier its writes need (reference lists are
# configuration, the rest data), so --run-live-perf under a read tier skips them.

#: Persistent reference list reused (or created once) by the metadata benchmark.
#: The benchmark owns this list: it creates it on first use and nothing else
#: reads it, so rewriting its label and description is safe on a shared tenant.
#: (A launch audit asked whether this could clobber tenant data; it cannot.)
PERF_REFERENCE_LIST_NAME = "sdk_live_suite_reference_list_perf"


def _delete_document(client: Any, *, document: Any | None) -> None:
    if document is None:
        return
    current = client.documents.get(
        entity_type_name=document.document_type,
        document_id=document.document_id,
    )
    if current is not None:
        current.delete()


@pytest.mark.live_data
def test_live_document_create_investigation(
    benchmark, perf_live_client, perf_investigation_fields
) -> None:
    def setup() -> tuple[tuple[()], dict[str, Any]]:
        holder: dict[str, Any] = {}
        seed = unique_token("perf-doc-create")
        field_values = create_field_values(
            perf_investigation_fields,
            seed=seed,
            client=perf_live_client,
        )
        return (), {"holder": holder, "field_values": field_values}

    def target(*, holder: dict[str, Any], field_values: dict[str, Any]) -> Any:
        document = perf_live_client.documents.create(
            entity_type_name="investigation",
            field_values=field_values,
        )
        holder["document"] = document
        return document

    def teardown(*, holder: dict[str, Any], field_values: dict[str, Any]) -> None:
        _delete_document(perf_live_client, document=holder.get("document"))

    run_benchmark(
        benchmark,
        perf_id="live.documents.create.investigation",
        suite="live",
        func=target,
        rounds=3,
        iterations=1,
        warmup_rounds=0,
        setup=setup,
        teardown=teardown,
    )


@pytest.mark.live_data
def test_live_document_update_fields_investigation(
    benchmark,
    perf_live_client,
    perf_investigation_fields,
) -> None:
    def setup() -> tuple[tuple[()], dict[str, Any]]:
        holder: dict[str, Any] = {}
        create_seed = unique_token("perf-doc-update-create")
        update_seed = unique_token("perf-doc-update")
        document = perf_live_client.documents.create(
            entity_type_name="investigation",
            field_values=create_field_values(
                perf_investigation_fields,
                seed=create_seed,
                client=perf_live_client,
            ),
        )
        holder["document"] = document
        return (), {
            "holder": holder,
            "changes": create_update_values(
                perf_investigation_fields,
                seed=update_seed,
                client=perf_live_client,
            ),
        }

    def target(*, holder: dict[str, Any], changes: dict[str, Any]) -> Any:
        document = holder["document"]
        return document.update_fields(**changes)

    def teardown(*, holder: dict[str, Any], changes: dict[str, Any]) -> None:
        _delete_document(perf_live_client, document=holder.get("document"))

    run_benchmark(
        benchmark,
        perf_id="live.documents.update_fields.investigation",
        suite="live",
        func=target,
        rounds=3,
        iterations=1,
        warmup_rounds=0,
        setup=setup,
        teardown=teardown,
    )


@pytest.mark.live_data
def test_live_alert_create_investigation(
    benchmark,
    perf_live_client,
    perf_investigation_fields,
    perf_alert_create_context,
) -> None:
    domain_id = perf_alert_create_context.domain_id
    scenario_id = perf_alert_create_context.scenario_ref
    active_queue_id = perf_alert_create_context.active_queue_id

    def setup() -> tuple[tuple[()], dict[str, Any]]:
        holder: dict[str, Any] = {}
        document = perf_live_client.documents.create(
            entity_type_name="investigation",
            field_values=create_field_values(
                perf_investigation_fields,
                seed=unique_token("perf-alert-doc"),
                client=perf_live_client,
            ),
        )
        holder["document"] = document
        return (), {"holder": holder}

    def target(*, holder: dict[str, Any]) -> Any:
        document = holder["document"]
        created_event = perf_live_client.alerts.create(
            domain_id=domain_id,
            actionable_entity=document,
            scenario_fired_events=[
                ScenarioFiredEventInput.for_entity(
                    scenario_id=scenario_id,
                    entity=(document.document_type, document.document_id),
                    scenario_name=perf_alert_create_context.scenario_name or scenario_id,
                    score=100,
                    recommended_queue_id=active_queue_id,
                    contributing_objects=[object_ref(document)],
                )
            ],
            score=100,
            recommended_queue_id=active_queue_id,
            alert_trigger_text=unique_token("perf-alert"),
            alert_origin_code="DEFAULT",
            generate_ids=True,
        )
        holder["alert_id"] = created_event.alert_id
        return created_event

    def teardown(*, holder: dict[str, Any]) -> None:
        # The shared helper dispositions the alert, deletes it when the
        # tenant allows, and fails loudly when it cannot close it.
        resolve_alert(
            perf_live_client,
            alert_id=holder.get("alert_id"),
            disposition_ids=perf_alert_create_context.disposition_ids,
        )
        _delete_document(perf_live_client, document=holder.get("document"))

    run_benchmark(
        benchmark,
        perf_id="live.alerts.create.investigation",
        suite="live",
        func=target,
        rounds=2,
        iterations=1,
        warmup_rounds=0,
        setup=setup,
        teardown=teardown,
    )


@pytest.mark.live_config
def test_live_reference_list_create(benchmark, perf_live_client) -> None:
    def setup() -> tuple[tuple[()], dict[str, Any]]:
        holder: dict[str, Any] = {}
        name = unique_token("sdk_perf_reference_list").replace("-", "_")
        return (), {"holder": holder, "name": name}

    def target(*, holder: dict[str, Any], name: str) -> Any:
        reference_list = perf_live_client.admin.reference_lists.create(
            name=name,
            label="SDK Perf Reference List",
            description="Transient performance benchmark reference list",
            alphabetical_sort=False,
            items=[
                ReferenceListItem(
                    code="BASE",
                    archived=False,
                    display_index=0,
                    description="Perf base item",
                )
            ],
        )
        holder["reference_list"] = reference_list
        return reference_list

    def teardown(*, holder: dict[str, Any], name: str) -> None:
        reference_list = holder.get("reference_list")
        if reference_list is not None:
            reference_list.update_metadata(archived=True)

    run_benchmark(
        benchmark,
        perf_id="live.reference_lists.create",
        suite="live",
        func=target,
        rounds=2,
        iterations=1,
        warmup_rounds=0,
        setup=setup,
        teardown=teardown,
    )


@pytest.mark.live_config
def test_live_reference_list_update_metadata(benchmark, perf_live_client) -> None:
    name = PERF_REFERENCE_LIST_NAME
    reference_list = perf_live_client.admin.reference_lists.get(name=name)
    if reference_list is None:
        reference_list = perf_live_client.admin.reference_lists.create(
            name=name,
            label="SDK Perf Metadata Reference List",
            description="Persistent performance benchmark reference list",
            alphabetical_sort=False,
            items=[
                ReferenceListItem(
                    code="BASE",
                    archived=False,
                    display_index=0,
                    description="Perf base item",
                )
            ],
        )

    benchmark_counter = count()

    def target() -> Any:
        token = next(benchmark_counter)
        return reference_list.update_metadata(
            label="SDK Perf Metadata Reference List",
            description=f"Perf metadata update {token}",
        )

    run_benchmark(
        benchmark,
        perf_id="live.reference_lists.update_metadata",
        suite="live",
        func=target,
        rounds=3,
        iterations=1,
        warmup_rounds=0,
    )


@pytest.mark.live_data
def test_live_workspace_create_investigation(benchmark, perf_investigation_document) -> None:
    def setup() -> tuple[tuple[()], dict[str, Any]]:
        return (), {"holder": {}}

    def target(*, holder: dict[str, Any]) -> Any:
        workspace = perf_investigation_document.workspaces.create(
            name=f"Workspace {unique_token('perf-workspace')}"
        )
        holder["workspace_id"] = workspace.id
        return workspace

    def teardown(*, holder: dict[str, Any]) -> None:
        workspace_id = holder.get("workspace_id")
        if workspace_id is not None:
            perf_investigation_document.workspaces.delete(workspace_id=workspace_id)

    run_benchmark(
        benchmark,
        perf_id="live.workspaces.create.investigation",
        suite="live",
        func=target,
        rounds=3,
        iterations=1,
        warmup_rounds=0,
        setup=setup,
        teardown=teardown,
    )


@pytest.mark.live_data
def test_live_insight_create_investigation(benchmark, perf_investigation_document) -> None:
    def setup() -> tuple[tuple[()], dict[str, Any]]:
        return (), {"holder": {}}

    def target(*, holder: dict[str, Any]) -> Any:
        insight = perf_investigation_document.insights.create(
            name=f"Insight {unique_token('perf-insight')}",
            cells=[InsightCell.text("<p>Performance benchmark insight</p>")],
        )
        holder["insight_id"] = insight.id
        return insight

    def teardown(*, holder: dict[str, Any]) -> None:
        insight_id = holder.get("insight_id")
        if insight_id is not None:
            perf_investigation_document.insights.delete(insight_id=insight_id)

    run_benchmark(
        benchmark,
        perf_id="live.insights.create.investigation",
        suite="live",
        func=target,
        rounds=3,
        iterations=1,
        warmup_rounds=0,
        setup=setup,
        teardown=teardown,
    )


@pytest.mark.live_data
def test_live_insight_update_investigation(benchmark, perf_investigation_document) -> None:
    def setup() -> tuple[tuple[()], dict[str, Any]]:
        holder: dict[str, Any] = {}
        insight = perf_investigation_document.insights.create(
            name=f"Insight {unique_token('perf-insight-update-create')}",
            cells=[InsightCell.text("<p>Before update</p>")],
        )
        holder["insight_id"] = insight.id
        return (), {"holder": holder}

    def target(*, holder: dict[str, Any]) -> Any:
        return perf_investigation_document.insights.update(
            insight_id=holder["insight_id"],
            insight=InsightUpdate(
                name=f"Insight {unique_token('perf-insight-update')}",
                cells=[InsightCell.text("<p>After update</p>")],
            ),
        )

    def teardown(*, holder: dict[str, Any]) -> None:
        insight_id = holder.get("insight_id")
        if insight_id is not None:
            perf_investigation_document.insights.delete(insight_id=insight_id)

    run_benchmark(
        benchmark,
        perf_id="live.insights.update.investigation",
        suite="live",
        func=target,
        rounds=3,
        iterations=1,
        warmup_rounds=0,
        setup=setup,
        teardown=teardown,
    )


@pytest.mark.live_data
def test_live_attachment_upload_investigation(
    benchmark,
    perf_live_client,
    perf_investigation_fields,
) -> None:
    attachment_counter = count()

    def setup() -> tuple[tuple[()], dict[str, Any]]:
        holder: dict[str, Any] = {}
        document = perf_live_client.documents.create(
            entity_type_name="investigation",
            field_values=create_field_values(
                perf_investigation_fields,
                seed=unique_token("perf-attachment-doc"),
                client=perf_live_client,
            ),
        )
        holder["document"] = document
        return (), {"holder": holder}

    def target(*, holder: dict[str, Any]) -> Any:
        index = next(attachment_counter)
        document = holder["document"]
        attachment = document.attachments.upload(
            file=f"attachment-{index}".encode(),
            name=f"perf-{index}.txt",
            content_type="text/plain",
        )
        return attachment

    def teardown(*, holder: dict[str, Any]) -> None:
        _delete_document(perf_live_client, document=holder.get("document"))

    run_benchmark(
        benchmark,
        perf_id="live.attachments.upload.investigation",
        suite="live",
        func=target,
        rounds=3,
        iterations=1,
        warmup_rounds=0,
        setup=setup,
        teardown=teardown,
    )

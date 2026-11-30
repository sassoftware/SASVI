# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any, cast

import pytest

import sasvi
import sasvi.reference_lists as reference_lists
from sasvi._filters import (
    combine_filter_clauses,
    filter_and,
    filter_ge,
)
from sasvi._filters import (
    filter_eq as shared_filter_eq,
)
from sasvi._generated.datahub.models.reference_list import ReferenceList
from sasvi._generated.datahub.models.reference_list_item import ReferenceListItem
from sasvi._generated.datahub.models.reference_list_summary_collection import (
    ReferenceListSummaryCollection,
)
from sasvi._generated.datahub.models.sas_error import SasError
from sasvi._generated.datahub.types import UNSET
from sasvi._generated.workflows.models.action_rep import ActionRep
from sasvi._generated.workflows.models.error_2 import Error2 as WorkflowError2
from sasvi._generated.workflows.models.workflow_instance_context_rep import (
    WorkflowInstanceContextRep,
)
from sasvi._generated.workflows.models.workflow_instance_context_rep_variables import (
    WorkflowInstanceContextRepVariables,
)
from sasvi._generated.workflows.models.workflow_task_rep import WorkflowTaskRep
from sasvi.errors import ReferenceListValidationError
from sasvi.reference_lists.service import (
    ReferenceListItemInput,
    ReferenceListItemRecord,
    ReferenceListRecord,
    ReferenceListsService,
    _input_item_code,
)
from sasvi.workflows.service import (
    WorkflowDefinition,
    WorkflowDefinitionsService,
    WorkflowDocumentRef,
    WorkflowHistoryEntry,
    WorkflowOperationError,
    WorkflowsService,
    WorkflowTask,
    WorkflowTaskAction,
    WorkflowTaskActionVariable,
    WorkflowTasksService,
    WorkflowVariable,
    _filter_eq,
    _normalize_workflow_contexts,
    _normalize_workflow_document_ref,
    _normalize_workflow_variables,
    _override_action_variables,
    _unwrap_workflow_process,
    _workflow_action_payload,
    _workflow_context_from_mapping,
)
from tests.test_capabilities import FakeReferenceListsAPI, FakeWorkflowsAPI
from tests.test_insights import FakeDatahubAPI, client_document


def test_reference_list_hierarchy_names_are_not_publicly_exported() -> None:
    removed_names = {
        "ReferenceListHierarchyItem",
    }

    for name in removed_names:
        assert not hasattr(sasvi, name)
        assert not hasattr(reference_lists, name)


def test_reference_list_helper_functions_cover_codes() -> None:
    item = ReferenceListItem.from_dict({"code": "HIGH", "archived": False, "displayIndex": 0})
    record = ReferenceListItemRecord(
        ReferenceListItem.from_dict({
            "code": "LOW",
            "label": "Low",
            "archived": False,
            "displayIndex": 1,
        })
    )

    assert _input_item_code(item) == "HIGH"
    assert _input_item_code(record) == "LOW"
    assert _input_item_code({"code": "MAP"}) == "MAP"

    with pytest.raises(Exception, match="include a code"):
        _input_item_code({"label": "No code"})


def test_reference_list_records_cover_list_shapes_metadata_errors_and_cycles() -> None:
    api = FakeReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))
    record = service.get(name="Priority")

    assert record is not None
    assert record.item("missing") is None

    api.snapshot.items = UNSET
    assert record.items.list() == []

    with pytest.raises(AttributeError, match="not editable"):
        record.created_at = "nope"  # type: ignore[attr-defined]

    api.snapshot.items = [
        ReferenceListItem.from_dict({
            "code": "ROOT",
            "label": "Root",
            "archived": False,
            "displayIndex": 0,
        }),
    ]

    assert "ReferenceListRecord(name='Priority'" in repr(record)
    assert "ReferenceListItemRecord(code='ROOT', label='Root')" == repr(record.item("ROOT"))
    record._cache = True
    record.items = record.items
    assert record._cache is True

    with pytest.raises(AttributeError, match="not autosavable on ReferenceListRecord"):
        record.label = "Urgency"
    with pytest.raises(AttributeError, match="not autosavable on ReferenceListRecord"):
        record.description = "Levels"
    with pytest.raises(AttributeError, match="not autosavable on ReferenceListRecord"):
        record.archived = True
    with pytest.raises(AttributeError, match="not autosavable on ReferenceListRecord"):
        record.max_code_length = 12
    with pytest.raises(AttributeError, match="not autosavable on ReferenceListRecord"):
        record.alphabetical_sort = False

    record.update_metadata(
        label="Urgency",
        description="Levels",
        archived=True,
        max_code_length=12,
        alphabetical_sort=False,
    )
    assert api.snapshot.label == "Urgency"
    assert api.snapshot.description == "Levels"
    assert api.snapshot.archived is True
    assert api.snapshot.max_code_length == 12
    assert api.snapshot.alphabetical_sort is False

    api.snapshot.id = UNSET
    with pytest.raises(Exception, match="has no id"):
        record.update_metadata(label="Renamed")

    missing_record = ReferenceListRecord(datahub_api=cast(Any, api), name="Missing", raw=None)
    api.get_reference_list_or_lists = lambda **kwargs: SasError(  # type: ignore[assignment]
        message="missing",
        http_status_code=404,
    )
    with pytest.raises(Exception, match="was not found"):
        missing_record.refresh()

    single_api = cast(
        Any,
        type(
            "SingleListAPI",
            (),
            {
                "get_reference_list_or_lists": staticmethod(
                    lambda **kwargs: ReferenceList(
                        name="Single",
                        archived=False,
                        max_code_length=10,
                        alphabetical_sort=True,
                        id=2,
                    )
                )
            },
        )(),
    )
    assert [item.name for item in ReferenceListsService(datahub_api=single_api).list()] == [
        "Single"
    ]
    none_api = cast(
        Any,
        type(
            "NoneListAPI",
            (),
            {"get_reference_list_or_lists": staticmethod(lambda **kwargs: None)},
        )(),
    )
    assert ReferenceListsService(datahub_api=none_api).list() == []


def test_reference_list_service_paginates_list_results() -> None:
    class PagedReferenceListsAPI:
        def __init__(self) -> None:
            self.calls: list[dict[str, Any]] = []
            self.names = ["A", "B", "C", "D", "E"]

        def get_reference_list_or_lists(self, **kwargs: Any) -> ReferenceListSummaryCollection:
            self.calls.append(kwargs)
            start = cast(int, kwargs.get("start", 0))
            limit = cast(int, kwargs.get("limit", 10))
            return ReferenceListSummaryCollection(
                name="referenceLists",
                count=len(self.names),
                items=[
                    type("Summary", (), {"name": name})()
                    for name in self.names[start : start + limit]
                ],
            )

    api = PagedReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))

    listed = service.list(page_size=2)
    capped = service.list(page_size=2, max_items=3)

    assert [item.name for item in listed] == ["A", "B", "C", "D", "E"]
    assert [item.name for item in capped] == ["A", "B", "C"]
    assert api.calls[0] == {"start": 0, "limit": 2}
    assert api.calls[1] == {"start": 2, "limit": 2}
    assert api.calls[2] == {"start": 4, "limit": 2}
    # API-2: page-size/max-items guards raise the typed reference-list
    # validation error (a ValidationError, not a bare ValueError) so callers
    # can catch the SDK's structured error contract.
    with pytest.raises(ReferenceListValidationError, match="page_size") as page_size_exc:
        service.list(page_size=0)
    assert page_size_exc.value.details == ("page_size=0",)
    with pytest.raises(ReferenceListValidationError, match="max_items") as max_items_exc:
        service.list(max_items=0)
    assert max_items_exc.value.details == ("max_items=0",)
    assert not isinstance(page_size_exc.value, ValueError)


def test_reference_list_create_accepts_simple_inputs_without_user_indexes() -> None:
    api = FakeReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))

    service.create(
        name="RiskLevels",
        label="Risk Levels",
        items=[
            ReferenceListItemInput(code="HIGH", label="High Risk"),
            {"code": "LOW", "label": "Low Risk"},
            {"code": "UNKNOWN", "label": "UNKNOWN"},
            ReferenceListItem(code="LEGACY", label="Legacy", archived=False, display_index=9),
        ],
        alphabetical_sort=False,
    )

    payload = cast(ReferenceList, api.snapshot).to_dict()

    assert payload["referenceListType"] == "LIST"
    assert payload["hierarchyLevel"] == 0
    assert [(item["code"], item["label"], item["displayIndex"]) for item in payload["items"]] == [
        ("HIGH", "High Risk", 0),
        ("LOW", "Low Risk", 1),
        ("UNKNOWN", "UNKNOWN", 2),
        ("LEGACY", "Legacy", 9),
    ]


def test_reference_list_create_from_values_generates_codes_and_localized_labels() -> None:
    for strategy, expected_codes in {
        "label": ["High Risk", "Needs Review"],
        "lower": ["high risk", "needs review"],
        "numeric": ["1", "2"],
        "upper_slug": ["HIGH_RISK", "NEEDS_REVIEW"],
    }.items():
        api = FakeReferenceListsAPI()
        service = ReferenceListsService(datahub_api=cast(Any, api))

        created = service.create_from_values(
            "RiskLevels",
            ["High Risk", "Needs Review"],
            label="Risk Levels",
            description="Analyst risk levels",
            code_strategy=strategy,
            alphabetical_sort=False,
        )

        payload = cast(ReferenceList, api.snapshot).to_dict()

        assert created.name == "RiskLevels"
        # Data Hub reads localeCd, not the locale the definition names.
        assert payload["localizedLabels"] == [{"localeCd": "en-US", "label": "Risk Levels"}]
        assert [item["code"] for item in payload["items"]] == expected_codes
        assert [item["displayIndex"] for item in payload["items"]] == [0, 1]
        assert payload["items"][0]["localizedLabels"] == [
            {"localeCd": "en-US", "label": "High Risk"}
        ]


def test_reference_list_create_from_values_rejects_bad_generated_codes() -> None:
    service = ReferenceListsService(datahub_api=cast(Any, FakeReferenceListsAPI()))

    with pytest.raises(Exception, match="Duplicate reference-list item codes"):
        service.create_from_values(
            "RiskLevels",
            ["High Risk", "High-Risk"],
            code_strategy="upper_slug",
        )

    with pytest.raises(Exception, match="exceeds max_code_length=4"):
        service.create_from_values(
            "RiskLevels",
            ["Too Long"],
            max_code_length=4,
        )

    # API-2: an unknown code strategy raises the typed reference-list
    # validation error carrying the offending strategy in its details.
    with pytest.raises(ReferenceListValidationError, match="code_strategy") as strategy_exc:
        service.create_from_values("RiskLevels", ["High"], code_strategy="unknown")
    assert strategy_exc.value.details == ("code_strategy='unknown'",)


def test_reference_list_create_from_mapping_preserves_order_and_can_skip_localized_labels() -> None:
    api = FakeReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))

    service.create_from_mapping(
        "RiskLevels",
        {"HIGH": "High Risk", "LOW": "Low Risk"},
        label="Risk Levels",
        locale=None,
        alphabetical_sort=False,
    )

    payload = cast(ReferenceList, api.snapshot).to_dict()

    assert "localizedLabels" not in payload
    assert [(item["code"], item["label"], item["displayIndex"]) for item in payload["items"]] == [
        ("HIGH", "High Risk", 0),
        ("LOW", "Low Risk", 1),
    ]


def test_reference_list_lookup_and_validation_helpers() -> None:
    api = FakeReferenceListsAPI()
    service = ReferenceListsService(datahub_api=cast(Any, api))
    reference_list = service.get(name="ALERT_REASON_CODES")

    assert reference_list is not None
    assert reference_list.to_lookup() == {
        "REVIEWED": "Reviewed",
        "ESCALATED": "Escalated",
    }
    assert reference_list.to_lookup(by="label") == {
        "Reviewed": "REVIEWED",
        "Escalated": "ESCALATED",
    }

    valid_result = reference_list.validate_values(["reviewed"], case_sensitive=False)
    invalid_result = reference_list.validate_values(
        ["REVIEWED", "reviewed", "missing"],
        case_sensitive=False,
    )

    assert valid_result.valid is True
    assert valid_result.to_dict() == {
        "valid": True,
        "checked_count": 1,
        "missing": [],
        "duplicates": [],
    }
    assert invalid_result.valid is False
    assert invalid_result.checked_count == 3
    assert [issue.to_dict() for issue in invalid_result.missing] == [{"value": "missing"}]
    assert [issue.to_dict() for issue in invalid_result.duplicates] == [
        {"value": "REVIEWED", "count": 2}
    ]

    label_result = reference_list.validate_values(["reviewed"], by="label", case_sensitive=False)

    assert label_result.valid is True

    # API-2: an unsupported lookup key raises the typed reference-list
    # validation error rather than a bare ValueError.
    with pytest.raises(ReferenceListValidationError, match="by must be one of") as by_exc:
        reference_list.to_lookup(by="id")
    assert by_exc.value.details == ("by='id'",)


def test_workflow_helper_normalization_and_payload_functions_cover_error_branches() -> None:
    document = client_document(FakeDatahubAPI())

    assert _filter_eq("name", "O'Reilly\\Case") == "eq(name,'O\\'Reilly\\\\Case')"
    assert shared_filter_eq("name", "O'Reilly\\Case") == "eq(name,'O\\'Reilly\\\\Case')"
    assert filter_ge("currentScore", 500) == "ge(currentScore,500)"
    assert filter_and("eq(a,'1')", "eq(b,'2')") == "and(eq(a,'1'),eq(b,'2'))"
    assert combine_filter_clauses("and", []) is None
    assert _override_action_variables("bad", overrides={"x": 1}) == []
    assert (
        _override_action_variables(
            [{"name": "owner", "type": "USER_GROUP"}],
            overrides={"owner": "sas"},
        )[0]["value"]
        == "sas"
    )
    # Always an ActionRep. A dict body reaches the generated operation
    # and is dropped, because it serializes the body only for an ActionRep.
    kept = _workflow_action_payload({"id": "keep"}, entity_field_values=None)
    assert isinstance(kept, ActionRep)
    assert kept.to_dict() == {"id": "keep"}

    with pytest.raises(WorkflowOperationError, match="must be a WorkflowTaskAction"):
        _workflow_action_payload(object())

    payload_rep = _workflow_action_payload(
        {
            "id": "complete",
            "entityFieldVariables": [{"name": "status", "value": "OPEN"}],
            "processVariables": [{"name": "owner", "type": "USER_GROUP"}],
        },
        entity_field_values={"status": "CLOSED"},
        process_variable_values={"owner": "sas"},
    )
    assert isinstance(payload_rep, ActionRep)
    payload = payload_rep.to_dict()
    assert cast(list[dict[str, Any]], payload["entityFieldVariables"])[0]["value"] == "CLOSED"
    assert cast(list[dict[str, Any]], payload["processVariables"])[0]["value"] == "sas"

    contexts = _normalize_workflow_contexts({
        "entity_type_name": "person",
        "document_id": "person-1",
        "variables": {"A": "B"},
    })
    assert contexts[0].entity_instance_id == "person-1"
    assert contexts[0].additional_properties["entityTypeName"] == "person"
    assert cast(Any, contexts[0].variables).additional_properties["A"] == "B"
    instance = WorkflowInstanceContextRep(entity_instance_id="person-2")
    assert _normalize_workflow_contexts(instance) == [instance]
    assert _normalize_workflow_contexts([instance])[0] is instance
    assert _normalize_workflow_contexts([{"document_id": "person-4"}])[0].entity_instance_id == (
        "person-4"
    )
    variables_model = WorkflowInstanceContextRepVariables.from_dict({"X": "Y"})
    aliased = _workflow_context_from_mapping({
        "entity_instance_id": "person-3",
        "variables": variables_model,
    })
    assert aliased.entity_instance_id == "person-3"
    assert aliased.variables is variables_model

    with pytest.raises(WorkflowOperationError, match="body items"):
        _normalize_workflow_contexts([object()])

    with pytest.raises(WorkflowOperationError, match="must be a dict"):
        _normalize_workflow_contexts(object())

    assert _normalize_workflow_variables(None).__class__.__name__ == "Unset"
    model_variables = WorkflowInstanceContextRepVariables.from_dict({"A": "B"})
    assert _normalize_workflow_variables(model_variables) is model_variables
    assert _normalize_workflow_variables({"C": "D"}).additional_properties["C"] == "D"

    assert _normalize_workflow_document_ref(document) == WorkflowDocumentRef(
        entity_type_name="alerts",
        document_id="alert-1",
    )
    assert _normalize_workflow_document_ref(("person", "1")).entity_type_name == "person"

    with pytest.raises(WorkflowOperationError, match="document_ref"):
        _normalize_workflow_document_ref(cast(Any, 7))

    context = _workflow_context_from_mapping({
        "entityName": "person",
        "documentId": "person-2",
        "flag": True,
    })
    assert context.entity_instance_id == "person-2"
    assert context.additional_properties["entityTypeName"] == "person"
    assert context.additional_properties["flag"] is True

    with pytest.raises(WorkflowOperationError, match="no process instances"):
        _unwrap_workflow_process(type("Created", (), {"items": []})())


def test_workflow_services_list_all_page_collections_consistently() -> None:
    api = FakeWorkflowsAPI()
    api.definitions = [
        type("Definition", (), {"id": "wf-1", "name": "investigation_workflow"})(),
        type("Definition", (), {"id": "wf-2", "name": "review_workflow"})(),
        type("Definition", (), {"id": "wf-3", "name": "audit_workflow"})(),
    ]
    api.tasks = [
        WorkflowTaskRep(id="task-1", name="Review"),
        WorkflowTaskRep(id="task-2", name="Approve"),
        WorkflowTaskRep(id="task-3", name="Close"),
    ]
    api.active_processes = [
        {
            "id": "process-1",
            "workflowName": "workflow-1",
            "entityName": "person",
            "entityInstanceId": "person-1",
        },
        {
            "id": "process-2",
            "workflowName": "workflow-2",
            "entityName": "person",
            "entityInstanceId": "person-2",
        },
        {
            "id": "process-3",
            "workflowName": "workflow-3",
            "entityName": "person",
            "entityInstanceId": "person-3",
        },
    ]

    definitions = WorkflowDefinitionsService(workflows_api=cast(Any, api)).list_all(batch_size=2)
    tasks = WorkflowTasksService(workflows_api=cast(Any, api)).list_all(batch_size=2)
    instances = WorkflowsService(workflows_api=cast(Any, api)).list_all(batch_size=2)

    assert [item.name for item in definitions] == [
        "investigation_workflow",
        "review_workflow",
        "audit_workflow",
    ]
    assert [item.id for item in tasks] == ["task-1", "task-2", "task-3"]
    assert [item.id for item in instances] == ["process-1", "process-2", "process-3"]
    assert ("get_workflows", {"start": 0, "limit": 2}) in api.calls
    assert ("get_workflows", {"start": 2, "limit": 2}) in api.calls
    task_calls = [kwargs for name, kwargs in api.calls if name == "get_workflow_tasks"]
    assert task_calls[0]["start"] == 0
    assert task_calls[0]["limit"] == 2
    assert task_calls[0]["include_only_workable_tasks"] is True
    assert ("get_active_workflow_processes", {"start": 2, "limit": 2}) in api.calls


@pytest.mark.parametrize("service_factory", ["definitions", "tasks", "instances"])
def test_workflow_services_list_all_reject_non_positive_batch_size(service_factory: str) -> None:
    api = FakeWorkflowsAPI()

    if service_factory == "definitions":
        service = WorkflowDefinitionsService(workflows_api=cast(Any, api))
    elif service_factory == "tasks":
        service = WorkflowTasksService(workflows_api=cast(Any, api))
    else:
        service = WorkflowsService(workflows_api=cast(Any, api))

    with pytest.raises(WorkflowOperationError, match="batch_size must be greater than 0"):
        service.list_all(batch_size=0)


def test_workflow_wrapper_models_cover_repr_and_required_field_branches() -> None:
    variable = WorkflowVariable({
        "id": "var-1",
        "name": "WF_OWNER",
        "label": "Owner",
        "type": "USER_GROUP",
        "isEntity": True,
        "defaultValue": {"users": ["sas"]},
    })
    assert variable.to_dict()["default_value"] == {"users": ["sas"]}
    assert "WorkflowVariable(" in repr(variable)

    action = WorkflowTaskAction(
        _raw={
            "id": "action-1",
            "name": "Approve",
            "disabled": True,
            "entityFieldVariables": [
                {"name": "status", "value": "", "defaultValue": "", "verifyValueIsSet": True}
            ],
            "processVariables": [
                {
                    "name": "owner",
                    "type": "USER_GROUP",
                    "value": "",
                    "defaultValue": "",
                    "setToNull": False,
                }
            ],
            "pagePrompt": {"defaults": [{"name": "page-1"}, {"label": "ignored"}]},
        }
    )
    assert action.required_inputs[0].name == "status"
    assert action.required_action_variables[1].name == "owner"
    assert action.page_prompt_names == ["page-1"]
    assert "disabled=True" in repr(action)

    variable_payload = WorkflowTaskActionVariable(
        _raw={
            "id": "var-2",
            "name": "owner",
            "type_": "USER_GROUP",
            "value": "",
            "defaultValue": "",
            "constrainingListName": "Owners",
            "allowMultipleSelections": True,
        },
        source="process_variable",
    )
    assert variable_payload.required is True
    assert variable_payload.to_dict()["source"] == "process_variable"
    assert "required=True" in repr(variable_payload)
    assert variable_payload.id == "var-2"
    assert variable_payload.type == "USER_GROUP"
    assert variable_payload.constraining_list_name == "Owners"
    assert variable_payload.allow_multiple_selections is True
    assert "value='sas'" in repr(
        WorkflowTaskActionVariable(
            _raw={"name": "owner", "type": "STRING", "value": "sas"},
            source="entity_field",
        )
    )

    definition = WorkflowDefinition(
        _raw={
            "id": "wf-1",
            "name": "investigation_workflow",
            "label": "Investigation Workflow",
            "entityName": "investigation",
            "enabled": True,
            "userDefinedProcessVariables": [{"id": "var-1", "name": "WF_OWNER"}],
        }
    )
    assert definition.variables[0].name == "WF_OWNER"
    assert definition.to_dict()["entity_name"] == "investigation"
    assert "WorkflowDefinition(" in repr(definition)
    assert (
        WorkflowDefinition(_raw={"id": "wf-2", "userDefinedProcessVariables": "bad"}).variables
        == []
    )

    empty_action = WorkflowTaskAction(
        _raw={
            "id": "empty",
            "name": "Empty",
            "entityFieldVariables": "bad",
            "processVariables": "bad",
            "pagePrompt": type("Prompt", (), {"defaults": "bad"})(),
        }
    )
    assert empty_action.entity_field_variables == []
    assert empty_action.process_variables == []
    assert empty_action.page_prompt_names == []
    assert "WorkflowTaskAction(" in repr(empty_action)

    history = WorkflowHistoryEntry(
        _raw={
            "id": "hist-1",
            "processInstanceId": "process-1",
            "taskName": "Review",
            "action": "COMPLETE",
            "startedAt": "2026-03-20T10:00:00Z",
            "completedAt": "2026-03-20T11:00:00Z",
            "assignee": "analyst",
            "entityInstanceId": "person-1",
            "workflowName": "investigation_workflow",
        }
    )
    assert history.to_dict()["workflow_name"] == "investigation_workflow"


def test_workflow_task_refresh_and_claim_resolution_cover_missing_and_no_assignee_errors() -> None:
    no_id_task = WorkflowTask(
        workflows_api=cast(Any, FakeWorkflowsAPI()),
        raw=WorkflowTaskRep(name="Review"),
    )
    with pytest.raises(WorkflowOperationError, match="has no id"):
        no_id_task.refresh()

    class MissingTaskAPI(FakeWorkflowsAPI):
        def get_workflow_task(self, **kwargs: Any) -> WorkflowError2:
            return WorkflowError2(http_status_code=404, version=2, message="missing")

    missing_task = WorkflowTask(
        workflows_api=cast(Any, MissingTaskAPI()),
        raw=WorkflowTaskRep(id="task-1", name="Review"),
    )
    with pytest.raises(WorkflowOperationError, match="was not found"):
        missing_task.refresh()
    with pytest.raises(WorkflowOperationError, match="was not found"):
        missing_task._resolve_claim_assignee(None)

    class NoAssigneeAPI(FakeWorkflowsAPI):
        def get_workflow_task(self, **kwargs: Any) -> WorkflowTaskRep:
            task = WorkflowTaskRep(id="task-1", name="Review")
            task.assignee = UNSET
            return task

    unassigned_task = WorkflowTask(
        workflows_api=cast(Any, NoAssigneeAPI()),
        raw=WorkflowTaskRep(id="task-1", name="Review"),
    )
    with pytest.raises(WorkflowOperationError, match="requires an assignee"):
        unassigned_task.claim()


def test_workflow_task_wrapper_properties_and_assignment_branches() -> None:
    api = FakeWorkflowsAPI()
    task = WorkflowTask(
        workflows_api=cast(Any, api),
        raw=WorkflowTaskRep(
            id="task-1",
            name="Review",
            assignee="analyst",
            description="Check details",
            process_instance_id="process-1",
            entity_instance_id="person-1",
            entity_name="person",
            workflow_name="person_verification_workflow",
            actions=[
                {
                    "id": "approve",
                    "name": "Approve",
                    "entityFieldVariables": [],
                    "processVariables": [],
                }
            ],
        ),
        current_username="sdk-user",
    )

    assert "WorkflowTask(id='task-1'" in repr(task)
    assert task.workflow_instance_id == "process-1"
    assert task.entity_name == "person"
    assert task.workflow_name == "person_verification_workflow"
    assert task.actions[0].name == "Approve"
    assert task.to_dict()["description"] == "Check details"
    assert task._resolve_claim_assignee("explicit") == "explicit"
    assert task._resolve_claim_assignee(None) == "analyst"

    task._cache = True
    assert task._cache is True

    task.assign("reviewer")
    assert api.calls[-2][0] == "update_claim_workflow_task"
    assert api.calls[-1][0] == "get_workflow_task"

    with pytest.raises(AttributeError, match="autosavable"):
        task.name = "Other"  # type: ignore[misc]

    with pytest.raises(AttributeError, match="autosavable"):
        task.assignee = "should-fail"  # type: ignore[misc]

    anonymous = WorkflowTask(
        workflows_api=cast(Any, api),
        raw=WorkflowTaskRep(id="task-2", name="Review"),
        current_username="sdk-user",
    )
    assert anonymous._resolve_claim_assignee(None) == "sdk-user"

    actionless = WorkflowTask(
        workflows_api=cast(Any, api),
        raw=WorkflowTaskRep(id="task-3", name="Review"),
    )
    assert actionless.actions == []
    assert (
        WorkflowTask(
            workflows_api=cast(Any, api),
            raw=cast(Any, {"id": "task-4", "actions": "bad"}),
        ).actions
        == []
    )

    with pytest.raises(WorkflowOperationError, match="has no id"):
        WorkflowTask(
            workflows_api=cast(Any, api),
            raw=WorkflowTaskRep(name="Review"),
        ).assign("reviewer")
    with pytest.raises(WorkflowOperationError, match="has no id"):
        WorkflowTask(
            workflows_api=cast(Any, api),
            raw=WorkflowTaskRep(name="Review"),
        )._resolve_claim_assignee(None)

    assert WorkflowDefinitionsService(workflows_api=cast(Any, api)).list(limit=1)[0].name == (
        "investigation_workflow"
    )

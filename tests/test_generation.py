# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

import pytest

from tools.generate_sdk import (
    FACADE_CLASS_NAMES,
    SERVICE_SPECS,
    _prefer_request_content_type_in_source,
    generate_selected_services,
    load_yaml,
    tree_digest,
)
from tools.generate_sdk._patches import guard_generated_parsing


@pytest.mark.specs
def test_generation_is_deterministic(tmp_path) -> None:
    service_names = list(SERVICE_SPECS)
    first_run = generate_selected_services(service_names, tmp_path / "first")
    second_run = generate_selected_services(service_names, tmp_path / "second")

    for first, second in zip(first_run, second_run, strict=True):
        assert tree_digest(first.generated_output_path) == tree_digest(second.generated_output_path)
        assert (first.generated_output_path / "_operation_index.py").exists()
        if first.service.key in FACADE_CLASS_NAMES:
            assert first.facade_output_path is not None
            assert second.facade_output_path is not None
            assert first.facade_output_path.read_text() == second.facade_output_path.read_text()
        else:
            assert first.facade_output_path is None
            assert second.facade_output_path is None


def test_tree_digest_ignores_python_cache_artifacts(tmp_path) -> None:
    package_root = tmp_path / "generated"
    model_file = package_root / "models" / "example.py"
    model_file.parent.mkdir(parents=True)
    model_file.write_text("value = 1\n")

    pycache_file = package_root / "models" / "__pycache__" / "example.cpython-314.pyc"
    pycache_file.parent.mkdir(parents=True)
    pycache_file.write_bytes(b"compiled")

    digest = tree_digest(package_root)

    assert set(digest) == {"models/example.py"}


@pytest.mark.specs
def test_generation_patches_case_insensitive_enum_checks(tmp_path) -> None:
    generated = {
        service.service.key: service
        for service in generate_selected_services(["datahub", "workflows"], tmp_path)
    }

    sheet_cell_type = (
        generated["datahub"].generated_output_path / "models" / "sheet_cell_type.py"
    ).read_text()
    participant_rep_type = (
        generated["workflows"].generated_output_path / "models" / "participant_rep_type.py"
    ).read_text()

    assert "normalized = value.upper()" in sheet_cell_type
    assert "normalized = value.upper()" in participant_rep_type


@pytest.mark.specs
def test_generation_extends_data_field_data_type_enum(tmp_path) -> None:
    generated = {
        service.service.key: service
        for service in generate_selected_services(["datahub"], tmp_path)
    }

    data_field_data_type = (
        generated["datahub"].generated_output_path / "models" / "data_field_data_type.py"
    ).read_text()

    assert '"USER_GROUP"' in data_field_data_type


@pytest.mark.specs
def test_sand_generation_prefers_vendor_media_types_and_accept_headers(tmp_path) -> None:
    generated = generate_selected_services(["sand"], tmp_path)[0]

    search_py = (generated.generated_output_path / "api" / "search" / "search.py").read_text()
    graph_py = (generated.generated_output_path / "api" / "network" / "graph_search.py").read_text()
    highlight_py = (generated.generated_output_path / "api" / "search" / "highlight.py").read_text()
    search_response_py = (
        generated.generated_output_path / "models" / "search_response.py"
    ).read_text()

    assert 'headers["Accept"] = "application/vnd.sas.sand.search.response+json"' in search_py
    assert 'headers["Content-Type"] = "application/vnd.sas.sand.search.request+json"' in search_py
    assert 'headers["Content-Type"] = "application/json"' not in search_py

    assert 'headers["Accept"] = "application/vnd.sas.sand.graph+json"' in graph_py
    assert 'headers["Content-Type"] = "application/vnd.sas.sand.graph.request+json"' in graph_py
    assert 'headers["Content-Type"] = "application/json"' not in graph_py

    assert 'headers["Accept"] = "application/vnd.sas.sand.highlighting+json"' in highlight_py
    assert (
        'headers["Content-Type"] = "application/vnd.sas.sand.highlighting.request+json"'
        in highlight_py
    )
    assert 'headers["Content-Type"] = "application/json"' not in highlight_py

    assert "visualizations_iterable = (" in search_response_py
    assert "_visualizations.values()" in search_response_py


@pytest.mark.specs
def test_alerts_generation_prefers_vendor_action_request_media_types(tmp_path) -> None:
    generated = generate_selected_services(["alerts"], tmp_path)[0]

    alerting_events_py = (
        generated.generated_output_path
        / "api"
        / "alerting_events"
        / "create_alerting_events_from_flat_and_nested.py"
    ).read_text()
    action_py = (
        generated.generated_output_path / "api" / "alerts" / "create_perform_action.py"
    ).read_text()
    disposition_py = (
        generated.generated_output_path
        / "api"
        / "alert_dispositions"
        / "create_perform_dispositions.py"
    ).read_text()
    simple_disposition_py = (
        generated.generated_output_path
        / "api"
        / "alerts"
        / "create_perform_simple_disposition_on_alert.py"
    ).read_text()
    scenario_fired_dispositions_py = (
        generated.generated_output_path
        / "api"
        / "scenario_fired_event_dispositions"
        / "create_scenario_fired_event_dispositions.py"
    ).read_text()
    extended_sfe_py = (
        generated.generated_output_path / "models" / "extended_scenario_fired_event_rep.py"
    ).read_text()
    disposition_request_py = (
        generated.generated_output_path / "models" / "disposition_request.py"
    ).read_text()

    assert "application/vnd.sas.investigation.triage.action.request+json" in action_py
    assert 'headers["Content-Type"] = "application/json"' not in action_py
    assert "application/vnd.sas.investigation.triage.alerting.data.flat+json" in alerting_events_py
    assert 'headers["Content-Type"] = "application/json"' not in alerting_events_py
    assert "if response.status_code in {200, 201}:" in alerting_events_py

    assert "application/vnd.sas.investigation.triage.disposition.request+json" in disposition_py
    assert 'headers["Content-Type"] = "application/json"' not in disposition_py
    assert "application/vnd.sas.investigation.triage.action.request+json" in simple_disposition_py
    assert 'headers["Content-Type"] = "application/json"' not in simple_disposition_py
    assert "application/vnd.sas.collection+json" in scenario_fired_dispositions_py
    assert 'headers["Content-Type"] = "application/json"' not in scenario_fired_dispositions_py
    assert 'if hasattr(self.value, "to_dict"):' in extended_sfe_py
    assert "elif isinstance(self.value, Mapping):" in extended_sfe_py
    assert 'if hasattr(scenario_fired_event_dispositions_item_data, "to_dict"):' in (
        disposition_request_py
    )


@pytest.mark.specs
def test_alerts_generation_collapses_queue_and_report_request_media_types(tmp_path) -> None:
    """One branch per body type, carrying ``application/json``."""
    generated = generate_selected_services(["alerts"], tmp_path)[0]
    api = generated.generated_output_path / "api"

    create_queue_py = (api / "queues" / "create_queue.py").read_text()
    assert create_queue_py.count("if isinstance(body, QueueRep):") == 1
    assert 'headers["Content-Type"] = "application/json"' in create_queue_py
    assert "application/vnd.sas.collection+json" not in create_queue_py

    for name, model in (
        ("create_disposition_history_users_report_query.py", "ReportUserDetailsDateQueryRep"),
        ("create_user_disposition_hierarchy_query.py", "ReportUserDateQueryRep"),
    ):
        report_py = (api / "reports" / name).read_text()
        assert report_py.count(f"if isinstance(body, {model}):") == 1
        assert 'headers["Content-Type"] = "application/json"' in report_py
        assert "user.date.query/json" not in report_py

    # A status parsed by a generated union function goes through
    # the same tolerant read as a single-model error branch.
    update_queue_py = (api / "queues" / "update_queue.py").read_text()
    assert "errors.parse_error_model(Error2, response, parse=_parse_response_400)" in (
        update_queue_py
    )
    assert "_parse_response_400(response.json())" not in update_queue_py
    assert (
        "def parse_error_model(model: Any, response: Any, parse: Any = None)"
        in (generated.generated_output_path / "errors.py").read_text()
    )


def test_request_content_type_transform_keeps_application_json_when_preferred() -> None:
    """``application/json`` can be the branch kept, not only the fallback dropped."""
    source = """\
def _get_kwargs(*, body: QueueRep | QueueRep | QueueRep | Unset = UNSET) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {}

    if isinstance(body, QueueRep):
        _kwargs["json"] = body.to_dict()
        headers["Content-Type"] = "application/vnd.sas.investigation.triage.queue+json"
    if isinstance(body, QueueRep):
        _kwargs["json"] = body.to_dict()
        headers["Content-Type"] = "application/json"
    if isinstance(body, QueueRep):
        _kwargs["json"] = body.to_dict()
        headers["Content-Type"] = "application/vnd.sas.collection+json"

    _kwargs["headers"] = headers
    return _kwargs
"""

    updated = _prefer_request_content_type_in_source(
        source, content_type="application/json", file_label="synthetic/create_queue.py"
    )

    assert updated.count("if isinstance(body, QueueRep):") == 1
    assert 'headers["Content-Type"] = "application/json"' in updated
    assert "collection+json" not in updated and "queue+json" not in updated


def test_request_content_type_transform_collapses_duplicate_generated_body_branches() -> None:
    source = """\
def _get_kwargs(*, body: DispositionRequest | DispositionRequest | Unset = UNSET) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {}

    if isinstance(body, DispositionRequest):
        _kwargs["json"] = body.to_dict()
        headers["Content-Type"] = (
            "application/vnd.sas.investigation.triage.disposition.request+json"
        )
    if isinstance(body, DispositionRequest):
        _kwargs["json"] = body.to_dict()
        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs
"""

    updated = _prefer_request_content_type_in_source(
        source,
        content_type="application/vnd.sas.investigation.triage.disposition.request+json",
        file_label="synthetic/create_perform_dispositions.py",
    )

    assert updated.count("if isinstance(body, DispositionRequest):") == 1
    assert (
        'headers["Content-Type"] = ('
        '\n            "application/vnd.sas.investigation.triage.disposition.request+json"\n'
        "        )" in updated
    )
    assert 'headers["Content-Type"] = "application/json"' not in updated


def test_request_content_type_transform_uses_branch_shape_not_exact_layout() -> None:
    source = """\
def _get_kwargs(*, body: DispositionRequest | DispositionRequest | Unset = UNSET) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {}

    if isinstance(body, DispositionRequest):
        headers["Content-Type"] = (
            "application/json"
        )
        _kwargs["json"] = body.to_dict()

    _kwargs["headers"] = headers
    return _kwargs
"""

    updated = _prefer_request_content_type_in_source(
        source,
        content_type="application/vnd.sas.investigation.triage.disposition.request+json",
        file_label="synthetic/layout_shift.py",
    )

    assert "application/vnd.sas.investigation.triage.disposition.request+json" in updated
    assert '_kwargs["json"] = body.to_dict()' in updated
    assert "application/json" not in updated


@pytest.mark.specs
def test_datahub_attachment_generation_prefers_application_json(tmp_path) -> None:
    generated = generate_selected_services(["datahub"], tmp_path)[0]

    attachment_py = (
        generated.generated_output_path / "api" / "attachments" / "create_document_attachment.py"
    ).read_text()
    create_lock_py = (
        generated.generated_output_path / "api" / "documents" / "create_document_lock.py"
    ).read_text()
    patch_document_py = (
        generated.generated_output_path / "api" / "documents" / "patch_document.py"
    ).read_text()

    assert 'headers["Content-Type"] = "application/json"' in attachment_py
    assert 'headers["Content-Type"] = "application/vnd.sas.datahub.file"' not in attachment_py
    assert "if not response.content or not response.content.strip():" in create_lock_py
    assert "if isinstance(body, list[JsonPatch" not in patch_document_py


@pytest.mark.specs
def test_workflows_generation_restores_xml_error_fallbacks_and_runtime_safe_list_checks(
    tmp_path,
) -> None:
    generated = generate_selected_services(["workflows"], tmp_path)[0]

    claim_selected_py = (
        generated.generated_output_path / "api" / "tasks" / "claim_workflow_tasks_selected.py"
    ).read_text()
    claim_task_py = (
        generated.generated_output_path / "api" / "tasks" / "update_claim_workflow_task.py"
    ).read_text()
    release_task_py = (
        generated.generated_output_path / "api" / "tasks" / "update_claim_released_workflow_task.py"
    ).read_text()
    delete_process_py = (
        generated.generated_output_path / "api" / "processes" / "delete_workflow_process.py"
    ).read_text()
    start_by_name_py = (
        generated.generated_output_path / "api" / "workflows" / "start_workflow_process_by_name.py"
    ).read_text()

    for source in (
        claim_selected_py,
        claim_task_py,
        release_task_py,
        delete_process_py,
        start_by_name_py,
    ):
        # An empty error body parses to an Error2 with the status, never None.
        assert "def _parse_error_response(response: httpx2.Response) -> Error2:" in source
        assert "        return None\n" not in source.split("def _get_kwargs")[0]
        assert "_parse_error_response(response)" in source

    start_by_id_py = (
        generated.generated_output_path / "api" / "workflows" / "start_workflow_process.py"
    ).read_text()
    for source in (start_by_name_py, start_by_id_py):
        assert "if isinstance(body, list):" in source
        assert "if isinstance(body, list[WorkflowInstanceContextRep]):" not in source


@pytest.mark.specs
def test_workflows_generation_extends_variable_type_enum(tmp_path) -> None:
    """P-36: VI 11.1 emits process-variable type DURATION that the spec omits."""
    generated = generate_selected_services(["workflows"], tmp_path)[0]
    source = (generated.generated_output_path / "models" / "variable_rep_type.py").read_text()
    assert '"DURATION"' in source


@pytest.mark.specs
def test_workflows_generation_drops_internal_settings_tag_operations(tmp_path) -> None:
    """Operations under an internal tag never reach the facade.

    SAS published eight Settings operations until November 2026. The tag stays
    pinned in KNOWN_INTERNAL_TAGS in case they return.
    """
    generated = generate_selected_services(["workflows"], tmp_path)[0]
    api_dir = generated.generated_output_path / "api"

    assert generated.removed_internal_operations == 0
    assert not (api_dir / "settings").exists()
    facade = generated.facade_output_path.read_text()
    assert "administrator_setting" not in facade


@pytest.mark.specs
def test_transport_generation_exposes_only_public_binary_operations(tmp_path) -> None:
    generated = generate_selected_services(["transport"], tmp_path)[0]
    api_dir = generated.generated_output_path / "api"

    operation_modules = sorted(
        path.relative_to(api_dir).as_posix()
        for path in api_dir.rglob("*.py")
        if path.name != "__init__.py"
    )
    # The published spec carries only the two public operations.
    assert generated.removed_internal_operations == 0
    assert operation_modules == ["export/export_all.py", "import_/import_all_from_zip.py"]

    import_py = (api_dir / "import_" / "import_all_from_zip.py").read_text()
    # application/zip and application/vnd.sas.zip collapse to one binary branch.
    assert "body: File," in import_py
    assert import_py.count('headers["Content-Type"]') == 1
    assert 'headers["Content-Type"] = "application/zip"' in import_py


@pytest.mark.specs
def test_datahub_generation_sends_json_suffixed_filter_media_types(tmp_path) -> None:
    """P-44/P-45: the spec omits +json on the filter/id request types; the server rejects that."""
    generated = generate_selected_services(["datahub"], tmp_path)[0]
    source = (
        generated.generated_output_path
        / "api"
        / "documents"
        / "get_filtered_document_collection.py"
    ).read_text()
    # Layout-agnostic: ruff may wrap the assignment, so check the literals only.
    assert '"application/vnd.sas.investigation.data.document.filter.request+json"' in source
    assert '"application/vnd.sas.investigation.data.document.id.request+json"' in source
    assert 'document.filter.request"' not in source
    assert 'document.id.request"' not in source


@pytest.mark.specs
def test_generation_guards_response_parsing_in_every_operation(tmp_path) -> None:
    """P-46 must reach every operation, not just the ones with error bodies."""
    generated = generate_selected_services(["datahub"], tmp_path)[0]
    root = generated.generated_output_path

    errors_module = (root / "errors.py").read_text()
    assert "def checked_parse(" in errors_module
    assert "def parse_error_model(" in errors_module
    assert "class MalformedResponse(" in errors_module

    operations = [path for path in (root / "api").rglob("*.py") if path.name != "__init__.py"]
    assert operations
    for path in operations:
        source = path.read_text()
        assert "errors.checked_parse(_parse_response" in source, path
        assert "status_code=errors.response_status(response)" in source, path
        # The crash this patch exists for: HTTPStatus(499) on a proxy status.
        assert "HTTPStatus(response.status_code)" not in source, path

    document = (root / "api" / "documents" / "get_document.py").read_text()
    assert "errors.parse_error_model(SasError, response)" in document
    # Data Hub v12 documents its own error model on the field-deletion 400s.
    delete_by_name = (root / "api" / "entity_types" / "delete_stored_object_by_name.py").read_text()
    assert "errors.parse_error_model(FieldDeletionError, response)" in delete_by_name

    # A parse failure names the model and the key, and no check_* raises.
    assert "model_path=_model_path(exc)" in errors_module
    assert 'reason=f"{type(exc).__name__}: {exc}"[:300]' in errors_module
    assert "def unknown_enum(" in (root / "_tolerant.py").read_text()
    enum_files = [
        path for path in (root / "models").glob("*.py") if "\ndef check_" in path.read_text()
    ]
    assert len(enum_files) >= 25
    for path in enum_files:
        source = path.read_text()
        assert "raise TypeError(" not in source, path
        assert source.count("unknown_enum(") == source.count("\ndef check_"), path
    # P-02 runs first, and its case-folding branch must survive the rewrite.
    sheet_cell_type = (root / "models" / "sheet_cell_type.py").read_text()
    assert "normalized = value.upper()" in sheet_cell_type
    assert 'unknown_enum("SheetCellType", value)' in sheet_cell_type
    # An integer enum (`value: int`) is rewritten too, not left raising.
    error_version = (root / "models" / "field_deletion_error_version.py").read_text()
    assert "def check_field_deletion_error_version(value: int)" in error_version
    assert 'unknown_enum("FieldDeletionErrorVersion", value)' in error_version
    entity_type = (root / "models" / "entity_type.py").read_text()
    assert '_fields = null_as_unset(cls.__name__, "fields")' in entity_type
    comments = (root / "models" / "comment_collection.py").read_text()
    assert '_items = d.pop("items") or []' in comments


@pytest.mark.specs
def test_response_parsing_guard_is_idempotent(tmp_path) -> None:
    """The patch runs on a tree it has already rewritten without doubling it."""
    generated = generate_selected_services(["folders"], tmp_path)[0]
    root = generated.generated_output_path
    before = tree_digest(root)

    guard_generated_parsing(root)

    assert tree_digest(root) == before


def test_response_parsing_guard_rejects_an_unknown_error_model(tmp_path) -> None:
    """A new error model in a 4xx branch must fail generation, not slip through."""
    root = tmp_path / "service"
    (root / "api" / "things").mkdir(parents=True)
    (root / "types.py").write_text("class Unset:\n    pass\n")
    (root / "errors.py").write_text(
        "from __future__ import annotations\n\n\n"
        "class UnexpectedStatus(Exception):\n"
        "    def __init__(self, status_code: int, content: bytes):\n"
        "        self.status_code = status_code\n"
        "        self.content = content\n\n\n"
        '__all__ = ["UnexpectedStatus"]\n'
    )
    (root / "api" / "things" / "get_thing.py").write_text(
        "def _parse_response(*, client, response):\n"
        "    if response.status_code == 404:\n"
        "        response_404 = BrandNewError.from_dict(response.json())\n\n"
        "        return response_404\n\n\n"
        "def _build_response(*, client, response):\n"
        "    return Response(\n"
        "        status_code=HTTPStatus(response.status_code),\n"
        "        content=response.content,\n"
        "        headers=response.headers,\n"
        "        parsed=_parse_response(client=client, response=response),\n"
        "    )\n"
    )

    with pytest.raises(ValueError, match="BrandNewError"):
        guard_generated_parsing(root)


def test_facade_methods_carry_the_operations_own_types() -> None:
    """The raw proxies are annotated, not bare.

    2,079 proxies had no annotations at all, so `client.api.*` type-checked
    anything: a wrong argument type reached the wire before it failed.
    """
    import inspect

    from sasvi.api.workflows import WorkflowsAPI

    signature = inspect.signature(WorkflowsAPI.get_workflows)
    assert signature.return_annotation != inspect.Signature.empty
    parameters = [p for name, p in signature.parameters.items() if name != "self"]
    assert parameters, "get_workflows should take keyword parameters"
    for parameter in parameters:
        assert parameter.annotation != inspect.Parameter.empty, parameter.name
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY, parameter.name


def test_facade_annotations_resolve_at_runtime() -> None:
    """`get_type_hints` must work, so the annotations name real objects.

    108 generated operation modules annotate with `Unset` without importing it,
    which is harmless there and would break a facade that copied the reference
    verbatim; the facade takes those from the service's own `types` module.
    """
    import typing

    from sasvi.api.workflows import WorkflowsAPI

    hints = typing.get_type_hints(WorkflowsAPI.get_workflows)
    assert "return" in hints
    assert hints["limit"] is not None


def test_a_detailed_proxy_returns_the_payload_not_the_envelope() -> None:
    # The proxy built from `sync_detailed` returns `.parsed`, so `Response[T]`
    # would have been a lie; it says `T | None`.
    import inspect

    from sasvi.api.workflows import WorkflowsAPI

    plain = str(inspect.signature(WorkflowsAPI.get_workflows).return_annotation)
    detailed = str(inspect.signature(WorkflowsAPI.get_workflows_detailed).return_annotation)
    assert "Response[" not in plain
    assert plain.endswith("| None")
    assert "Response[" in detailed


def test_an_async_proxy_is_a_coroutine_function() -> None:
    import inspect

    from sasvi.api.workflows import WorkflowsAPI

    assert inspect.iscoroutinefunction(WorkflowsAPI.get_workflows_async)
    assert not inspect.iscoroutinefunction(WorkflowsAPI.get_workflows)


def test_operation_index_refuses_a_new_name_collision(tmp_path) -> None:
    """Two operations claiming one facade method must fail generation.

    `create_handle_import_async` is a real alerts operation whose name collides
    with the `_async` suffix the facade appends. It resolved by silent
    overwrite, which dropped the other operation's async twin and told nobody.
    """
    from tools.generate_sdk import _facade

    api_dir = tmp_path / "api" / "things"
    api_dir.mkdir(parents=True)
    (tmp_path / "api" / "__init__.py").write_text("", encoding="utf-8")
    (api_dir / "__init__.py").write_text("", encoding="utf-8")
    body = "def sync():\n    ...\n\n\nasync def asyncio():\n    ...\n"
    (api_dir / "do_thing.py").write_text(body, encoding="utf-8")
    # Collides with the `_async` twin the facade generates for `do_thing`.
    (api_dir / "do_thing_async.py").write_text(body, encoding="utf-8")

    with pytest.raises(ValueError, match="do_thing_async"):
        _facade.write_operation_index(tmp_path)


def test_the_known_collision_stays_allowlisted() -> None:
    # Renaming either side would break raw callers, and turning a sync call
    # into a coroutine breaks them silently.
    from tools.generate_sdk._facade import ALLOWED_OPERATION_NAME_COLLISIONS

    assert ALLOWED_OPERATION_NAME_COLLISIONS == {"create_handle_import_async"}


def test_the_allowlisted_collision_keeps_its_synchronous_meaning() -> None:
    # `create_handle_import_async` is the alerts operation of that name, called
    # synchronously -- not the async twin of `create_handle_import`.
    import inspect

    from sasvi.api.alerts import AlertsAPI

    assert not inspect.iscoroutinefunction(AlertsAPI.create_handle_import_async)
    assert inspect.iscoroutinefunction(AlertsAPI.create_handle_import_async_async)


def test_facade_annotations_do_not_repeat_a_union_member() -> None:
    # The generator emits a body type once per content type, so a JSON +
    # multipart body renders as `X | X | Unset`.
    from tools.generate_sdk._facade import _dedupe_union

    assert _dedupe_union("_op_get.Rep | _op_get.Rep | _types.Unset") == "_op_get.Rep | _types.Unset"
    assert _dedupe_union("str") == "str"
    # Only the top-level union is collapsed; a nested one is left alone.
    assert _dedupe_union("list[int | int]") == "list[int | int]"

    import re
    from pathlib import Path

    source = Path("src/sasvi/api/workflows.py").read_text(encoding="utf-8")
    # The aliases are named after the operation module, not numbered.
    assert "SelectionRep | _types.Unset" in source
    assert not re.search(r"(_op_\w+\.SelectionRep) \| \1\b", source)


# ---------------------------------------------------------------------------
# Internal parameters and schemas do not reach the public surface.
# Only operations and tags flagged x-sas-internal were dropped. The flag was
# then stripped from everything else, so `optimizeAuthorizations` (folders) and
# `entityLevelRules` (datahub) became public SDK names.
# ---------------------------------------------------------------------------


def _internal_nodes(node, path="#"):
    found = []
    if isinstance(node, dict):
        if node.get("x-sas-internal") is True:
            found.append(path)
        for key, child in node.items():
            found.extend(_internal_nodes(child, f"{path}/{key}"))
    elif isinstance(node, list):
        for index, child in enumerate(node):
            found.extend(_internal_nodes(child, f"{path}/{index}"))
    return found


@pytest.mark.specs
@pytest.mark.parametrize("service_key", sorted(SERVICE_SPECS))
def test_no_internal_node_survives_normalization(service_key: str) -> None:
    from tools.generate_sdk._normalize import (
        _INTERNAL_SCHEMA_ALLOWLIST,
        remove_internal_operations,
        remove_internal_parameters_and_schemas,
    )

    spec = load_yaml(SERVICE_SPECS[service_key].source)
    remove_internal_operations(spec)
    remove_internal_parameters_and_schemas(spec)

    # Checked before the strip pass, which would hide a survivor by deleting the flag.
    assert _internal_nodes(spec) == []
    assert _INTERNAL_SCHEMA_ALLOWLIST == {}


@pytest.mark.specs
def test_known_internal_names_are_removed_and_counted() -> None:
    """Internal parameters, schemas and operations are dropped and counted.

    The published specs no longer carry these flags, so they are put back on
    the names the fuller SAS export flagged.
    """
    from tools.generate_sdk._normalize import normalize_spec_with_removals

    folders_spec = load_yaml(SERVICE_SPECS["folders"].source)
    folders_spec["paths"]["/folders"]["get"].setdefault("parameters", []).append({
        "name": "optimizeAuthorizations",
        "in": "query",
        "schema": {"type": "boolean"},
        "x-sas-internal": True,
    })
    folders, folder_removals = normalize_spec_with_removals(folders_spec, SERVICE_SPECS["folders"])
    names = {p.get("name") for p in folders["paths"]["/folders"]["get"]["parameters"]}
    assert "optimizeAuthorizations" not in names
    assert folder_removals.parameters == 1

    datahub_spec = load_yaml(SERVICE_SPECS["datahub"].source)
    datahub_spec["components"]["schemas"]["entityLevelRules"] = {
        "type": "object",
        "x-sas-internal": True,
    }
    datahub_spec["paths"]["/access"] = {
        "get": {
            "operationId": "getEntitySecurityRulesForAllEntities",
            "x-sas-internal": True,
            "responses": {"200": {"description": "ok"}},
        }
    }
    datahub, datahub_removals = normalize_spec_with_removals(datahub_spec, SERVICE_SPECS["datahub"])
    assert "entityLevelRules" not in datahub["components"]["schemas"]
    assert "/access" not in datahub["paths"]
    assert datahub_removals.schemas == 1
    assert datahub_removals.operations == 1


def _toy_spec() -> dict:
    return {
        "paths": {
            "/things": {
                "parameters": [{"$ref": "#/components/parameters/secretPathLevel"}],
                "get": {
                    "parameters": [
                        {"$ref": "#/components/parameters/limit"},
                        {"$ref": "#/components/parameters/secret"},
                        {"name": "inlineSecret", "in": "query", "x-sas-internal": True},
                    ],
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/thing"}
                                }
                            }
                        }
                    },
                },
            }
        },
        "components": {
            "parameters": {
                "limit": {"name": "limit", "in": "query"},
                "secret": {"name": "secret", "in": "query", "x-sas-internal": True},
                "secretPathLevel": {"name": "s2", "in": "query", "x-sas-internal": True},
            },
            "schemas": {
                "thing": {
                    "type": "object",
                    "required": ["id", "hidden"],
                    "properties": {
                        "id": {"type": "string"},
                        "hidden": {"type": "string", "x-sas-internal": True},
                    },
                },
                "internalOuter": {
                    "x-sas-internal": True,
                    "properties": {"inner": {"$ref": "#/components/schemas/internalInner"}},
                },
                "internalInner": {"x-sas-internal": True, "type": "object"},
            },
        },
    }


def test_internal_parameters_are_dropped_inline_and_by_reference() -> None:
    from tools.generate_sdk._normalize import remove_internal_parameters_and_schemas

    spec = _toy_spec()
    removals = remove_internal_parameters_and_schemas(spec)

    assert spec["paths"]["/things"]["parameters"] == []
    assert spec["paths"]["/things"]["get"]["parameters"] == [
        {"$ref": "#/components/parameters/limit"}
    ]
    assert set(spec["components"]["parameters"]) == {"limit"}
    assert removals.parameters == 3


def test_internal_properties_and_transitively_orphaned_schemas_are_dropped() -> None:
    from tools.generate_sdk._normalize import remove_internal_parameters_and_schemas

    spec = _toy_spec()
    removals = remove_internal_parameters_and_schemas(spec)

    thing = spec["components"]["schemas"]["thing"]
    assert set(thing["properties"]) == {"id"}
    assert thing["required"] == ["id"]
    assert removals.properties == 1
    # internalInner is referenced, but only by another orphaned internal schema.
    assert set(spec["components"]["schemas"]) == {"thing"}
    assert removals.schemas == 2
    assert _internal_nodes(spec) == []


def test_an_internal_schema_a_public_operation_needs_names_its_referrer(monkeypatch) -> None:
    from tools.generate_sdk import _normalize

    spec = _toy_spec()
    spec["components"]["schemas"]["thing"]["properties"]["rules"] = {
        "$ref": "#/components/schemas/internalOuter"
    }
    with pytest.raises(ValueError, match=r"internalOuter is x-sas-internal but .*schemas\.thing"):
        _normalize.remove_internal_parameters_and_schemas(spec)

    allowed = _toy_spec()
    allowed["components"]["schemas"]["thing"]["properties"]["rules"] = {
        "$ref": "#/components/schemas/internalInner"
    }
    monkeypatch.setattr(_normalize, "_INTERNAL_SCHEMA_ALLOWLIST", {"internalInner": "toy reason"})
    _normalize.remove_internal_parameters_and_schemas(allowed)
    assert "internalInner" in allowed["components"]["schemas"]
    assert "internalOuter" not in allowed["components"]["schemas"]


def test_an_internal_node_of_an_unhandled_kind_stops_generation() -> None:
    from tools.generate_sdk._normalize import remove_internal_parameters_and_schemas

    spec = _toy_spec()
    spec["paths"]["/things"]["get"]["responses"]["200"]["x-sas-internal"] = True
    with pytest.raises(ValueError, match="survived normalization"):
        remove_internal_parameters_and_schemas(spec)


# Eight alert PUTs answer 412/428 but declared no If-Match header.


def _if_match_headers(spec: dict, path_name: str, *, method: str = "put") -> list[dict]:
    return [
        parameter
        for parameter in spec["paths"][path_name][method].get("parameters", [])
        if parameter.get("in") == "header" and parameter.get("name") == "If-Match"
    ]


@pytest.mark.specs
def test_alert_updates_gain_an_optional_if_match_header() -> None:
    from tools.generate_sdk._normalize import (
        ALERT_UPDATES_MISSING_IF_MATCH,
        normalize_spec_with_removals,
    )

    source = load_yaml(SERVICE_SPECS["alerts"].source)
    for path_name in ALERT_UPDATES_MISSING_IF_MATCH.values():
        assert _if_match_headers(source, path_name) == [], path_name

    normalized, _ = normalize_spec_with_removals(source, SERVICE_SPECS["alerts"])

    assert len(ALERT_UPDATES_MISSING_IF_MATCH) == 8
    for path_name in ALERT_UPDATES_MISSING_IF_MATCH.values():
        (header,) = _if_match_headers(normalized, path_name)
        assert header["required"] is False
        assert header["schema"] == {"type": "string"}
    # The strategy PUT declared the header upstream and keeps exactly one.
    assert len(_if_match_headers(normalized, "/strategies/{strategyId}")) == 1


def test_every_alert_update_operation_takes_if_match() -> None:
    import inspect

    from sasvi.api import AlertsAPI

    for name in (
        "update_queue",
        "update_domain",
        "update_alert_dispositions",
        "update",
        "update_triage_definitions",
        "update_routing_rules",
        "update_enrichment_fields",
        "update_scenario_tags",
    ):
        for method in (name, f"{name}_async", f"{name}_detailed", f"{name}_detailed_async"):
            assert "if_match" in inspect.signature(getattr(AlertsAPI, method)).parameters, method


@pytest.mark.specs
def test_the_document_put_gains_an_optional_if_match_header() -> None:
    """The locked document PUT can go through the generated operation."""
    from tools.generate_sdk._normalize import (
        DATAHUB_UPDATES_MISSING_IF_MATCH,
        declare_if_match_on_document_put,
        normalize_spec_with_removals,
    )

    source = load_yaml(SERVICE_SPECS["datahub"].source)
    for path_name in DATAHUB_UPDATES_MISSING_IF_MATCH.values():
        assert _if_match_headers(source, path_name) == [], path_name

    normalized, _ = normalize_spec_with_removals(source, SERVICE_SPECS["datahub"])

    for path_name in DATAHUB_UPDATES_MISSING_IF_MATCH.values():
        (header,) = _if_match_headers(normalized, path_name)
        assert header["required"] is False
        assert header["schema"] == {"type": "string"}
    with pytest.raises(ValueError, match="already declares If-Match"):
        declare_if_match_on_document_put(normalized)
    del source["paths"]["/documents/{entityTypeName}/{documentId}"]["put"]
    with pytest.raises(ValueError, match="updateInternalDocument"):
        declare_if_match_on_document_put(source)


@pytest.mark.specs
def test_the_file_deletes_gain_an_optional_if_match_header() -> None:
    """The attachment delete can send If-Match through the generated operations."""
    from tools.generate_sdk._normalize import (
        DATAHUB_DELETES_MISSING_IF_MATCH,
        declare_if_match_on_file_deletes,
        normalize_spec_with_removals,
    )

    source = load_yaml(SERVICE_SPECS["datahub"].source)
    for path_name in DATAHUB_DELETES_MISSING_IF_MATCH.values():
        assert _if_match_headers(source, path_name, method="delete") == [], path_name

    normalized, _ = normalize_spec_with_removals(source, SERVICE_SPECS["datahub"])

    for path_name in DATAHUB_DELETES_MISSING_IF_MATCH.values():
        (header,) = _if_match_headers(normalized, path_name, method="delete")
        assert header["required"] is False
        assert header["description"].endswith("item to delete.")
    with pytest.raises(ValueError, match=r"already declares If-Match"):
        declare_if_match_on_file_deletes(normalized)
    del source["paths"]["/documents/{objectTypeName}/{objectId}/files/{fileId}"]["delete"]
    with pytest.raises(ValueError, match="no DELETE .* with operationId 'deleteFile'"):
        declare_if_match_on_file_deletes(source)


def test_the_file_delete_facades_take_if_match() -> None:
    import inspect

    from sasvi.api import DatahubAPI

    for name in ("delete_file", "delete_document_attachments"):
        for method in (name, f"{name}_async", f"{name}_detailed", f"{name}_detailed_async"):
            assert "if_match" in inspect.signature(getattr(DatahubAPI, method)).parameters, method


@pytest.mark.specs
def test_the_raw_upload_gets_a_binary_body_and_a_content_length_header() -> None:
    """createNewFile can carry a streamed binary body with its length."""
    import copy

    from tools.generate_sdk._normalize import FILES_RAW_UPLOAD, fix_raw_upload_operation

    _operation_id, path_name = FILES_RAW_UPLOAD
    source = load_yaml(SERVICE_SPECS["files"].source)
    fixed = copy.deepcopy(source)

    assert fix_raw_upload_operation(fixed) == 1

    operation = fixed["paths"][path_name]["post"]
    assert operation["requestBody"]["content"]["*/*"]["schema"] == {
        "type": "string",
        "format": "binary",
    }
    (length,) = [p for p in operation["parameters"] if p.get("name") == "Content-Length"]
    assert length["in"] == "header"
    assert length["required"] is False
    with pytest.raises(ValueError, match="already types its body as binary"):
        fix_raw_upload_operation(fixed)
    del source["paths"][path_name]["post"]
    with pytest.raises(ValueError, match="createNewFile"):
        fix_raw_upload_operation(source)


def test_the_generated_raw_upload_keeps_the_callers_content_type() -> None:
    """P-62 and P-63 in the committed module, and the facade's new argument."""
    import inspect

    from sasvi._generated.files.api.files import create_new_file
    from sasvi._generated.files.types import File
    from sasvi.api import FilesAPI

    kwargs = create_new_file._get_kwargs(
        body=File(payload=b"x"), content_type="application/pdf", content_length="1"
    )
    assert kwargs["url"] == "/files"
    assert kwargs["headers"]["Content-Type"] == "application/pdf"
    assert kwargs["headers"]["Content-Length"] == "1"
    default = create_new_file._get_kwargs(body=File(payload=b"x"))
    assert default["headers"]["Content-Type"] == "*/*"
    assert "content_length" in inspect.signature(FilesAPI.create_new_file).parameters


@pytest.mark.specs
def test_the_suppressed_scenario_create_takes_the_version_2_collection() -> None:
    """Both declared single-item media types answer 415 live."""
    import copy

    from tools.generate_sdk._normalize import (
        SUPPRESSED_SCENARIO_CREATE,
        SUPPRESSED_SCENARIO_CREATE_MEDIA_TYPE,
        type_suppressed_scenario_create_body,
    )

    _operation_id, path_name = SUPPRESSED_SCENARIO_CREATE
    source = load_yaml(SERVICE_SPECS["alerts"].source)
    fixed = copy.deepcopy(source)

    assert type_suppressed_scenario_create_body(fixed) == 1

    content = fixed["paths"][path_name]["post"]["requestBody"]["content"]
    assert content == {
        SUPPRESSED_SCENARIO_CREATE_MEDIA_TYPE: {
            "schema": {"$ref": "#/components/schemas/suppressedScenarioCollectionRep"}
        }
    }
    with pytest.raises(ValueError, match="request media types changed"):
        type_suppressed_scenario_create_body(fixed)
    del source["paths"][path_name]["post"]
    with pytest.raises(ValueError, match="createSuppressedScenarios"):
        type_suppressed_scenario_create_body(source)


@pytest.mark.specs
def test_declaring_if_match_refuses_a_missing_operation() -> None:
    from tools.generate_sdk._normalize import declare_if_match_on_alert_updates

    spec = load_yaml(SERVICE_SPECS["alerts"].source)
    del spec["paths"]["/queues/{queueId}"]["put"]

    with pytest.raises(ValueError, match="updateQueue"):
        declare_if_match_on_alert_updates(spec)


@pytest.mark.specs
def test_declaring_if_match_refuses_an_operation_upstream_already_fixed() -> None:
    from tools.generate_sdk._normalize import declare_if_match_on_alert_updates

    spec = load_yaml(SERVICE_SPECS["alerts"].source)
    declare_if_match_on_alert_updates(spec)

    with pytest.raises(ValueError, match="already declares If-Match"):
        declare_if_match_on_alert_updates(spec)


def test_strategy_scenarios_and_queue_metrics_generate_typed_models() -> None:
    """Scenario rows were typed as alerts, metric rows as nothing."""
    from sasvi._generated.alerts.models.queue_metrics_rep import QueueMetricsRep
    from sasvi._generated.alerts.models.scenario_collection_rep import ScenarioCollectionRep
    from sasvi._generated.alerts.models.scenario_rep import ScenarioRep

    collection = ScenarioCollectionRep.from_dict({
        "count": 1,
        "items": [
            {"scenarioId": "1", "scenarioName": "Scenario 1", "strategyId": "s", "version": 2}
        ],
    })
    (scenario,) = collection.items
    assert isinstance(scenario, ScenarioRep)
    assert (scenario.scenario_id, scenario.scenario_name, scenario.version) == (
        "1",
        "Scenario 1",
        2,
    )
    # The published scenarioRep omits these two; the generator adds them back.
    assert scenario.strategy_id == "s"
    assert ScenarioRep.from_dict({"scenarioDescription": "d"}).scenario_description == "d"

    metrics = QueueMetricsRep.from_dict({"id": "q", "active_alerts": 4, "median_score": None})
    assert (metrics.id, metrics.active_alerts, metrics.median_score) == ("q", 4, None)


@pytest.mark.specs
def test_extending_scenarios_refuses_a_spec_upstream_already_fixed() -> None:
    from tools.generate_sdk._normalize import extend_scenario_rep

    spec = load_yaml(SERVICE_SPECS["alerts"].source)
    extend_scenario_rep(spec)

    with pytest.raises(ValueError, match="already declares"):
        extend_scenario_rep(spec)


@pytest.mark.specs
def test_extending_scenarios_refuses_items_not_typed_as_scenarios() -> None:
    from tools.generate_sdk._normalize import extend_scenario_rep

    spec = load_yaml(SERVICE_SPECS["alerts"].source)
    del spec["components"]["schemas"]["scenarioCollectionRep"]

    with pytest.raises(ValueError, match="not an array of scenarioRep"):
        extend_scenario_rep(spec)


def test_extending_scenarios_restores_the_schema_a_spec_typed_as_alerts() -> None:
    """Alerts v9 types a strategy's scenarios as alerts and drops scenarioRep."""
    from tools.generate_sdk._normalize import extend_scenario_rep

    spec: dict[str, Any] = {
        "components": {
            "schemas": {
                "alertRep": {"type": "object"},
                "scenarioCollectionRep": {
                    "allOf": [
                        {"$ref": "#/components/schemas/baseCollection2"},
                        {
                            "type": "object",
                            "properties": {
                                "items": {
                                    "type": "array",
                                    "items": {"$ref": "#/components/schemas/alertRep"},
                                }
                            },
                        },
                    ]
                },
            }
        }
    }

    extend_scenario_rep(spec)

    schemas = spec["components"]["schemas"]
    items = schemas["scenarioCollectionRep"]["allOf"][1]["properties"]["items"]["items"]
    assert items == {"$ref": "#/components/schemas/scenarioRep"}
    assert {"scenarioId", "scenarioName", "scenarioDescription", "strategyId"} <= set(
        schemas["scenarioRep"]["properties"]
    )


@pytest.mark.specs
def test_typing_queue_metrics_refuses_a_spec_upstream_already_fixed() -> None:
    from tools.generate_sdk._normalize import type_queue_metrics_items

    spec = load_yaml(SERVICE_SPECS["alerts"].source)
    type_queue_metrics_items(spec)

    with pytest.raises(ValueError, match="no longer answers an array of bare objects"):
        type_queue_metrics_items(spec)


@pytest.mark.specs
def test_typing_queue_metrics_refuses_a_missing_operation() -> None:
    from tools.generate_sdk._normalize import type_queue_metrics_items

    spec = load_yaml(SERVICE_SPECS["alerts"].source)
    del spec["paths"]["/strategies/{strategyId}/queues/metrics"]["get"]

    with pytest.raises(ValueError, match="getQueueMetricsByStrategy"):
        type_queue_metrics_items(spec)


@pytest.mark.specs
def test_a_schema_upstream_now_ships_is_not_overwritten() -> None:
    from tools.generate_sdk._normalize import type_queue_metrics_items

    spec = load_yaml(SERVICE_SPECS["alerts"].source)
    spec["components"]["schemas"]["queueMetricsRep"] = {"type": "object"}

    with pytest.raises(ValueError, match="already declares the schema 'queueMetricsRep'"):
        type_queue_metrics_items(spec)

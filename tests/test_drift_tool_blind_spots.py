# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The maintenance diff tools report what they used to miss.

``tools.spec_diff`` compared nested required sets only where both specs had a
``required`` list, so the first required field on a nested object or an inline
request body read "No differences found". ``tools.generate_sdk --check``
returned no difference when a facade was never generated, and the sync step
deleted the committed tree before copying a generated one that did not exist.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest

from tools.generate_sdk import _cli
from tools.generate_sdk._compare import compare_files, compare_trees
from tools.generate_sdk._generator import sync_generated_file, sync_generated_tree
from tools.generate_sdk._specs import SERVICE_SPECS, GeneratedService
from tools.spec_diff import diff_specs, render_diff

_SPEC: dict[str, Any] = {
    "openapi": "3.0.1",
    "info": {"title": "T", "version": "1"},
    "paths": {
        "/things": {
            "post": {
                "operationId": "createThing",
                "requestBody": {
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {"name": {"type": "string"}},
                            }
                        }
                    }
                },
                "responses": {"201": {"description": "created"}},
            }
        }
    },
    "components": {
        "schemas": {
            "thing": {
                "type": "object",
                "properties": {
                    "owner": {
                        "type": "object",
                        "properties": {"id": {"type": "string"}},
                    },
                    "labels": {
                        "type": "object",
                        "required": ["key"],
                        "properties": {"key": {}, "value": {}},
                    },
                },
            }
        }
    },
}


def _report(new: dict[str, Any]) -> str:
    return render_diff(diff_specs(_SPEC, new), old_label="old", new_label="new")


def test_a_first_required_field_on_a_nested_component_object_is_reported() -> None:
    new = copy.deepcopy(_SPEC)
    new["components"]["schemas"]["thing"]["properties"]["owner"]["required"] = ["id"]
    diff = diff_specs(_SPEC, new)
    assert diff.newly_required_fields == [
        ("schema 'thing'/properties/owner", ["id"]),
    ]
    assert "No differences found" not in _report(new)


def test_a_first_required_field_on_an_inline_request_body_is_reported() -> None:
    new = copy.deepcopy(_SPEC)
    body = new["paths"]["/things"]["post"]["requestBody"]["content"]["application/json"]
    body["schema"]["required"] = ["name"]
    diff = diff_specs(_SPEC, new)
    assert [names for _, names in diff.newly_required_fields] == [["name"]]
    assert "body 'application/json'/schema" in diff.newly_required_fields[0][0]


def test_an_addition_to_an_existing_required_list_is_still_reported() -> None:
    new = copy.deepcopy(_SPEC)
    new["components"]["schemas"]["thing"]["properties"]["labels"]["required"].append("value")
    assert diff_specs(_SPEC, new).newly_required_fields == [
        ("schema 'thing'/properties/labels", ["value"]),
    ]


def test_an_unchanged_spec_still_has_no_differences() -> None:
    assert "No differences found" in _report(copy.deepcopy(_SPEC))


# The report said "No differences found" for every change below,
# and the runbook told the maintainer to skip regeneration on that report.


def _with_owner_ref() -> dict[str, Any]:
    spec = copy.deepcopy(_SPEC)
    schemas = spec["components"]["schemas"]
    schemas["person"] = {"type": "object", "properties": {"name": {"type": "string"}}}
    schemas["group"] = {"type": "object", "properties": {"name": {"type": "string"}}}
    schemas["thing"]["properties"]["owner"] = {"$ref": "#/components/schemas/person"}
    schemas["thing"]["properties"]["tags"] = {"type": "array", "items": {"type": "string"}}
    spec["paths"]["/things"]["post"]["responses"]["201"]["content"] = {
        "application/json": {"schema": {"$ref": "#/components/schemas/thing"}}
    }
    return spec


def test_a_property_type_change_is_reported() -> None:
    old = _with_owner_ref()
    new = copy.deepcopy(old)
    new["components"]["schemas"]["thing"]["properties"]["tags"]["type"] = "object"
    diff = diff_specs(old, new)
    assert diff.schemas_changed == [
        ("thing", ["schema 'thing'/properties/tags/type: 'array' -> 'object'"])
    ]
    report = render_diff(diff, old_label="old", new_label="new")
    assert "Schemas with other changes (1):" in report
    assert "'array' -> 'object'" in report


def test_a_removed_property_is_reported() -> None:
    old = _with_owner_ref()
    new = copy.deepcopy(old)
    del new["components"]["schemas"]["thing"]["properties"]["tags"]
    ((name, changes),) = diff_specs(old, new).schemas_changed
    assert name == "thing"
    assert changes == [
        "schema 'thing'/properties/tags: removed " + '{"items":{"type":"string"},"type":"array"}'
    ]


def test_a_ref_retarget_is_reported() -> None:
    old = _with_owner_ref()
    new = copy.deepcopy(old)
    new["components"]["schemas"]["thing"]["properties"]["owner"]["$ref"] = (
        "#/components/schemas/group"
    )
    assert diff_specs(old, new).schemas_changed == [
        (
            "thing",
            [
                "schema 'thing'/properties/owner/$ref: "
                "'#/components/schemas/person' -> '#/components/schemas/group'"
            ],
        )
    ]


def test_a_changed_array_items_schema_is_reported() -> None:
    old = _with_owner_ref()
    new = copy.deepcopy(old)
    new["components"]["schemas"]["thing"]["properties"]["tags"]["items"] = {
        "$ref": "#/components/schemas/person"
    }
    ((_, changes),) = diff_specs(old, new).schemas_changed
    assert changes == [
        "schema 'thing'/properties/tags/items/$ref: added '#/components/schemas/person'",
        "schema 'thing'/properties/tags/items/type: removed 'string'",
    ]


def test_a_new_nullable_is_reported() -> None:
    old = _with_owner_ref()
    new = copy.deepcopy(old)
    new["components"]["schemas"]["thing"]["properties"]["owner"]["nullable"] = True
    ((_, changes),) = diff_specs(old, new).schemas_changed
    assert changes == ["schema 'thing'/properties/owner/nullable: added True"]


def test_a_swapped_response_schema_is_reported() -> None:
    old = _with_owner_ref()
    new = copy.deepcopy(old)
    new["paths"]["/things"]["post"]["responses"]["201"]["content"]["application/json"] = {
        "schema": {"$ref": "#/components/schemas/person"}
    }
    diff = diff_specs(old, new)
    (change,) = diff.operations_changed
    assert change.schema_changes == [
        "response 201/content/application/json/schema/$ref: "
        "'#/components/schemas/thing' -> '#/components/schemas/person'"
    ]
    assert "schema: response 201/content/application/json/schema/$ref" in render_diff(
        diff, old_label="old", new_label="new"
    )


def test_a_changed_request_body_schema_is_reported() -> None:
    old = _with_owner_ref()
    new = copy.deepcopy(old)
    body = new["paths"]["/things"]["post"]["requestBody"]["content"]["application/json"]
    body["schema"]["properties"]["name"]["type"] = "integer"
    (change,) = diff_specs(old, new).operations_changed
    assert change.schema_changes == [
        "body 'application/json'/schema/properties/name/type: 'string' -> 'integer'"
    ]


def test_prose_enum_and_newly_required_changes_stay_out_of_the_catch_all() -> None:
    """What other sections report, and what never changes generated code, is not repeated."""
    old = _with_owner_ref()
    new = copy.deepcopy(old)
    thing = new["components"]["schemas"]["thing"]
    thing["description"] = "a thing"
    thing["properties"]["tags"]["items"]["enum"] = ["a"]
    thing["required"] = ["owner"]
    thing["properties"]["labels"]["required"] = []
    diff = diff_specs(old, new)
    assert diff.schemas_changed == [
        ("thing", ["schema 'thing'/properties/labels/required: no longer required: key"])
    ]
    assert diff.newly_required_fields == [("thing", ["owner"])]
    assert diff.enum_changes == []


def test_a_failed_copy_leaves_the_committed_tree_in_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The committed tree was removed before the copy, so a mid-copy
    failure left no tree at all."""
    import shutil

    committed = _file(tmp_path / "committed" / "client.py")
    generated = _file(tmp_path / "build" / "client.py", "y")
    generated.parent.joinpath("extra.py").write_text("z")

    def failing_copytree(source: Path, target: Path, **kwargs: Any) -> None:
        Path(target).mkdir(parents=True)
        (Path(target) / "client.py").write_text("partial")
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(shutil, "copytree", failing_copytree)
    with pytest.raises(OSError, match="No space left"):
        sync_generated_tree(generated.parent, committed.parent)

    assert committed.read_text(encoding="utf-8") == "x"
    assert sorted(path.name for path in committed.parent.parent.iterdir()) == ["build", "committed"]

    monkeypatch.undo()
    sync_generated_tree(generated.parent, committed.parent)
    assert committed.read_text(encoding="utf-8") == "y"
    assert (committed.parent / "extra.py").exists()
    assert sorted(path.name for path in committed.parent.parent.iterdir()) == ["build", "committed"]


def test_fields_inside_a_removed_or_added_object_are_not_newly_required() -> None:
    new = copy.deepcopy(_SPEC)
    del new["components"]["schemas"]["thing"]["properties"]["owner"]
    new["components"]["schemas"]["thing"]["properties"]["tag"] = {
        "type": "object",
        "required": ["code"],
        "properties": {"code": {}},
    }
    assert diff_specs(_SPEC, new).newly_required_fields == []


# --- generated-code drift -------------------------------------------------


def _file(path: Path, text: str = "x") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_a_facade_that_was_not_generated_is_drift(tmp_path: Path) -> None:
    committed = _file(tmp_path / "committed" / "files.py")
    assert compare_files(tmp_path / "build" / "files_api.py", committed) == [
        "not generated: files_api.py"
    ]


def test_a_facade_missing_on_both_sides_is_drift(tmp_path: Path) -> None:
    differences = compare_files(tmp_path / "a" / "files_api.py", tmp_path / "b" / "files.py")
    assert differences and "neither generated nor committed" in differences[0]


def test_matching_and_changed_facades_keep_their_results(tmp_path: Path) -> None:
    generated = _file(tmp_path / "build" / "files_api.py", "same")
    assert compare_files(generated, _file(tmp_path / "c" / "files.py", "same")) == []
    assert compare_files(generated, _file(tmp_path / "d" / "files.py", "other")) == [
        "changed file: files.py"
    ]
    assert compare_files(generated, tmp_path / "e" / "files.py") == ["missing file: files.py"]


@pytest.mark.parametrize("make_dir", [False, True], ids=["absent", "empty"])
def test_an_absent_or_empty_generated_tree_is_drift(tmp_path: Path, make_dir: bool) -> None:
    generated = tmp_path / "build" / "client"
    if make_dir:
        generated.mkdir(parents=True)
    assert compare_trees(generated, tmp_path / "committed") == [
        "not generated: client is missing or empty"
    ]


def test_sync_keeps_the_committed_tree_when_nothing_was_generated(tmp_path: Path) -> None:
    committed = _file(tmp_path / "committed" / "client.py")
    with pytest.raises(FileNotFoundError, match="nothing synced"):
        sync_generated_tree(tmp_path / "build" / "missing", committed.parent)
    assert committed.exists()
    with pytest.raises(FileNotFoundError, match="nothing synced"):
        sync_generated_file(tmp_path / "build" / "files_api.py", committed)
    assert committed.read_text(encoding="utf-8") == "x"


def test_check_fails_and_names_the_service_when_its_facade_was_not_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    service = SERVICE_SPECS["files"]
    generated_tree = tmp_path / "build" / "files"
    # The freshly generated client matches the committed one byte for byte.
    for path in service.package_dir.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            target = generated_tree / path.relative_to(service.package_dir)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())

    def generate(names: list[str], root: Path) -> list[GeneratedService]:
        return [
            GeneratedService(
                service=service,
                normalized_spec_path=tmp_path / "spec.yaml",
                generator_config_path=tmp_path / "config.yaml",
                generated_output_path=generated_tree,
                facade_output_path=tmp_path / "build" / "files_api.py",  # never written
                removed_internal_operations=0,
                media_type_overrides={},
            )
        ]

    monkeypatch.setattr(_cli, "generate_selected_services", generate)
    monkeypatch.setattr(_cli, "compare_manifest", lambda: [])
    monkeypatch.setattr(_cli, "BUILD_DIR", tmp_path / "artifacts")

    assert _cli.main(["--check", "--service", "files"]) == 1
    assert "files: not generated: files_api.py" in capsys.readouterr().out

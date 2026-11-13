# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``tools.spec_diff`` reports a renamed or retagged operation.

The raw method name comes from the spec's ``operationId`` and the generated
module path from its first tag. The diff keys operations by method and path, so
two specs that differed only in those two fields printed "No differences
found." and an upstream rename of ``client.api.<svc>.<method>`` went unseen.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from tools.spec_diff import diff_specs, main, render_diff, resolve_service_key

_OLD = """
openapi: 3.0.3
info: {title: T, version: "1"}
paths:
  /things:
    get:
      operationId: getThings
      tags: [Things]
      responses: {"200": {description: ok}}
"""

_NEW = """
openapi: 3.0.3
info: {title: T, version: "1"}
paths:
  /things:
    get:
      operationId: listThings
      tags: [Stuff]
      responses: {"200": {description: ok}}
"""


def _render(old: dict, new: dict, **kwargs: str) -> str:
    return render_diff(diff_specs(old, new, **kwargs), old_label="T 1", new_label="T 1")


def test_a_changed_operation_id_is_reported_as_a_breaking_rename() -> None:
    diff = diff_specs(yaml.safe_load(_OLD), yaml.safe_load(_NEW), service="alerts")

    assert not diff.is_empty
    assert diff.has_breaking_renames
    [rename] = diff.operations_renamed
    assert (rename.key, rename.old_method, rename.new_method) == (
        "GET /things",
        "get_things",
        "list_things",
    )

    output = render_diff(diff, old_label="T 1", new_label="T 1")
    assert "No differences found." not in output
    assert "Raw methods renamed, BREAKING (1):" in output
    assert "RENAMED client.api.alerts.get_things -> list_things" in output


def test_a_changed_tag_is_reported_as_a_module_move() -> None:
    old = yaml.safe_load(_OLD)
    new = yaml.safe_load(_OLD)
    new["paths"]["/things"]["get"]["tags"] = ["Stuff And More"]

    diff = diff_specs(old, new)

    assert not diff.is_empty
    assert not diff.has_breaking_renames
    assert diff.operations_renamed == []
    output = render_diff(diff, old_label="T 1", new_label="T 1")
    assert "No differences found." not in output
    assert "Tag changes, informational (1):" in output
    assert "GET /things  moves api/things/ -> api/stuff_and_more/" in output


def test_a_tag_change_renames_an_operation_that_has_no_id() -> None:
    # The generator builds a missing id from the first tag and the path, so
    # here the tag alone decides the method name.
    old = yaml.safe_load(_OLD)
    new = yaml.safe_load(_OLD)
    del old["paths"]["/things"]["get"]["operationId"]
    del new["paths"]["/things"]["get"]["operationId"]
    new["paths"]["/things"]["get"]["tags"] = ["Stuff"]

    output = _render(old, new, service="datahub")

    assert "RENAMED client.api.datahub.things_get_things -> stuff_get_things" in output


def test_an_id_change_the_generator_absorbs_is_not_called_breaking() -> None:
    old = yaml.safe_load(_OLD)
    new = yaml.safe_load(_OLD)
    new["paths"]["/things"]["get"]["operationId"] = "get_things"

    diff = diff_specs(old, new)

    assert not diff.has_breaking_renames
    output = render_diff(diff, old_label="T 1", new_label="T 1")
    assert "No differences found." not in output
    assert "Raw methods renamed, BREAKING (0):" in output
    assert "operationId changed, raw method name unchanged (1):" in output
    assert "operationId: getThings -> get_things" in output


def test_the_service_comes_from_the_registered_title_or_file_name() -> None:
    assert resolve_service_key({"info": {"title": "Data Hub"}}) == "datahub"
    assert resolve_service_key({}, file_names=("svi-alert-v9-openapi.yml",)) == "alerts"
    assert resolve_service_key({"info": {"title": "T"}}) == "<svc>"


def test_cli_prints_the_rename_and_still_exits_zero(tmp_path: Path, capsys) -> None:
    old_path = tmp_path / "a.yml"
    new_path = tmp_path / "b.yml"
    old_path.write_text(_OLD)
    new_path.write_text(_NEW)

    exit_code = main([str(old_path), str(new_path)])

    # The tool is a report. Every breaking diff it prints exits 0.
    assert exit_code == 0
    output = capsys.readouterr().out
    assert "No differences found." not in output
    assert "RENAMED client.api.<svc>.get_things -> list_things" in output
    assert "moves api/things/ -> api/stuff/" in output

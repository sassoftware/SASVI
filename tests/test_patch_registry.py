# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Tests for the post-generation patch registry.

The registry replaces ad-hoc patch orchestration. The contract: every patch
documents itself (id, reason, upstream note), targets are service-scoped, and
failures are loud with triage guidance — never silent skips.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from tools.generate_sdk import PACKAGE_DIR, REGISTRY, SERVICE_SPECS, _patches, main
from tools.generate_sdk._patches import PatchError, run_patches

_REPO_ROOT = Path(__file__).resolve().parent.parent
SERVICES_SASLOGON = SERVICE_SPECS["saslogon"]


def _minimal_saslogon_tree(root: Path) -> None:
    (root / "api").mkdir()
    (root / "types.py").write_text("class Unset:\n    pass\n")
    (root / "errors.py").write_text(
        "from __future__ import annotations\n\n\nclass UnexpectedStatus(Exception):\n"
        "    def __init__(self, status_code: int, content: bytes):\n"
        "        self.status_code = status_code\n"
        "        self.content = content\n\n\n"
        '__all__ = ["UnexpectedStatus"]\n'
    )
    # P-47 refuses a tree with fewer typed optional keys than its floor for the service.
    (root / "models").mkdir()
    (root / "models" / "token.py").write_text(
        "from ..types import UNSET, Unset\n\n\nclass Token:\n    @classmethod\n"
        "    def from_dict(cls, d):\n"
        '        _scope = d.pop("scope", UNSET)\n'
        "        scope: list[str] | Unset = UNSET\n"
        '        _links = d.pop("links", UNSET)\n'
        "        links: list[str] | Unset = UNSET\n"
        "        return cls()\n"
    )


def test_registry_entries_are_well_formed() -> None:
    ids = [patch.id for patch in REGISTRY]
    assert ids == sorted(ids), "registry must stay in id order"
    assert len(ids) == len(set(ids)), "patch ids must be unique"
    for patch in REGISTRY:
        assert re.fullmatch(r"P-\d{2}", patch.id), patch.id
        assert patch.reason.strip(), f"{patch.id} is missing a reason"
        assert patch.upstream_note.strip(), f"{patch.id} is missing an upstream note"
        assert set(patch.services) <= set(SERVICE_SPECS), (
            f"{patch.id} names unknown services {patch.services!r}"
        )
        if not patch.targets:
            # Whole-tree patches must be deliberate: P-01 adds the __future__
            # import, P-46 guards response parsing, P-47 rewrites every
            # enum check and typed optional key to tolerate drift.
            assert patch.id in {"P-01", "P-46", "P-47"}, (
                f"{patch.id} declares no targets; whole-tree patches need review"
            )


def test_registry_targets_exist_in_committed_generated_trees() -> None:
    """Cheap drift guard: every patch target must exist in the committed
    generated output. If a regeneration removes a target, this fails before
    anyone hits the loud PatchError during the next generation run."""

    for patch in REGISTRY:
        for service_key in patch.services:
            service_dir = PACKAGE_DIR / service_key
            for target in patch.targets:
                assert (service_dir / target).is_file(), (
                    f"{patch.id}: target {target} not found in committed "
                    f"_generated/{service_key} tree"
                )


def test_run_patches_fails_loudly_on_missing_target(tmp_path: Path) -> None:
    # A tree without the patch's target is what a spec version bump that renames
    # files looks like. It holds one module so the whole-tree P-01 has work to do.
    (tmp_path / "client.py").write_text("VALUE = 1\n")
    with pytest.raises(PatchError) as excinfo:
        run_patches(tmp_path, SERVICE_SPECS["datahub"])

    message = str(excinfo.value)
    assert "Patch P-02" in message
    assert "Why this patch exists:" in message
    assert "new spec version" in message
    assert "Api-Version-Updates.md#patch-failures" in message


def test_run_patches_wraps_layout_errors_with_guidance(tmp_path: Path) -> None:
    # Provide the P-02 target with a layout the patch cannot recognize: the
    # internal ValueError must surface as a PatchError with triage guidance.
    target = tmp_path / "models" / "sheet_cell_type.py"
    target.parent.mkdir(parents=True)
    target.write_text("def check_sheet_cell_type(value):\n    return value\n")

    with pytest.raises(PatchError) as excinfo:
        run_patches(tmp_path, SERVICE_SPECS["datahub"])

    message = str(excinfo.value)
    assert "Patch P-02" in message
    assert "Unexpected enum check layout" in message
    assert "Api-Version-Updates.md#patch-failures" in message


def test_run_patches_reports_applied_summary(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    # The saslogon service has only the whole-tree patches, so a minimal tree
    # applies cleanly and reports all three.
    _minimal_saslogon_tree(tmp_path)
    applied = run_patches(tmp_path, SERVICE_SPECS["saslogon"])

    assert [patch.id for patch in applied] == ["P-01", "P-46", "P-47"]
    assert "saslogon: applied 3 patches (P-01, P-46, P-47)" in capsys.readouterr().out


def test_list_patches_prints_registry_and_generates_nothing(
    capsys: pytest.CaptureFixture,
) -> None:
    exit_code = main(["--list-patches"])

    assert exit_code == 0
    output = capsys.readouterr().out
    for patch in REGISTRY:
        assert patch.id in output
    assert "| ID | Services | Targets | Reason | Upstream note |" in output


def test_a_patch_that_changes_nothing_is_reported_as_obsolete(tmp_path: Path) -> None:
    """Upstream shipped the fix, so the patch must leave the registry."""
    _minimal_saslogon_tree(tmp_path)
    run_patches(tmp_path, SERVICE_SPECS["saslogon"])

    # The tree now already carries every fix, which is what freshly generated
    # code looks like once upstream has corrected the spec or the generator.
    with pytest.raises(PatchError) as excinfo:
        run_patches(tmp_path, SERVICE_SPECS["saslogon"])

    message = str(excinfo.value)
    assert "Patch P-01 (saslogon)" in message
    assert "changed nothing" in message
    assert "Delete the patch from REGISTRY" in message
    assert "Api-Version-Updates.md#patch-failures" in message


def test_rerunning_the_registry_is_allowed_when_asked_for(tmp_path: Path) -> None:
    _minimal_saslogon_tree(tmp_path)
    run_patches(tmp_path, SERVICE_SPECS["saslogon"])

    applied = run_patches(tmp_path, SERVICE_SPECS["saslogon"], allow_noop=True)

    assert [patch.id for patch in applied] == ["P-01", "P-46", "P-47"]


def test_an_enum_value_upstream_already_added_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``add_enum_value`` returns early when the value is there already."""
    add_value = next(patch for patch in REGISTRY if patch.id == "P-04")
    service_dir = PACKAGE_DIR / "datahub"
    for target in add_value.targets:
        destination = tmp_path / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        # The committed tree is the patched tree, so the value is present.
        destination.write_text((service_dir / target).read_text())

    monkeypatch.setattr(_patches, "REGISTRY", (add_value,))
    with pytest.raises(PatchError, match="changed nothing"):
        run_patches(tmp_path, SERVICE_SPECS["datahub"])


def test_tolerance_patch_runs_after_the_patches_whose_output_it_rewrites() -> None:
    """P-47 must see the P-02/P-03 enum checks and the P-46 error module.

    Patches registered after it (P-48 onward) only rewrite request
    building, which P-47 does not touch.
    """
    ids = [patch.id for patch in REGISTRY]
    position = ids.index("P-47")
    assert position > max(ids.index(earlier) for earlier in ("P-02", "P-03", "P-46"))
    tolerance = REGISTRY[position]
    assert tolerance.needs_service, "the SAS Logon tree must not record a parse reason"
    assert tolerance.services == ()


def test_tolerance_patch_rejects_an_enum_check_it_cannot_rewrite(tmp_path: Path) -> None:
    """A check_* left raising would bring the whole-response failure back."""
    _minimal_saslogon_tree(tmp_path)
    (tmp_path / "models" / "shape.py").write_text(
        "from typing import Literal, cast\n\n"
        'Shape = Literal["circle"]\n\n'
        'SHAPE_VALUES: set[Shape] = {"circle"}\n\n\n'
        "def check_shape(value: str) -> Shape:\n"
        "    if value in SHAPE_VALUES:\n"
        "        return cast(Shape, value)\n"
        '    raise TypeError(f"a new upstream message {value!r}")\n'
    )

    with pytest.raises(PatchError, match=r"Patch P-47 \(saslogon\).*Unexpected enum check layout"):
        run_patches(tmp_path, SERVICES_SASLOGON)


def test_tolerance_patch_rejects_a_tree_below_its_floor(tmp_path: Path) -> None:
    """A from_dict layout change must not shrink the rewrite to nothing."""
    _minimal_saslogon_tree(tmp_path)
    (tmp_path / "models" / "token.py").write_text("class Token:\n    pass\n")

    with pytest.raises(PatchError, match="below the floors"):
        run_patches(tmp_path, SERVICES_SASLOGON)


def test_sas_logon_parse_failures_carry_no_reason(tmp_path: Path) -> None:
    """Hard rule 4: the exception text can quote a token out of the response body."""
    _minimal_saslogon_tree(tmp_path)
    run_patches(tmp_path, SERVICES_SASLOGON)
    saslogon = (tmp_path / "errors.py").read_text()
    assert "model_path=_model_path(exc)" in saslogon
    assert "reason=f" not in saslogon

    other = tmp_path / "other"
    other.mkdir()
    _minimal_saslogon_tree(other)
    _patches.add_future_annotations_imports(other)
    _patches.guard_generated_parsing(other)
    _patches.tolerate_response_drift(other, "transport", enforce_floors=False)
    assert 'reason=f"{type(exc).__name__}: {exc}"[:300]' in (other / "errors.py").read_text()


_WITH_HEADERS = """def _get_kwargs() -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {"method": "post", "url": "/x"}

    _kwargs["headers"] = headers
    return _kwargs
"""

_WITHOUT_HEADERS = """def _get_kwargs() -> dict[str, Any]:
    _kwargs: dict[str, Any] = {"method": "delete", "url": "/x"}

    return _kwargs
"""


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (_WITH_HEADERS, '    headers["Accept"] = "application/json"\n'),
        (_WITHOUT_HEADERS, '    _kwargs["headers"] = {"Accept": "application/json"}\n'),
    ],
)
def test_add_default_accept_header_handles_both_generated_layouts(
    tmp_path: Path, source: str, expected: str
) -> None:
    """An operation with no header parameters builds no headers dict."""
    from tools.generate_sdk._patches import add_default_accept_header

    (tmp_path / "op.py").write_text(source)
    add_default_accept_header(tmp_path, relative_path="op.py", accept_header="application/json")
    patched = (tmp_path / "op.py").read_text()
    assert expected in patched
    namespace: dict[str, Any] = {"Any": Any}
    exec(compile(patched, "op.py", "exec"), namespace)  # noqa: S102 - our own fixture
    assert namespace["_get_kwargs"]()["headers"] == {"Accept": "application/json"}


def test_add_default_accept_header_refuses_an_unknown_layout(tmp_path: Path) -> None:
    from tools.generate_sdk._patches import add_default_accept_header

    (tmp_path / "op.py").write_text("def _get_kwargs():\n    return {}\n")
    with pytest.raises(ValueError, match="Unexpected generated headers layout"):
        add_default_accept_header(tmp_path, relative_path="op.py", accept_header="x")


def test_keep_declared_content_type_lets_the_header_parameter_win(tmp_path: Path) -> None:
    """The body's media type became a default, not an overwrite."""
    from tools.generate_sdk._patches import keep_declared_content_type

    source = (
        "def _get_kwargs(content_type):\n"
        "    headers = {}\n"
        "    if content_type:\n"
        '        headers["Content-Type"] = content_type\n'
        '    headers["Content-Type"] = "*/*"\n'
        "    return headers\n"
    )
    (tmp_path / "op.py").write_text(source)
    keep_declared_content_type(tmp_path, relative_path="op.py")
    namespace: dict[str, Any] = {}
    exec(compile((tmp_path / "op.py").read_text(), "op.py", "exec"), namespace)  # noqa: S102
    assert namespace["_get_kwargs"]("application/pdf") == {"Content-Type": "application/pdf"}
    assert namespace["_get_kwargs"](None) == {"Content-Type": "*/*"}
    with pytest.raises(ValueError, match="Unexpected"):
        keep_declared_content_type(tmp_path, relative_path="op.py")


def test_strip_path_fragment_removes_only_the_named_fragment(tmp_path: Path) -> None:
    """The fragment the spec uses to list two uploads on one path."""
    from tools.generate_sdk._patches import strip_path_fragment

    (tmp_path / "op.py").write_text('_kwargs = {\n    "url": "/files#rawUpload",\n}\n')
    strip_path_fragment(tmp_path, relative_path="op.py", path="/files#rawUpload")
    assert '"url": "/files",' in (tmp_path / "op.py").read_text()
    with pytest.raises(ValueError, match="Unexpected url layout"):
        strip_path_fragment(tmp_path, relative_path="op.py", path="/files#rawUpload")

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The public names and signatures are recorded, and a break needs a changelog entry.

Nothing recorded the SDK's public surface, so a renamed keyword, a dropped
method or a name that fell out of ``__all__`` passed the gate. These tests run
``tools.api_snapshot --check`` in-process, require every entry removed or
changed since the released baseline to be named under "Unreleased" in
``CHANGELOG.md``, and unit-test the differ on small fixtures.
"""

from __future__ import annotations

import enum
import json
import pathlib
from typing import Any, Literal, Optional, Union

import pytest
import yaml

from tools import api_snapshot

_ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_the_recorded_snapshot_matches_the_code(capsys: pytest.CaptureFixture[str]) -> None:
    status = api_snapshot.check()
    assert status == 0, capsys.readouterr().out


def test_the_file_on_disk_is_what_write_would_produce() -> None:
    """Sorted and indented, so a hand edit or a re-sorted file does not pass."""
    assert api_snapshot.SNAPSHOT.read_text(encoding="utf-8") == api_snapshot.dumps(
        api_snapshot.build_snapshot()
    )


def test_a_break_since_the_baseline_is_named_in_the_changelog() -> None:
    baseline = json.loads(api_snapshot.BASELINE.read_text(encoding="utf-8"))
    recorded = json.loads(api_snapshot.SNAPSHOT.read_text(encoding="utf-8"))
    difference = api_snapshot.diff(baseline, recorded)
    unreleased = api_snapshot.unreleased_section(
        (_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    )
    missing = api_snapshot.unmentioned(difference.breaking, unreleased)
    assert not missing, (
        "These public entries were removed or changed since the released baseline and "
        "'Unreleased' in CHANGELOG.md does not name them. Name each one (for example "
        "`Document.update`), or cover a wholesale change with a wildcard such as "
        "`sasvi.api.AlertsAPI.*`:\n  " + "\n  ".join(missing)
    )


def test_the_snapshot_covers_the_three_sections() -> None:
    recorded = json.loads(api_snapshot.SNAPSHOT.read_text(encoding="utf-8"))
    assert set(recorded["modules"]) == set(api_snapshot.PUBLIC_MODULES)
    document = recorded["modules"]["sasvi.documents"]["Document"]
    assert document["kind"] == "class"
    assert document["members"]["update"].startswith("(self")
    assert recorded["modules"]["sasvi.documents"]["DocumentCollection"]["members"]["create_async"]
    conflict = recorded["modules"]["sasvi.errors"]["DocumentConflictError"]
    assert conflict["bases"] == ["DocumentOperationError", "ConflictError"]
    assert "get_alert" in recorded["facades"]["AlertsAPI"]
    assert "EnrichedDocument" in recorded["types"]["datahub"]
    assert {"File", "FileModel", "UNSET"} <= set(recorded["types"]["datahub"])
    assert "models" not in recorded
    text = api_snapshot.SNAPSHOT.read_text(encoding="utf-8")
    assert " at 0x" not in text
    assert "typing.Union" not in text


def test_every_module_in_the_api_reference_is_in_the_snapshot() -> None:
    """A documented import path the snapshot never recorded.

    ``sasvi.insights``, ``sasvi.handles``, ``sasvi.values``, ``sasvi.entities`` and
    ``sasvi.documents.workspaces`` are in pydoc-markdown.yml and in the Guides, but
    ``PUBLIC_MODULES`` left them out, so renaming an ``InsightCell`` keyword passed
    ``--check``. Every non-underscore entry of the reference config is pinned here.
    """
    config = yaml.safe_load((_ROOT / "pydoc-markdown.yml").read_text(encoding="utf-8"))
    documented = {
        name
        for loader in config["loaders"]
        for key in ("modules", "packages")
        for name in loader.get(key) or ()
        if not any(part.startswith("_") for part in name.split("."))
    }
    missing = sorted(documented - set(api_snapshot.PUBLIC_MODULES))
    assert not missing, f"in pydoc-markdown.yml but not in api_snapshot.PUBLIC_MODULES: {missing}"
    for module_name in (
        "sasvi.insights",
        "sasvi.handles",
        "sasvi.values",
        "sasvi.entities",
        "sasvi.documents.workspaces",
    ):
        assert module_name in api_snapshot.PUBLIC_MODULES
    recorded = json.loads(api_snapshot.SNAPSHOT.read_text(encoding="utf-8"))
    assert "InsightCell" in recorded["modules"]["sasvi.insights"]
    assert "raw_get" in recorded["modules"]["sasvi.handles"]
    assert "WorkspacesManager" in recorded["modules"]["sasvi.documents.workspaces"]


class _WithExit:
    def __enter__(self) -> _WithExit:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def __iter__(self) -> list[int]:  # type: ignore[override]
        return []

    def __len__(self) -> int:
        return 0

    def _private(self) -> None:
        return None


def test_own_dunders_are_recorded_so_a_dropped_exit_is_a_difference() -> None:
    """Removing ``SVIClient.__exit__`` was "no difference".

    ``describe_class`` skipped every underscore name but ``__init__``. A dunder the
    SDK defines itself is part of the contract (``with SVIClient(...)``,
    ``len(results)``, ``for hit in results``), so it is recorded; a private helper
    still is not.
    """
    import sasvi
    from sasvi.search import SearchResults

    client = api_snapshot.describe_class(sasvi.SVIClient)["members"]
    assert "__enter__" in client and "__exit__" in client
    results = api_snapshot.describe_class(SearchResults)["members"]
    assert "__iter__" in results and "__len__" in results
    recorded = json.loads(api_snapshot.SNAPSHOT.read_text(encoding="utf-8"))
    members = recorded["modules"]["sasvi"]["SVIClient"]["members"]
    assert "__exit__" in members
    without_exit = api_snapshot.build_snapshot()
    del without_exit["modules"]["sasvi"]["SVIClient"]["members"]["__exit__"]
    difference = api_snapshot.diff(recorded, without_exit)
    assert difference.breaking == ["sasvi.SVIClient.__exit__"]


def test_only_dunders_the_sdk_defines_itself_are_recorded() -> None:
    """A synthesised ``__eq__`` or a standard-library helper stays out.

    The test class is not under ``src/sasvi``, so even its own ``__exit__`` is not
    recorded; a dataclass's generated ``__eq__``/``__repr__`` and an enum's
    inherited helpers would otherwise enter the file with a rendering that
    differs between Python versions.
    """
    import dataclasses

    members = api_snapshot.describe_class(_WithExit)["members"]
    assert "__exit__" not in members and "_private" not in members

    @dataclasses.dataclass
    class Point:
        x: int

    assert "__eq__" not in api_snapshot.describe_class(Point)["members"]
    assert api_snapshot._is_own_dunder("__init__", _WithExit.__init__) is False
    assert api_snapshot._is_own_dunder("_private", _WithExit._private) is False
    text = api_snapshot.SNAPSHOT.read_text(encoding="utf-8")
    assert "__replace__" not in text
    assert str(api_snapshot.ROOT) not in text


# ---------------------------------------------------------------------------
# The differ, on small fixtures
# ---------------------------------------------------------------------------


def _surface(members: dict[str, str], *, types: list[str] | None = None) -> dict[str, Any]:
    return {
        "modules": {
            "sasvi.documents": {
                "Document": {"kind": "class", "bases": ["RawBackedHandle"], "members": members}
            }
        },
        "facades": {"AlertsAPI": {"get_alert": "(self, *, alert_id: str) -> AlertRep"}},
        "types": {"alerts": types if types is not None else ["AlertRep"]},
    }


def test_a_removed_name_is_reported_and_breaks() -> None:
    before = _surface({"update": "(self) -> Document", "delete": "(self) -> None"})
    after = _surface({"update": "(self) -> Document"})
    difference = api_snapshot.diff(before, after)
    assert difference
    assert difference.removed == {"sasvi.documents.Document.delete": "(self) -> None"}
    assert not difference.added
    assert not difference.changed
    assert difference.breaking == ["sasvi.documents.Document.delete"]
    assert "removed  sasvi.documents.Document.delete" in difference.render()


def test_a_changed_signature_is_reported_with_both_forms() -> None:
    before = _surface({"update": "(self, mapping: dict) -> Document"})
    after = _surface({"update": "(self, *, mapping: dict) -> Document"})
    difference = api_snapshot.diff(before, after)
    assert difference.changed == {
        "sasvi.documents.Document.update": (
            "(self, mapping: dict) -> Document",
            "(self, *, mapping: dict) -> Document",
        )
    }
    rendered = difference.render()
    assert "was  (self, mapping: dict) -> Document" in rendered
    assert "now  (self, *, mapping: dict) -> Document" in rendered
    assert difference.breaking == ["sasvi.documents.Document.update"]


def test_an_added_name_is_reported_and_breaks_nothing() -> None:
    before = _surface({"update": "(self) -> Document"})
    after = _surface(
        {"update": "(self) -> Document", "clear": "(self) -> None"}, types=["AlertRep", "NewRep"]
    )
    difference = api_snapshot.diff(before, after)
    assert difference
    assert set(difference.added) == {"sasvi.documents.Document.clear", "sasvi.types.alerts.NewRep"}
    assert difference.breaking == []


def test_a_baseline_models_section_is_read_as_the_old_package() -> None:
    # A baseline cut before 1.0 records the models under ``sasvi.models``. Moving
    # them to ``sasvi.types`` removes those paths, and the diff has to say so.
    before = {**_surface({}), "models": {"alerts": ["AlertRep"]}}
    difference = api_snapshot.diff(before, _surface({}))
    assert difference.removed == {"sasvi.models.alerts.AlertRep": "model"}
    assert difference.breaking == ["sasvi.models.alerts.AlertRep"]
    assert api_snapshot.unmentioned(difference.breaking, "Removed `sasvi.models.*`.") == []


def test_a_changed_base_is_a_change_of_the_class_entry() -> None:
    before = _surface({})
    after = _surface({})
    after["modules"]["sasvi.documents"]["Document"]["bases"] = ["object"]
    assert list(api_snapshot.diff(before, after).changed) == ["sasvi.documents.Document"]


def test_identical_surfaces_have_no_difference() -> None:
    assert not api_snapshot.diff(_surface({"a": "()"}), _surface({"a": "()"}))


def test_check_fails_on_a_difference_and_prints_it(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    recorded = api_snapshot.build_snapshot()
    del recorded["modules"]["sasvi.documents"]["Document"]["members"]["update"]
    recorded["facades"]["AlertsAPI"]["gone_method"] = "(self) -> None"
    path = tmp_path / "public_api.json"
    path.write_text(api_snapshot.dumps(recorded), encoding="utf-8")
    assert api_snapshot.check(path) == 1
    output = capsys.readouterr().out
    assert "added    sasvi.documents.Document.update" in output
    assert "removed  sasvi.api.AlertsAPI.gone_method" in output
    assert api_snapshot.check(tmp_path / "absent.json") == 1


@pytest.mark.parametrize(
    ("path", "text", "named"),
    [
        ("sasvi.documents.Document.update", "`Document.update` now takes keywords.", True),
        ("sasvi.documents.Document.update", "`sasvi.documents.Document.update` changed.", True),
        ("sasvi.documents.Document.update", "`Document.update_async` changed.", False),
        ("sasvi.documents.Document.update", "An update to the documents.", False),
        ("sasvi.documents.Document", "`Document` lost a base.", True),
        ("sasvi.documents.Document", "`DocumentCollection` changed.", False),
        ("sasvi.api.AlertsAPI.get_alert", "`get_alert` takes `alert_id`.", True),
        ("sasvi.api.AlertsAPI.get_alert", "Regenerated: `sasvi.api.AlertsAPI.*`.", True),
        ("sasvi.api.AlertsAPI.get_alert", "Regenerated: `sasvi.api.*`.", True),
        ("sasvi.api.AlertsAPI.get_alert", "Regenerated: `sasvi.api.FilesAPI.*`.", False),
        ("sasvi.models.alerts.AlertRep", "`AlertRep` is gone.", True),
        ("sasvi.types.datahub.FileModel", "`FileModel` is gone.", True),
        ("sasvi.types.datahub.FileModel", "`File` is gone.", False),
        ("sasvi.types.FieldValue.value", "`value` is gone.", False),
        ("sasvi.documents.Document.__init__", "`Document(...)` takes a runtime.", True),
        ("sasvi.documents.Document.__init__", "`Documents` changed.", False),
    ],
)
def test_what_counts_as_naming_an_entry(path: str, text: str, named: bool) -> None:
    assert (api_snapshot.unmentioned([path], text) == []) is named


def test_only_the_unreleased_section_is_read() -> None:
    changelog = (
        "# Changelog\n\n## Unreleased\n\n`Document.update`\n\n## 0.1.0\n\n`Document.delete`\n"
    )
    section = api_snapshot.unreleased_section(changelog)
    assert "Document.update" in section
    assert "Document.delete" not in section
    assert api_snapshot.unreleased_section("# Changelog\n") == ""


# ---------------------------------------------------------------------------
# Rendering that must not depend on the Python version
# ---------------------------------------------------------------------------


class _Colour(enum.Enum):
    RED = "red"


class _Unset:
    pass


_Unset.__name__ = "Unset"


def _sample(
    a: int,
    /,
    b: Optional[str] = None,  # noqa: UP045 - the old spelling is the point
    *args: int,
    c: Union[int, str] = 3,  # noqa: UP007
    d: Literal["x", "y"] = "x",
    e: Any = _Unset(),  # noqa: B008
    f: _Colour = _Colour.RED,
    g: object = object(),  # noqa: B008
    **kwargs: bool,
) -> list[int]:
    return []


def test_a_signature_renders_without_version_specific_reprs() -> None:
    # This module has ``from __future__ import annotations``, so the annotations are
    # the compiler's strings (it writes ``'x'`` for ``"x"``) and come back unchanged.
    # The defaults are objects and go through the renderer.
    assert api_snapshot.render_signature(_sample) == (
        "(a: int, /, b: Optional[str] = None, *args: int, c: Union[int, str] = 3, "
        "d: Literal['x', 'y'] = 'x', e: Any = UNSET, f: _Colour = _Colour.RED, "
        "g: object = <object>, **kwargs: bool) -> list[int]"
    )


def test_annotation_objects_render_the_same_on_every_version() -> None:
    assert api_snapshot.render_annotation(Optional[str]) == "str | None"  # noqa: UP045
    assert api_snapshot.render_annotation(Union[int, str]) == "int | str"  # noqa: UP007
    assert api_snapshot.render_annotation(int | None) == "int | None"
    assert api_snapshot.render_annotation(Literal["a", 1]) == "Literal['a', 1]"
    assert api_snapshot.render_annotation(dict[str, list[int]]) == "dict[str, list[int]]"
    assert api_snapshot.render_default(frozenset({2, 1})) == "frozenset({1, 2})"
    assert api_snapshot.render_default((1,)) == "(1,)"
    assert api_snapshot.render_default(_sample) == "_sample"

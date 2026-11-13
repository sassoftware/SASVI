# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Inventory of the sync-only methods on the objects the async API returns.

``website/docs/Guides/async.md`` said documents, alerts, search and workflows had async
twins on their hot paths while hydration, the disposition listing and both
``current_tasks`` methods had none. Nothing compared that sentence to the code.

This module computes, for every class an ``_async`` call can hand back, the
public methods that have no ``_async`` sibling and are not known to be pure. It
compares the result to ``tests/snapshots/async_sync_only.json`` and compares the
block between the ``async-inventory`` markers in the guide to a rendering of
that snapshot. A new sync-only method, a new twin or an edit to the block fails
here until all three agree.

"Performs I/O" cannot be decided by introspection, so the rule is: a public
method that is not a property, has no ``_async`` sibling and is not in
``PURE_METHODS`` counts as sync-only I/O. ``PURE_METHODS`` gives a reason per
entry, and a stale entry fails.

Run ``python tests/test_async_inventory.py --write`` to regenerate the snapshot
and the guide block after a deliberate change.
"""

from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "tests" / "snapshots" / "async_sync_only.json"
GUIDE = ROOT / "website" / "docs" / "Guides" / "async.md"
START = "<!-- async-inventory:start -->"
END = "<!-- async-inventory:end -->"

# Methods that never touch the network. ``*.name`` covers every inventoried
# class, ``Class.name`` covers one.
PURE_METHODS: dict[str, str] = {
    "*.to_dict": "Serializes the snapshot the object already holds.",
    "*.raw_dict": "Copies the raw payload the object already holds.",
    "Alert.alert_raw_dict": "Copies the Alerts-service payload the alert already holds.",
    "Document.get_field": "Reads the loaded field mapping.",
    "Document.require_field": "Reads the loaded field mapping.",
    "ChildDocument.get_field": "Reads the loaded field mapping.",
    "ChildDocument.require_field": "Reads the loaded field mapping.",
    "WorkflowTask.action": "Looks an action up in the loaded task payload.",
    "SearchHit.get": "Mapping access to the fields the search returned.",
    "SearchHit.keys": "Mapping access to the fields the search returned.",
    "SearchHit.values": "Mapping access to the fields the search returned.",
    "SearchHit.items": "Mapping access to the fields the search returned.",
    "SearchHit.to_ref": "Builds a reference from the hit's own type and id.",
    "SearchResults.to_refs": "Builds references from the hits already on the page.",
    "ChildrenManager.of": "Returns a collection bound to a child type. It sends nothing.",
}


def inventoried_classes() -> list[type]:
    """Return every class an ``_async`` call can hand back to a caller."""
    from sasvi.admin.service import AlertDispositionOption
    from sasvi.alerts import Alert
    from sasvi.alerts._alert import AlertingEvent
    from sasvi.alerts._records import ProductivityRatingOption
    from sasvi.alerts._scenario_events import ScenarioFiredEvent, ScenarioFiredEventsManager
    from sasvi.documents import ChildDocument, Document
    from sasvi.documents import _children as children
    from sasvi.documents import _managers as managers
    from sasvi.documents.insights import InsightsManager
    from sasvi.documents.workspaces import WorkspacesManager
    from sasvi.reference_lists.service import ReferenceListItemsManager, ReferenceListRecord
    from sasvi.search.results import (
        PathResult,
        PathResults,
        SearchHit,
        SearchResultRef,
        SearchResults,
    )
    from sasvi.workflows.service import WorkflowInstance, WorkflowTask

    return [
        Document,
        ChildDocument,
        Alert,
        AlertingEvent,
        ScenarioFiredEvent,
        # ``alert.scenario_fired_events`` and ``event.productivity_options()``
        # hand these back, and both send requests synchronously, but neither was
        # listed, so the guide's "cannot go stale" table omitted them.
        ScenarioFiredEventsManager,
        ProductivityRatingOption,
        AlertDispositionOption,
        WorkflowTask,
        WorkflowInstance,
        # The reference-list record and its items manager were missing,
        # so the sync-only mutators never reached the snapshot or the guide.
        ReferenceListRecord,
        ReferenceListItemsManager,
        SearchHit,
        SearchResultRef,
        SearchResults,
        PathResult,
        PathResults,
        managers.CommentsManager,
        managers.AttachmentsManager,
        managers.ImagesManager,
        InsightsManager,
        WorkspacesManager,
        managers.RelationshipsManager,
        managers.ConditionsManager,
        managers.HistoryManager,
        children.ChildrenManager,
        children.ChildDocumentCollection,
        managers.ChildHistoryManager,
        managers.ChildImagesManager,
    ]


def twinless_methods(cls: type, *, skip_bases: tuple[type, ...] = ()) -> list[str]:
    """Return the public non-property methods of ``cls`` with no ``_async`` sibling.

    A method defined on one of ``skip_bases`` is left to that class's own entry.
    """
    names: list[str] = []
    for name in dir(cls):
        if name.startswith("_") or name.endswith("_async"):
            continue
        member = inspect.getattr_static(cls, name)
        if isinstance(member, property):
            continue
        if isinstance(member, (staticmethod, classmethod)):
            member = member.__func__
        if not inspect.isfunction(member):
            continue
        if hasattr(cls, f"{name}_async"):
            continue
        owner = next(base for base in cls.__mro__ if name in vars(base))
        if owner is not cls and issubclass(owner, skip_bases):
            continue
        names.append(name)
    return names


def _is_pure(cls: type, name: str) -> bool:
    return f"*.{name}" in PURE_METHODS or f"{cls.__name__}.{name}" in PURE_METHODS


def compute_inventory() -> dict[str, list[str]]:
    """Return ``{class name: sync-only methods}`` for every inventoried class."""
    classes = inventoried_classes()
    inventory: dict[str, list[str]] = {}
    for cls in classes:
        others = tuple(other for other in classes if other is not cls)
        names = [n for n in twinless_methods(cls, skip_bases=others) if not _is_pure(cls, n)]
        if names:
            inventory[cls.__name__] = sorted(names)
    return inventory


def render_block(inventory: dict[str, list[str]]) -> str:
    """Render the guide block for an inventory."""
    lines = ["| Object | Sync-only methods |", "| --- | --- |"]
    for class_name, names in inventory.items():
        lines.append(f"| `{class_name}` | {', '.join(f'`{name}`' for name in names)} |")
    return "\n".join(lines)


def _guide_block(text: str) -> str:
    assert text.count(START) == 1, f"{GUIDE} needs exactly one {START} marker"
    assert text.count(END) == 1, f"{GUIDE} needs exactly one {END} marker"
    return text.split(START, 1)[1].split(END, 1)[0].strip("\n")


def test_the_sync_only_inventory_matches_the_checked_in_list() -> None:
    expected = json.loads(SNAPSHOT.read_text(encoding="utf-8"))

    assert compute_inventory() == expected, (
        "The sync-only methods on the objects the async API returns changed. Add the "
        "_async twin, or list a pure method in PURE_METHODS with a reason, or run "
        "`python tests/test_async_inventory.py --write` and review the guide."
    )


def test_the_guide_block_is_the_rendered_inventory() -> None:
    expected = json.loads(SNAPSHOT.read_text(encoding="utf-8"))

    assert _guide_block(GUIDE.read_text(encoding="utf-8")) == render_block(expected), (
        "website/docs/Guides/async.md drifted from tests/snapshots/async_sync_only.json. "
        "Run `python tests/test_async_inventory.py --write`."
    )


def test_every_pure_method_entry_still_names_a_twinless_method() -> None:
    classes = inventoried_classes()
    twinless = {(cls.__name__, name) for cls in classes for name in twinless_methods(cls)}
    stale = []
    for key, reason in PURE_METHODS.items():
        class_name, name = key.split(".", 1)
        hit = any(n == name and class_name in ("*", c) for c, n in twinless)
        if not hit or not reason.strip():
            stale.append(key)

    assert stale == []


def test_the_methods_that_gained_async_twins_are_off_the_list() -> None:
    inventory = compute_inventory()

    assert "hydrate" not in inventory.get("SearchHit", [])
    assert "SearchResultRef" not in inventory
    assert "SearchResults" not in inventory
    assert "disposition_options" not in inventory.get("Alert", [])
    assert "current_alerting_event" not in inventory.get("Alert", [])
    assert "WorkflowInstance" not in inventory
    assert "current_tasks" not in inventory.get("Document", [])


def test_the_rule_reports_a_method_that_loses_its_twin() -> None:
    class Base:
        def shared(self) -> None: ...

    class Handle(Base):
        value = 1

        @property
        def label(self) -> str:
            return ""

        def fetch(self) -> None: ...

        async def fetch_async(self) -> None: ...

        def lonely(self) -> None: ...

        def _private(self) -> None: ...

    assert twinless_methods(Handle) == ["lonely", "shared"]
    assert twinless_methods(Handle, skip_bases=(Base,)) == ["lonely"]


def _write() -> None:
    inventory = compute_inventory()
    SNAPSHOT.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    text = GUIDE.read_text(encoding="utf-8")
    head, rest = text.split(START, 1)
    tail = rest.split(END, 1)[1]
    GUIDE.write_text(f"{head}{START}\n{render_block(inventory)}\n{END}{tail}", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] != ["--write"]:
        raise SystemExit("usage: python tests/test_async_inventory.py --write")
    _write()

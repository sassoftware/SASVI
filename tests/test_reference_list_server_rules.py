# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Reference lists against the rules Data Hub applies to a write.

Observed on Stable 2026.10. A list that sorts alphabetically takes no display
index but 0 (400 DH6153). The label and description come from
``localizedLabels`` and ``localizedDescriptions``; the plain keys of a write are
ignored, and a missing label is made from the name or the code. The tenant below
does the same.
"""

from __future__ import annotations

import json
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import AdminOperationError
from sasvi.reference_lists import ReferenceListItemInput
from tests import shared_loop

pytestmark = pytest.mark.parametrize("run_async", [False, True], ids=["sync", "async"])


class _Tenant:
    """A Data Hub with one list, showing labels in ``locale``."""

    def __init__(self, locale: str = "en-US") -> None:
        self.locale = locale
        self.state: dict[str, Any] = {}
        self.next_id = 0

    def _stored(self, key: str, body: dict[str, Any], default: str | None) -> list[dict[str, Any]]:
        name = {"localizedLabels": "label", "localizedDescriptions": "description"}[key]
        entries = [dict(entry) for entry in body.get(key) or ()]
        if not entries and default is not None:
            entries = [{"localeCd": self.locale, name: default}]
        for entry in entries:
            self.next_id += 1
            entry.setdefault("id", self.next_id)
        return entries

    def _store(self, body: dict[str, Any], identity: str) -> dict[str, Any]:
        stored = {k: v for k, v in body.items() if k not in ("label", "description")}
        default = identity.replace("_", " ").title()
        stored["localizedLabels"] = self._stored("localizedLabels", body, default)
        stored["localizedDescriptions"] = self._stored("localizedDescriptions", body, None)
        for key, name in (("localizedLabels", "label"), ("localizedDescriptions", "description")):
            shown = [e for e in stored[key] if e["localeCd"] == self.locale] or stored[key]
            if shown:
                stored[name] = shown[0][name]
        return stored

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        if request.method == "GET":
            return httpx2.Response(200, json=self.state, headers={"ETag": "v1"})
        body = json.loads(request.content)
        items = body.get("items") or []
        if body["alphabeticalSort"] and any(item["displayIndex"] for item in items):
            return httpx2.Response(400, json={"errorCode": "DH6153", "message": "display index"})
        self.state = {**self._store(body, body["name"]), "id": 7}
        self.state["items"] = [self._store(item, item["code"]) for item in items]
        return httpx2.Response(
            201 if request.method == "POST" else 200, json=self.state, headers={"ETag": "v1"}
        )

    def client(self) -> SVIClient:
        transport = {"transport": httpx2.MockTransport(self.handler)}
        config = SVIConfig(
            base_url="https://viya.example.test",
            max_retries=0,
            sync_httpx_args=transport,
            async_httpx_args=transport,
        )
        return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))

    def labels(self) -> dict[str, str]:
        return {item["code"]: item["label"] for item in self.state["items"]}

    def texts(self, code: str) -> dict[str, str]:
        item = next(item for item in self.state["items"] if item["code"] == code)
        return {entry["localeCd"]: entry["label"] for entry in item["localizedLabels"]}


def _call(owner: Any, method: str, run_async: bool, *args: Any, **kwargs: Any) -> Any:
    if run_async:
        return shared_loop.run(getattr(owner, f"{method}_async")(*args, **kwargs))
    return getattr(owner, method)(*args, **kwargs)


def _lists(tenant: _Tenant) -> Any:
    return tenant.client().admin.reference_lists


_ITEMS = [{"code": "HIGH", "label": "Very high"}, {"code": "LOW", "label": "Quite low"}]


@pytest.mark.parametrize("alphabetical_sort", [True, False])
def test_create_keeps_the_labels_and_sends_an_index_the_server_takes(
    run_async: bool, alphabetical_sort: bool
) -> None:
    tenant = _Tenant()

    _call(
        _lists(tenant),
        "create",
        run_async,
        name="risk_levels",
        label="Risk of SDK",
        description="Analyst levels",
        alphabetical_sort=alphabetical_sort,
        items=[*_ITEMS, ReferenceListItemInput(code="MID", label="In between", description="mid")],
    )

    assert tenant.state["label"] == "Risk of SDK"
    assert tenant.state["description"] == "Analyst levels"
    assert tenant.labels() == {"HIGH": "Very high", "LOW": "Quite low", "MID": "In between"}
    assert tenant.state["items"][2]["description"] == "mid"
    expected = [0, 0, 0] if alphabetical_sort else [0, 1, 2]
    assert [item["displayIndex"] for item in tenant.state["items"]] == expected


def test_create_from_values_and_mapping_work_with_the_default_sort(run_async: bool) -> None:
    tenant = _Tenant()
    _call(_lists(tenant), "create_from_values", run_async, "r", ["eBay", "b c"], description="why")
    assert tenant.labels() == {"EBAY": "eBay", "B_C": "b c"}
    assert (tenant.state["label"], tenant.state["description"]) == ("r", "why")

    _call(
        _lists(tenant), "create_from_mapping", run_async, "r", {"A": "a!", "B": "b!"}, label="L l"
    )
    assert tenant.labels() == {"A": "a!", "B": "b!"}
    assert tenant.state["label"] == "L l"


def test_create_writes_the_locale_it_is_given(run_async: bool) -> None:
    tenant = _Tenant(locale="de-DE")
    _call(_lists(tenant), "create", run_async, name="r", label="Eins", locale="de-DE")
    assert [e["localeCd"] for e in tenant.state["localizedLabels"]] == ["de-DE"]

    _call(_lists(tenant), "create", run_async, name="r", label="Eins", locale=None)
    assert tenant.state["label"] == "R"


def test_a_code_string_names_no_locale(run_async: bool) -> None:
    # A tenant without en-US refuses an en-US label, and a bare code asks for none.
    tenant = _Tenant(locale="de-DE")
    _call(_lists(tenant), "create", run_async, name="r", items=["HIGH", "LOW"])
    assert tenant.texts("HIGH") == {"de-DE": "High"}


def _bilingual(run_async: bool, *, alphabetical_sort: bool = True) -> tuple[_Tenant, Any]:
    tenant = _Tenant(locale="de-DE")
    both = [{"localeCd": "en-US", "label": "Red"}, {"localeCd": "de-DE", "label": "Rot"}]
    record = _call(
        _lists(tenant),
        "create",
        run_async,
        name="colours",
        alphabetical_sort=alphabetical_sort,
        items=[{"code": "R", "localizedLabels": both}, {"code": "E", "localizedLabels": both[:1]}],
    )
    return tenant, record


def test_update_metadata_changes_the_shown_locale_and_keeps_the_others(run_async: bool) -> None:
    tenant, record = _bilingual(run_async)
    tenant.state["localizedLabels"] = [
        {"id": 1, "localeCd": "en-US", "label": "Colours"},
        {"id": 2, "localeCd": "de-DE", "label": "Farben"},
    ]
    tenant.state["label"] = "Farben"
    _call(record, "refresh", run_async)

    _call(record, "update_metadata", run_async, label="Bunt", description="Neu")

    assert {e["localeCd"]: e["label"] for e in tenant.state["localizedLabels"]} == {
        "en-US": "Colours",
        "de-DE": "Bunt",
    }
    assert tenant.state["description"] == "Neu"

    _call(record, "update_metadata", run_async, archived=True)
    assert (tenant.state["label"], tenant.state["description"]) == ("Bunt", "Neu")

    _call(record, "update_metadata", run_async, description=None)
    assert "description" not in tenant.state


def test_alphabetical_sort_can_be_turned_on(run_async: bool) -> None:
    tenant, record = _bilingual(run_async, alphabetical_sort=False)
    assert [item["displayIndex"] for item in tenant.state["items"]] == [0, 1]

    _call(record, "update_metadata", run_async, alphabetical_sort=True)

    assert [item["displayIndex"] for item in tenant.state["items"]] == [0, 0]


def test_item_writes_leave_the_other_items_and_locales_alone(run_async: bool) -> None:
    tenant, record = _bilingual(run_async)

    _call(record.items, "append", run_async, {"code": "G", "label": "Grün"})
    assert tenant.texts("G") == {"de-DE": "Grün"}
    # The server showed this one in en-US, so it must not gain a de-DE label.
    assert tenant.texts("E") == {"en-US": "Red"}

    _call(record.items, "upsert", run_async, {"code": "R", "label": "Dunkelrot"})
    assert tenant.texts("R") == {"en-US": "Red", "de-DE": "Dunkelrot"}

    _call(record.items, "upsert", run_async, {"code": "R", "archived": True})
    assert tenant.texts("R") == {"en-US": "Red", "de-DE": "Dunkelrot"}


def test_a_changed_label_of_an_item_read_from_the_server_is_written(run_async: bool) -> None:
    tenant, record = _bilingual(run_async)
    listed = _call(record.items, "list", run_async)
    payload = {**listed[0].raw.to_dict(), "label": "Neu"}

    _call(record.items, "replace", run_async, [payload, listed[1]])

    assert tenant.texts("R") == {"en-US": "Red", "de-DE": "Neu"}


def test_an_entry_the_caller_wrote_wins_over_the_plain_label(run_async: bool) -> None:
    tenant = _Tenant()
    own = ({"localeCd": "en-US", "label": "Localized"},)
    item = ReferenceListItemInput(code="A", label="Plain", localized_labels=own)
    _call(_lists(tenant), "create", run_async, name="r", items=[item])
    assert tenant.labels() == {"A": "Localized"}


def _entries(**texts: str) -> list[dict[str, Any]]:
    codes = {"en": "en-US", "de": "de-DE"}
    return [{"localeCd": codes[key], "label": text} for key, text in texts.items()]


def _german(run_async: bool, label: list[dict[str, Any]], **items: Any) -> tuple[_Tenant, Any]:
    """A list on a tenant that shows German, with these label entries."""
    tenant = _Tenant(locale="de-DE")
    record = _call(
        _lists(tenant),
        "create",
        run_async,
        name="states",
        items=[{"code": code, "localizedLabels": entries} for code, entries in items.items()],
    )
    tenant.state["localizedLabels"] = [{"id": i, **entry} for i, entry in enumerate(label, 90)]
    tenant.state["label"] = label[-1]["label"]
    _call(record, "refresh", run_async)
    return tenant, record


def _list_texts(tenant: _Tenant) -> dict[str, str]:
    return {entry["localeCd"]: entry["label"] for entry in tenant.state["localizedLabels"]}


def test_a_label_that_reads_the_same_in_two_locales_needs_a_locale(run_async: bool) -> None:
    tenant, record = _german(run_async, _entries(en="Status", de="Status"))

    with pytest.raises(AdminOperationError, match="locale="):
        _call(record, "update_metadata", run_async, label="Phase")
    assert _list_texts(tenant) == {"en-US": "Status", "de-DE": "Status"}

    _call(record, "update_metadata", run_async, label="Phase", locale="de-DE")
    assert _list_texts(tenant) == {"en-US": "Status", "de-DE": "Phase"}


def test_the_items_tell_which_locale_an_equal_label_is_in(run_async: bool) -> None:
    tenant, record = _german(
        run_async, _entries(en="Status", de="Status"), R=_entries(en="Red", de="Rot")
    )
    _call(record, "update_metadata", run_async, label="Phase")
    assert _list_texts(tenant) == {"en-US": "Status", "de-DE": "Phase"}


@pytest.mark.parametrize("method", ["replace", "upsert"])
@pytest.mark.parametrize("read", [False, True], ids=["plain", "read"])
def test_an_item_label_may_become_another_locales_text(
    run_async: bool, method: str, read: bool
) -> None:
    tenant, record = _german(
        run_async, _entries(en="Colours", de="Farben"), R=_entries(en="Red", de="Rot")
    )
    item = _call(record.items, "list", run_async)[0].raw.to_dict() if read else {"code": "R"}
    item["label"] = "Red"
    _call(record.items, method, run_async, [item] if method == "replace" else item)
    assert tenant.texts("R") == {"en-US": "Red", "de-DE": "Red"}


@pytest.mark.parametrize("method", ["replace", "upsert"])
@pytest.mark.parametrize("read", [False, True], ids=["plain", "read"])
def test_an_item_shown_in_a_fallback_locale_is_edited_there(
    run_async: bool, method: str, read: bool
) -> None:
    tenant, record = _german(
        run_async, _entries(en="Colours", de="Farben"), R=_entries(en="Red"), N=_entries(en="No")
    )
    items = _call(record.items, "list", run_async)
    item = items[0].raw.to_dict() if read else {"code": "R"}
    item["label"] = "Blue"
    _call(record.items, method, run_async, [item, items[1]] if method == "replace" else item)
    assert tenant.texts("R") == {"en-US": "Blue"}
    assert tenant.texts("N") == {"en-US": "No"}


def test_an_item_write_can_name_the_locale(run_async: bool) -> None:
    tenant, record = _german(run_async, _entries(en="Status", de="Status"), R=_entries(en="Red"))
    with pytest.raises(AdminOperationError, match="locale="):
        _call(record.items, "append", run_async, {"code": "G", "label": "Grau"})
    _call(record.items, "append", run_async, {"code": "G", "label": "Grau"}, locale="de-DE")
    _call(record.items, "upsert", run_async, {"code": "R", "label": "Rot"}, locale="de-DE")
    assert tenant.texts("G") == {"de-DE": "Grau"}
    assert tenant.texts("R") == {"en-US": "Red", "de-DE": "Rot"}


def test_entries_the_caller_changed_win_over_the_plain_label(run_async: bool) -> None:
    tenant, record = _german(
        run_async, _entries(en="Colours", de="Farben"), R=_entries(en="Red", de="Rot")
    )
    item = {"code": "R", "label": "Plain", "localizedLabels": _entries(en="Ruby", de="Rubin")}
    _call(record.items, "replace", run_async, [item])
    assert tenant.texts("R") == {"en-US": "Ruby", "de-DE": "Rubin"}

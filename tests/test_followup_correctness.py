# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the 2026-07-11 follow-up correctness pass.

Covers the bounded correctness fixes: multi-select field coercion order,
QueueRecord.domain_id fallback removal, within_hops(0) rejection, async-job
non-scalar JSON encoding, and the _match_created_child ambiguity guard.
"""

from __future__ import annotations

import datetime as dt
import json
from decimal import Decimal
from uuid import UUID

import httpx2
import pytest

from sasvi._document_runtime import DocumentRuntimeError
from sasvi._entity_metadata import EntityFieldInfo, serialize_field_value
from sasvi.admin._implementation import QueueRecord
from sasvi.errors import MalformedResponseError, SearchScopeError


def test_multiselect_integer_tuple_coerces_each_element() -> None:
    # Previously the tuple hit int((1, 2)) -> TypeError because the multi-select
    # branch sat after the INTEGER coercion.
    info = EntityFieldInfo(name="codes", data_type="INTEGER", allow_multiple_selections=True)
    assert serialize_field_value((1, 2, 3), field_info=info) == [1, 2, 3]


def test_multiselect_boolean_tuple_coerces_each_element() -> None:
    # Previously returned bool((True, False)) -> always True.
    info = EntityFieldInfo(name="flags", data_type="BOOLEAN", allow_multiple_selections=True)
    assert serialize_field_value((True, False), field_info=info) == [True, False]


def test_multiselect_string_tuple_still_lists() -> None:
    info = EntityFieldInfo(name="tags", data_type="STRING", allow_multiple_selections=True)
    assert serialize_field_value(("a", "b"), field_info=info) == ["a", "b"]


def test_queue_domain_id_has_no_id_fallback() -> None:
    # A payload with only `id` must NOT report the queue's own id as the domain id.
    assert QueueRecord({"id": "queue-1", "queueName": "Triage"}).domain_id is None
    assert QueueRecord({"id": "queue-1", "domainId": "dom-9"}).domain_id == "dom-9"


def test_within_hops_zero_rejected() -> None:
    from sasvi.search._pattern import SearchPattern

    pattern = SearchPattern(_search=object())
    with pytest.raises(SearchScopeError, match="hops >= 1"):
        pattern.within_hops(0)
    # A valid hop count still works.
    assert pattern.within_hops(2)._hop_limit == 2


def test_submit_async_job_json_encodes_non_scalars() -> None:
    from sasvi.documents import _bulk

    captured: dict[str, object] = {}

    class _FakeHttpx:
        def request(self, method, url, **kwargs):  # noqa: ANN001, ARG002
            captured["params"] = dict(kwargs["json"]["parameters"])
            return httpx2.Response(201, json=kwargs["json"])

    class _FakeGeneratedClient:
        def get_httpx_client(self):  # noqa: ANN201
            return _FakeHttpx()

    class _FakeDatahub:
        _client = _FakeGeneratedClient()

    _bulk.submit_async_job(
        _FakeDatahub(),
        parameters={"flag": True, "opts": {"deep": True}, "name": "plain", "count": 5},
    )
    params = captured["params"]
    assert params["flag"] == "true"  # JSON bool, not Python "True"
    assert json.loads(params["opts"]) == {"deep": True}
    assert params["name"] == "plain"
    assert params["count"] == "5"


def test_match_created_child_raises_when_ambiguous() -> None:
    from sasvi.documents._create import _match_created_child

    # No new id found by set-diff AND count did not grow by exactly one -> raise
    # instead of binding to a pre-existing child.
    existing = [{"name": "a"}, {"name": "b"}]  # no string ids
    updated = [{"name": "a"}, {"name": "b"}, {"name": "c"}, {"name": "d"}]
    # The write landed, so this is an unreadable answer, not a failure.
    with pytest.raises(MalformedResponseError, match="unambiguously"):
        _match_created_child(existing=existing, updated=updated)


def test_match_created_child_trusts_last_when_one_added() -> None:
    from sasvi.documents._create import _match_created_child

    existing = [{"name": "a"}]
    updated = [{"name": "a"}, {"name": "c"}]
    assert _match_created_child(existing=existing, updated=updated) == {"name": "c"}


def test_synonym_expansion_requires_two_or_more_terms() -> None:
    # The docstring promised two or more.
    from sasvi.admin._synonyms import Synonym
    from sasvi.errors import AdminOperationError

    with pytest.raises(AdminOperationError, match="two or more"):
        Synonym.expansion(["solo"])
    assert Synonym.expansion(["a", "b"]).terms == "a,b"


def test_admin_exports_alert_actions_and_solutions() -> None:
    # Both were reachable via client.admin but unimportable.
    from sasvi.admin import AlertActionsService, SolutionsService

    assert AlertActionsService.__name__ == "AlertActionsService"
    assert SolutionsService.__name__ == "SolutionsService"


# The documented multi-select form is a list. Only tuples were handled, so
# a list on a STRING field was stored as its repr, an INTEGER list raised a raw
# TypeError and a BOOLEAN list became True.
@pytest.mark.parametrize(
    ("data_type", "logical", "value", "expected"),
    [
        ("STRING", None, ["high-risk", "vendor"], ["high-risk", "vendor"]),
        ("STRING", "REFERENCE_DATA", ["pep", "sanctions"], ["pep", "sanctions"]),
        ("INTEGER", None, [1, "2"], [1, 2]),
        ("BOOLEAN", None, [False, False], [False, False]),
        ("FLOAT", None, [1, 2.5], [1.0, 2.5]),
        ("DATE", None, ["2026-01-02"], ["2026-01-02"]),
    ],
)
def test_multiselect_list_coerces_each_element(
    data_type: str, logical: str | None, value: list[object], expected: list[object]
) -> None:
    info = EntityFieldInfo(
        name="tags",
        data_type=data_type,
        logical_data_type=logical,
        allow_multiple_selections=True,
    )
    assert serialize_field_value(value, field_info=info) == expected


@pytest.mark.parametrize("data_type", ["STRING", "INTEGER", "BOOLEAN", "DATE"])
def test_a_list_for_a_single_value_field_is_refused(data_type: str) -> None:
    info = EntityFieldInfo(name="status", data_type=data_type)
    with pytest.raises(DocumentRuntimeError, match="does not allow multiple selections"):
        serialize_field_value(["a", "b"], field_info=info)


def test_a_json_field_still_takes_a_list() -> None:
    info = EntityFieldInfo(name="payload", data_type="JSON")
    assert serialize_field_value([1, 2], field_info=info) == [1, 2]


def test_document_update_sends_a_multiselect_list_as_a_list() -> None:
    from typing import Any, cast

    from sasvi._generated.datahub.models.entity_type import EntityType
    from sasvi._generated.datahub.models.entity_type_field import EntityTypeField
    from sasvi.documents import DocumentCollection

    from .test_capabilities import FakeAlertDocumentsAPI

    class MultiSelectDocumentsAPI(FakeAlertDocumentsAPI):
        def get_stored_object_by_name(self, **kwargs: Any) -> EntityType:
            self.calls.append(("get_stored_object_by_name", kwargs))
            return EntityType(
                name=kwargs["name"],
                type_="MANAGED",
                fields=[
                    EntityTypeField(
                        name="tags", data_type="STRING", allow_multiple_selections=True
                    ),
                    EntityTypeField(
                        name="watch_lists",
                        data_type="STRING",
                        logical_data_type="REFERENCE_DATA",
                        allow_multiple_selections=True,
                    ),
                ],
            )

    api = MultiSelectDocumentsAPI()
    document = DocumentCollection(datahub_api=cast(Any, api)).get(
        entity_type_name="investigation", document_id="4"
    )
    assert document is not None
    document.update({"tags": ["high-risk", "vendor"], "watch_lists": ["pep", "sanctions"]})

    patch_call = next(kwargs for name, kwargs in api.calls if name == "patch_document")
    assert [operation.value for operation in patch_call["body"]] == [
        ["high-risk", "vendor"],
        ["pep", "sanctions"],
    ]


def test_match_created_child_refuses_two_new_children() -> None:
    """Another writer's child appearing in the same window was returned as ours."""
    from sasvi.documents._create import _match_created_child

    existing = [{"id": "a"}]
    updated = [{"id": "a"}, {"id": "carol"}, {"id": "bob"}]
    # The child was created, so the error is the uncertain-outcome type.
    with pytest.raises(MalformedResponseError, match="cannot tell which is yours"):
        _match_created_child(existing=existing, updated=updated)


# The scalar coercions truth-tested, truncated or repr'd values that did
# not fit the field, or let a bare ValueError/TypeError escape. Every refusal is
# now a DocumentOperationError raised before anything is sent.
def _info(data_type: str) -> EntityFieldInfo:
    return EntityFieldInfo(name="f", data_type=data_type)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (True, True),
        (False, False),
        (1, True),
        (0, False),
        ("false", False),
        ("FALSE", False),
        (" no ", False),
        ("0", False),
        ("true", True),
        ("Yes", True),
        ("1", True),
    ],
)
def test_boolean_fields_read_the_documented_words(value: object, expected: bool) -> None:
    assert serialize_field_value(value, field_info=_info("BOOLEAN")) is expected


@pytest.mark.parametrize("value", ["x", "", "off", 2, {"k": 1}, b"true", 1.0])
def test_boolean_fields_refuse_what_they_cannot_read(value: object) -> None:
    with pytest.raises(DocumentRuntimeError, match="takes True, False"):
        serialize_field_value(value, field_info=_info("BOOLEAN"))


@pytest.mark.parametrize("data_type", ["INTEGER", "LONG", "SMALLINT"])
@pytest.mark.parametrize(
    "value",
    ["x", "1.5", "12,50", 2.345, Decimal("2.5"), float("nan"), dt.date(2026, 1, 1), {"k": 1}, b"1"],
)
def test_integer_fields_refuse_with_a_typed_error(data_type: str, value: object) -> None:
    with pytest.raises(DocumentRuntimeError, match="takes a"):
        serialize_field_value(value, field_info=_info(data_type))


def test_integer_fields_accept_whole_numbers_in_any_form() -> None:
    info = _info("INTEGER")
    assert serialize_field_value(7, field_info=info) == 7
    assert serialize_field_value(" 7 ", field_info=info) == 7
    assert serialize_field_value(2.0, field_info=info) == 2
    assert serialize_field_value(Decimal("3"), field_info=info) == 3
    assert serialize_field_value(True, field_info=info) == 1


@pytest.mark.parametrize("data_type", ["FLOAT", "DOUBLE", "NUMERIC"])
@pytest.mark.parametrize("value", ["x", float("nan"), float("inf"), Decimal("NaN"), {"k": 1}, b"1"])
def test_numeric_fields_refuse_non_finite_and_unreadable_values(
    data_type: str, value: object
) -> None:
    with pytest.raises(DocumentRuntimeError, match="takes a"):
        serialize_field_value(value, field_info=_info(data_type))


def test_numeric_fields_accept_numbers_and_numeric_strings() -> None:
    info = _info("NUMERIC")
    assert serialize_field_value("12.5", field_info=info) == 12.5
    assert serialize_field_value(Decimal("1234567890.125"), field_info=info) == 1234567890.125
    assert serialize_field_value(3, field_info=info) == 3.0


@pytest.mark.parametrize("value", [{"k": 1}, b"x", {"a"}, object(), {"id": "u", "type": "user"}])
def test_string_fields_never_store_a_repr(value: object) -> None:
    with pytest.raises(DocumentRuntimeError, match="takes a STRING value"):
        serialize_field_value(value, field_info=_info("STRING"))


def test_string_fields_convert_scalars_and_dates() -> None:
    info = _info("STRING")
    assert serialize_field_value(42, field_info=info) == "42"
    assert serialize_field_value(True, field_info=info) == "True"
    assert serialize_field_value(dt.date(2026, 5, 13), field_info=info) == "2026-05-13"
    assert serialize_field_value(UUID(int=1), field_info=info) == str(UUID(int=1))


@pytest.mark.parametrize("data_type", ["DATE", "TIMESTAMP", "TIMESTAMP_WITH_TIME_ZONE"])
@pytest.mark.parametrize("value", [{"k": 1}, b"2026-01-01", 20260101])
def test_date_and_timestamp_fields_refuse_non_date_values(data_type: str, value: object) -> None:
    with pytest.raises(DocumentRuntimeError, match="takes a"):
        serialize_field_value(value, field_info=_info(data_type))


def test_the_documented_zone_handling_of_dates_and_timestamps() -> None:
    aware = dt.datetime(2026, 5, 13, 23, 30, tzinfo=dt.timezone(dt.timedelta(hours=5)))
    # The calendar date in the value's own zone, not converted to UTC.
    assert serialize_field_value(aware, field_info=_info("DATE")) == "2026-05-13"
    # A naive datetime goes out without a zone; the server picks one.
    naive = dt.datetime(2026, 5, 13, 14, 30, 15)
    assert serialize_field_value(naive, field_info=_info("TIMESTAMP")) == "2026-05-13T14:30:15"


def test_a_child_create_sends_false_for_the_string_false() -> None:
    """The wire body of ``children.of(t).create(field_values={"active": "false"})``."""
    from sasvi import SVIClient, SVIConfig
    from sasvi.auth import StaticTokenProvider
    from tests.test_child_write_precondition import BASE_URL, FakeDataHub

    class Server(FakeDataHub):
        def __init__(self) -> None:
            super().__init__(mode="if_match")
            self.put_bodies: list[dict[str, object]] = []

        def handler(self, request: httpx2.Request) -> httpx2.Response:
            if request.url.path == "/svi-datahub/admin/storedObjects":
                name = request.url.params.get("name")
                body: dict[str, object] = {"name": name, "type": "MANAGED"}
                if name == "child":
                    body["parentName"] = "parent"
                    body["fields"] = [
                        {"name": "child_id", "dataType": "STRING"},
                        {"name": "name", "dataType": "STRING"},
                        {"name": "active", "dataType": "BOOLEAN"},
                    ]
                return httpx2.Response(200, json=body)
            if request.method == "PUT":
                self.put_bodies.append(json.loads(request.content))
            return super().handler(request)

    server = Server()
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(server.handler)},
    )
    with SVIClient(config=config, auth=StaticTokenProvider("t")) as client:
        parent = client.documents.get(entity_type_name="parent", document_id="p1")
        assert parent is not None
        parent.children.of("child").create(field_values={"name": "n", "active": "false"})

    sent = server.put_bodies[-1]["fieldValues"]["child"][-1]["fieldValues"]  # type: ignore[index]
    assert sent["active"] is False

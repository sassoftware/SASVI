# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests: a value the spec does not know no longer fails the response.

The generated models closed every enum and rejected an explicit null on a key
the spec calls non-null. One entity type with ``"nodeShape": "HEXAGON_2027"``
made ``admin.entity_types.list()`` and ``verify_connection()`` raise
``MalformedResponseError`` with empty ``details``. Patch P-47 lets the value
through, logs it once, and makes the remaining parse failures name the model
and the key.
"""

from __future__ import annotations

import importlib
import inspect
import logging
import pickle
import re
from collections.abc import Iterator
from typing import Any

import httpx2
import pytest

from sasvi import SVIClient, SVIConfig
from sasvi.auth import StaticTokenProvider
from sasvi.errors import MalformedResponseError
from tests import shared_loop

BASE_URL = "https://viya.example.test"
SERVICES = ("alerts", "datahub", "files", "folders", "sand", "saslogon", "transport", "workflows")
UNKNOWN = "ZZ_UNKNOWN_2027"

_ENUM_KEY = re.compile(
    r'(?P<var>_\w+) = d\.pop\(\s*"(?P<key>[^"]+)", UNSET\s*\)(?:(?!d\.pop\().)*?'
    r"= check_\w+\(\s*(?P=var)\s*\)",
    re.DOTALL,
)
_ENUM_LIST_KEY = re.compile(
    r'(?P<var>_\w+) = d\.pop\(\s*"(?P<key>[^"]+)", UNSET\s*\)(?:(?!d\.pop\().)*?'
    r"for (?P<item>\w+_item_data) in (?P=var):(?:(?!d\.pop\().)*?= check_\w+\((?P=item)\)",
    re.DOTALL,
)
_NULL_KEY = re.compile(r'null_as_unset\(\s*cls\.__name__,\s*"([^"]+)"\s*\)')
_REQUIRED = re.compile(r'^\s+\w+ = (?P<expr>.*d\.pop\("(?P<key>[^"]+)"\).*)$', re.MULTILINE)
_ITEM_MODEL = re.compile(r"(\w+)\.from_dict\(\w+_item_data\)")


def _models(service: str) -> Any:
    return importlib.import_module(f"sasvi._generated.{service}.models")


def _source(model: Any) -> str:
    return inspect.getsource(model.from_dict)


def _minimal(service: str, model: Any) -> dict[str, Any]:
    """Build the smallest payload ``model.from_dict`` accepts: its required keys."""
    payload: dict[str, Any] = {}
    for match in _REQUIRED.finditer(_source(model)):
        expr, key = match.group("expr"), match.group("key")
        nested = re.match(r"(\w+)\.from_dict\(d\.pop", expr)
        if nested:
            payload[key] = _minimal(service, getattr(_models(service), nested.group(1)))
        elif "or []" in expr or "cast(list" in expr:
            payload[key] = []
        elif enum := re.search(r"check_(\w+)\(d\.pop", expr):
            # A known value, so that only the key under test drifts.
            module = importlib.import_module(f"sasvi._generated.{service}.models.{enum.group(1)}")
            payload[key] = sorted(getattr(module, f"{enum.group(1).upper()}_VALUES"))[0]
        elif "BytesIO" in expr:
            payload[key] = b"x"
        else:
            payload[key] = "x"
    return payload


def _all_models() -> Iterator[tuple[str, str, Any]]:
    for service in SERVICES:
        module = _models(service)
        for name in module.__all__:
            model = getattr(module, name)
            if inspect.isclass(model) and hasattr(model, "from_dict"):
                yield service, name, model


def _enum_cases() -> list[Any]:
    cases = []
    for service, name, model in _all_models():
        source = _source(model)
        for match in _ENUM_LIST_KEY.finditer(source):
            cases.append(
                pytest.param(
                    service, name, match.group("key"), True, id=f"{name}.{match.group('key')}[]"
                )
            )
        listed = {match.group("key") for match in _ENUM_LIST_KEY.finditer(source)}
        for match in _ENUM_KEY.finditer(source):
            if match.group("key") not in listed:
                cases.append(
                    pytest.param(
                        service, name, match.group("key"), False, id=f"{name}.{match.group('key')}"
                    )
                )
    return cases


def _null_cases() -> list[Any]:
    return [
        pytest.param(service, name, key, id=f"{name}.{key}")
        for service, name, model in _all_models()
        for key in _NULL_KEY.findall(_source(model))
    ]


def _collection_cases() -> list[Any]:
    cases = []
    for service in SERVICES:
        module = _models(service)
        for name in module.__all__:
            if not name.endswith("Collection"):
                continue
            items = [
                item
                for item in _ITEM_MODEL.findall(_source(getattr(module, name)))
                if item not in {"Link", "SasLink"}
            ]
            cases.extend(pytest.param(service, name, item, id=f"{name}-{item}") for item in items)
    return cases


ENUM_CASES = _enum_cases()
NULL_CASES = _null_cases()
COLLECTION_CASES = _collection_cases()


@pytest.fixture(autouse=True)
def _fresh_drift_log() -> Iterator[None]:
    """The log-once memory is per process, so each test starts with it empty."""
    modules = [
        importlib.import_module(f"sasvi._generated.{service}._tolerant") for service in SERVICES
    ]
    for module in modules:
        module._SEEN.clear()
    yield
    for module in modules:
        module._SEEN.clear()


def _drift_warnings(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [
        record
        for record in caplog.records
        if record.name.endswith("._tolerant") and record.levelno == logging.WARNING
    ]


def test_the_sweeps_found_the_generated_surface() -> None:
    """A regex that stops matching must fail here, not shrink the sweep to nothing."""
    assert len(ENUM_CASES) >= 120
    assert len(NULL_CASES) >= 700
    assert len(COLLECTION_CASES) >= 40


@pytest.mark.parametrize(("service", "name", "key", "is_list"), ENUM_CASES)
def test_an_unknown_enum_value_is_kept_and_logged_once(
    service: str, name: str, key: str, is_list: bool, caplog: pytest.LogCaptureFixture
) -> None:
    model = getattr(_models(service), name)
    payload = {**_minimal(service, model), key: [UNKNOWN] if is_list else UNKNOWN}

    with caplog.at_level(logging.DEBUG, logger="sasvi"):
        first = model.from_dict(dict(payload))
        model.from_dict(dict(payload))

    assert first.to_dict()[key] == payload[key]
    warnings = _drift_warnings(caplog)
    assert len(warnings) == 1, [record.getMessage() for record in warnings]
    assert repr(UNKNOWN) in warnings[0].getMessage()


@pytest.mark.parametrize(("service", "name", "key"), NULL_CASES)
def test_a_null_on_a_typed_optional_key_reads_as_absent(
    service: str, name: str, key: str, caplog: pytest.LogCaptureFixture
) -> None:
    model = getattr(_models(service), name)
    payload = {**_minimal(service, model), key: None}

    with caplog.at_level(logging.DEBUG, logger="sasvi"):
        parsed = model.from_dict(dict(payload))
        model.from_dict(dict(payload))

    assert key not in parsed.to_dict()
    assert _drift_warnings(caplog) == []
    debug = [record for record in caplog.records if record.name.endswith("._tolerant")]
    assert len(debug) == 1
    assert debug[0].levelno == logging.DEBUG
    assert f"{name}.{key}" in debug[0].getMessage()


@pytest.mark.parametrize(("service", "name", "item_name"), COLLECTION_CASES)
def test_one_drifted_item_does_not_fail_its_collection(
    service: str, name: str, item_name: str, caplog: pytest.LogCaptureFixture
) -> None:
    module = _models(service)
    collection, item_model = getattr(module, name), getattr(module, item_name)
    item_source = _source(item_model)
    list_keys = {match.group("key") for match in _ENUM_LIST_KEY.finditer(item_source)}
    enum_keys = {match.group("key") for match in _ENUM_KEY.finditer(item_source)} - list_keys
    good = _minimal(service, item_model)
    drifted = {
        **good,
        **dict.fromkeys(_NULL_KEY.findall(item_source)),
        **dict.fromkeys(enum_keys, UNKNOWN),
        **{key: [UNKNOWN] for key in list_keys},
    }
    items_key = "features" if name == "GeoJsonFeatureCollection" else "items"
    payload = {**_minimal(service, collection), items_key: [good, drifted], "links": None}

    with caplog.at_level(logging.WARNING, logger="sasvi"):
        first = collection.from_dict(dict(payload))
        collection.from_dict(dict(payload))

    parsed_items = first.to_dict()[items_key]
    assert len(parsed_items) == 2
    for key in enum_keys:
        assert parsed_items[1][key] == UNKNOWN
    assert len(_drift_warnings(caplog)) == len(enum_keys) + len(list_keys)


def test_a_required_list_sent_as_null_reads_as_empty() -> None:
    from sasvi._generated.datahub.models import CommentCollection

    assert CommentCollection.from_dict({"items": None}).items == []


def test_the_drift_log_is_capped_and_safe_to_print(caplog: pytest.LogCaptureFixture) -> None:
    from sasvi._generated.datahub import _tolerant

    with caplog.at_level(logging.WARNING, logger="sasvi"):
        assert _tolerant.unknown_enum("Shape", "evil\nINFO forged line" + "x" * 200) is not None
        for index in range(_tolerant._SEEN_LIMIT + 50):
            _tolerant.unknown_enum("Shape", f"value-{index}")

    messages = [record.getMessage() for record in _drift_warnings(caplog)]
    assert "\n" not in messages[0]
    assert len(messages[0]) < 250
    assert len(_tolerant._SEEN) == _tolerant._SEEN_LIMIT
    # One line per distinct value up to the cap, then one line saying it is full.
    assert len(messages) == _tolerant._SEEN_LIMIT + 1
    assert sum("full" in message for message in messages) == 1


def test_generated_code_does_not_import_the_handwritten_package() -> None:
    for service in SERVICES:
        source = inspect.getsource(importlib.import_module(f"sasvi._generated.{service}._tolerant"))
        assert not re.search(r"^\s*(from|import) sasvi\b", source, re.MULTILINE), service


# ---------------------------------------------------------------------------
# End to end, through handwritten public methods
# ---------------------------------------------------------------------------


def _client(handler: Any) -> SVIClient:
    transport = httpx2.MockTransport(handler)
    config = SVIConfig(
        base_url=BASE_URL,
        max_retries=0,
        retry_backoff_seconds=0.0,
        sync_httpx_args={"transport": transport},
        async_httpx_args={"transport": transport},
    )
    return SVIClient(config=config, auth=StaticTokenProvider("fictional-token"))


def _call(mode: str, client: SVIClient, sync: Any, async_: Any) -> Any:
    if mode == "sync":
        return sync(client)
    return shared_loop.run(async_(client))


def _entity_types(request: httpx2.Request) -> httpx2.Response:
    if request.url.path.endswith("/admin/storedObjects/all"):
        return httpx2.Response(
            200,
            json=[
                {"id": 1, "name": "person", "label": "Person", "type": "MANAGED"},
                {
                    "id": 2,
                    "name": "vessel",
                    "label": "Vessel",
                    "type": "MANAGED",
                    "nodeShape": "HEXAGON_2027",
                    "fields": None,
                },
            ],
        )
    return httpx2.Response(404, json={})


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_new_node_shape_does_not_fail_the_entity_type_listing(
    mode: str, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING, logger="sasvi"):
        with _client(_entity_types) as client:
            listed = _call(
                mode,
                client,
                lambda c: c.admin.entity_types.list(),
                lambda c: c.admin.entity_types.list_async(),
            )
            _call(
                mode,
                client,
                lambda c: c.verify_connection(),
                lambda c: c.verify_connection_async(),
            )

    assert [entity_type.name for entity_type in listed] == ["person", "vessel"]
    warnings = _drift_warnings(caplog)
    assert len(warnings) == 1
    assert "EntityTypeNodeShape" in warnings[0].getMessage()
    assert "'HEXAGON_2027'" in warnings[0].getMessage()


def _alert(request: httpx2.Request) -> httpx2.Response:
    path = request.url.path
    if path.endswith("/scenarioFiredEvents"):
        event = {"scenarioFiredEventId": "s1", "replicationPolicy": "MIRRORED_2027"}
        return httpx2.Response(200, json={"items": [event], "count": 1, "start": 0, "limit": 50})
    if path.endswith("/alerts/a1"):
        # The alert service and the Data Hub document read share this shape.
        return httpx2.Response(
            200,
            json={"alertId": "a1", "alertStatusId": "OPEN", "links": None, "enrichmentJson": None},
        )
    return httpx2.Response(404, json={})


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_an_alert_read_survives_nulls_and_a_new_replication_policy(mode: str) -> None:
    with _client(_alert) as client:
        alert = _call(
            mode,
            client,
            lambda c: c.alerts.get(alert_id="a1"),
            lambda c: c.alerts.get_async(alert_id="a1"),
        )
        assert alert is not None
        # The event manager has no async twin, so both modes list through it.
        events = alert.scenario_fired_events.list()

    assert alert.alert_id == "a1"
    assert [event.id for event in events] == ["s1"]
    assert events[0].raw.replication_policy == "MIRRORED_2027"


def _tasks(request: httpx2.Request) -> httpx2.Response:
    items = [
        {"id": "1", "name": "ok"},
        {"id": "2", "name": "new", "boundaryEventType": "TIMER_CYCLE_2027"},
    ]
    return httpx2.Response(
        200,
        json={"items": items, "count": 2, "start": 0, "limit": 10, "links": []},
        headers={"content-type": "application/vnd.sas.collection+json"},
    )


async def _collect(iterable: Any) -> list[Any]:
    result = await iterable if inspect.isawaitable(iterable) else iterable
    if hasattr(result, "__aiter__"):
        return [item async for item in result]
    return list(result)


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_new_boundary_event_type_does_not_fail_the_task_listing(mode: str) -> None:
    with _client(_tasks) as client:
        tasks = _call(
            mode,
            client,
            lambda c: list(c.workflows.tasks.list()),
            lambda c: _collect(c.workflows.tasks.list_async()),
        )

    assert [task.id for task in tasks] == ["1", "2"]


def _missing_required(request: httpx2.Request) -> httpx2.Response:
    # FieldValue.fieldName is required by the spec, and the second item lacks it.
    items = [{"fieldName": "a", "count": 1}, {"count": 2}]
    return httpx2.Response(200, json={"items": items, "count": 2, "start": 0, "limit": 10})


@pytest.mark.parametrize("mode", ["sync", "async"])
def test_a_missing_required_key_names_the_model_path_and_the_key(mode: str) -> None:
    with _client(_missing_required) as client:
        with pytest.raises(MalformedResponseError) as raised:
            _call(
                mode,
                client,
                lambda c: c.api.datahub.get_document_field_values(
                    object_type_name="person", document_id="1", field_name=["a"]
                ),
                lambda c: c.api.datahub.get_document_field_values_async(
                    object_type_name="person", document_id="1", field_name=["a"]
                ),
            )

    error = raised.value
    assert error.details == ("FieldValueCollection > FieldValue", "KeyError: 'fieldName'")
    assert "while parsing FieldValueCollection > FieldValue" in str(error)
    assert "KeyError: 'fieldName'" in str(error)
    assert error.status_code == 200


def test_a_sas_logon_parse_failure_does_not_quote_the_body() -> None:
    """Hard rule 4: the exception text can quote a token out of the response."""
    from sasvi._generated.datahub import errors as datahub_errors
    from sasvi._generated.saslogon import errors as saslogon_errors

    class _Secret:
        @classmethod
        def from_dict(cls, data: dict[str, Any]) -> Any:
            raise ValueError(f"bad value {data['access_token']}")

    response = httpx2.Response(200, json={"access_token": "fictional-token-value"})

    def parse(*, client: Any, response: httpx2.Response) -> Any:
        return _Secret.from_dict(response.json())

    with pytest.raises(saslogon_errors.MalformedResponse) as redacted:
        saslogon_errors.checked_parse(parse, client=None, response=response)
    with pytest.raises(datahub_errors.MalformedResponse) as open_:
        datahub_errors.checked_parse(parse, client=None, response=response)

    assert redacted.value.reason == ""
    assert redacted.value.model_path == "_Secret"
    assert open_.value.reason == "ValueError: bad value fictional-token-value"

    restored = pickle.loads(pickle.dumps(open_.value))
    assert (restored.status_code, restored.reason, restored.model_path) == (
        200,
        open_.value.reason,
        "_Secret",
    )

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""SAND event timestamps are tokenized text, not date-times.

A SAND type's event prescriptions name record fields in braces, such as
``"pointTimestamp": "{last_seen_at}"``. The spec typed the three timestamps as
``format: date-time``, so the generated model parsed them with
``datetime.fromisoformat``: a type configuration with events failed to load,
and ``admin.search_types.update`` refused to send the body ``get`` had just
returned ("Invalid isoformat string", live on 2026-12-17). The generator now
types them as plain strings.
"""

from __future__ import annotations

import copy
import json
from typing import Any

import httpx2
import pytest

import sasvi
from sasvi._generated.sand.models.type_ import Type as SandType
from sasvi._generated.sand.models.type_configuration_event_fields import (
    TypeConfigurationEventFields,
)
from sasvi.auth import StaticTokenProvider
from sasvi.types.sand import UNSET
from tests import shared_loop
from tools.generate_sdk import SERVICE_SPECS, load_yaml, normalize_spec_document
from tools.generate_sdk._normalize import (
    SAND_EVENT_FIELD_TOKENIZED_TIMESTAMPS,
    untype_tokenized_event_timestamps,
)

_TOKENS = {
    "pointTimestamp": "{last_seen_at}",
    "intervalStartTimestamp": "{start_date}T{start_time}",
    "intervalEndTimestamp": "{/end_date}",
}

_TYPE_PATH = "/svi-sand/admin/config/types/person"


def _type_with_events() -> dict[str, Any]:
    return {
        "name": "person",
        "config": {
            "events": [
                {"fields": {"category": "seen", "label": "Last seen", **_TOKENS}},
            ]
        },
    }


def _event_fields_spec() -> dict[str, Any]:
    properties = {
        name: {"type": "string", "format": "date-time"}
        for name in SAND_EVENT_FIELD_TOKENIZED_TIMESTAMPS
    }
    return {
        "components": {
            "schemas": {
                "typeConfigurationEventFields": {"type": "object", "properties": properties}
            }
        }
    }


@pytest.mark.specs
def test_sand_normalization_types_the_event_timestamps_as_strings() -> None:
    normalized, _ = normalize_spec_document(
        load_yaml(SERVICE_SPECS["sand"].source), SERVICE_SPECS["sand"]
    )

    properties = normalized["components"]["schemas"]["typeConfigurationEventFields"]["properties"]
    for name in SAND_EVENT_FIELD_TOKENIZED_TIMESTAMPS:
        assert properties[name]["type"] == "string"
        assert "format" not in properties[name]


def test_untyping_refuses_a_property_upstream_already_fixed() -> None:
    spec = _event_fields_spec()
    untype_tokenized_event_timestamps(spec)

    with pytest.raises(ValueError, match="no longer a date-time string"):
        untype_tokenized_event_timestamps(spec)


def test_untyping_refuses_a_missing_schema_or_property() -> None:
    with pytest.raises(ValueError, match="typeConfigurationEventFields is missing"):
        untype_tokenized_event_timestamps({"components": {"schemas": {}}})

    spec = _event_fields_spec()
    del spec["components"]["schemas"]["typeConfigurationEventFields"]["properties"][
        "intervalEndTimestamp"
    ]
    with pytest.raises(ValueError, match="intervalEndTimestamp is missing"):
        untype_tokenized_event_timestamps(spec)


def test_event_fields_round_trip_their_tokens() -> None:
    fields = TypeConfigurationEventFields.from_dict(dict(_TOKENS))

    assert fields.point_timestamp == "{last_seen_at}"
    assert fields.to_dict() == _TOKENS


def test_null_event_timestamps_read_as_absent() -> None:
    # F-581: a plain string parser let None escape the str | Unset contract.
    fields = TypeConfigurationEventFields.from_dict(dict.fromkeys(_TOKENS))

    assert fields.point_timestamp is UNSET
    assert fields.interval_start_timestamp is UNSET
    assert fields.interval_end_timestamp is UNSET
    assert fields.to_dict() == {}


def test_a_type_with_events_round_trips_through_the_model() -> None:
    body = _type_with_events()

    assert SandType.from_dict(copy.deepcopy(body)).to_dict() == body


@pytest.mark.parametrize("mode", ["sync", "async"])
@pytest.mark.parametrize(
    "null_keys", [(), ("pointTimestamp",), ("intervalStartTimestamp", "intervalEndTimestamp")]
)
def test_search_type_update_sends_a_type_with_event_tokens(
    mode: str, null_keys: tuple[str, ...]
) -> None:
    """F-581: keep tokens but omit null timestamps when sending a type back."""
    puts: list[httpx2.Request] = []
    body = _type_with_events()
    body["config"]["events"][0]["fields"].update(dict.fromkeys(null_keys))

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == _TYPE_PATH
        if request.method == "PUT":
            puts.append(request)
        return httpx2.Response(200, json=body, headers={"ETag": "12"})

    config = sasvi.SVIConfig(
        base_url="https://viya.example.test",
        max_retries=0,
        sync_httpx_args={"transport": httpx2.MockTransport(handler)},
        async_httpx_args={"transport": httpx2.MockTransport(handler)},
    )
    client = sasvi.SVIClient(config=config, auth=StaticTokenProvider("t"))
    search_types = client.admin.search_types

    if mode == "sync":
        record = search_types.get(name="person")
        search_types.update(name="person", body=record.raw_dict(), if_match=record.etag)
    else:
        record = shared_loop.run(search_types.get_async(name="person"))
        shared_loop.run(
            search_types.update_async(name="person", body=record.raw_dict(), if_match=record.etag)
        )

    (put,) = puts
    sent = json.loads(put.content)
    assert sent["config"]["events"][0]["fields"] == {
        "category": "seen",
        "label": "Last seen",
        **{key: value for key, value in _TOKENS.items() if key not in null_keys},
    }

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Write->read fidelity matrix for every manifest business field kind.

THE proving test of the manifest-provisioned overhaul: ``manifest_field_case``
fans out at collection time over every business field of every manifest entity
(pure YAML parse, zero network). For each case the test creates a document
carrying a kind-representative value, re-fetches it with a FRESH
``documents.get`` (a new snapshot, never the create-time handle), and asserts
the server's read-back contract for that kind via a per-kind comparator.

Values are built from the manifest ``FieldSpec.kind`` (the true kind), not
from server field metadata: the VI wire schema collapses kinds on read-back
(``ref`` == ``string`` as STRING/255; ``text``/``object_json``/``list_json``
as STRING/4000), so ``tests.live.support.sample_field_value`` — which keys off
the server-reported ``data_type`` — cannot pick kind-exact representatives.
The SDK's own serializer (``sasvi._entity_metadata.serialize_field_value``)
still runs on create, so this suite also proves that path per data type.

Per-kind read-back contract (observed live; asserted by the comparators):

============  =============================================================
kind          server read-back
============  =============================================================
string        identical str
masked str    ``None`` in the default document representation -- even for
              reveal-authorized callers (the OpenAPI contract: "If a field
              is masked, its value will not appear in the `fieldValues`
              object"); cleartext only via the ``minimally.masked``
              media type -- see ``test_live_masked_field_contract``
text          identical str
enum          the reference-list item code as a plain str
ref           identical str (STRING on the wire; the SDK has no typed
              document-reference field value -- callers encode/decode)
user_ref      identical JSON chooser str. The caller must PRE-ENCODE via
              ``sasvi.values.serialize_user_group_value``: the provisioned
              field reads back ``data_type == "STRING"`` (storedObject
              quirk, see ``scoping.align_observed_to_desired``), so the
              SDK's UserRef auto-serialization never triggers and a raw
              ``UserRef`` would be stored as its ``repr``
boolean       JSON true (Python ``True``)
date          ``YYYY-MM-DD`` str, no time component
datetime      ISO-8601 UTC str with milliseconds and ``Z`` suffix
              (``2021-06-15T08:09:10.000Z``); compared as instants
integer       JSON number (Python ``int``)
number        JSON number (Python ``float``), full written precision
              preserved for NUMERIC(10,2) and DOUBLE
object_json   identical JSON str (STRING wire type; the SDK does not decode)
list_json     identical JSON str (STRING wire type; the SDK does not decode)
============  =============================================================
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable
from typing import Any

import pytest

from sasvi import CustomEndpointClient, SVIClient, UserRef
from sasvi.documents import Document
from sasvi.values import serialize_user_group_value
from tests.live_fixtures._provision.specs.field import FieldSpec
from tests.live_fixtures.session import EntityFixture, FixtureMap

from .support import CleanupRegistry, object_ref

#: Media types for the two masked document representations (datahub OpenAPI).
#: The bare (no ``+json``) forms 500 on the current server build; the default
#: representation (``application/json``) omits masked values entirely.
_MINIMALLY_MASKED_ACCEPT = (
    "application/vnd.sas.investigation.data.minimally.masked.enriched.document+json"
)
_MASKED_ACCEPT = "application/vnd.sas.investigation.data.masked.enriched.document+json"

pytestmark = [pytest.mark.live, pytest.mark.live_data]

# Kind-representative values. Date and datetime are deliberately distinct so a
# server that conflated the two column types could not pass both comparators.
_DATE_VALUE = dt.date(1999, 12, 31)
_DATETIME_VALUE = dt.datetime(2021, 6, 15, 8, 9, 10, tzinfo=dt.timezone.utc)
_INTEGER_VALUE = 42
#: NUMERIC(10,2)/DOUBLE precision probe -- must survive with both decimals.
_NUMBER_VALUE = 12345.67
_OBJECT_JSON_VALUE: dict[str, Any] = {"kind": "object_json", "nested": {"count": 3}, "flag": True}
_LIST_JSON_VALUE: list[Any] = ["alpha", 2, {"key": "value"}, False]


# ──────────────────────────────────────────────────────────────────────────
# Document helpers (LIFO cleanup via CleanupRegistry)
# ──────────────────────────────────────────────────────────────────────────


def _create_document(
    client: SVIClient,
    *,
    entity_type_name: str,
    field_values: dict[str, Any],
    cleanup: CleanupRegistry,
) -> Document:
    """Create a document with exactly `field_values` and register LIFO cleanup."""
    document = client.documents.create(
        entity_type_name=entity_type_name,
        field_values=field_values,
    )

    def _delete_document() -> None:
        current = client.documents.get(
            entity_type_name=entity_type_name,
            document_id=document.document_id,
        )
        if current is not None:
            current.delete()

    cleanup.add(f"delete:{entity_type_name}:{document.document_id}", _delete_document)
    return document


def _required_values(entity: EntityFixture, token: str) -> dict[str, Any]:
    """Values for the entity's required fields (all plain strings per manifest)."""
    values: dict[str, Any] = {}
    for spec in entity.fields:
        if spec.required:
            assert spec.kind == "string", (
                f"manifest required field {entity.name}.{spec.name} has kind {spec.kind!r}; "
                "extend _required_values before adding non-string required fields"
            )
            values[spec.name] = f"{token}-{spec.name}"
    return values


def _ref_target_value(
    client: SVIClient,
    fixture_map: FixtureMap,
    entity_name: str,
    token: str,
    cleanup: CleanupRegistry,
) -> str:
    """Create a managed target doc and encode an object reference to it.

    ``ref`` is STRING/255 on the wire, so the reference is carried as a
    caller-encoded ``<entity_type>/<document_id>`` string.
    """
    target_entity_name = next(
        (name for name in fixture_map.entities if name != entity_name),
        entity_name,
    )
    target_entity = fixture_map.entities[target_entity_name]
    target = _create_document(
        client,
        entity_type_name=target_entity.name,
        field_values=_required_values(target_entity, token),
        cleanup=cleanup,
    )
    ref = object_ref(target)
    return f"{ref.entity_type_name}/{ref.document_id}"


def _enum_code(fixture_map: FixtureMap, field: FieldSpec) -> str:
    """A declared code of the wired reference list (never a server lookup)."""
    assert field.reference_list_name, f"enum field {field.name} has no wired list"
    items = fixture_map.reference_lists[field.reference_list_name].items
    assert items, f"reference list {field.reference_list_name} declares no items"
    # Use the last declared code so a server defaulting to the first item
    # could not pass by accident.
    return items[-1].code


def _write_value(
    field: FieldSpec,
    *,
    entity_name: str,
    token: str,
    client: SVIClient,
    fixture_map: FixtureMap,
    cleanup: CleanupRegistry,
    username: str,
) -> Any:
    """The kind-representative value written for `field`."""
    kind = field.kind
    if kind == "string":
        return f"{token}-{field.name}"
    if kind == "text":
        return f"{token} long-form text for {field.name}: " + "lorem ipsum " * 8
    if kind == "enum":
        if field.allow_multiple_selections:
            # A list must reach the server as a
            # list, not as the string "['open', 'closed']".
            items = fixture_map.reference_lists[str(field.reference_list_name)].items
            return [item.code for item in items[-2:]]
        return _enum_code(fixture_map, field)
    if kind == "ref":
        return _ref_target_value(client, fixture_map, entity_name, token, cleanup)
    if kind == "user_ref":
        # Pre-encode the chooser JSON: the provisioned field reports STRING
        # (not USER_GROUP) in entity metadata, so the SDK's UserRef
        # auto-serialization never triggers for it.
        return serialize_user_group_value(UserRef(username))
    if kind == "boolean":
        return True
    if kind == "date":
        return _DATE_VALUE
    if kind == "datetime":
        return _DATETIME_VALUE
    if kind == "integer":
        return _INTEGER_VALUE
    if kind == "number":
        return _NUMBER_VALUE
    if kind == "object_json":
        # STRING/4000 on the wire: the caller owns the JSON encoding.
        return json.dumps(_OBJECT_JSON_VALUE, separators=(",", ":"))
    if kind == "list_json":
        return json.dumps(_LIST_JSON_VALUE, separators=(",", ":"))
    raise AssertionError(f"no representative value for field kind {kind!r}")


# ──────────────────────────────────────────────────────────────────────────
# Per-kind read-back comparators. Each documents the server contract it
# asserts; loosen only when the server demonstrably changes behavior.
# ──────────────────────────────────────────────────────────────────────────


def _as_utc_instant(value: Any) -> dt.datetime:
    """Normalize a server datetime read-back to an aware UTC datetime.

    The server returns ISO-8601 strings; accepts a trailing ``Z`` and
    fractional seconds. A naive string is interpreted as UTC.
    """
    assert isinstance(value, str), f"datetime read-back should be an ISO string, got {value!r}"
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def _compare_string(written: Any, read: Any) -> None:
    """STRING round-trips byte-identically."""
    assert read == written, f"string mismatch: wrote {written!r}, read {read!r}"


def _compare_enum(written: Any, read: Any) -> None:
    """REFERENCE_DATA reads back as the plain item code string; a multi-select
    field reads back as the list of codes."""
    if isinstance(written, list):
        assert isinstance(read, list), f"multi-select read back {read!r}, not a list"
        assert sorted(read) == sorted(written), f"wrote {written!r}, read {read!r}"
        return
    assert read == written, f"enum code mismatch: wrote {written!r}, read {read!r}"


def _compare_user_ref(written: Any, read: Any) -> None:
    """The pre-encoded chooser array string round-trips through the STRING
    column; compare parsed JSON so key order and whitespace are irrelevant."""
    assert isinstance(written, str)
    assert isinstance(read, str), f"user_ref read-back should be a JSON string, got {read!r}"
    assert json.loads(read) == json.loads(written), (
        f"user_ref mismatch: wrote {written!r}, read {read!r}"
    )


def _compare_masked_default(written: Any, read: Any) -> None:
    """A masked field's value is OMITTED from the default document
    representation (read as None) -- even for reveal-authorized callers.

    The full contract, incl. the reveal path, is asserted by
    ``test_live_masked_field_contract``.
    """
    assert read is None, (
        f"masked field should read as None on the default representation; "
        f"wrote {written!r}, read {read!r}"
    )


def _compare_boolean(written: Any, read: Any) -> None:
    """BOOLEAN reads back as JSON true/false (a Python bool), not a string."""
    assert isinstance(read, bool), f"boolean read-back should be a bool, got {read!r}"
    assert read == written


def _compare_date(written: Any, read: Any) -> None:
    """DATE reads back as a bare ``YYYY-MM-DD`` string with no time part."""
    assert isinstance(read, str), f"date read-back should be a string, got {read!r}"
    assert dt.date.fromisoformat(read) == written, (
        f"date mismatch: wrote {written.isoformat()}, read {read!r}"
    )


def _compare_datetime(written: Any, read: Any) -> None:
    """TIMESTAMP reads back as an ISO-8601 UTC string; compare as instants.

    No tolerance window: the server preserves the written instant exactly
    (only the serialization differs, e.g. added milliseconds / ``Z`` suffix).
    """
    assert _as_utc_instant(read) == written, (
        f"datetime instant mismatch: wrote {written.isoformat()}, read {read!r}"
    )


def _compare_integer(written: Any, read: Any) -> None:
    """INTEGER reads back as a JSON number (Python int), value-exact."""
    assert isinstance(read, int) and not isinstance(read, bool), (
        f"integer read-back should be an int, got {read!r}"
    )
    assert read == written


def _compare_number(written: Any, read: Any) -> None:
    """NUMERIC/DOUBLE reads back as a JSON number preserving both decimals."""
    assert isinstance(read, int | float) and not isinstance(read, bool), (
        f"number read-back should be numeric, got {read!r}"
    )
    assert read == pytest.approx(written, abs=1e-9), (
        f"number precision lost: wrote {written!r}, read {read!r}"
    )


def _compare_object_json(written: Any, read: Any) -> None:
    """object_json (STRING wire type) round-trips the JSON text; the parsed
    value must equal the original dict."""
    assert isinstance(read, str), f"object_json read-back should be a string, got {read!r}"
    assert json.loads(read) == _OBJECT_JSON_VALUE, (
        f"object_json mismatch: wrote {written!r}, read {read!r}"
    )


def _compare_list_json(written: Any, read: Any) -> None:
    """list_json (STRING wire type) round-trips the JSON text; the parsed
    value must equal the original list."""
    assert isinstance(read, str), f"list_json read-back should be a string, got {read!r}"
    assert json.loads(read) == _LIST_JSON_VALUE, (
        f"list_json mismatch: wrote {written!r}, read {read!r}"
    )


_COMPARATORS: dict[str, Callable[[Any, Any], None]] = {
    "string": _compare_string,
    "text": _compare_string,
    "enum": _compare_enum,
    "ref": _compare_string,  # STRING on the wire: byte-identical round-trip
    "user_ref": _compare_user_ref,
    "boolean": _compare_boolean,
    "date": _compare_date,
    "datetime": _compare_datetime,
    "integer": _compare_integer,
    "number": _compare_number,
    "object_json": _compare_object_json,
    "list_json": _compare_list_json,
}


def _field_spec(fixture_map: FixtureMap, entity_name: str, field_name: str) -> FieldSpec:
    entity = fixture_map.entities[entity_name]
    spec = next((f for f in entity.fields if f.name == field_name), None)
    assert spec is not None, f"manifest declares no field {entity_name}.{field_name}"
    return spec


# ──────────────────────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────────────────────


def test_live_field_round_trip(
    manifest_field_case: str,
    live_client: SVIClient,
    live_settings: Any,
    fixture_map: FixtureMap,
    cleanup_registry: CleanupRegistry,
    sdt_token: Callable[..., str],
) -> None:
    """Create a document carrying one kind-representative field value and
    assert the server's read-back contract via a FRESH get."""
    entity_name, _, field_name = manifest_field_case.partition(".")
    entity = fixture_map.entities[entity_name]
    field = _field_spec(fixture_map, entity_name, field_name)
    token = sdt_token()

    written = _write_value(
        field,
        entity_name=entity_name,
        token=token,
        client=live_client,
        fixture_map=fixture_map,
        cleanup=cleanup_registry,
        username=live_settings.username,
    )
    field_values = _required_values(entity, token)
    field_values[field.name] = written
    document = _create_document(
        live_client,
        entity_type_name=entity.name,
        field_values=field_values,
        cleanup=cleanup_registry,
    )

    # FRESH get: a brand-new snapshot from the server, never the create-time
    # handle's cached state.
    loaded = live_client.documents.get(
        entity_type_name=entity.name,
        document_id=document.document_id,
    )
    assert loaded is not None
    read = loaded.fields.get(field.name)
    comparator = _compare_masked_default if field.masked else _COMPARATORS[field.kind]
    if not field.masked:
        assert read is not None, f"{manifest_field_case}: wrote {written!r}, read back None"
    comparator(written, read)


def test_live_masked_field_contract(
    live_client: SVIClient,
    fixture_map: FixtureMap,
    cleanup_registry: CleanupRegistry,
    sdt_token: Callable[..., str],
) -> None:
    """The full masked-field read-back contract, for a reveal-AUTHORIZED user.

    The manifest masks ``sdt_person.national_id`` with
    ``authorized_to_reveal_masked: [sviusrs (group)]`` and the live-test user
    is a member of ``sviusrs`` -- yet the server contracts (verified live):

    1. The DEFAULT document representation (what ``documents.get`` uses)
       OMITS the masked value entirely -- it reads as ``None`` regardless of
       reveal authorization. Authorization only shows up in the enriched
       payload's ``fieldRestrictions.<type>.<field>.masked
       .currentUserIsAuthorizedToReveal`` flag.
    2. The ``minimally.masked.enriched.document+json`` representation returns
       the CLEARTEXT value for a reveal-authorized caller.
    3. The ``masked.enriched.document+json`` representation returns a
       fixed-length bullet placeholder (``•``), never the value.
    """
    masked_cases = [
        (entity, field)
        for entity in fixture_map.entities.values()
        for field in entity.fields
        if field.masked
    ]
    assert masked_cases, "manifest declares no masked field"
    entity, field = masked_cases[0]
    reveal_principals = {(p.type, p.id) for p in field.authorized_to_reveal_masked}
    assert ("group", "sviusrs") in reveal_principals, (
        "test assumes the live user's sviusrs group is reveal-authorized; "
        f"manifest declares {reveal_principals}"
    )

    token = sdt_token()
    secret = f"{token}-secret-{field.name}"
    field_values = _required_values(entity, token)
    field_values[field.name] = secret
    document = _create_document(
        live_client,
        entity_type_name=entity.name,
        field_values=field_values,
        cleanup=cleanup_registry,
    )

    # 1. Default representation: value omitted (None), restriction flag set.
    loaded = live_client.documents.get(
        entity_type_name=entity.name,
        document_id=document.document_id,
    )
    assert loaded is not None
    assert loaded.fields.get(field.name) is None, (
        "masked value must be omitted from the default document representation"
    )
    restriction = loaded.raw_dict()["fieldRestrictions"][entity.name][field.name]
    assert restriction["masked"]["currentUserIsAuthorizedToReveal"] is True

    # 2. Minimally-masked representation: cleartext for the authorized caller.
    # live-waiver: CustomEndpointClient.put, CustomEndpointClient.put_async,
    # CustomEndpointClient.patch, CustomEndpointClient.patch_async -- a raw PUT or
    # PATCH against a tenant route would repeat a write the typed services send
    # with their ETag guard; the origin lock and body handling are shared with
    # the GET below and pinned in tests/test_one_shot_bodies.py.
    assert isinstance(live_client.custom, CustomEndpointClient)
    minimally = live_client.custom.get(
        f"/svi-datahub/documents/{entity.name}/{document.document_id}",
        headers={"Accept": _MINIMALLY_MASKED_ACCEPT},
    )
    assert minimally.status_code == 200
    revealed = minimally.json()["fieldValues"].get(field.name)
    assert revealed == secret, (
        f"reveal-authorized minimally-masked read-back should be cleartext; "
        f"wrote {secret!r}, read {revealed!r}"
    )

    # 3. Fully-masked representation: bullet placeholder, never the value.
    masked = live_client.custom.get(
        f"/svi-datahub/documents/{entity.name}/{document.document_id}",
        headers={"Accept": _MASKED_ACCEPT},
    )
    assert masked.status_code == 200
    placeholder = masked.json()["fieldValues"].get(field.name)
    assert isinstance(placeholder, str) and placeholder, (
        f"masked representation should return a placeholder string, got {placeholder!r}"
    )
    assert set(placeholder) == {"•"}, (
        f"masked placeholder should be bullet characters, got {placeholder!r}"
    )
    assert secret not in placeholder

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class _StubField:
    name: str
    label: str
    data_type: str
    required: bool = False
    writable: bool = True
    constraining_list_name: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label,
            "data_type": self.data_type,
            "required": self.required,
            "writable": self.writable,
            "constraining_list_name": self.constraining_list_name,
        }


@dataclass
class _StubEntity:
    """Mirrors the local attributes of ``EntityTypeRecord`` that the CLI renders."""

    name: str
    label: str
    _fields: list[_StubField] = field(default_factory=list)
    id: int | None = None
    description: str | None = None
    mode: str | None = None
    data_store_name: str | None = "ds"
    table_name: str | None = None
    version: int | None = None
    parent_name: str | None = None
    system_reserved: bool = False
    history_enabled: bool = False
    indexed_for_search: bool = True
    conditions: list[Any] = field(default_factory=list)
    child_entity_type_names: list[str] = field(default_factory=list)

    def location_items(self) -> list[Any]:
        return []

    def time_items(self) -> list[Any]:
        return []

    def time_location_items(self) -> list[Any]:
        return []

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label,
            "fields": [f.to_dict() for f in self._fields],
        }

    def fields(self, *, writable_only: bool = False) -> list[_StubField]:
        if writable_only:
            return [f for f in self._fields if f.writable]
        return list(self._fields)


class _StubEntityTypes:
    def __init__(self, records: list[_StubEntity]) -> None:
        self._records = records

    def list(self, *, exclude_unauthorized: bool = False) -> list[_StubEntity]:
        return list(self._records)

    def get(self, *, name: str) -> _StubEntity | None:
        for record in self._records:
            if record.name == name:
                return record
        return None


@dataclass
class _StubRelType:
    qualified_name: str
    label: str
    from_object_name: str
    to_object_name: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "qualified_name": self.qualified_name,
            "label": self.label,
            "from_object_name": self.from_object_name,
            "to_object_name": self.to_object_name,
        }


class _StubRelTypes:
    def __init__(self, records: list[_StubRelType]) -> None:
        self._records = records

    def for_entity_type(
        self,
        *,
        entity_type_name: str,
        other_entity_type_name: str | None = None,
        type_: str | None = None,
    ) -> list[_StubRelType]:
        result = []
        for record in self._records:
            endpoints = {record.from_object_name, record.to_object_name}
            if entity_type_name not in endpoints:
                continue
            if other_entity_type_name is not None and other_entity_type_name not in endpoints:
                continue
            result.append(record)
        return result


class _StubConfig:
    def __init__(self, entities, relationships) -> None:
        self.entity_types = entities
        self.relationship_types = relationships


class _StubClient:
    def __init__(self, entities, relationships=None) -> None:
        self.admin = _StubConfig(entities, relationships or _StubRelTypes([]))

    def close(self) -> None:
        return None

    def __enter__(self) -> _StubClient:
        return self

    def __exit__(self, *_args: Any) -> None:
        return None


def _install_client(monkeypatch, client) -> None:
    from sasvi.cli import client as cli_client

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: client)


def test_entity_list_renders_names(cli_runner, sasvi_app, monkeypatch, configured_env):
    entities = _StubEntityTypes([
        _StubEntity("supplier", "Supplier"),
        _StubEntity("investigation", "Investigation"),
    ])
    _install_client(monkeypatch, _StubClient(entities))
    result = cli_runner.invoke(sasvi_app, ["entity", "list"])
    assert result.exit_code == 0, result.output
    assert "supplier" in result.output
    assert "Investigation" in result.output


def test_entity_show_not_found(cli_runner, sasvi_app, monkeypatch, configured_env):
    entities = _StubEntityTypes([])
    _install_client(monkeypatch, _StubClient(entities))
    result = cli_runner.invoke(sasvi_app, ["entity", "show", "nope"])
    assert result.exit_code == 4, result.output


def test_entity_show_suggests_close_match(cli_runner, sasvi_app, monkeypatch, configured_env):
    entities = _StubEntityTypes([
        _StubEntity("supplier", "Supplier"),
        _StubEntity("investigation", "Investigation"),
    ])
    _install_client(monkeypatch, _StubClient(entities))

    result = cli_runner.invoke(sasvi_app, ["entity", "show", "suplier"])
    assert result.exit_code == 4, result.output
    assert "Did you mean" in (result.stderr or result.output)
    assert "supplier" in (result.stderr or result.output)


def test_entity_fields_table(cli_runner, sasvi_app, monkeypatch, configured_env):
    entity = _StubEntity(
        "supplier",
        "Supplier",
        _fields=[
            _StubField("party_name_stnd", "Standard Name", "string", required=True),
            _StubField(
                "alert_category",
                "Alert Category",
                "string",
                constraining_list_name="alert_category",
            ),
        ],
    )
    _install_client(monkeypatch, _StubClient(_StubEntityTypes([entity])))

    result = cli_runner.invoke(sasvi_app, ["entity", "fields", "supplier"])
    assert result.exit_code == 0, result.output
    assert "party_name_stnd" in result.output
    assert "alert_category" in result.output


def test_entity_fields_writable_only(cli_runner, sasvi_app, monkeypatch, configured_env):
    entity = _StubEntity(
        "supplier",
        "Supplier",
        _fields=[
            _StubField("writable_one", "W", "string", writable=True),
            _StubField("readonly_one", "R", "string", writable=False),
        ],
    )
    _install_client(monkeypatch, _StubClient(_StubEntityTypes([entity])))

    result = cli_runner.invoke(
        sasvi_app, ["--json", "entity", "fields", "supplier", "--writable-only"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    names = {row["name"] for row in payload}
    assert names == {"writable_one"}


def test_relationship_between(cli_runner, sasvi_app, monkeypatch, configured_env):
    rels = _StubRelTypes([
        _StubRelType("sup_to_org", "Member of", "supplier", "organisation"),
        _StubRelType("org_to_inv", "Investigated", "organisation", "investigation"),
    ])
    _install_client(monkeypatch, _StubClient(_StubEntityTypes([]), relationships=rels))
    result = cli_runner.invoke(
        sasvi_app, ["--json", "relationship", "between", "supplier", "organisation"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert len(payload) == 1
    assert payload[0]["qualified_name"] == "sup_to_org"

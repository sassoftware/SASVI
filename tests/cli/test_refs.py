# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest


@dataclass
class _StubRecord:
    """Mimics ReferenceListRecord.to_dict() + attribute access."""

    name: str
    label: str

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "label": self.label, "id": f"id-{self.name}"}


@dataclass
class _StubItem:
    code: str
    label: str
    archived: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "label": self.label, "archived": self.archived}


class _StubItemsManager:
    def __init__(self, items: list[_StubItem]) -> None:
        self._items = items

    def list(self) -> list[_StubItem]:
        return list(self._items)


class _StubRecordWithItems(_StubRecord):
    items: _StubItemsManager

    def __init__(self, name: str, label: str, items: list[_StubItem]) -> None:
        super().__init__(name=name, label=label)
        self.items = _StubItemsManager(items)

    def validate_values(self, values, *, by="code", case_sensitive=True):
        valid = {item.code for item in self.items.list()}
        missing = [{"value": v} for v in values if v not in valid]

        class _Result:
            def __init__(self, missing_list):
                self.valid = not missing_list
                self.missing = missing_list
                self.duplicates: list[Any] = []

            def to_dict(self):
                return {
                    "valid": self.valid,
                    "checked_count": len(values),
                    "missing": self.missing,
                    "duplicates": self.duplicates,
                }

        return _Result(missing)


class _StubRefsService:
    def __init__(
        self,
        records: list[_StubRecord] | None = None,
        named: dict[str, _StubRecordWithItems] | None = None,
    ) -> None:
        self._records = records or []
        self._named = named or {}

    def list(self, *, max_items: int | None = None, page_size: int = 1000):
        self.page_sizes = [*getattr(self, "page_sizes", []), page_size]
        if max_items is not None:
            return self._records[:max_items]
        return list(self._records)

    def get(self, *, name: str):
        return self._named.get(name)


@dataclass
class _StubConfig:
    reference_lists: _StubRefsService


@dataclass
class _StubClient:
    refs: _StubRefsService

    def __post_init__(self) -> None:
        self.admin = _StubConfig(self.refs)

    def close(self) -> None:
        return None

    def __enter__(self) -> _StubClient:
        return self

    def __exit__(self, *_args: Any) -> None:
        return None


def _install_client(monkeypatch, client) -> None:
    from sasvi.cli import client as cli_client

    monkeypatch.setattr(cli_client, "build_client", lambda **_kw: client)


def test_refs_list_table(cli_runner, sasvi_app, monkeypatch, configured_env):
    records = [_StubRecord("alert_category", "Alert Category"), _StubRecord("priority", "Priority")]
    _install_client(monkeypatch, _StubClient(_StubRefsService(records=records)))

    result = cli_runner.invoke(sasvi_app, ["refs", "list"])
    assert result.exit_code == 0, result.output
    assert "alert_category" in result.output
    assert "Priority" in result.output


def test_refs_list_json(cli_runner, sasvi_app, monkeypatch, configured_env):
    records = [_StubRecord("alert_category", "Alert Category")]
    _install_client(monkeypatch, _StubClient(_StubRefsService(records=records)))

    result = cli_runner.invoke(sasvi_app, ["--json", "refs", "list"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload[0]["name"] == "alert_category"
    assert payload[0]["id"] == "id-alert_category"


def test_refs_show_not_found(cli_runner, sasvi_app, monkeypatch, configured_env):
    _install_client(monkeypatch, _StubClient(_StubRefsService()))
    result = cli_runner.invoke(sasvi_app, ["refs", "show", "nope"])
    assert result.exit_code == 4, result.output


def test_refs_show_suggests_close_match(cli_runner, sasvi_app, monkeypatch, configured_env):
    """A typo'd name surfaces ``Did you mean: <real-name>?`` in the hint."""

    records = [_StubRecord("alert_category", "Alert Category"), _StubRecord("priority", "P")]
    _install_client(monkeypatch, _StubClient(_StubRefsService(records=records)))

    result = cli_runner.invoke(sasvi_app, ["refs", "show", "alert_categry"])
    assert result.exit_code == 4, result.output
    assert "Did you mean" in (result.stderr or result.output)
    assert "alert_category" in (result.stderr or result.output)


def test_refs_items_renders_codes(cli_runner, sasvi_app, monkeypatch, configured_env):
    items = [_StubItem("HIGH", "High"), _StubItem("LOW", "Low")]
    named = {"risk": _StubRecordWithItems("risk", "Risk", items)}
    _install_client(monkeypatch, _StubClient(_StubRefsService(named=named)))

    result = cli_runner.invoke(sasvi_app, ["refs", "items", "risk"])
    assert result.exit_code == 0, result.output
    assert "HIGH" in result.output
    assert "LOW" in result.output


def test_refs_validate_missing_value_exit_one(cli_runner, sasvi_app, monkeypatch, configured_env):
    items = [_StubItem("HIGH", "High"), _StubItem("LOW", "Low")]
    named = {"risk": _StubRecordWithItems("risk", "Risk", items)}
    _install_client(monkeypatch, _StubClient(_StubRefsService(named=named)))

    result = cli_runner.invoke(sasvi_app, ["--json", "refs", "validate", "risk", "HIGH", "UNKNOWN"])
    assert result.exit_code == 1, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["valid"] is False
    assert any(issue["value"] == "UNKNOWN" for issue in payload["missing"])


def test_refs_validate_passes(cli_runner, sasvi_app, monkeypatch, configured_env):
    items = [_StubItem("HIGH", "High"), _StubItem("LOW", "Low")]
    named = {"risk": _StubRecordWithItems("risk", "Risk", items)}
    _install_client(monkeypatch, _StubClient(_StubRefsService(named=named)))

    result = cli_runner.invoke(sasvi_app, ["--json", "refs", "validate", "risk", "HIGH", "LOW"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["valid"] is True


def test_refs_export_writes_file(cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path):
    named = {"risk": _StubRecordWithItems("risk", "Risk", [])}
    _install_client(monkeypatch, _StubClient(_StubRefsService(named=named)))

    out = tmp_path / "risk.json"
    result = cli_runner.invoke(sasvi_app, ["refs", "export", "risk", str(out)])
    assert result.exit_code == 0, result.output
    assert out.is_file()
    payload = json.loads(out.read_text())
    assert payload["name"] == "risk"
    if sys.platform != "win32":
        # Exports can contain tenant data — owner-only from creation.
        import stat

        assert stat.S_IMODE(out.stat().st_mode) == 0o600


# --- refs create -------------------------------------------------------------


class _CreatingRefs(_StubRefsService):
    """Stub that records create_from_values / create_from_mapping calls."""

    def __init__(self) -> None:
        super().__init__()
        self.values_calls: list[dict[str, Any]] = []
        self.mapping_calls: list[dict[str, Any]] = []

    def create_from_values(self, name: str, values, **kwargs):
        self.values_calls.append({"name": name, "values": list(values), **kwargs})
        return _StubRecord(name=name, label=name)

    def create_from_mapping(self, name: str, items, **kwargs):
        self.mapping_calls.append({"name": name, "items": dict(items), **kwargs})
        return _StubRecord(name=name, label=name)


def test_refs_create_dry_run_does_not_call_api(cli_runner, sasvi_app, monkeypatch, configured_env):
    refs = _CreatingRefs()
    _install_client(monkeypatch, _StubClient(refs))

    result = cli_runner.invoke(
        sasvi_app,
        [
            "--json",
            "refs",
            "create",
            "risk",
            "--from-values",
            "High",
            "--from-values",
            "Low",
            "--dry-run",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["status"] == "dry-run"
    assert payload["plan"]["mode"] == "values"
    assert payload["plan"]["values"] == ["High", "Low"]
    assert refs.values_calls == []
    assert refs.mapping_calls == []


def test_refs_create_from_values_with_yes(cli_runner, sasvi_app, monkeypatch, configured_env):
    refs = _CreatingRefs()
    _install_client(monkeypatch, _StubClient(refs))

    result = cli_runner.invoke(
        sasvi_app,
        [
            "--json",
            "refs",
            "create",
            "risk",
            "--from-values",
            "High",
            "--from-values",
            "Low",
            "--yes",
        ],
    )
    assert result.exit_code == 0, result.output
    assert len(refs.values_calls) == 1
    call = refs.values_calls[0]
    assert call["name"] == "risk"
    assert call["values"] == ["High", "Low"]
    assert call["code_strategy"] == "upper_slug"


def test_refs_create_from_csv_two_columns(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    refs = _CreatingRefs()
    _install_client(monkeypatch, _StubClient(refs))
    csv_path = tmp_path / "risk.csv"
    csv_path.write_text("code,label\nHIGH,High\nLOW,Low\n", encoding="utf-8")

    result = cli_runner.invoke(
        sasvi_app,
        [
            "--json",
            "refs",
            "create",
            "risk",
            "--from-csv",
            str(csv_path),
            "--yes",
        ],
    )
    assert result.exit_code == 0, result.output
    assert len(refs.mapping_calls) == 1
    assert refs.mapping_calls[0]["items"] == {"HIGH": "High", "LOW": "Low"}
    assert refs.values_calls == []


def test_refs_create_from_csv_single_column(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    refs = _CreatingRefs()
    _install_client(monkeypatch, _StubClient(refs))
    csv_path = tmp_path / "risk.csv"
    csv_path.write_text("value\nHigh\nLow\n", encoding="utf-8")

    result = cli_runner.invoke(
        sasvi_app,
        [
            "--json",
            "refs",
            "create",
            "risk",
            "--from-csv",
            str(csv_path),
            "--yes",
        ],
    )
    assert result.exit_code == 0, result.output
    assert refs.values_calls[0]["values"] == ["High", "Low"]
    assert refs.mapping_calls == []


def test_refs_create_requires_yes_in_json_mode(cli_runner, sasvi_app, monkeypatch, configured_env):
    refs = _CreatingRefs()
    _install_client(monkeypatch, _StubClient(refs))
    result = cli_runner.invoke(
        sasvi_app,
        ["--json", "refs", "create", "risk", "--from-values", "High"],
    )
    assert result.exit_code == 2, result.output
    assert refs.values_calls == []


def test_refs_create_rejects_mixed_width_csv(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    refs = _CreatingRefs()
    _install_client(monkeypatch, _StubClient(refs))
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text("a\nb,c\n", encoding="utf-8")

    result = cli_runner.invoke(
        sasvi_app,
        ["--json", "refs", "create", "risk", "--from-csv", str(csv_path), "--yes"],
    )
    assert result.exit_code == 2, result.output


def test_refs_create_requires_one_of_values_or_csv(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    refs = _CreatingRefs()
    _install_client(monkeypatch, _StubClient(refs))
    result = cli_runner.invoke(sasvi_app, ["refs", "create", "risk", "--yes"])
    assert result.exit_code == 2, result.output


@pytest.mark.parametrize(
    "label",
    [
        "Suppliers [draft]",
        "[/]",
        "[link=https://evil.example]Open[/link]",
        "[bold red]URGENT[/bold red]",
    ],
)
def test_refs_list_shows_a_bracketed_label_as_it_is(
    cli_runner, sasvi_app, monkeypatch, configured_env, label
):
    """A label was parsed as Rich markup, so a tag vanished or `[/]` exited 70."""
    records = [_StubRecord("list-one", label)]
    _install_client(monkeypatch, _StubClient(_StubRefsService(records=records)))

    result = cli_runner.invoke(sasvi_app, ["refs", "list"])

    assert result.exit_code == 0, result.output
    assert label in result.output
    assert "internal error" not in (result.stderr or "")


def test_refs_list_does_not_turn_a_label_into_a_terminal_hyperlink(
    cli_runner, sasvi_app, monkeypatch, configured_env
):
    """`[link=…]` in a label became an OSC 8 hyperlink the user could not see."""
    monkeypatch.setenv("SASVI_COLOR", "always")
    from sasvi.cli import output

    monkeypatch.setattr(output, "_console_stdout", None)
    label = "x [link=https://evil.example]Open[/link]"
    _install_client(monkeypatch, _StubClient(_StubRefsService(records=[_StubRecord("l", label)])))

    result = cli_runner.invoke(sasvi_app, ["refs", "list"])

    assert result.exit_code == 0, result.output
    assert "\x1b]8;" not in result.output
    assert "[link=https://evil.example]Open[/link]" in result.output


def test_refs_list_page_size_follows_the_limit(cli_runner, sasvi_app, monkeypatch, configured_env):
    """`--limit 5` fetched a 1000-record page."""
    service = _StubRefsService(records=[_StubRecord("a", "A"), _StubRecord("b", "B")])
    _install_client(monkeypatch, _StubClient(service))

    result = cli_runner.invoke(sasvi_app, ["--json", "refs", "list", "--limit", "1"])

    assert result.exit_code == 0, result.output
    assert [row["name"] for row in json.loads(result.stdout)["data"]] == ["a"]
    assert service.page_sizes == [1]


@pytest.mark.parametrize(
    "argv",
    [
        ["refs", "validate", "risk", "HIGH", "--by", "bogus"],
        ["refs", "create", "risk", "--from-values", "A", "--code-strategy", "upper", "--dry-run"],
        ["refs", "create", "risk", "--from-values", "A", "--code-strategy", "upper", "--yes"],
    ],
    ids=["by", "code-strategy-dry-run", "code-strategy-yes"],
)
def test_an_unknown_choice_is_a_usage_error_before_anything_runs(
    cli_runner, sasvi_app, monkeypatch, configured_env, argv
):
    """A free-text value reached the SDK after the prompt and exited 1 with a trace hint."""
    service = _StubRefsService(records=[_StubRecord("risk", "Risk")])
    _install_client(monkeypatch, _StubClient(service))

    result = cli_runner.invoke(sasvi_app, argv)

    assert result.exit_code == 2, result.output
    assert "--verbose" not in result.output
    assert not hasattr(service, "page_sizes")


# --- Input and output hygiene ------------------------------------------------


def test_refs_create_from_csv_refuses_a_file_above_the_limit_unread(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """The stat runs before any byte is read, as the GeoJSON upload does."""
    from sasvi.cli.commands import refs as refs_mod

    refs = _CreatingRefs()
    _install_client(monkeypatch, _StubClient(refs))
    monkeypatch.setattr(refs_mod, "_MAX_CSV_BYTES", 8)
    csv_path = tmp_path / "risk.csv"
    csv_path.write_text("value\nHigh\nLow\n", encoding="utf-8")
    opened: list[str] = []
    original_open = Path.open

    def observed(self, *args, **kwargs):
        if self == csv_path:
            opened.append(str(self))
        return original_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", observed)

    result = cli_runner.invoke(
        sasvi_app, ["refs", "create", "risk", "--from-csv", str(csv_path), "--yes"]
    )

    assert result.exit_code == 2, result.output
    assert "above the 8-byte limit" in result.output
    assert opened == [], "the oversized CSV was read before it was refused"
    assert refs.values_calls == [] and refs.mapping_calls == []


def test_refs_export_refuses_an_existing_file_unless_overwrite(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """``refs export`` replaced an unrelated file silently."""
    named = {"risk": _StubRecordWithItems("risk", "Risk", [])}
    _install_client(monkeypatch, _StubClient(_StubRefsService(named=named)))
    out = tmp_path / "notes.json"
    out.write_text("my notes", encoding="utf-8")

    refused = cli_runner.invoke(sasvi_app, ["refs", "export", "risk", str(out)])
    assert refused.exit_code == 2, refused.output
    assert "already exists" in refused.output
    assert out.read_text(encoding="utf-8") == "my notes"

    replaced = cli_runner.invoke(sasvi_app, ["refs", "export", "risk", str(out), "--overwrite"])
    assert replaced.exit_code == 0, replaced.output
    assert json.loads(out.read_text())["name"] == "risk"


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="needs symlinks")
def test_refs_export_refuses_a_symlink_destination(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    named = {"risk": _StubRecordWithItems("risk", "Risk", [])}
    _install_client(monkeypatch, _StubClient(_StubRefsService(named=named)))
    victim = tmp_path / "victim.json"
    victim.write_text("untouched", encoding="utf-8")
    link = tmp_path / "link.json"
    link.symlink_to(victim)

    result = cli_runner.invoke(sasvi_app, ["refs", "export", "risk", str(link), "--overwrite"])

    assert result.exit_code == 2, result.output
    assert victim.read_text(encoding="utf-8") == "untouched"


def test_refs_show_items_and_export_emit_their_json_envelopes(
    cli_runner, sasvi_app, monkeypatch, configured_env, tmp_path
):
    """Each command names its schema; the conftest validates the payload."""
    items = [_StubItem("HIGH", "High")]
    named = {"risk": _StubRecordWithItems("risk", "Risk", items)}
    _install_client(monkeypatch, _StubClient(_StubRefsService(named=named)))

    show = json.loads(cli_runner.invoke(sasvi_app, ["--json", "refs", "show", "risk"]).stdout)
    listed = json.loads(cli_runner.invoke(sasvi_app, ["--json", "refs", "items", "risk"]).stdout)
    out = tmp_path / "risk.json"
    exported = cli_runner.invoke(sasvi_app, ["--json", "refs", "export", "risk", str(out)])

    assert show["schema"] == "sasvi.refs.show/1"
    assert show["data"]["name"] == "risk"
    assert listed == {
        "schema": "sasvi.refs.items/1",
        "data": [{"code": "HIGH", "label": "High", "archived": False}],
    }
    assert exported.exit_code == 0, exported.output
    assert json.loads(exported.stdout) == {
        "schema": "sasvi.refs.export/1",
        "data": {"status": "ok", "path": str(out)},
    }

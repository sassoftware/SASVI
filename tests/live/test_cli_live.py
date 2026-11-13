# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live tests for the ``sasvi`` CLI.

These tests drive the real ``sasvi.cli.app`` against a live Viya tenant using
Typer's ``CliRunner`` — the same in-process pattern ``tests/cli/`` uses, but
with a real :class:`SVIClient` underneath. They cover the read-only matrix the
manual smoke sweep ran by hand so that a regression like the close-before-render
bug fails CI instead of being found later.

Gating: everything here is read-only, so the whole module is
``live_read`` (tier 1) + ``smoke`` — ``tools/live_run.py --smoke`` picks the
tests up alongside the SDK live smoke tests and they run against any tenant
with zero provisioning. The module-local discovery fixtures *prefer* the manifest
``sdt_`` namespace when it exists on the tenant (deterministic on provisioned
tenants) and fall back to plain discovery otherwise (arbitrary tenants keep
working at tier 1).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from sasvi import SVIConfig, __version__, compatibility, generator_version
from sasvi.cli.app import app as sasvi_cli_app
from sasvi.cli.schemas import SCHEMA_VERSIONS, schema_name
from sasvi.cli.schemas.models import envelope_adapter
from sasvi.errors import SVIError
from tests.live_fixtures.session import FixtureMap

from .support import LiveSettings, is_absence

pytestmark = [pytest.mark.live, pytest.mark.live_read, pytest.mark.smoke]


@pytest.fixture
def cli_runner():
    from typer.testing import CliRunner

    return CliRunner()


@pytest.fixture
def sasvi_app():
    return sasvi_cli_app


@pytest.fixture(autouse=True)
def _cli_env_propagation(
    live_client,
    live_settings: LiveSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Propagate the live-client's resolved config into ``os.environ``.

    The CLI calls ``SVIClient.from_env()`` internally, which reads the same
    ``SASVI_*`` env vars ``live_settings_from_env`` does. The harness never
    changes ``verify_ssl`` on its own (the automatic fallback it once
    described was dead code), so the value forwarded here is the one the
    operator set, read back from the bound ``live_client``.
    """

    monkeypatch.setenv("SASVI_BASE_URL", live_settings.base_url)
    monkeypatch.setenv("SASVI_USERNAME", live_settings.username)
    monkeypatch.setenv("SASVI_PASSWORD", live_settings.password)
    # A CA bundle path was forwarded as "true", so the CLI dropped it.
    verify_ssl = live_client.runtime_config.verify_ssl
    monkeypatch.setenv(
        "SASVI_VERIFY_SSL",
        verify_ssl if isinstance(verify_ssl, str) else ("true" if verify_ssl else "false"),
    )
    assert isinstance(live_client.runtime_config, SVIConfig)
    # Force wide terminal so Rich tables don't truncate cell content in any
    # assertions that scan ``result.output`` (matches tests/cli/conftest.py).
    monkeypatch.setenv("COLUMNS", "200")
    # Belt-and-braces: a stale token in a developer's shell would override the
    # password grant we're trying to exercise.
    monkeypatch.delenv("SASVI_ACCESS_TOKEN", raising=False)


#: Schema name (``sasvi.refs.list/1``) to the command path that emits it.
_COMMAND_BY_SCHEMA = {schema_name(command): command for command in SCHEMA_VERSIONS}


def _envelope_data(stdout: str) -> Any:
    """Return the ``data`` of a ``--json`` document after validating its envelope.

    The document is checked against the command's shipped schema model, so a
    live run also proves the published output contract matches what a real
    tenant produces.
    """

    document = json.loads(stdout)
    assert set(document) == {"schema", "data"}, document
    command = _COMMAND_BY_SCHEMA.get(document["schema"])
    assert command is not None, f"unknown schema {document['schema']!r}"
    envelope_adapter(command).validate_json(stdout)
    return document["data"]


def _invoke_json(runner, app, *args: str) -> tuple[int, Any]:
    """Invoke the CLI with ``--json`` and return ``(exit_code, data)``.

    ``data`` is the envelope's payload, or ``None`` when the command wrote no
    document to stdout (errors go to stderr).
    """

    result = runner.invoke(app, ["--json", *args])
    data: Any = None
    if result.stdout.strip():
        data = _envelope_data(result.stdout)
    return result.exit_code, data


# --- Diagnostics -------------------------------------------------------------


def test_live_cli_version(cli_runner, sasvi_app) -> None:
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "version")
    assert exit_code == 0
    # `sasvi version --json` gained a `compatibility` block; this asserted exact
    # equality with {"version": ...} and had been failing ever since, unseen
    # because the live suite does not run in CI (live-verified 2026-09-16).
    assert payload["version"] == __version__
    assert payload["compatibility"] == compatibility().to_dict()
    # The generator version `sasvi doctor` prints next to the service majors.
    assert generator_version().count(".") == 2


def test_live_cli_auth_status(cli_runner, sasvi_app) -> None:
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "auth", "status")
    assert exit_code == 0
    assert payload is not None
    # The autouse fixture sets username+password and clears the access token.
    assert payload["effective_mode"] == "env: SASVI_USERNAME + SASVI_PASSWORD"
    assert payload["env"]["SASVI_BASE_URL"]
    assert payload["env"]["SASVI_ACCESS_TOKEN"] is None


def test_live_cli_doctor(cli_runner, sasvi_app) -> None:
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "doctor")
    assert exit_code == 0, payload
    assert payload is not None
    statuses = {row["name"]: row["status"] for row in payload}
    # The seven checks must all be present.
    assert set(statuses) >= {
        "env-base-url",
        "env-auth",
        "tls",
        "auth-acquire",
        "connection",
        "identity",
        "compat",
    }
    # No FAIL is allowed when running against a healthy tenant; SKIP is fine
    # for endpoints the tenant doesn't expose (e.g. identity).
    fails = [name for name, status in statuses.items() if status == "FAIL"]
    assert not fails, f"unexpected FAIL rows: {fails}"


def test_live_cli_whoami(cli_runner, sasvi_app) -> None:
    result = cli_runner.invoke(sasvi_app, ["--json", "whoami"])
    if result.exit_code == 1 and "identities" in (result.stderr or result.output):
        pytest.skip("tenant does not expose /identities/users/@currentUser")
    assert result.exit_code == 0, result.output
    payload = _envelope_data(result.stdout)
    assert "id" in payload


# --- Reference lists ---------------------------------------------------------
#
# The CLI is meant to be useful against arbitrary tenants, so its fixtures
# prefer the manifest ``sdt_`` objects when the tenant has them (deterministic
# on provisioned tenants) but always fall back to plain discovery.


@pytest.fixture(scope="session")
def first_reference_list_name(live_client, _fixture_map_or_none: FixtureMap | None) -> str:
    """Prefer a manifest reference list (``sdt_status`` first); else first listed."""
    if _fixture_map_or_none is not None:
        for name in _fixture_map_or_none.reference_lists:
            if live_client.admin.reference_lists.get(name=name) is not None:
                return name
    records = live_client.admin.reference_lists.list(max_items=5)
    if not records:
        pytest.skip("tenant does not expose any reference lists")
    return str(records[0].name)


@pytest.fixture(scope="session")
def first_reference_list_code(live_client, first_reference_list_name: str) -> str:
    record = live_client.admin.reference_lists.get(name=first_reference_list_name)
    assert record is not None
    items = record.items.list()
    if not items:
        pytest.skip(f"reference list {first_reference_list_name!r} has no items")
    return str(items[0].code)


def test_live_cli_refs_list(cli_runner, sasvi_app) -> None:
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "refs", "list", "--limit", "5")
    assert exit_code == 0, payload
    assert isinstance(payload, list)
    assert payload, "expected at least one reference list on the tenant"
    assert all("name" in row for row in payload)


def test_live_cli_refs_show(cli_runner, sasvi_app, first_reference_list_name: str) -> None:
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "refs", "show", first_reference_list_name
    )
    assert exit_code == 0, payload
    assert payload is not None
    assert payload.get("name") == first_reference_list_name


def test_live_cli_refs_items(cli_runner, sasvi_app, first_reference_list_name: str) -> None:
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "refs", "items", first_reference_list_name
    )
    assert exit_code == 0, payload
    assert isinstance(payload, list)
    assert payload, f"reference list {first_reference_list_name!r} unexpectedly empty"
    assert all("code" in item for item in payload)


def test_live_cli_refs_validate_pass(
    cli_runner,
    sasvi_app,
    first_reference_list_name: str,
    first_reference_list_code: str,
) -> None:
    exit_code, payload = _invoke_json(
        cli_runner,
        sasvi_app,
        "refs",
        "validate",
        first_reference_list_name,
        first_reference_list_code,
    )
    assert exit_code == 0, payload
    assert payload is not None
    assert payload["valid"] is True
    assert payload["missing"] == []


def test_live_cli_refs_validate_fail(cli_runner, sasvi_app, first_reference_list_name: str) -> None:
    bogus = "__sasvi_cli_live_definitely_not_a_real_code__"
    exit_code, payload = _invoke_json(
        cli_runner,
        sasvi_app,
        "refs",
        "validate",
        first_reference_list_name,
        bogus,
    )
    assert exit_code == 1, payload
    assert payload is not None
    assert payload["valid"] is False
    assert any(issue["value"] == bogus for issue in payload["missing"])


# --- Entity metadata ---------------------------------------------------------


@pytest.fixture(scope="session")
def discovered_entity_type(live_client, _fixture_map_or_none: FixtureMap | None) -> str:
    """Prefer a manifest entity (``sdt_person`` first); else first entity type."""
    entity_types = live_client.admin.entity_types.list()
    if not entity_types:
        pytest.skip("tenant has no entity types")
    names = [str(entity_type.name) for entity_type in entity_types]
    if _fixture_map_or_none is not None:
        for name in _fixture_map_or_none.entities:
            if name in names:
                return name
    return names[0]


@pytest.fixture(scope="session")
def discovered_relationship_type(live_client, _fixture_map_or_none: FixtureMap | None) -> Any:
    """Prefer a manifest relationship type; else first relationship type."""
    rel_types = live_client.admin.relationship_types.list()
    if not rel_types:
        pytest.skip("tenant has no relationship types")
    if _fixture_map_or_none is not None:
        manifest_names = set(_fixture_map_or_none.relationships)
        for rel in rel_types:
            if getattr(rel, "name", None) in manifest_names:
                return rel
    return rel_types[0]


def test_live_cli_entity_list(cli_runner, sasvi_app, discovered_entity_type: str) -> None:
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "entity", "list")
    assert exit_code == 0, payload
    assert isinstance(payload, list)
    names = {row["name"] for row in payload}
    assert discovered_entity_type in names


def test_live_cli_entity_show(cli_runner, sasvi_app, discovered_entity_type: str) -> None:
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "entity", "show", discovered_entity_type
    )
    assert exit_code == 0, payload
    assert payload is not None
    assert payload.get("name") == discovered_entity_type


def test_live_cli_entity_fields(cli_runner, sasvi_app, discovered_entity_type: str) -> None:
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "entity", "fields", discovered_entity_type
    )
    assert exit_code == 0, payload
    assert isinstance(payload, list)
    assert payload, f"{discovered_entity_type!r} should have at least one field"
    assert all("name" in row for row in payload)


def test_live_cli_relationship_between(
    cli_runner, sasvi_app, discovered_relationship_type: Any
) -> None:
    rel = discovered_relationship_type
    from_name = getattr(rel, "from_object_name", None)
    to_name = getattr(rel, "to_object_name", None)
    if not from_name or not to_name:
        pytest.skip("discovered relationship type lacks from/to object names")
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "relationship", "between", from_name, to_name
    )
    assert exit_code == 0, payload
    assert isinstance(payload, list)
    assert payload, f"expected at least one relationship type between {from_name!r} and {to_name!r}"


# --- Search + documents ------------------------------------------------------


@pytest.fixture(scope="session")
def discovered_search_type(live_client, _fixture_map_or_none: FixtureMap | None) -> str:
    """A SAND search type whose backing index actually responds.

    Manifest entities are probed first (their indexes are deterministic on a
    provisioned tenant). ``admin.search_types`` lists *configured* types, but
    on some tenants the SAND alias for a type isn't provisioned (the API
    returns 404). Probe in order and return the first one that successfully
    answers a tiny query.
    """

    from sasvi.search import Q

    candidates: list[str] = []
    if _fixture_map_or_none is not None:
        candidates.extend(_fixture_map_or_none.entities)
    search_types = live_client.admin.search_types.list(limit=10)
    candidates.extend(
        name for record in search_types if (name := str(record.name)) not in candidates
    )
    if not candidates:
        pytest.skip("tenant has no SAND search types configured")
    for name in candidates:
        try:
            # Q.text("*") = raw Lucene wildcard; bypasses safe-text escaping
            # so we can probe whether the index alias responds at all.
            live_client.search.types(name).query(Q.text("*")).summary(limit=1)
        except SVIError as exc:
            if not is_absence(exc):  # A missing alias is a 404; anything else fails
                raise
            continue
        return name
    pytest.skip("no configured SAND search type currently has a live index alias")


def test_live_cli_search(cli_runner, sasvi_app, discovered_search_type: str) -> None:
    """`sasvi search` returns a list and (when hits exist) the documented JSON
    shape — ``document_id``, ``entity_type_name``, ``label``, ``fields``."""

    # ``--lucene`` so ``*`` is interpreted as a wildcard; without it the safe
    # default would escape the star to a literal character and return zero hits.
    exit_code, payload = _invoke_json(
        cli_runner,
        sasvi_app,
        "search",
        discovered_search_type,
        "*",
        "--limit",
        "5",
        "--lucene",
    )
    assert exit_code == 0, payload
    assert isinstance(payload, list)
    for hit in payload:
        assert "document_id" in hit
        assert "entity_type_name" in hit
        assert "label" in hit
        assert hit["entity_type_name"] == discovered_search_type


@pytest.fixture(scope="session")
def discovered_document_ref(
    live_client,
    _fixture_map_or_none: FixtureMap | None,
    discovered_entity_type: str,
) -> tuple[str, str]:
    """Find one (entity_type, document_id) live, or skip.

    Same candidate ordering as ``residual.search_corpus``: manifest entities
    first, then the discovered entity type, then a bounded walk over the rest
    of the tenant's entity types.
    """

    candidates: list[str] = []
    if _fixture_map_or_none is not None:
        candidates.extend(_fixture_map_or_none.entities)
    if discovered_entity_type not in candidates:
        candidates.append(discovered_entity_type)
    fallback = sorted(
        name
        for entity_type in live_client.admin.entity_types.list()
        if (name := str(entity_type.name)) not in candidates
    )
    for name in [*candidates, *fallback[:10]]:
        try:
            docs = live_client.documents.list(entity_type_name=name, limit=1)
        except SVIError as exc:
            if not is_absence(exc):  # Some tenants gate listing per type
                raise
            continue
        if docs:
            return name, str(docs[0].document_id)
    pytest.skip("tenant has no documents reachable by the live client")


def test_live_cli_doc_get(cli_runner, sasvi_app, discovered_document_ref: tuple[str, str]) -> None:
    entity_type, document_id = discovered_document_ref
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "doc", "get", entity_type, document_id)
    assert exit_code == 0, payload
    assert payload is not None
    assert payload.get("document_id") == document_id


# --- Raw HTTP ----------------------------------------------------------------


def test_live_cli_raw_get_whoami(cli_runner, sasvi_app) -> None:
    result = cli_runner.invoke(
        sasvi_app, ["--json", "raw", "get", "/identities/users/@currentUser"]
    )
    if result.exit_code != 0:
        pytest.skip("tenant does not expose /identities/users/@currentUser via custom client")
    payload = _envelope_data(result.stdout)
    assert "id" in payload


# --- Configuration bundles ---------------------------------------------------


def test_live_cli_config_export_then_inspect(cli_runner, sasvi_app, tmp_path: Path) -> None:
    archive_path = tmp_path / "live_full.zip"
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "config", "export", str(archive_path))
    assert exit_code == 0, payload
    assert archive_path.is_file()
    assert payload is not None
    assert payload["status"] == "ok"
    assert payload["format"] == "sas-transport"
    assert payload["entry_count"] > 0

    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "config", "inspect", str(archive_path))
    assert exit_code == 0, payload
    assert payload is not None
    assert payload["format"] == "sas-transport"
    assert payload["folders"]


def test_live_cli_config_bundle_export_then_inspect(cli_runner, sasvi_app, tmp_path: Path) -> None:
    bundle_path = tmp_path / "live_bundle.zip"
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "config", "export", str(bundle_path), "--format", "bundle"
    )
    assert exit_code == 0, payload
    assert bundle_path.is_file()
    assert payload is not None
    assert payload["status"] == "ok"
    assert payload["size_bytes"] > 0

    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "config", "inspect", str(bundle_path))
    assert exit_code == 0, payload
    assert payload is not None
    assert payload["manifest"]["format"] == "sasvi.config-bundle"
    assert payload["components"]


# --- Indexing (read-only) ------------------------------------------------------


def test_live_cli_index_version(cli_runner, sasvi_app) -> None:
    """`sasvi index version` reports the SAND index format version."""
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "index", "version")
    assert exit_code == 0, payload
    assert isinstance(payload, dict)
    assert isinstance(payload.get("index_format_version"), int)
    assert isinstance(payload.get("upgrade_required"), bool)


def test_live_cli_index_name(cli_runner, sasvi_app, discovered_search_type: str) -> None:
    """`sasvi index name TYPE` resolves the current index for a searchable type."""
    # TYPE is positional since the CLI flag rename; `--type` exits 2 (usage).
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "index", "name", discovered_search_type
    )
    assert exit_code == 0, payload
    assert isinstance(payload, dict)
    assert payload.get("type_name") == discovered_search_type
    assert payload.get("name")


def test_live_cli_index_name_missing_type_exits_4(cli_runner, sasvi_app) -> None:
    """A type with no index exits 4 (not found) rather than crashing."""
    exit_code, _payload = _invoke_json(
        cli_runner, sasvi_app, "index", "name", "sdt_no_such_type_for_cli"
    )
    assert exit_code == 4


# --- Workflows + alerts (read-only) -------------------------------------------


def test_live_cli_workflow_definitions_list(cli_runner, sasvi_app) -> None:
    """`sasvi workflow definitions list --json` returns the documented row shape."""
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "workflow", "definitions", "list", "--limit", "5"
    )
    assert exit_code == 0, payload
    assert isinstance(payload, list)
    for row in payload[:1]:
        assert {"id", "name", "entity_name", "workflow_version"} <= set(row)


def test_live_cli_workflow_processes_list(cli_runner, sasvi_app) -> None:
    """`sasvi workflow processes list --view all --json` lists processes without error."""
    # `--all` means "every page" CLI-wide; the process view is `--view`.
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "workflow", "processes", "list", "--view", "all", "--limit", "5"
    )
    assert exit_code == 0, payload
    assert isinstance(payload, list)


def test_live_cli_alert_list_and_audit(cli_runner, sasvi_app) -> None:
    """`sasvi alert list` then `history --types` and `versions` on the first alert."""
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "alert", "list", "--limit", "1")
    assert exit_code == 0, payload
    assert isinstance(payload, list)
    if not payload:
        pytest.skip("tenant has no alerts")
    alert_id = payload[0]["document_id"]
    exit_code, types = _invoke_json(cli_runner, sasvi_app, "alert", "history", alert_id, "--types")
    assert exit_code == 0, types
    assert isinstance(types, list)
    exit_code, versions = _invoke_json(cli_runner, sasvi_app, "alert", "versions", alert_id)
    assert exit_code == 0, versions
    assert isinstance(versions, list) and versions

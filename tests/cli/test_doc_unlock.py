# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``sasvi doc unlock`` releases a lock left on a document.

Driven through the real SDK over ``httpx2.MockTransport`` so the assertions are
on the requests the command sends.
"""

from __future__ import annotations

import json
from typing import Any

from tests.cli.conftest import CliTransport

_DOCUMENT = {"id": "d1", "objectTypeName": "case", "fieldValues": {"title": "t"}}
_LOCKS = "/svi-datahub/locks/documents"


def _route(transport: CliTransport, *, locked: bool) -> None:
    transport.route("GET", "/svi-datahub/documents/case/d1", json=_DOCUMENT)
    transport.route("GET", _LOCKS, json=locked)
    transport.route("DELETE", _LOCKS, status=204)


def _lock_calls(transport: CliTransport) -> list[str]:
    return [method for method, path in transport.calls if path == _LOCKS]


def test_unlock_releases_a_held_lock(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    _route(cli_transport, locked=True)

    result = cli_runner.invoke(sasvi_app, ["--json", "doc", "unlock", "case", "d1", "--yes"])

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"] == {"released": True}
    assert _lock_calls(cli_transport) == ["GET", "DELETE"]
    (delete,) = [r for r in cli_transport.requests if r.method == "DELETE"]
    assert dict(delete.url.params) == {"type": "case", "id": "d1"}


def test_unlock_sends_no_delete_when_nothing_is_held(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    _route(cli_transport, locked=False)

    result = cli_runner.invoke(sasvi_app, ["--json", "doc", "unlock", "case", "d1", "--yes"])

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"] == {"released": False}
    assert _lock_calls(cli_transport) == ["GET"]


def test_unlock_force_skips_the_check(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    _route(cli_transport, locked=False)

    result = cli_runner.invoke(
        sasvi_app, ["--json", "doc", "unlock", "case", "d1", "--force", "--yes"]
    )

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["data"] == {"released": True}
    assert _lock_calls(cli_transport) == ["DELETE"]


def test_unlock_without_yes_sends_nothing(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    _route(cli_transport, locked=True)

    result = cli_runner.invoke(sasvi_app, ["--json", "doc", "unlock", "case", "d1"])

    assert result.exit_code == 2, result.output
    assert "--yes" in result.output
    assert cli_transport.requests == []


def test_unlock_missing_document_exits_4(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    result = cli_runner.invoke(sasvi_app, ["doc", "unlock", "case", "gone", "--yes"])

    assert result.exit_code == 4, result.output
    assert _lock_calls(cli_transport) == []


def test_unlock_refused_by_the_service_is_an_error(
    cli_runner: Any, sasvi_app: Any, cli_transport: CliTransport
) -> None:
    cli_transport.route("GET", "/svi-datahub/documents/case/d1", json=_DOCUMENT)
    cli_transport.route("GET", _LOCKS, json=True)
    cli_transport.route(
        "DELETE", _LOCKS, status=403, json={"httpStatusCode": 403, "message": "not the owner"}
    )

    result = cli_runner.invoke(sasvi_app, ["--json", "doc", "unlock", "case", "d1", "--yes"])

    assert result.exit_code != 0
    assert "released" not in result.stdout

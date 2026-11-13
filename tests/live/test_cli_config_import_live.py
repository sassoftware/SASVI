# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Live CLI config import: tier-3 (``live_config``) twin of ``test_cli_live``.

Split out of ``test_cli_live`` because that module is ``live_read`` + ``smoke``
for every test, and a self-import rewrites tenant configuration: it needs
exactly one tier marker (``tests/test_live_marker_hygiene.py``) and must not
run in the smoke subset.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.live_fixtures.tiering import tenant_import_allowed

from .test_cli_live import (  # noqa: F401 - fixtures are resolved by name
    _cli_env_propagation,
    _invoke_json,
    cli_runner,
    sasvi_app,
)

pytestmark = [pytest.mark.live, pytest.mark.live_config]


def test_live_cli_config_import_round_trips(
    cli_runner,  # noqa: F811 - pytest fixture imported above
    sasvi_app,  # noqa: F811
    tmp_path: Path,
) -> None:
    """``sasvi config import`` of the tenant's own bundle and transport archive.

    Opt-in like the SDK self-import (``SASVI_TEST_ALLOW_TENANT_IMPORT=1``): both
    imports rewrite configuration providers with no dry run. Live-verified on
    a blank RACE tenant, 2026-09-13: validate-only 200 for sand (alerts skipped
    by design), bundle import 200/200, transport import 202 → completed.
    """
    if not tenant_import_allowed():
        pytest.skip(
            "tenant-import-disabled: set SASVI_TEST_ALLOW_TENANT_IMPORT=1 on a throwaway tenant"
        )
    bundle_path = tmp_path / "self_bundle.zip"
    archive_path = tmp_path / "self_full.zip"
    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "config", "export", str(bundle_path), "--format", "bundle"
    )
    assert exit_code == 0, payload
    exit_code, payload = _invoke_json(cli_runner, sasvi_app, "config", "export", str(archive_path))
    assert exit_code == 0, payload

    # Without --yes in a non-interactive run nothing is sent (the refusal goes
    # to stderr, which _invoke_json does not capture; the exit code is the contract).
    exit_code, _ = _invoke_json(cli_runner, sasvi_app, "config", "import", str(bundle_path))
    assert exit_code != 0

    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "config", "import", str(bundle_path), "--validate-only", "--yes"
    )
    assert exit_code == 0, payload
    assert payload is not None
    by_component = {item["component"]: item for item in payload["components"]}
    assert by_component["sand"]["success"] is True
    assert by_component["alerts"]["skipped"] is True  # no validation-only alerts import

    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "config", "import", str(bundle_path), "--wait-for-refresh", "--yes"
    )
    assert exit_code == 0, payload
    assert payload is not None and payload["success"] is True
    assert all(item["success"] for item in payload["components"])

    exit_code, payload = _invoke_json(
        cli_runner, sasvi_app, "config", "import", str(archive_path), "--yes", "--timeout", "900"
    )
    assert exit_code == 0, payload
    assert payload is not None and payload["success"] is True
    assert payload["pending"] is False
    if payload["status_code"] == 202:
        assert payload["job_status"] == "completed"

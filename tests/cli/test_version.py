# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json

from sasvi import __version__, compatibility


def test_version_human(cli_runner, sasvi_app):
    result = cli_runner.invoke(sasvi_app, ["version"])
    assert result.exit_code == 0, result.output
    assert __version__ in result.stdout
    for cadence in compatibility().viya_cadences:
        assert f"{cadence.track} {cadence.version}" in result.stdout
    assert "alerts v9" in result.stdout


def test_version_json(cli_runner, sasvi_app):
    result = cli_runner.invoke(sasvi_app, ["--json", "version"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)["data"]
    assert payload["version"] == __version__
    assert payload["compatibility"] == compatibility().to_dict()


def test_help_lists_subcommands(cli_runner, sasvi_app):
    result = cli_runner.invoke(sasvi_app, ["--help"])
    assert result.exit_code == 0, result.output
    for command in ("auth", "doctor", "whoami", "version"):
        assert command in result.stdout


def test_json_and_quiet_are_mutually_exclusive(cli_runner, sasvi_app):
    result = cli_runner.invoke(sasvi_app, ["--json", "--quiet", "version"])
    assert result.exit_code != 0
    assert "cannot be combined" in result.stderr or "cannot be combined" in result.output

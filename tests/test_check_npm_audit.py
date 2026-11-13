# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The website audit gate fails on any advisory without a current exception."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest

from tools.check_npm_audit import EXCEPTIONS, check, load_exceptions, main

_TODAY = dt.date(2026, 10, 6)


def _report(*advisories: tuple[str, str]) -> dict[str, Any]:
    vulnerabilities: dict[str, Any] = {}
    for package, ghsa in advisories:
        vulnerabilities[package] = {
            "via": [{"name": package, "url": f"https://github.com/advisories/{ghsa}"}]
        }
        # A parent that is vulnerable only through the package names it, not a dict.
        vulnerabilities[f"parent-of-{package}"] = {"via": [package]}
    return {"vulnerabilities": vulnerabilities}


def _exception(advisory: str, review_by: str = "2027-01-31") -> dict[str, str]:
    return {"advisory": advisory, "package": "p", "review_by": review_by, "reason": "r"}


def test_an_advisory_without_an_exception_fails() -> None:
    failures, _ = check(_report(("braces", "GHSA-vfj7-8cjw-p6xm")), {}, today=_TODAY)
    assert failures == ["GHSA-vfj7-8cjw-p6xm (braces) has no exception"]


def test_a_current_exception_passes_and_an_expired_one_fails() -> None:
    report = _report(("braces", "GHSA-vfj7-8cjw-p6xm"))
    current = {"GHSA-vfj7-8cjw-p6xm": _exception("GHSA-vfj7-8cjw-p6xm")}
    assert check(report, current, today=_TODAY) == ([], [])
    expired = {"GHSA-vfj7-8cjw-p6xm": _exception("GHSA-vfj7-8cjw-p6xm", "2026-10-05")}
    failures, _ = check(report, expired, today=_TODAY)
    assert failures and "expired on 2026-10-05" in failures[0]


def test_an_exception_nothing_reports_is_named_for_removal() -> None:
    stale = {"GHSA-aaaa-bbbb-cccc": _exception("GHSA-aaaa-bbbb-cccc")}
    assert check({"vulnerabilities": {}}, stale, today=_TODAY) == (
        [],
        ["GHSA-aaaa-bbbb-cccc (p) is no longer reported; remove its exception"],
    )


def test_a_report_npm_could_not_produce_fails_closed(tmp_path: Path) -> None:
    report = tmp_path / "audit.json"
    report.write_text(json.dumps({"error": {"code": "ENOTFOUND"}}), encoding="utf-8")
    assert main([str(report)]) == 2


@pytest.mark.parametrize("missing", ["reason", "review_by"])
def test_an_exception_without_a_reason_or_date_is_rejected(tmp_path: Path, missing: str) -> None:
    entry = _exception("GHSA-aaaa-bbbb-cccc")
    del entry[missing]
    path = tmp_path / "exceptions.json"
    path.write_text(json.dumps({"exceptions": [entry]}), encoding="utf-8")
    with pytest.raises(ValueError, match=missing):
        load_exceptions(path)


def test_the_committed_exceptions_are_well_formed() -> None:
    exceptions = load_exceptions(EXCEPTIONS)
    assert exceptions
    for entry in exceptions.values():
        assert len(entry["reason"]) > 40, entry["advisory"]


def test_ci_runs_the_typecheck_and_the_audit_gate_on_node_22() -> None:
    root = Path(__file__).resolve().parents[1]
    ci = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    deploy = (root / ".github" / "workflows" / "deploy-doc.yml").read_text(encoding="utf-8")
    assert "npm run typecheck" in ci
    assert "tools.check_npm_audit npm-audit.json" in ci
    assert "node-version: 20" not in ci + deploy
    package = json.loads((root / "website" / "package.json").read_text(encoding="utf-8"))
    assert package["engines"]["node"] == ">=22.12.0"


def test_metadata_counts_without_named_advisories_fail() -> None:
    """Only the vulnerabilities map was trusted."""
    import datetime as dt

    from tools.check_npm_audit import check

    report = {"vulnerabilities": {}, "metadata": {"vulnerabilities": {"high": 2, "total": 2}}}
    failures, _ = check(report, {}, today=dt.date(2026, 10, 26))
    assert failures == ["the report's metadata counts 2 vulnerabilities but names no advisory"]


def test_an_exception_dated_past_the_horizon_fails() -> None:
    import datetime as dt

    from tools.check_npm_audit import check

    exceptions = {
        "GHSA-aaaa-bbbb-cccc": {
            "advisory": "GHSA-aaaa-bbbb-cccc",
            "package": "p",
            "review_by": "2030-01-01",
            "reason": "r",
        }
    }
    via = {"url": "https://github.com/advisories/GHSA-aaaa-bbbb-cccc", "name": "p"}
    report = {"vulnerabilities": {"p": {"via": [via]}}}
    failures, _ = check(report, exceptions, today=dt.date(2026, 10, 26))
    assert any("more than 183 days away" in failure for failure in failures)

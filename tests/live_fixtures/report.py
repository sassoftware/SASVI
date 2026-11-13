# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Capability report for live-test sessions.

Collects one `CapabilityRecord` per exercised capability and renders the lot
as JSON (written to ``artifacts/live/capability_report.json``) and as an
aligned plain-text table for the pytest terminal summary. The report never
carries credentials: the tenant is identified by bare hostname only.

Schema 2 records what a release needs to trust the run: which build was
tested (`sdk_version`, `python_version`, `git_commit`, `git_dirty`), which
tenant and cadence it ran against (`declared_viya_cadence`), what was selected
(`selection`), and how it ended (`outcomes`, `exit_status`, `failed`). Schema 1
recorded capabilities but not whether the session passed, so a report from a run
that failed halfway looked exactly like a clean one.
"""

from __future__ import annotations

import json
import platform
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

import pytest

#: Where session reports land: <repo-root>/artifacts/live.
REPORT_DIR = Path(__file__).resolve().parents[2] / "artifacts" / "live"

_TABLE_COLUMNS = ("name", "kind", "status", "tier", "reason")

#: Statuses that mean the capability was actually exercised against the tenant.
_EXERCISED = frozenset({"provisioned", "verified", "passed"})


def sdk_version() -> str:
    """Return the installed ``sasvi`` version, or ``"unknown"``."""
    try:
        from importlib.metadata import version

        return version("sasvi")
    except Exception:  # pragma: no cover - only when sasvi is not installed
        return "unknown"


def git_state(repo: Path | None = None) -> tuple[str, bool | None]:
    """Return the commit the run tested and whether the tree was dirty.

    A report from a dirty tree cannot be tied to a commit, which is exactly
    what a release needs to know before trusting it.

    Args:
        repo: Repository to inspect. Defaults to this file's repository.

    Returns:
        ``(commit, dirty)``. The commit is ``"unknown"`` and ``dirty`` is
        ``None`` when git is unavailable or the directory is not a checkout.
    """
    root = repo if repo is not None else Path(__file__).resolve().parents[2]

    def _git(*args: str) -> str | None:
        try:
            done = subprocess.run(
                ["git", *args], cwd=root, capture_output=True, text=True, timeout=10, check=False
            )
        except (OSError, subprocess.SubprocessError):  # pragma: no cover - no git
            return None
        return done.stdout.strip() if done.returncode == 0 else None

    commit = _git("rev-parse", "HEAD")
    if commit is None:
        return "unknown", None
    status = _git("status", "--porcelain")
    return commit, bool(status) if status is not None else None


def host_only(url: str) -> str:
    """Reduce a URL (or bare host) to its hostname — no scheme, creds, port, path."""
    text = url.strip()
    if not text:
        return ""
    if "//" not in text:
        # A bare host (possibly with userinfo/port/path fragments) — give
        # urlsplit a scheme so it parses the netloc instead of the path.
        text = f"//{text}"
    return urlsplit(text).hostname or ""


@dataclass
class CapabilityRecord:
    """One capability outcome for the session report."""

    name: str
    kind: str
    status: str  # provisioned|reused|verified|drifted|failed|tier-gated|skipped
    tier: int
    reason: str = ""


@dataclass
class CapabilityReport:
    """Session-level summary of live capabilities exercised (or gated)."""

    started: str
    finished: str
    base_url_host: str
    tier: int
    run_id: str
    records: list[CapabilityRecord] = field(default_factory=list)
    #: Cadence the operator declared for the tenant (``SASVI_TEST_VIYA_CADENCE``).
    declared_viya_cadence: str = ""
    #: The pytest selection this session ran, e.g. ``-m live tests/live``.
    selection: str = ""
    #: pytest's exit status. ``None`` until the session finishes.
    exit_status: int | None = None
    #: Node ids of the tests that failed or errored.
    failed: list[str] = field(default_factory=list)

    schema_version = 2

    def outcomes(self) -> dict[str, int]:
        """Count the records by status.

        Returns:
            ``{status: count}``, sorted by status, so a reader sees at a glance
            whether a run verified anything or only skipped.
        """
        return dict(sorted(Counter(record.status for record in self.records).items()))

    def exercised_count(self) -> int:
        """Return how many capabilities the tenant actually exercised."""
        return sum(1 for record in self.records if record.status in _EXERCISED)

    def to_json(self) -> str:
        commit, dirty = git_state()
        payload = {
            "schema_version": self.schema_version,
            "started": self.started,
            "finished": self.finished,
            # Defense in depth: even if a full URL was stored, emit host only.
            "base_url_host": host_only(self.base_url_host),
            "tier": self.tier,
            "run_id": self.run_id,
            "sdk_version": sdk_version(),
            "python_version": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "git_commit": commit,
            "git_dirty": dirty,
            "declared_viya_cadence": self.declared_viya_cadence,
            "selection": self.selection,
            "exit_status": self.exit_status,
            "outcomes": self.outcomes(),
            "exercised": self.exercised_count(),
            "failed": list(self.failed),
            "records": [
                {
                    "name": record.name,
                    "kind": record.kind,
                    "status": record.status,
                    "tier": record.tier,
                    "reason": record.reason,
                }
                for record in self.records
            ],
        }
        return json.dumps(payload, indent=2, sort_keys=False)

    def render_table(self) -> str:
        if not self.records:
            return "(no live capability records)"
        rows = [
            (record.name, record.kind, record.status, str(record.tier), record.reason)
            for record in self.records
        ]
        widths = [
            max(len(column), *(len(row[i]) for row in rows))
            for i, column in enumerate(_TABLE_COLUMNS)
        ]
        lines = [
            "  ".join(column.ljust(widths[i]) for i, column in enumerate(_TABLE_COLUMNS)).rstrip(),
            "  ".join("-" * widths[i] for i in range(len(_TABLE_COLUMNS))),
        ]
        lines.extend(
            "  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)).rstrip() for row in rows
        )
        return "\n".join(lines)


#: Stash slot the pytest plugin uses to accumulate the session's report.
REPORT_KEY: pytest.StashKey[CapabilityReport] = pytest.StashKey()


def write_report(report: CapabilityReport, directory: Path = REPORT_DIR) -> Path:
    """Write the session report, plus a copy that later runs cannot overwrite.

    ``capability_report.json`` is the latest run. The ``run_id`` copy beside it
    is what a release acceptance record cites, because the plain name is
    clobbered by the next session.

    Args:
        report: The session report to serialize.
        directory: Destination directory, created when missing.

    Returns:
        Path to ``capability_report.json``.
    """
    directory.mkdir(parents=True, exist_ok=True)
    payload = report.to_json() + "\n"
    path = directory / "capability_report.json"
    path.write_text(payload, encoding="utf-8")
    if report.run_id:
        (directory / f"capability_report-{report.run_id}.json").write_text(
            payload, encoding="utf-8"
        )
    return path


__all__ = [
    "REPORT_DIR",
    "REPORT_KEY",
    "CapabilityRecord",
    "CapabilityReport",
    "git_state",
    "host_only",
    "sdk_version",
    "write_report",
]

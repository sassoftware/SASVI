# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""``tools.release_check`` refuses a release before anything is uploaded."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tools import release_check
from tools.generate_sdk._fetch import SpecLockError
from tools.generate_sdk._specs import SERVICE_SPECS

from .git_checkout import needs_git

pytestmark = needs_git

_VERSION = "1.2.0"
_CHANGELOG = f"""# Changelog

## Unreleased

## {_VERSION} (2026-10-21)

### Added. Something useful

It does a thing.

## 1.1.0 (2026-09-01)

Older notes.
"""


def _git(root: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    return subprocess.run(
        ["git", *args], cwd=root, env=env, capture_output=True, text=True, check=True
    ).stdout.strip()


def _write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _commit(root: Path) -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "change")


def _record_evidence(root: Path, **overrides: object) -> None:
    record: dict[str, object] = {
        "version": _VERSION,
        "tier": "3",
        "counts": {"passed": 140, "failed": 0, "errors": 0, "skipped": 5},
        "trees": {tree: _git(root, "rev-parse", f"HEAD:{tree}") for tree in ("src", "tests")},
    }
    record.update(overrides)
    _write(root, f"release-evidence/v{_VERSION}.json", json.dumps(record))
    _commit(root)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A release-ready tree: every check passes."""
    _git(tmp_path, "init", "-q")
    _write(tmp_path, "pyproject.toml", f'[project]\nname = "sasvi"\nversion = "{_VERSION}"\n')
    _write(tmp_path, "src/sasvi/_version.py", f'__version__ = "{_VERSION}"\n')
    _write(tmp_path, "CHANGELOG.md", _CHANGELOG)
    _write(tmp_path, "tests/snapshots/public_api.json", '{"a": 1}')
    _write(tmp_path, "tests/snapshots/public_api_baseline.json", '{"a": 1}')
    _commit(tmp_path)
    _record_evidence(tmp_path)
    return tmp_path


def _not_on_pypi(url: str) -> int:
    return 404


_PINNED = {service.url: service.sha256 for service in SERVICE_SPECS.values()}


def _problems(root: Path, lookup=_not_on_pypi, spec_hash=_PINNED.__getitem__) -> list[str]:
    return release_check.run_checks(root, lookup=lookup, spec_hash=spec_hash).problems


def test_a_changed_spec_is_refused(repo: Path) -> None:
    changed = SERVICE_SPECS["workflows"].url

    problems = _problems(repo, spec_hash=lambda url: "0" if url == changed else _PINNED[url])

    assert len(problems) == 1
    assert "published workflows spec no longer matches" in problems[0]


def test_an_unreachable_spec_fails_closed(repo: Path) -> None:
    def down(url: str) -> str:
        raise SpecLockError("HTTP 403")

    problems = _problems(repo, spec_hash=down)

    assert len(problems) == len(SERVICE_SPECS)
    assert all("could not read the published" in p for p in problems)


def test_a_ready_release_passes_and_yields_its_notes(repo: Path) -> None:
    report = release_check.run_checks(repo, lookup=_not_on_pypi, spec_hash=_PINNED.__getitem__)

    assert report.problems == []
    notes = release_check.release_notes(report)
    assert "### Added. Something useful" in notes
    assert "Older notes" not in notes


def test_the_pypi_lookup_asks_for_this_version(repo: Path) -> None:
    asked: list[str] = []

    def lookup(url: str) -> int:
        asked.append(url)
        return 404

    release_check.run_checks(repo, lookup=lookup, spec_hash=_PINNED.__getitem__)

    assert asked == [f"https://pypi.org/pypi/sasvi/{_VERSION}/json"]


def test_a_version_already_on_pypi_is_refused(repo: Path) -> None:
    problems = _problems(repo, lookup=lambda url: 200)

    assert any("already on PyPI" in p for p in problems)


def test_an_unreachable_pypi_fails_closed(repo: Path) -> None:
    def down(url: str) -> int:
        raise OSError("no route")

    assert any("could not ask PyPI" in p for p in _problems(repo, lookup=down))


def test_mismatched_versions_are_refused(repo: Path) -> None:
    _write(repo, "src/sasvi/_version.py", '__version__ = "1.1.9"\n')

    assert any("_version.py declares '1.1.9'" in p for p in _problems(repo))


def test_a_missing_changelog_section_is_refused(repo: Path) -> None:
    _write(repo, "CHANGELOG.md", "# Changelog\n\n## Unreleased\n\n### Added. X\n")

    problems = _problems(repo)

    assert any(f"no '## {_VERSION} (YYYY-MM-DD)' section" in p for p in problems)
    assert any("entries under '## Unreleased'" in p for p in problems)


def test_a_stale_api_baseline_is_refused(repo: Path) -> None:
    _write(repo, "tests/snapshots/public_api.json", '{"a": 1, "b": 2}')

    assert any("--write-baseline" in p for p in _problems(repo))


def test_missing_live_evidence_is_refused(repo: Path) -> None:
    (repo / "release-evidence" / f"v{_VERSION}.json").unlink()

    assert any("is missing" in p for p in _problems(repo))


def test_evidence_for_other_code_is_refused(repo: Path) -> None:
    """A change to src/ after the live run invalidates the evidence."""
    _write(repo, "src/sasvi/client.py", "changed = True\n")
    _commit(repo)

    problems = _problems(repo)

    assert any("tested src/ tree" in p for p in problems)
    assert not any("tested tests/ tree" in p for p in problems)


@pytest.mark.parametrize(
    ("override", "fragment"),
    [
        ({"counts": {"passed": 139, "failed": 1, "errors": 0, "skipped": 5}}, "did not pass"),
        ({"counts": {"passed": 0, "failed": 0, "errors": 0, "skipped": 5}}, "did not pass"),
        ({"tier": "2"}, "tier '2'"),
    ],
)
def test_an_unclean_or_partial_live_run_is_refused(
    repo: Path, override: dict[str, object], fragment: str
) -> None:
    _record_evidence(repo, **override)

    assert any(fragment in p for p in _problems(repo))


def test_a_waiver_passes_and_is_announced_in_the_notes(repo: Path) -> None:
    _write(repo, f"release-evidence/v{_VERSION}.json", '{"waived": "no tenant this month"}')
    _commit(repo)

    report = release_check.run_checks(repo, lookup=_not_on_pypi, spec_hash=_PINNED.__getitem__)

    assert report.problems == []
    assert "no tenant this month" in release_check.release_notes(report)


def test_every_problem_is_reported_not_only_the_first(repo: Path) -> None:
    _write(repo, "src/sasvi/_version.py", '__version__ = "0.0.1"\n')
    _write(repo, "tests/snapshots/public_api.json", "{}")

    assert len(_problems(repo, lookup=lambda url: 200)) >= 3


def test_main_writes_the_notes_and_reports_failures(
    repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path_factory, capsys
) -> None:
    monkeypatch.setattr(release_check, "ROOT", repo)
    original = release_check.run_checks
    monkeypatch.setattr(release_check, "run_checks", lambda: original(repo, lookup=_not_on_pypi))
    notes = tmp_path_factory.mktemp("out") / "notes.md"

    assert release_check.main(["--notes", str(notes)]) == 0
    assert "Something useful" in notes.read_text()

    monkeypatch.setattr(release_check, "run_checks", lambda: original(repo, lookup=lambda url: 200))
    assert release_check.main([]) == 1
    assert "already on PyPI" in capsys.readouterr().err

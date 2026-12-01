# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Refuse a release before anything is built or uploaded.

PyPI never lets a version number be reused, so an upload with the wrong
version, notes or code is permanent. The release workflow runs this first::

    python -m tools.release_check --notes release_notes.md

It checks, for the version ``pyproject.toml`` declares:

- ``src/sasvi/_version.py`` declares the same version;
- the version is not on PyPI yet;
- ``CHANGELOG.md`` has a ``## <version> (YYYY-MM-DD)`` section and an empty
  ``## Unreleased`` section, if that heading is there at all;
- developer.sas.com still serves every pinned OpenAPI spec;
- the released API baseline equals the current API snapshot;
- ``release-evidence/v<version>.json`` records a clean tier-3 live run of
  exactly this ``src/`` and ``tests/`` tree, or a reason the run was waived.

Every failure is reported, not only the first. With ``--notes`` the version's
CHANGELOG section is written to that file for the GitHub release.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from tools.generate_sdk._fetch import SpecLockError, published_sha256
from tools.generate_sdk._specs import SERVICE_SPECS
from tools.wheel_smoke import project_version

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = "release-evidence"
PYPI_URL = "https://pypi.org/pypi/{name}/{version}/json"
PACKAGE = "sasvi"
#: The trees a live run's evidence must match.
EVIDENCE_TREES = ("src", "tests")
REQUIRED_TIER = "3"

#: Returns the HTTP status of a GET, or raises OSError when PyPI is unreachable.
StatusLookup = Callable[[str], int]
#: Returns the SHA-256 of the spec published at a URL, or raises SpecLockError.
SpecHash = Callable[[str], str]


@dataclass
class Report:
    """The outcome of every check, plus the release notes."""

    version: str
    problems: list[str] = field(default_factory=list)
    notes: str = ""
    waiver: str | None = None


def _pypi_status(url: str) -> int:
    request = urllib.request.Request(url, headers={"User-Agent": "sasvi-release-check"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - fixed https URL
            return int(response.status)
    except urllib.error.HTTPError as exc:
        return int(exc.code)


def _declared_package_version(root: Path) -> str | None:
    text = (root / "src" / "sasvi" / "_version.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.MULTILINE)
    return match.group(1) if match else None


def _sections(changelog: str) -> dict[str, str]:
    """Split a CHANGELOG into ``{heading: body}`` on its ``## `` headings."""
    sections: dict[str, str] = {}
    current: str | None = None
    lines: list[str] = []
    for line in changelog.splitlines():
        if line.startswith("## "):
            if current is not None:
                sections[current] = "\n".join(lines).strip()
            current, lines = line[3:].strip(), []
        elif current is not None:
            lines.append(line)
    if current is not None:
        sections[current] = "\n".join(lines).strip()
    return sections


def _tree_hash(root: Path, path: str) -> str:
    return subprocess.run(
        ["git", "rev-parse", f"HEAD:{path}"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def check_versions(root: Path, report: Report) -> None:
    """The two declared versions must agree."""
    declared = _declared_package_version(root)
    if declared != report.version:
        report.problems.append(
            f"pyproject.toml declares {report.version!r} but src/sasvi/_version.py "
            f"declares {declared!r}"
        )


def check_not_on_pypi(report: Report, lookup: StatusLookup) -> None:
    """The version must not exist on PyPI yet."""
    url = PYPI_URL.format(name=PACKAGE, version=report.version)
    try:
        status = lookup(url)
    except OSError as exc:
        report.problems.append(f"could not ask PyPI whether {report.version} exists: {exc}")
        return
    if status == 200:
        report.problems.append(
            f"{PACKAGE} {report.version} is already on PyPI; bump the version in "
            "pyproject.toml and src/sasvi/_version.py"
        )
    elif status != 404:
        report.problems.append(f"PyPI answered HTTP {status} for {url}; cannot tell")


def check_specs_published(report: Report, spec_hash: SpecHash) -> None:
    """Every pinned spec must still be what developer.sas.com serves."""
    # SAS changes specs in place. `tools.verify` reuses a local copy that matches
    # the lock, so it passed on a maintainer's machine while the release
    # workflow, which starts without one, could not have downloaded it.
    for key, service in SERVICE_SPECS.items():
        try:
            published = spec_hash(service.url)
        except SpecLockError as exc:
            report.problems.append(f"could not read the published {key} spec: {exc}")
            continue
        if published != service.sha256:
            report.problems.append(
                f"the published {key} spec no longer matches its pin; refresh it as "
                "website/docs/Contributing/Api-Version-Updates.md describes"
            )


def check_changelog(root: Path, report: Report) -> None:
    """A dated section for the version, and nothing left under Unreleased."""
    sections = _sections((root / "CHANGELOG.md").read_text(encoding="utf-8"))
    heading = re.compile(rf"^{re.escape(report.version)} \(\d{{4}}-\d{{2}}-\d{{2}}\)$")
    matches = [title for title in sections if heading.match(title)]
    if not matches:
        report.problems.append(
            f"CHANGELOG.md has no '## {report.version} (YYYY-MM-DD)' section; move the "
            "Unreleased entries under it"
        )
    else:
        report.notes = sections[matches[0]]
        if not report.notes:
            report.problems.append(f"the CHANGELOG section for {report.version} is empty")
    if sections.get("Unreleased"):
        report.problems.append(
            "CHANGELOG.md still has entries under '## Unreleased'; they would ship unannounced"
        )


def check_api_baseline(root: Path, report: Report) -> None:
    """The released baseline must be the surface being released."""
    snapshots = root / "tests" / "snapshots"
    current = json.loads((snapshots / "public_api.json").read_text(encoding="utf-8"))
    baseline = json.loads((snapshots / "public_api_baseline.json").read_text(encoding="utf-8"))
    if current != baseline:
        report.problems.append(
            "tests/snapshots/public_api_baseline.json is not the current API surface; run "
            "`python -m tools.api_snapshot --write-baseline` in the release change"
        )


def check_live_evidence(root: Path, report: Report) -> None:
    """A clean tier-3 live run of exactly this code, or a stated waiver."""
    # CI cannot reach a tenant, so the live run happens on a maintainer's
    # machine. Without a record tied to the code, a release could ship code no
    # tenant ever ran, and nothing would notice.
    path = root / EVIDENCE_DIR / f"v{report.version}.json"
    if not path.is_file():
        report.problems.append(
            f"{EVIDENCE_DIR}/{path.name} is missing; run "
            "`python -m tools.live_run --tier 3 --evidence` and commit the file, or "
            'commit {"waived": "<reason>"} there'
        )
        return
    try:
        evidence = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.problems.append(f"{EVIDENCE_DIR}/{path.name} is not JSON: {exc}")
        return
    waived = evidence.get("waived")
    if isinstance(waived, str) and waived.strip():
        report.waiver = waived.strip()
        return
    if str(evidence.get("tier")) != REQUIRED_TIER:
        report.problems.append(
            f"the live run in {path.name} was tier {evidence.get('tier')!r}, not tier "
            f"{REQUIRED_TIER}"
        )
    counts = evidence.get("counts", {})
    if counts.get("failed", 1) or counts.get("errors", 1) or not counts.get("passed"):
        report.problems.append(f"the live run in {path.name} did not pass cleanly: {counts}")
    trees = evidence.get("trees", {})
    for tree in EVIDENCE_TREES:
        actual = _tree_hash(root, tree)
        if trees.get(tree) != actual:
            report.problems.append(
                f"the live run in {path.name} tested {tree}/ tree {trees.get(tree)!r}, but "
                f"this commit has {actual!r}; rerun the live suite on this code"
            )


def run_checks(
    root: Path = ROOT,
    lookup: StatusLookup = _pypi_status,
    spec_hash: SpecHash = published_sha256,
) -> Report:
    """Run every release check and collect all failures.

    Args:
        root: Repository root.
        lookup: Returns the HTTP status for a PyPI JSON URL.
        spec_hash: Returns the SHA-256 of the spec published at a URL.

    Returns:
        The report: its ``problems`` list is empty when the release may proceed.
    """
    report = Report(version=project_version(root))
    check_versions(root, report)
    check_not_on_pypi(report, lookup)
    check_specs_published(report, spec_hash)
    check_changelog(root, report)
    check_api_baseline(root, report)
    check_live_evidence(root, report)
    return report


def release_notes(report: Report) -> str:
    """Return the GitHub release body for the version."""
    body = report.notes
    if report.waiver:
        body += f"\n\nNo live run covers exactly this release: {report.waiver}"
    return body.strip() + "\n"


def main(argv: list[str] | None = None) -> int:
    """Run the release checks.

    Args:
        argv: Optional argument list.

    Returns:
        ``0`` when the release may proceed, ``1`` otherwise.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--notes", type=Path, help="Write the version's release notes here.")
    args = parser.parse_args(argv)
    report = run_checks()
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if report.waiver:
        message = f"WARNING: v{report.version} ships without an exact live run: {report.waiver}"
        print(message, file=sys.stderr)
        if summary:
            with open(summary, "a", encoding="utf-8") as handle:
                handle.write(f"> **{message}**\n")
    if report.problems:
        print(f"release check FAILED for {PACKAGE} {report.version}:", file=sys.stderr)
        for problem in report.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    if args.notes:
        args.notes.write_text(release_notes(report), encoding="utf-8")
    print(f"release check passed for {PACKAGE} {report.version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

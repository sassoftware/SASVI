# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Lint workflows and local composite actions for action-pinning hygiene.

Run via ``.venv/bin/python -m tools.check_actions_pinned``. Exits non-zero
when any ``uses:`` line references an action by a non-SHA tag (e.g.
``@v4.2.2`` or ``@main``). In transition, the lint accepts
``@<version>`` strings while still flagging bare ``@v4`` floating tags;
operators should migrate every entry to a 40-char SHA before lifting the
allowance.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

_WORKFLOWS_DIR = Path(__file__).resolve().parent.parent / ".github" / "workflows"
_ACTIONS_DIR = Path(__file__).resolve().parent.parent / ".github" / "actions"

# Match `uses: owner/repo@<ref>` (skipping local actions of the form `./.github/...`).
# The leading list dash is optional — a step written ``name:`` first has a
# dash-less ``uses:`` line, and a reusable-workflow ``uses:`` at job level has no
# dash either. Both must still be scanned.
_USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s@]+)@(\S+)")

# A full SHA is 40 lowercase hex characters.
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")

# A patch-pinned tag we accept during the SHA migration: vMAJOR.MINOR.PATCH.
_PATCH_TAG_RE = re.compile(r"^v\d+\.\d+\.\d+$")

# `uses: docker://image:tag` has no `@`, so _USES_RE never matched it and
# a floating container tag ran unchecked. Any `uses:` line is now classified.
_ANY_USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*(\S+)")
_DOCKER_DIGEST_RE = re.compile(r"^docker://[^\s@]+@sha256:[0-9a-f]{64}$")


def _scan_workflow(path: Path) -> list[str]:
    findings: list[str] = []
    for lineno, line in enumerate(path.read_text().splitlines(), start=1):
        target = _ANY_USES_RE.match(line)
        if target is None or target.group(1).startswith("./"):
            continue
        reference = target.group(1).strip("'\"")
        if reference.startswith("docker://"):
            if not _DOCKER_DIGEST_RE.match(reference):
                findings.append(
                    f"{path.name}:{lineno}: {reference} is not pinned by digest. Use "
                    "docker://<image>@sha256:<64 hex>."
                )
            continue
        match = _USES_RE.match(line)
        if not match:
            findings.append(
                f"{path.name}:{lineno}: {reference} names no ref. Pin it to a 40-char commit SHA."
            )
            continue
        action, ref = match.group(1), match.group(2)
        if _SHA_RE.match(ref):
            continue
        if _PATCH_TAG_RE.match(ref):
            # Accept during migration but flag if floating-major slipped through.
            continue
        findings.append(
            f"{path.name}:{lineno}: {action}@{ref} is not SHA-pinned and not a "
            "patch tag (e.g. v4.2.2). Pin to a 40-char commit SHA."
        )
    return findings


def files_to_scan() -> list[Path]:
    """Return every workflow and every local composite action definition."""
    # Scan both .yml and .yaml — a workflow saved with the alternate
    # extension would otherwise escape the pinning check entirely.
    files = {*_WORKFLOWS_DIR.glob("*.yml"), *_WORKFLOWS_DIR.glob("*.yaml")}
    # A local composite action runs its own `uses:` steps, so an
    # unpinned action inside one reached the workflow that calls it unchecked.
    files |= {*_ACTIONS_DIR.glob("**/action.yml"), *_ACTIONS_DIR.glob("**/action.yaml")}
    return sorted(files)


def main() -> int:
    if not _WORKFLOWS_DIR.exists():
        # A missing directory passed, so a moved or misspelt path
        # silently turned the lint into a no-op.
        print(f"No workflows directory at {_WORKFLOWS_DIR}", file=sys.stderr)
        return 1
    all_findings: list[str] = []
    for path in files_to_scan():
        all_findings.extend(_scan_workflow(path))
    if all_findings:
        print("\n".join(all_findings))
        return 1
    print("All GitHub Actions are at least patch-pinned. Consider SHA pinning next.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

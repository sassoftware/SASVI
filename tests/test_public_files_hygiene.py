# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""No public file names a maintainer-only path, and none of them is tracked.

The maintainers keep their notes in a private companion repository: the
agent instructions (``AGENTS.md``, ``CLAUDE.md``), the security reviews
(``security/``), plans and analyses (``internal/``), the backlog
(``backlog.md``) and the engineering learnings (``LEARNINGS.md``). A
maintainer's clone may link them in locally; they are never tracked here.
None of it exists in this repository. A public file that names one of those
paths points its reader at something they cannot open, and a tracked copy
of one would publish it. The audit's negative control once found live
mentions in CHANGELOG.md and in a Contributing page.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent

#: Paths that live only in the private companion repository.
MAINTAINER_ONLY: tuple[str, ...] = (
    "AGENTS.md",
    "CLAUDE.md",
    "LEARNINGS.md",
    "backlog.md",
    "internal",
    "security",
)

#: Public files that may still name a maintainer-only path, as paths relative to
#: the repository root. Empty: every mention was fixed in the change that added
#: this gate.
_SKIP: frozenset[str] = frozenset()


def _pattern(names: list[str]) -> re.Pattern[str]:
    files = [re.escape(name) for name in names if "." in name]
    directories = [re.escape(name) for name in names if "." not in name]
    alternatives: list[str] = []
    if directories:
        # ``internal/`` and ``../security/reviews``, but not ``/security/`` inside
        # a URL and not the word ``security`` on its own.
        alternatives.append(r"(?:\.\./)*(?:" + "|".join(directories) + r")/")
    if files:
        alternatives.append(r"(?:" + "|".join(files) + r")\b")
    return re.compile(r"(?<![\w./-])(?:" + "|".join(alternatives) + ")")


def mentions(text: str, names: list[str]) -> list[tuple[int, str]]:
    """Return ``(line number, matched text)`` for every mention of a forbidden path."""
    pattern = _pattern(names)
    found: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        found.extend((number, match.group(0)) for match in pattern.finditer(line))
    return found


def _public_files() -> list[Path]:
    root_files = [
        path
        for path in sorted(_REPO_ROOT.glob("*"))
        if path.is_file()
        and path.suffix in {".md", ".txt"}
        and path.name not in MAINTAINER_ONLY
        and path.name != "CLAUDE.local.md"
    ]
    docs = sorted(
        path
        for path in (_REPO_ROOT / "website" / "docs").rglob("*")
        if path.is_file() and path.suffix in {".md", ".mdx"}
    )
    examples = sorted(
        path
        for path in (_REPO_ROOT / "examples").rglob("*")
        if path.is_file() and path.suffix in {".ipynb", ".py", ".md"}
    )
    return [*root_files, *docs, *examples]


_PUBLIC_FILES = _public_files()


def test_no_maintainer_only_path_is_tracked() -> None:
    if not (_REPO_ROOT / ".git").exists():
        pytest.skip("not a git checkout (sdist run)")
    tracked = subprocess.run(
        ["git", "ls-files", "--", *MAINTAINER_ONLY, ".claude", ".vscode"],
        cwd=_REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert not tracked, "these belong in the private companion repository, not here: " + ", ".join(
        tracked
    )


def test_the_matcher_takes_path_forms_and_leaves_plain_words() -> None:
    names = ["LEARNINGS.md", "backlog.md", "internal", "security"]
    text = "\n".join([
        "see internal/AGENTS.md and ../security/reviews/2026.md",
        "the backlog.md file; LEARNINGS.md too",
        "security is a plain word; internal matters; https://x.test/security/ is a URL",
        "docs/security/x and MYLEARNINGS.md and backlog.mdx are something else",
    ])
    assert mentions(text, names) == [
        (1, "internal/"),
        (1, "../security/"),
        (2, "backlog.md"),
        (2, "LEARNINGS.md"),
    ]


def test_the_public_set_covers_the_published_surfaces() -> None:
    relative = {str(path.relative_to(_REPO_ROOT)) for path in _PUBLIC_FILES}
    assert {"README.md", "CHANGELOG.md", "CONTRIBUTING.md"} <= relative
    assert not {"AGENTS.md", "CLAUDE.md"} & relative
    assert any(name.startswith("website/docs/") for name in relative)
    assert any(name.endswith(".ipynb") for name in relative)
    assert not {"LEARNINGS.md", "backlog.md"} & relative
    assert not any(name.startswith(("internal/", "security/", ".claude/")) for name in relative)


@pytest.mark.parametrize("path", _PUBLIC_FILES, ids=lambda p: str(p.relative_to(_REPO_ROOT)))
def test_no_public_file_names_a_maintainer_only_path(path: Path) -> None:
    relative = str(path.relative_to(_REPO_ROOT))
    if relative in _SKIP:
        pytest.skip("listed in _SKIP")
    found = mentions(path.read_text(encoding="utf-8", errors="replace"), list(MAINTAINER_ONLY))
    assert not found, (
        f"{relative} names a path that lives only in the maintainers' private "
        f"repository, so the reference dangles for a public reader: "
        + ", ".join(f"line {number}: {text!r}" for number, text in found)
    )

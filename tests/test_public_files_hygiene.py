# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""No public file names a path that ``scripts/promote.sh`` strips from ``main``.

``main`` is ``dev`` minus the paths in the script's ``EXCLUDE`` list, and the
published docs, the README, the CHANGELOG and the example notebooks are read
from ``main`` (or from the docs site built from it). A public file that names
``internal/``, ``security/``, ``backlog.md`` or ``LEARNINGS.md`` points its
reader at something that does not exist there and tells them where the
maintainer-only material lives. Nothing checked this; the audit's negative
control found live mentions in CHANGELOG.md and in a Contributing page.

The forbidden names are read from the script so the two cannot drift. The
dot-directories in that list (``.claude``, ``.vscode``) are tool configuration
a Contributing page may legitimately describe, so they are not forbidden.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_PROMOTE = _REPO_ROOT / "scripts" / "promote.sh"

#: Public files that may still name a stripped path, as paths relative to the
#: repository root. Empty: every current mention is fixed in the same change
#: that adds this gate.
_SKIP: frozenset[str] = frozenset()


def promoted_away() -> list[str]:
    """Return the ``EXCLUDE`` entries of ``scripts/promote.sh`` in file order."""
    text = _PROMOTE.read_text(encoding="utf-8")
    match = re.search(r"^EXCLUDE=\(\n(.*?)^\)", text, re.MULTILINE | re.DOTALL)
    assert match, "scripts/promote.sh no longer declares EXCLUDE=( ... ) one entry per line"
    entries = [line.strip() for line in match.group(1).splitlines()]
    return [entry for entry in entries if entry and not entry.startswith("#")]


def forbidden_names() -> list[str]:
    """Return the stripped paths a public file must not name (dot-directories excluded)."""
    return [entry for entry in promoted_away() if not entry.startswith(".")]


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
    stripped = set(promoted_away())
    root_files = [
        path
        for path in sorted(_REPO_ROOT.glob("*"))
        if path.is_file() and path.suffix in {".md", ".txt"} and path.name not in stripped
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


def test_the_promote_script_still_strips_the_maintainer_only_paths() -> None:
    names = promoted_away()
    for required in (
        "AGENTS.md",
        "CLAUDE.md",
        "LEARNINGS.md",
        "backlog.md",
        "internal",
        "security",
    ):
        assert required in names, f"scripts/promote.sh EXCLUDE no longer lists {required}"
    assert forbidden_names() == [
        "AGENTS.md",
        "CLAUDE.md",
        "LEARNINGS.md",
        "backlog.md",
        "internal",
        "security",
    ]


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
def test_no_public_file_names_a_path_stripped_from_main(path: Path) -> None:
    relative = str(path.relative_to(_REPO_ROOT))
    if relative in _SKIP:
        pytest.skip("listed in _SKIP")
    found = mentions(path.read_text(encoding="utf-8", errors="replace"), forbidden_names())
    assert not found, (
        f"{relative} names a path that scripts/promote.sh strips from main, so the "
        f"reference dangles for a public reader: "
        + ", ".join(f"line {number}: {text!r}" for number, text in found)
    )

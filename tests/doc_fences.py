# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Shared extraction of python code fences from the documentation.

Both the hygiene checks and the snippet checks read the same blocks, so the
parsing lives in one place.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOC_PAGES = sorted(
    path
    for pattern in ("website/docs/**/*.md", "website/docs/**/*.mdx")
    for path in REPO_ROOT.glob(pattern)
    if "website/docs/api/generated" not in path.as_posix()
)


@dataclass(frozen=True)
class Fence:
    """One python code block, with where it came from.

    Attributes:
        path: Documentation page the block is in.
        line: 1-based line of the block's first line of code.
        source: The block's code.
    """

    path: Path
    line: int
    source: str

    @property
    def location(self) -> str:
        """Return a ``path:line`` reference a reader can jump to."""
        return f"{self.path.relative_to(REPO_ROOT)}:{self.line}"

    @property
    def is_before_snippet(self) -> bool:
        """Whether the block deliberately shows a removed API ("# Before")."""
        first = self.source.strip().splitlines()[0] if self.source.strip() else ""
        return first.strip().lower().startswith("# before")


def python_fences(path: Path) -> list[Fence]:
    """Return every ```python / ```py block in one page.

    Args:
        path: Markdown page to read.

    Returns:
        The blocks, in document order.
    """
    return python_fences_from_text(path.read_text(encoding="utf-8"), path=path)


def python_fences_from_text(text: str, *, path: Path | None = None) -> list[Fence]:
    """Return every ```python / ```py block in ``text``.

    Args:
        text: Markdown source.
        path: Page the text came from, for the location reference.

    Returns:
        The blocks, in document order.
    """
    fences: list[Fence] = []
    current: list[str] | None = None
    start = 0
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if current is None:
            if stripped.startswith("```") and stripped[3:].strip().lower() in {"python", "py"}:
                current = []
                start = number + 1
        elif stripped.startswith("```"):
            fences.append(Fence(path=path or REPO_ROOT, line=start, source="\n".join(current)))
            current = None
        else:
            current.append(line)
    return fences

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Fold the generated per-module reference pages into one page per public package.

``pydoc-markdown`` renders one Markdown file per Python module. Loading the SDK
with ``packages:`` is what makes the reference contain anything at all (loading
only the top-level ``modules:`` renders each package's ``__init__.py`` alone, so
every re-exported name came out as a bare heading with no signature and no
docstring), but it names each output page after the module that defines the
symbol. Most of those modules are private: ``sasvi.documents._managers``,
``sasvi.admin._indexing``. Publishing those as reference URLs would advertise an
import path that callers must not use.

Every one of those symbols is re-exported from its package, so the package is the
honest unit of publication. This script merges each package's module pages into a
single ``index.md`` and deletes the per-module files. ``scripts/build_docs.sh``
runs it straight after ``pydoc-markdown``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

_FRONTMATTER = "---"

# Docusaurus parses .md as MDX, where a bare `{` opens a JavaScript expression.
# Docstrings are full of brace-bearing literals (``GET /admin/indices/{type}``,
# ``{code: label}``), and pydoc-markdown flattens an RST ``Example::`` block into
# undecorated prose, so `body={...}` reaches the page with nothing protecting it.
# The build then fails with "Could not parse expression with acorn" and does not
# name the file. Escape braces, but only outside code, where MDX is looking.
_CODE_SPAN = re.compile(r"(`+)(?:.|\n)*?\1")
_BRACES = str.maketrans({"{": "&#123;", "}": "&#125;"})


def _escape_mdx_braces(body: str) -> str:
    """Escape braces in prose so MDX does not read them as expressions.

    Args:
        body: Rendered Markdown for one page, frontmatter already removed.

    Returns:
        The same Markdown with braces outside fenced blocks and code spans
        replaced by HTML entities.
    """
    out: list[str] = []
    in_fence = False
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue
        # Escape only the stretches between code spans; a span's contents are
        # already literal to MDX.
        rebuilt, last = [], 0
        for match in _CODE_SPAN.finditer(line):
            rebuilt.append(line[last : match.start()].translate(_BRACES))
            rebuilt.append(match.group(0))
            last = match.end()
        rebuilt.append(line[last:].translate(_BRACES))
        out.append("".join(rebuilt))
    return "\n".join(out)


def _split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Return the page's frontmatter mapping and its body.

    Args:
        text: Full contents of a generated Markdown page.

    Returns:
        A ``(frontmatter, body)`` pair. The frontmatter is empty when the page
        has none.
    """
    if not text.startswith(_FRONTMATTER):
        return {}, text
    _, raw, body = text.split(_FRONTMATTER, 2)
    fields: dict[str, str] = {}
    for line in raw.strip().splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields, body.lstrip("\n")


def _merge_package(package_dir: Path, *, private_only: bool) -> int:
    """Merge one package directory's module pages into ``index.md``.

    Args:
        package_dir: Directory holding the generated pages for a single package.
        private_only: Fold in only the private (underscore-prefixed) module pages,
            leaving public ones as pages of their own. True for the reference root,
            where ``sasvi.errors``, ``sasvi.auth`` and their siblings are top-level
            modules callers import by name and that ``website/docs/api/index.md`` links to
            individually.

    Returns:
        The number of module pages folded in.
    """
    index = package_dir / "__init__.md"
    if not index.exists():
        return 0

    # Sorted so the output is byte-identical on every run; CI diffs the tree.
    fragments = sorted(
        path
        for path in package_dir.glob("*.md")
        if path.name != "__init__.md" and (path.name.startswith("_") or not private_only)
    )
    if not fragments:
        index.rename(package_dir / "index.md")
        return 0

    head, body = _split_frontmatter(index.read_text(encoding="utf-8"))
    parts = [body.rstrip()]
    for fragment in fragments:
        _, fragment_body = _split_frontmatter(fragment.read_text(encoding="utf-8"))
        fragment_body = fragment_body.strip()
        if fragment_body:
            parts.append(fragment_body)
        fragment.unlink()

    label = head.get("sidebar_label", package_dir.name)
    title = head.get("title", f"sasvi.{package_dir.name}")
    merged = f"---\nsidebar_label: {label}\ntitle: {title}\n---\n\n" + "\n\n".join(parts) + "\n"
    (package_dir / "index.md").write_text(merged, encoding="utf-8")
    index.unlink(missing_ok=True)
    return len(fragments)


def main(root: Path) -> int:
    """Merge every package under the generated reference root.

    Args:
        root: The ``website/docs/api/generated`` directory.

    Returns:
        Process exit code: 0 on success, 1 when the root does not exist.
    """
    if not root.is_dir():
        print(f"no generated reference at {root}", file=sys.stderr)
        return 1

    # pydoc-markdown writes this, nothing reads it: website/sidebars.ts pulls the
    # reference in with an `autogenerated` entry that walks the directory, and the
    # ids inside it point at the pre-rename `__init__` pages.
    (root / "sidebar.json").unlink(missing_ok=True)

    package_root = root / "sasvi"
    for package_dir in [package_root, *sorted(p for p in package_root.rglob("*") if p.is_dir())]:
        folded = _merge_package(package_dir, private_only=package_dir == package_root)
        if folded:
            print(f"{package_dir.relative_to(root)}: folded in {folded} module page(s)")

    # Every page, not only the merged ones: sasvi/values.md carries a brace-bearing
    # literal too, and it is never merged.
    escaped = 0
    for page in sorted(root.rglob("*.md")):
        head, body = _split_frontmatter(page.read_text(encoding="utf-8"))
        safe = _escape_mdx_braces(body)
        if safe != body:
            front = "".join(f"{key}: {value}\n" for key, value in head.items())
            page.write_text(f"---\n{front}---\n\n{safe}", encoding="utf-8")
            escaped += 1
    if escaped:
        print(f"escaped MDX braces in {escaped} page(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "website/docs/api/generated")))

# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Check that every source file carries the copyright and license header.

Run via ``.venv/bin/python -m tools.check_source_headers``. Exits non-zero and
lists the offending files when a source file does not start with the header.
``--fix`` writes the header into those files instead.

The header is the one the SAS open source starter kit requires. It sits at the
top of the file, above any other header, so license scanners find it. Only a
shebang line may come before it.

Source files are the Python, shell, TypeScript, JavaScript and CSS files that
git tracks or would track. Tool configuration (``CONFIG_FILES``) is exempt.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HEADER_LINES = (
    "Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.",
    "SPDX-License-Identifier: Apache-2.0",
)

# Suffix -> (comment prefix, comment suffix) for one header line.
_COMMENT_STYLES: dict[str, tuple[str, str]] = {
    ".py": ("# ", ""),
    ".sh": ("# ", ""),
    ".ts": ("// ", ""),
    ".tsx": ("// ", ""),
    ".js": ("// ", ""),
    ".css": ("/* ", " */"),
}

# Configuration, not source code: the starter kit ships these without a header.
# babel.config.js is not listed: the OSPO compliance check counts it as source.
CONFIG_FILES = frozenset({
    "website/docusaurus.config.ts",
    "website/sidebars.ts",
})


def render_header(suffix: str) -> str:
    """Return the header as comment lines for a file type.

    Args:
        suffix: File suffix including the dot, such as ``".py"``.

    Returns:
        The commented header, ending in a newline.
    """
    prefix, closing = _COMMENT_STYLES[suffix]
    return "".join(f"{prefix}{line}{closing}\n" for line in HEADER_LINES)


def has_header(text: str, suffix: str) -> bool:
    """Report whether file content starts with the header.

    Args:
        text: Full file content.
        suffix: File suffix including the dot.

    Returns:
        ``True`` when the header is the first thing in the file, or the first
        thing after a shebang line.
    """
    if text.startswith("#!"):
        text = text.partition("\n")[2]
    return text.startswith(render_header(suffix))


def add_header(text: str, suffix: str) -> str:
    """Return file content with the header in place.

    Args:
        text: Full file content.
        suffix: File suffix including the dot.

    Returns:
        ``text`` unchanged when it already has the header, otherwise ``text``
        with the header inserted at the top, below a shebang line if present.
    """
    if has_header(text, suffix):
        return text
    shebang = ""
    if text.startswith("#!"):
        first, newline, text = text.partition("\n")
        shebang = first + newline
    return shebang + render_header(suffix) + text


def stamp_tree(root: Path) -> None:
    """Write the header into every Python file under a directory.

    The SDK generator calls this on its build output, so generated code carries
    the header and ``tools.generate_sdk --check`` compares like with like.

    Args:
        root: Directory to walk.
    """
    for path in sorted(root.rglob("*.py")):
        stamp_file(path)


def stamp_file(path: Path) -> None:
    """Write the header into one source file if it lacks it.

    Args:
        path: File to update in place.
    """
    text = path.read_text(encoding="utf-8")
    stamped = add_header(text, path.suffix)
    if stamped != text:
        path.write_text(stamped, encoding="utf-8")


def source_files(root: Path = ROOT) -> list[Path]:
    """List the source files that must carry the header.

    Args:
        root: Repository root.

    Returns:
        Sorted paths of the tracked and untracked-but-not-ignored files whose
        suffix is a source type and that are not in ``CONFIG_FILES``.
    """
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    names = {name for name in result.stdout.split("\0") if name}
    return sorted(
        root / name
        for name in names
        if Path(name).suffix in _COMMENT_STYLES
        and name not in CONFIG_FILES
        and (root / name).is_file()
    )


def missing_headers(root: Path = ROOT) -> list[Path]:
    """Return the source files that do not start with the header.

    Args:
        root: Repository root.

    Returns:
        Sorted paths of the offending files.
    """
    return [
        path
        for path in source_files(root)
        if not has_header(path.read_text(encoding="utf-8"), path.suffix)
    ]


def main(argv: list[str] | None = None) -> int:
    """Check, or with ``--fix`` repair, the source headers.

    Args:
        argv: Command-line arguments; defaults to ``sys.argv[1:]``.

    Returns:
        ``0`` when every source file has the header, ``1`` otherwise.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fix", action="store_true", help="write the header into files missing it")
    args = parser.parse_args(argv)

    missing = missing_headers()
    if args.fix:
        for path in missing:
            stamp_file(path)
        print(f"added the source header to {len(missing)} file(s)")
        return 0
    if missing:
        print("Source files missing the copyright and license header:")
        for path in missing:
            print(f"  - {path.relative_to(ROOT)}")
        print("Run: python -m tools.check_source_headers --fix")
        return 1
    print("Every source file carries the copyright and license header.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

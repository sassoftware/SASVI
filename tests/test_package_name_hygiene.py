# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The old package name does not come back.

The SDK was renamed from ``svi`` to ``sasvi`` before its first publication. An
old branch, a pasted snippet or a stale doc page can bring the old import, the
old source path or the old environment prefix back, and nothing else would
notice: ``import svi`` in a docs page is only text.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# These four shapes are how the old name reappears. SAS service names
# (``svi-datahub``), the ``SVIClient`` class family and a client variable named
# ``svi`` are legitimate and match none of them.
_OLD_NAME = re.compile(
    r"^\s*(?:>>> )?(?:from|import)\s+svi\b"
    r"|\bsrc/svi\b"
    r"|(?<![A-Za-z0-9_])SVI_(?!ADMIN_ALLOW_DESTRUCTIVE)[A-Z]"
    r"|pip install [\"']?svi\b",
    re.MULTILINE,
)

# Records of the time before the rename, and files that quote the old name on purpose.
_EXEMPT_PREFIXES = (
    "internal/",
    "security/reviews/20",
)
_EXEMPT_FILES = {
    "CHANGELOG.md",  # the entry shows the before/after table
    "tests/test_package_name_hygiene.py",
}
_TEXT_SUFFIXES = {
    ".py", ".md", ".mdx", ".toml", ".yml", ".yaml", ".json", ".ipynb", ".sh", ".ts", ".tsx",
    ".example",
}  # fmt: skip


def _tracked_text_files() -> list[str]:
    listed = subprocess.run(
        ["git", "ls-files", "-c", "-o", "--exclude-standard"],
        check=True,
        capture_output=True,
        text=True,
        cwd=ROOT,
    ).stdout.splitlines()
    return [
        name
        for name in listed
        if Path(name).suffix in _TEXT_SUFFIXES
        and name not in _EXEMPT_FILES
        and not name.startswith(_EXEMPT_PREFIXES)
        and (ROOT / name).is_file()
    ]


def _old_names(text: str) -> list[str]:
    return [match.group(0).strip() for match in _OLD_NAME.finditer(text)]


def test_no_tracked_file_uses_the_old_package_name() -> None:
    hits = {
        name: found
        for name in _tracked_text_files()
        if (found := _old_names((ROOT / name).read_text(encoding="utf-8", errors="replace")))
    }
    assert not hits, f"The package is `sasvi` and the variables are `SASVI_*`: {hits}"


def test_the_guard_sees_each_old_shape() -> None:
    assert _old_names("from svi import SVIClient\n") == ["from svi"]
    assert _old_names("    import svi\n") == ["import svi"]
    assert _old_names("see `src/svi/errors.py`") == ["src/svi"]
    assert _old_names('os.environ["SVI_BASE_URL"]') == ["SVI_B"]
    assert _old_names("pip install svi") == ["pip install svi"]


def test_the_guard_leaves_legitimate_names_alone() -> None:
    kept = (
        "from sasvi import SVIClient\n"
        "svi = SVIClient.from_env()\n"
        "svi.documents.get(...)\n"
        'default_path="/svi-datahub"\n'
        "SASVI_BASE_URL=https://example.com\n"
        "SVI_ADMIN_ALLOW_DESTRUCTIVE=true\n"
        "class SVIError(Exception): ...\n"
    )
    assert _old_names(kept) == []

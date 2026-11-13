# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The docstring gate refuses internal fix numbers in public docstrings.

``F-<n>`` numbers name this repository's hardening fixes. The API reference is
generated from docstrings, so a number in a public docstring was published to
readers who had nothing to follow it to. The rule lives in
``tools.check_docstrings``. The number belongs in a ``#`` comment.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools.check_docstrings import FIX_NUMBER_HINT, find_fix_numbers, main

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC = _REPO_ROOT / "src" / "sasvi"
_REFERENCE_ROOT = _REPO_ROOT / "website" / "docs" / "api" / "generated"
_FIX_NUMBER = re.compile(r"\bF-\d+\b")

# Generated reference pages that may keep a fix number, each with its reason.
# Empty on purpose: nothing a reader sees needs one.
_REFERENCE_ALLOWLIST: dict[str, str] = {}


def _write(tmp_path: Path, source: str) -> Path:
    path = tmp_path / "sample.py"
    path.write_text(source, encoding="utf-8")
    return path


def _names(path: Path) -> list[str]:
    return [name for hits in find_fix_numbers(path).values() for _, name in hits]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param('"""Module summary (F-198)."""\n', ["<module>"], id="module"),
        pytest.param(
            '"""Module."""\n\n\ndef fetch():\n'
            '    """Fetch.\n\n    F-12: it used to hang.\n    """\n',
            ["fetch"],
            id="function-paragraph",
        ),
        pytest.param(
            '"""Module."""\n\n\nasync def fetch_async():\n'
            '    """Fetch, since F-229 in chunks."""\n',
            ["fetch_async"],
            id="async-function-inline",
        ),
        pytest.param(
            '"""Module."""\n\n\nclass Thing:\n    """A thing (F-3)."""\n\n'
            '    def run(self):\n        """Run it (F-4)."""\n\n'
            '    @property\n    def size(self):\n        """The size, per F-5."""\n',
            ["Thing", "Thing.run", "Thing.size"],
            id="class-method-property",
        ),
        pytest.param(
            '"""Module."""\n\nLIMIT = 3\n"""The limit.\n\nF-211: it was too low.\n"""\n',
            ["LIMIT"],
            id="attribute-docstring",
        ),
        pytest.param(
            '"""Module."""\n\n\nclass Thing:\n    """A thing."""\n\n'
            '    def __repr__(self):\n        """Redacted repr (F-30)."""\n',
            ["Thing.__repr__"],
            id="dunder-is-public",
        ),
    ],
)
def test_a_fix_number_in_a_public_docstring_is_reported(
    tmp_path: Path, source: str, expected: list[str]
) -> None:
    """Module, class, callable, property and attribute docstrings are all checked."""
    assert _names(_write(tmp_path, source)) == expected


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(
            '"""Module."""\n# F-198: the comment is where the number belongs.\n\n\n'
            'def fetch():\n    """Fetch."""\n    # F-12: it used to hang.\n',
            id="number-in-comments",
        ),
        pytest.param(
            '"""Module."""\n\n\ndef fetch():\n'
            '    """Read the UTF-8 body. RF-12 and F-sharp are not fix numbers."""\n',
            id="lookalikes",
        ),
    ],
)
def test_a_fix_number_outside_a_docstring_passes(tmp_path: Path, source: str) -> None:
    """Comments keep the number, and lookalike words do not match."""
    assert _names(_write(tmp_path, source)) == []


def test_private_names_are_exempt(tmp_path: Path) -> None:
    """A private callable, a private class's members and a private constant may keep one."""
    source = (
        '"""Module."""\n\n_LIMIT = 3\n"""F-1: private constant."""\n\n\n'
        'def _helper():\n    """F-2: private function."""\n\n\n'
        'class _Hidden:\n    """F-3: private class."""\n\n'
        '    def run(self):\n        """F-4: member of a private class."""\n\n\n'
        'class Shown:\n    """A public class."""\n\n'
        '    def _inner(self):\n        """F-5: private method."""\n'
    )
    assert _names(_write(tmp_path, source)) == []


def test_generated_packages_are_skipped_and_shims_are_not(tmp_path: Path) -> None:
    """``_generated`` and ``api`` are out of scope. ``types`` is rendered, so it is in."""
    for package in ("_generated", "api", "types"):
        (tmp_path / package).mkdir()
        (tmp_path / package / "__init__.py").write_text('"""Package (F-9)."""\n', encoding="utf-8")
    found = find_fix_numbers(tmp_path)
    assert [Path(key).parent.name for key in found] == ["types"]


def test_the_gate_fails_and_says_what_to_write_instead(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The exit code is 1 and the message says to describe the code in plain words."""
    path = _write(tmp_path, '"""Module."""\n\n\ndef fetch():\n    """Fetch (F-198)."""\n')
    assert main([str(path)]) == 1
    out = capsys.readouterr().out
    assert f"docstring of 'fetch' {FIX_NUMBER_HINT}" in out
    assert "plain words" in out


def test_no_public_docstring_in_the_sdk_names_a_fix_number() -> None:
    """The handwritten ``sasvi`` surface is clean."""
    found = find_fix_numbers(_SRC)
    formatted = [
        f"{path}:{lineno}: {name}" for path, hits in found.items() for lineno, name in hits
    ]
    assert not formatted, f"These docstrings {FIX_NUMBER_HINT}:\n" + "\n".join(formatted)


def test_the_generated_api_reference_names_no_fix_number() -> None:
    """Nothing under ``website/docs/api/generated`` shows a reader an ``F-<n>``."""
    pages = sorted(_REFERENCE_ROOT.rglob("*.md*"))
    if not pages:
        pytest.skip(f"no generated reference under {_REFERENCE_ROOT}; run scripts/build_docs.sh")
    offenders: list[str] = []
    for page in pages:
        rel = page.relative_to(_REFERENCE_ROOT).as_posix()
        if rel in _REFERENCE_ALLOWLIST:
            continue
        for lineno, line in enumerate(page.read_text(encoding="utf-8").splitlines(), start=1):
            if _FIX_NUMBER.search(line):
                offenders.append(f"{rel}:{lineno}: {line.strip()[:120]}")
    assert not offenders, (
        "The API reference is generated from docstrings, and these lines publish an "
        "internal fix number. Move it to a `#` comment and regenerate:\n" + "\n".join(offenders)
    )


def test_user_facing_docs_name_no_fix_number() -> None:
    """Guides and the landing page explain behaviour without the internal number.

    ``website/docs/Contributing`` is for people working in this repository and may keep them.
    """
    docs = _REPO_ROOT / "website" / "docs"
    offenders = [
        f"{page.relative_to(docs).as_posix()}:{lineno}"
        for page in sorted(docs.rglob("*.md*"))
        if "Contributing" not in page.relative_to(docs).parts
        and "generated" not in page.relative_to(docs).parts
        for lineno, line in enumerate(page.read_text(encoding="utf-8").splitlines(), start=1)
        if _FIX_NUMBER.search(line)
    ]
    assert not offenders, "Rephrase without the fix number:\n" + "\n".join(offenders)

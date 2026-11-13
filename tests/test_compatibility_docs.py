# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The published compatibility tables must match what the package reports.

sasvi.compatibility() is the source of truth: service majors come from the generator manifest and
Viya cadences from ``sasvi._compatibility._VIYA_CADENCES``. The docs matrix and the README table
repeat them for readers, and this test keeps the three from drifting apart.
"""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

from sasvi import __version__, compatibility

ROOT = Path(__file__).resolve().parents[1]
MATRIX_PAGE = ROOT / "website" / "docs" / "concepts" / "compatibility-and-viya-cadence.md"
README = ROOT / "README.md"

# Service columns of the docs matrix, in order, mapped to generator manifest keys.
_SERVICE_COLUMNS = (
    ("Alerts", "alerts"),
    ("Datahub", "datahub"),
    ("SAND", "sand"),
    ("Workflows", "workflows"),
    ("Files", "files"),
    ("Folders", "folders"),
    ("SASLogon", "saslogon"),
    ("Transport", "transport"),
)
# Written out rather than an em dash: the published tables are prose, and the
# dash read as a typo next to real cadence values.
_EMPTY = "None yet"


class _TableRows(HTMLParser):
    """Collect the text of every <td>/<th> cell, grouped by <tr>."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            self._cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cell is not None:
            self.rows[-1].append("".join(self._cell).strip())
            self._cell = None

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)


def _expected_cadences(track: str) -> str:
    versions = [c.version for c in compatibility().viya_cadences if c.track == track]
    return ", ".join(versions) or _EMPTY


def _matrix_row() -> list[str]:
    parser = _TableRows()
    parser.feed(MATRIX_PAGE.read_text(encoding="utf-8"))
    rows = [row for row in parser.rows if row and row[0] == __version__]
    assert len(rows) == 1, (
        f"{MATRIX_PAGE.relative_to(ROOT)}: expected exactly one matrix row for sasvi "
        f"{__version__}, found {len(rows)}"
    )
    return rows[0]


def test_docs_matrix_header_lists_the_expected_service_columns():
    parser = _TableRows()
    parser.feed(MATRIX_PAGE.read_text(encoding="utf-8"))
    headers = [cell for row in parser.rows for cell in row]
    positions = [headers.index(label) for label, _ in _SERVICE_COLUMNS]
    assert positions == sorted(positions), (
        f"{MATRIX_PAGE.relative_to(ROOT)}: service columns must appear in the order "
        f"{[label for label, _ in _SERVICE_COLUMNS]}"
    )


def test_docs_matrix_row_matches_the_package():
    row = _matrix_row()
    # sasvi-version, Viya Stable, Viya LTS, one cell per service, Notes.
    assert len(row) == 3 + len(_SERVICE_COLUMNS) + 1, row
    page = MATRIX_PAGE.relative_to(ROOT)
    assert row[1] == _expected_cadences("Stable"), f"{page}: Viya Stable cell for {__version__}"
    assert row[2] == _expected_cadences("LTS"), f"{page}: Viya LTS cell for {__version__}"
    majors = {s.service: f"v{s.major}" for s in compatibility().services}
    for (label, key), cell in zip(_SERVICE_COLUMNS, row[3:-1], strict=True):
        assert cell == majors.get(key, _EMPTY), f"{page}: {label} cell for {__version__}"


def test_every_manifest_service_has_a_matrix_column():
    columns = {key for _, key in _SERVICE_COLUMNS}
    missing = {s.service for s in compatibility().services} - columns
    assert not missing, f"{MATRIX_PAGE.relative_to(ROOT)}: add matrix columns for {missing}"


def test_readme_table_matches_the_package():
    text = README.read_text(encoding="utf-8")
    section = text.split("\n### Compatibility\n", 1)[1].split("\n## ", 1)[0]
    rows = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in section.splitlines()
        if line.strip().startswith("|")
    ]
    matches = [row for row in rows if row[0] == f"`{__version__}`"]
    assert len(matches) == 1, f"README.md: expected one compatibility row for `{__version__}`"
    row = matches[0]
    assert row[1] == _expected_cadences("Stable"), "README.md: Viya Stable cell"
    assert row[2] == _expected_cadences("LTS"), "README.md: Viya LTS cell"


def test_not_yet_live_verified_note_matches_the_package():
    """The page may claim "not yet live-verified" only while that is true.

    ``live_verified_on`` is the claim that a real tenant ran this code. When one
    is set the note has to go, and while none is set it has to stay -- otherwise
    the page drifts into implying verification nobody performed.
    """
    verified = [
        cadence for cadence in compatibility().viya_cadences if cadence.live_verified_on is not None
    ]
    note = "not yet live-verified"
    page = MATRIX_PAGE.read_text(encoding="utf-8")

    if verified:
        assert note not in page, (
            f"{MATRIX_PAGE.relative_to(ROOT)} still says {note!r}, but "
            f"{[c.version for c in verified]} carry a live_verified_on date"
        )
    else:
        assert note in page, (
            f"{MATRIX_PAGE.relative_to(ROOT)} must say {note!r} while no cadence "
            "has a live_verified_on date"
        )

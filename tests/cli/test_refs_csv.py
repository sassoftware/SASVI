# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""`sasvi refs create --from-csv` reads the file as CSV, not as lines.

The file was split into lines before the csv module saw it, so a newline
inside a quoted field disappeared from the value. Excel's "CSV UTF-8" byte-order
mark turned the header into data, and a file in another encoding crashed with
an internal error instead of a usage error.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from sasvi.cli.commands.refs import _parse_csv_input
from sasvi.cli.errors import CLIAbort


def test_a_quoted_newline_is_kept_in_the_value(tmp_path: Path) -> None:
    path = tmp_path / "list.csv"
    path.write_bytes(b'code,label\r\nA,"first\nsecond"\r\n')
    mode, values, mapping = _parse_csv_input(path)
    assert mode == "mapping"
    assert mapping == {"A": "first\nsecond"}


def test_an_excel_byte_order_mark_does_not_turn_the_header_into_data(tmp_path: Path) -> None:
    path = tmp_path / "list.csv"
    path.write_bytes("﻿code,label\r\nA,Alpha\r\n".encode())
    assert _parse_csv_input(path) == ("mapping", None, {"A": "Alpha"})


def test_a_file_that_is_not_utf8_is_a_usage_error(tmp_path: Path) -> None:
    path = tmp_path / "list.csv"
    path.write_bytes("code,label\nA,caf\xe9\n".encode("latin-1"))
    with pytest.raises(CLIAbort) as excinfo:
        _parse_csv_input(path)
    assert excinfo.value.exit_code == 2


@pytest.mark.parametrize(
    ("content", "row", "what"),
    [
        ("code,label\nA,Alpha\n,Beta\n", 3, "empty code"),
        ("code,label\nA,\n", 2, "empty label"),
        ("A,\nB,\n", 1, "empty label"),
    ],
    ids=["empty-code", "empty-label", "trailing-comma"],
)
def test_an_empty_code_or_label_cell_is_a_usage_error_with_its_row(
    tmp_path: Path, content: str, row: int, what: str
) -> None:
    """An empty cell went to the tenant as "" and a trailing comma made a mapping."""
    path = tmp_path / "list.csv"
    path.write_text(content)

    with pytest.raises(CLIAbort) as excinfo:
        _parse_csv_input(path)

    assert excinfo.value.exit_code == 2
    assert f"row {row}" in excinfo.value.message
    assert what in excinfo.value.message


@pytest.mark.parametrize("delimiter", [";", "\t"], ids=["semicolon", "tab"])
def test_a_semicolon_or_tab_separated_export_is_read_as_two_columns(
    tmp_path: Path, delimiter: str
) -> None:
    """A locale's Excel "CSV" uses `;`, and was read as one column."""
    path = tmp_path / "list.csv"
    path.write_text(f"code{delimiter}label\nA{delimiter}Alpha\nB{delimiter}Beta\n")

    assert _parse_csv_input(path) == ("mapping", None, {"A": "Alpha", "B": "Beta"})


def test_a_label_code_header_is_a_header_and_the_columns_are_swapped(tmp_path: Path) -> None:
    """`label,code` became a data row and the codes were sent as labels."""
    path = tmp_path / "list.csv"
    path.write_text("label,code\nAlpha,A\n")

    assert _parse_csv_input(path) == ("mapping", None, {"A": "Alpha"})


def test_a_comma_in_a_quoted_value_does_not_change_the_delimiter(tmp_path: Path) -> None:
    path = tmp_path / "list.csv"
    path.write_text('code,label\nA,"Alpha, the first"\n')

    assert _parse_csv_input(path) == ("mapping", None, {"A": "Alpha, the first"})

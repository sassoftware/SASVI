# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""The live tools autoload the repo-root ``.env`` and parse it like a shell would.

``_load_dotenv`` read ``./.env`` while every tool docstring promised the
repo-root file, so a run from a subdirectory asked for ``--base-url``; an
``export KEY=value`` line set a key literally named ``export KEY``; and
``KEY=30 # seconds`` stored ``30 # seconds``.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from tools import _live_env

_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _blank_env(monkeypatch) -> None:
    for key in ("SASVI_DOTENV", "SASVI_BASE_URL", "SASVI_USERNAME", "SASVI_TIMEOUT", "EXTRA"):
        monkeypatch.setenv(key, "placeholder")
        monkeypatch.delenv(key)


def test_default_path_is_the_repo_root_env_whatever_the_cwd(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    assert _live_env.REPO_DOTENV == _ROOT / ".env"
    assert _live_env.default_dotenv_path() == _ROOT / ".env"


def test_sasvi_dotenv_names_another_file(monkeypatch, tmp_path) -> None:
    other = tmp_path / "tenant.env"
    other.write_text("SASVI_BASE_URL=https://other.example.test\n", encoding="utf-8")
    monkeypatch.setenv("SASVI_DOTENV", str(other))

    assert _live_env.default_dotenv_path() == other
    _live_env._load_dotenv()
    assert os.environ["SASVI_BASE_URL"] == "https://other.example.test"


def test_load_from_a_subdirectory_still_finds_the_named_file(monkeypatch, tmp_path) -> None:
    """The cwd no longer matters: a run from website/ loads the same file."""
    dotenv = tmp_path / ".env"
    dotenv.write_text("SASVI_BASE_URL=https://viya.example.test\n", encoding="utf-8")
    monkeypatch.setenv("SASVI_DOTENV", str(dotenv))
    nested = tmp_path / "website" / "docs"
    nested.mkdir(parents=True)
    monkeypatch.chdir(nested)

    _live_env._load_dotenv()

    assert os.environ["SASVI_BASE_URL"] == "https://viya.example.test"


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("SASVI_USERNAME=u", ("SASVI_USERNAME", "u")),
        ("export SASVI_USERNAME=u", ("SASVI_USERNAME", "u")),
        ("export\tSASVI_USERNAME=u", ("SASVI_USERNAME", "u")),
        ("SASVI_TIMEOUT=30 # seconds", ("SASVI_TIMEOUT", "30")),
        ("SASVI_TIMEOUT=30\t# seconds", ("SASVI_TIMEOUT", "30")),
        ('SASVI_PASSWORD="p # not a comment"', ("SASVI_PASSWORD", "p # not a comment")),
        ("SASVI_PASSWORD='p # not a comment'", ("SASVI_PASSWORD", "p # not a comment")),
        ("URL=https://host/path#fragment", ("URL", "https://host/path#fragment")),
        ("EMPTY=", ("EMPTY", "")),
        ("  SPACED =  value  ", ("SPACED", "value")),
        ("# a comment", None),
        ("", None),
        ("no-equals-sign", None),
        ("=value", None),
    ],
)
def test_parse_dotenv_line(line: str, expected: tuple[str, str] | None) -> None:
    assert _live_env.parse_dotenv_line(line) == expected


def test_export_lines_and_inline_comments_load_as_a_shell_would(monkeypatch, tmp_path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "\n".join([
            "export SASVI_USERNAME=u",
            "SASVI_TIMEOUT=30 # seconds",
            'EXTRA="keep # this"',
        ]),
        encoding="utf-8",
    )
    monkeypatch.setenv("SASVI_DOTENV", str(dotenv))

    _live_env._load_dotenv()

    assert os.environ["SASVI_USERNAME"] == "u"
    assert "export SASVI_USERNAME" not in os.environ
    assert os.environ["SASVI_TIMEOUT"] == "30"
    assert float(os.environ["SASVI_TIMEOUT"]) == 30.0
    assert os.environ["EXTRA"] == "keep # this"


def test_exported_environment_beats_the_file(monkeypatch, tmp_path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("SASVI_USERNAME=file-user\n", encoding="utf-8")
    monkeypatch.setenv("SASVI_DOTENV", str(dotenv))
    monkeypatch.setenv("SASVI_USERNAME", "env-user")

    _live_env._load_dotenv()

    assert os.environ["SASVI_USERNAME"] == "env-user"


def test_a_missing_file_loads_nothing(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SASVI_DOTENV", str(tmp_path / "absent.env"))
    _live_env._load_dotenv()
    assert "SASVI_USERNAME" not in os.environ


def test_the_live_harness_reads_the_same_file_as_the_tools(monkeypatch, tmp_path) -> None:
    """``tests.live.support.load_repo_env`` had its own cwd-relative copy."""
    from tests.live import support

    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "export SASVI_BASE_URL=https://viya.example.test # tenant\n", encoding="utf-8"
    )
    monkeypatch.setenv("SASVI_DOTENV", str(dotenv))
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    support.load_repo_env()

    assert os.environ["SASVI_BASE_URL"] == "https://viya.example.test"

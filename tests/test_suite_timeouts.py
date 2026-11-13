# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A hung test fails in minutes instead of hanging the suite."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from tests.conftest import _SLOW_TEST_TIMEOUT_SECONDS, pytest_collection_modifyitems

_ROOT = Path(__file__).resolve().parent.parent


def test_the_suite_has_a_default_per_test_timeout() -> None:
    options = tomllib.loads((_ROOT / "pyproject.toml").read_text())["tool"]["pytest"]["ini_options"]

    assert 0 < options["timeout"] <= 300
    # "thread" also interrupts a test blocked in C code, which "signal" cannot.
    assert options["timeout_method"] == "thread"


def test_this_offline_test_runs_under_the_default(request: pytest.FixtureRequest) -> None:
    assert request.node.get_closest_marker("timeout") is None
    assert request.config.getini("timeout") == "120"


class _Item:
    """The slice of ``pytest.Item`` the collection hook touches."""

    def __init__(self, *keywords: str, own_timeout: int | None = None) -> None:
        self.keywords = dict.fromkeys(keywords, True)
        self.markers: list[pytest.Mark] = []
        if own_timeout is not None:
            self.markers.append(pytest.mark.timeout(own_timeout).mark)

    def add_marker(self, marker: pytest.MarkDecorator) -> None:
        self.markers.append(marker.mark)
        self.keywords[marker.mark.name] = True

    def get_closest_marker(self, name: str) -> pytest.Mark | None:
        return next((mark for mark in self.markers if mark.name == name), None)


class _Config:
    def getoption(self, _name: str) -> bool:
        return True


def _timeout_after_collection(item: _Item) -> tuple[object, ...] | None:
    pytest_collection_modifyitems(_Config(), [item])  # type: ignore[arg-type,list-item]
    marker = item.get_closest_marker("timeout")
    return None if marker is None else marker.args


# The ids are prefixed because pytest turns a bare id into a keyword, and a test
# whose own keywords include "live" is skipped offline by the hook under test.
@pytest.mark.parametrize(
    "keyword",
    ["live", "live_data", "perf", "perf_live", "perf_micro"],
    ids=lambda keyword: f"marked-{keyword}",
)
def test_live_and_perf_tests_get_the_wider_limit(keyword: str) -> None:
    assert _timeout_after_collection(_Item(keyword)) == (_SLOW_TEST_TIMEOUT_SECONDS,)


def test_an_offline_test_keeps_the_default() -> None:
    assert _timeout_after_collection(_Item("smoke_free")) is None


def test_a_test_that_set_its_own_timeout_keeps_it() -> None:
    assert _timeout_after_collection(_Item("live", own_timeout=30)) == (30,)

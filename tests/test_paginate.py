# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the shared progress-capped paginator.

Covers the two failure modes hard rule 8 forbids: an unbounded loop against a
server that never advances (hang/OOM), and silent truncation when a page is
short or a server total is omitted. Both sync and async variants are exercised.
"""

from __future__ import annotations

import asyncio
import logging

import pytest

from sasvi._service_utils import Page, paginate, paginate_async
from sasvi.errors import IncompleteListingError


def _collect_async(agen) -> list:
    async def run() -> list:
        return [item async for item in agen]

    return asyncio.run(run())


def test_paginate_walks_all_pages_until_short_page() -> None:
    pages = [[1, 2], [3, 4], [5]]

    def fetch(start: int, limit: int) -> list[int]:
        index = start // 2
        return pages[index] if index < len(pages) else []

    assert list(paginate(fetch, page_size=2, id_of=lambda x: x)) == [1, 2, 3, 4, 5]


def test_paginate_respects_max_items() -> None:
    def fetch(start: int, limit: int) -> list[int]:
        return list(range(start, start + limit))

    assert list(paginate(fetch, page_size=10, max_items=25, id_of=lambda x: x)) == list(range(25))


def test_paginate_raises_on_a_non_advancing_server() -> None:
    # A server that ignores ``start`` and re-serves the same full page forever
    # must terminate via the repeat guard, not loop until OOM. It raises
    # instead of returning a silently truncated result.
    calls = {"n": 0}

    def fetch(start: int, limit: int) -> list[int]:
        calls["n"] += 1
        return [1, 2]  # always a full page, always the same ids

    with pytest.raises(IncompleteListingError) as raised:
        list(paginate(fetch, page_size=2, id_of=lambda x: x, label="Test"))

    assert raised.value.reason == "repeated_page"
    assert raised.value.label == "Test"
    assert raised.value.next_start == 2
    # A handful of calls, not thousands.
    assert calls["n"] == 2


def test_paginate_page_cap_bounds_a_pathological_advancing_server() -> None:
    # A server that advances just enough to defeat the repeat guard (new id each
    # page) is still bounded by the page cap.
    def fetch(start: int, limit: int) -> list[int]:
        return [start]  # one new id per page, never short, never repeats

    with pytest.raises(IncompleteListingError) as raised:
        list(paginate(fetch, page_size=1, max_items=None, id_of=lambda x: x, label="Test"))

    assert raised.value.reason == "page_cap"
    assert raised.value.pages_fetched == 10_001


def test_paginate_rejects_bad_page_size() -> None:
    with pytest.raises(ValueError, match="page_size"):
        list(paginate(lambda start, limit: [], page_size=0))


def test_paginate_async_parity() -> None:
    pages = [[1, 2], [3, 4], [5]]

    async def fetch(start: int, limit: int) -> list[int]:
        index = start // 2
        return pages[index] if index < len(pages) else []

    assert _collect_async(paginate_async(fetch, page_size=2, id_of=lambda x: x)) == [1, 2, 3, 4, 5]


def test_paginate_async_raises_on_a_non_advancing_server() -> None:
    calls = {"n": 0}

    async def fetch(start: int, limit: int) -> list[int]:
        calls["n"] += 1
        return [1, 2]

    with pytest.raises(IncompleteListingError) as raised:
        _collect_async(paginate_async(fetch, page_size=2, id_of=lambda x: x))

    assert raised.value.reason == "repeated_page"
    assert calls["n"] == 2


# ---------------------------------------------------------------------------
# Follow the server's own total instead of guessing from page size
# ---------------------------------------------------------------------------


def test_a_server_total_beats_a_short_page() -> None:
    # A server that caps `limit` below what was asked used to end the walk at
    # the first short page, silently returning part of the collection.
    calls: list[tuple[int, int]] = []

    def fetch(start: int, limit: int) -> Page[int]:
        calls.append((start, limit))
        rows = list(range(start, min(start + 2, 5)))
        return Page(items=rows, total=5)

    assert list(paginate(fetch, page_size=10, id_of=lambda x: x)) == [0, 1, 2, 3, 4]
    assert calls == [(0, 10), (2, 10), (4, 10)]


def test_a_short_last_page_ends_the_walk_without_an_extra_request() -> None:
    calls = 0

    def fetch(start: int, limit: int) -> Page[int]:
        nonlocal calls
        calls += 1
        return Page(items=list(range(start, min(start + 2, 3))), total=3)

    assert list(paginate(fetch, page_size=2, id_of=lambda x: x)) == [0, 1, 2]
    assert calls == 2  # the short second page ends it


def test_a_total_never_ends_a_walk_that_is_still_returning_full_pages() -> None:
    # Some services report the page length as `count`. Trusting that as an upper
    # bound would truncate the collection at page one, so a full page always
    # costs one more request.
    calls: list[int] = []

    def fetch(start: int, limit: int) -> Page[int]:
        calls.append(start)
        rows = list(range(start, min(start + 2, 5)))
        return Page(items=rows, total=len(rows))

    assert list(paginate(fetch, page_size=2, id_of=lambda x: x)) == [0, 1, 2, 3, 4]
    assert calls == [0, 2, 4]


def test_consumed_advances_the_offset_when_rows_are_filtered_out() -> None:
    # The page callable drops a row it cannot bind; the offset must still move
    # by what the server returned, or the walk re-reads it forever.
    calls: list[int] = []

    def fetch(start: int, limit: int) -> Page[int]:
        calls.append(start)
        rows = list(range(start, min(start + 2, 6)))
        kept = [row for row in rows if row % 2 == 0]
        return Page(items=kept, total=6, consumed=len(rows))

    assert list(paginate(fetch, page_size=2, id_of=lambda x: x)) == [0, 2, 4]
    # Offsets move by rows returned, not by rows kept; the last full page costs
    # one confirming request.
    assert calls == [0, 2, 4, 6]


def test_rows_running_out_early_warns_by_default(caplog: pytest.LogCaptureFixture) -> None:
    def fetch(start: int, limit: int) -> Page[int]:
        rows = list(range(start, min(start + 2, 2)))
        return Page(items=rows, total=10)

    with caplog.at_level(logging.WARNING, logger="sasvi"):
        assert list(paginate(fetch, page_size=2, id_of=lambda x: x, label="Docs")) == [0, 1]

    # A count can include rows this caller cannot see, so this is not an error.
    assert any("short of the 10 rows" in r.getMessage() for r in caplog.records)


def test_rows_running_out_early_raises_for_a_read_modify_write_caller() -> None:
    def fetch(start: int, limit: int) -> Page[int]:
        rows = list(range(start, min(start + 2, 2)))
        return Page(items=rows, total=10)

    with pytest.raises(IncompleteListingError) as raised:
        list(
            paginate(
                fetch,
                page_size=2,
                id_of=lambda x: x,
                label="Synonyms",
                on_short_of_total="raise",
            )
        )

    assert raised.value.reason == "short_of_total"
    assert raised.value.server_total == 10


def test_max_items_still_ends_the_walk_normally() -> None:
    def fetch(start: int, limit: int) -> Page[int]:
        return Page(items=list(range(start, start + limit)), total=1000)

    assert list(paginate(fetch, page_size=10, max_items=25, id_of=lambda x: x)) == list(range(25))


def test_async_follows_the_server_total_too() -> None:
    async def fetch(start: int, limit: int) -> Page[int]:
        return Page(items=list(range(start, min(start + 2, 5))), total=5)

    assert _collect_async(paginate_async(fetch, page_size=10, id_of=lambda x: x)) == [0, 1, 2, 3, 4]
